"""Private read-only growth layout planner over exact physical TPI identities.

One scalar tail append, with explicit final layouts for every observed by-value
owner. No topology selector, inferred offsets, alias resolution, native writer,
or cross-stream/ABI admission. Unqualified geometry fails closed.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

from . import codeview
from .editing import BUILTINS, numeric
from .errors import PdbError
from .metadata_primitives import encode_metadata
from .pdb import PDB
from .pdb_edit_dependencies import inspect_dependencies
from .pdb_edit_budget import _budget
from .pdb_edit_source import read_edit_tpi
from .types import TypeIndex
from .udt_member_rename_differential import _members
from .util import file_sha256

_SCALAR = {v[0]: v[1] for n, v in BUILTINS.items() if not n.startswith('cv_64p')}
_APPEND = {BUILTINS[n][0] for n in ('int8', 'uint8', 'int16', 'uint16', 'int32',
                                   'uint32', 'int64', 'uint64', 'float32')}
_OWNER_KINDS = {codeview.LF_STRUCTURE, codeview.LF_CLASS}
_MAX_SIZE = (1 << 64) - 1
_GLOBAL_HOLD = 'IPI_SYMBOL_PRODUCER_AND_ABI_CLOSURE_NOT_CERTIFIED'


def _fail(reason):
    raise PdbError('PDB_EDIT_RESIZE_' + reason)

def _require(condition, reason):
    if not condition:
        _fail(reason)

def _sha(raw):
    return hashlib.sha256(raw).hexdigest()

def _integer(value, low, high):
    return type(value) is int and low <= value <= high

def _text(value, limit):
    return (type(value) is str and bool(value.strip()) and '\0' not in value
            and len(value.encode('utf-8')) <= limit)

def _exact(row, keys, reason):
    _require(type(row) is dict and set(row) == set(keys), reason)

def _declarations(layouts, budget=None):
    budget = _budget(budget)
    raw = encode_metadata(layouts, _fail, integer_bits=64)
    _require(len(raw) <= budget.metadata_bytes, 'METADATA_BUDGET')
    rows = json.loads(raw)
    _require(type(rows) is list and 1 <= len(rows) <= budget.resize_owners, 'OWNER_BUDGET')
    result = {}
    for row in rows:
        _exact(row, ('index', 'name', 'record_sha256', 'field_list_index', 'field_list_sha256',
                     'old_size', 'size', 'alignment', 'members', 'evidence'), 'LAYOUT_SHAPE')
        ix = row['index']
        _require(_integer(ix, 0x1000, 0xffffffff) and ix not in result, 'OWNER_INDEX')
        _require(_integer(row['field_list_index'], 0x1000, 0xffffffff), 'FIELDLIST_INDEX')
        _require(_text(row['name'], 512), 'OWNER_NAME')
        _require(_integer(row['old_size'], 1, _MAX_SIZE) and
                 _integer(row['size'], row['old_size'] + 1, _MAX_SIZE), 'GROWTH_SIZE')
        _require(type(row['alignment']) is int and row['alignment'] in (1, 2, 4, 8), 'ALIGNMENT')
        _exact(row['evidence'], ('declaration', 'layout', 'dependency_review'), 'EVIDENCE_SHAPE')
        _require(all(_text(v, 2048) for v in row['evidence'].values()), 'EVIDENCE_REQUIRED')
        members = row['members']
        _require(type(members) is list and 1 <= len(members) <= budget.resize_members, 'MEMBER_BUDGET')
        for member in members:
            _exact(member, ('name', 'type_index', 'offset'), 'MEMBER_SHAPE')
            _require(_text(member['name'], 128) and _integer(member['type_index'], 1, 0xffffffff)
                     and _integer(member['offset'], 0, _MAX_SIZE), 'MEMBER_VALUE')
        _require(len({m['name'] for m in members}) == len(members), 'DUPLICATE_MEMBER')
        result[ix] = row
    return result

def _geometry(members, size, widths, alignments, alignment):
    """Strict contiguous natural-alignment subset; no invented padding."""
    at = 0
    largest = 1
    for m in members:
        t = m['type_index']
        _require(t in widths and t in alignments, 'UNSUPPORTED_MEMBER_STORAGE')
        a, w = alignments[t], widths[t]
        _require(m['offset'] == at and at % a == 0, 'MEMBER_GEOMETRY')
        largest = max(largest, a)
        at += w
        _require(at <= size, 'MEMBER_BOUNDS')
    _require(at == size and alignment == largest and size % alignment == 0, 'LAYOUT_SIZE_ALIGNMENT')

def _owner_suffix(row, old_size, name, props):
    """Validate the original identity bytes before moving and repadding them."""
    start = 20 + len(numeric(old_size))
    end = row.find(b'\0', start)
    _require(end > start and row[start:end] == name.encode('utf-8'), 'OWNER_NAME_BYTES')
    if props & 0x200:
        unique = end + 1
        end = row.find(b'\0', unique)
        _require(end > unique, 'OWNER_UNIQUE_NAME')
        try:
            row[unique:end].decode('utf-8', 'strict')
        except UnicodeDecodeError:
            _fail('OWNER_UNIQUE_NAME')
    pad = (-end - 1) % 4
    _require(row[end+1:] == bytes(range(0xf0 + pad, 0xf0, -1)), 'OWNER_PADDING')
    return row[start:end+1]

def _plan_resize(source, *, expected_source_sha256, root_index, layouts, budget=None):
    """Validate explicitly supplied final layouts, returning a non-emitting plan.

    Physical direct by-value TPI closure is required; ordinary pointer inbound
    edges are reported but do not propagate size. Unknown leaves, aliases,
    complex storage or other references remain held. Source and full record
    hashes pin the declarations. This never grants write authorization.
    """
    budget = _budget(budget)
    proposed = _declarations(layouts, budget)
    source = Path(source).resolve(strict=True)
    inventory = inspect_dependencies(source, expected_source_sha256=expected_source_sha256,
                                     type_index=root_index, max_records=budget.tpi_records,
                                     max_source_bytes=budget.source_bytes, max_edges=budget.dependency_edges)
    holds = set(inventory['explicit_holds']) - {_GLOBAL_HOLD}
    _require(not holds and not inventory['unresolved_tpi_records'],
             'DEPENDENCY_HELD:' + ','.join(sorted(holds)))
    order = inventory['observed_aggregate_order']
    _require(set(proposed) == set(order) and root_index in proposed, 'EXACT_OWNER_SET')
    old_width, final_width = dict(_SCALAR), dict(_SCALAR)
    alignment_by_type = dict(_SCALAR)
    results = []
    with PDB(source) as pdb:
        decoded = pdb.tpi()['records']
        native = read_edit_tpi(pdb, decoded)
        _require(struct.unpack_from('<I', native.raw)[0] == 20040203, 'TPI_VERSION')
        index = TypeIndex(decoded)
        owners = Counter(r.field_list for r in decoded if r.field_list and not r.forward)
        names = Counter(r.name for r in decoded if r.kind in
                        (_OWNER_KINDS | {codeview.LF_UNION}) and not r.forward)
        for ix in order:
            spec = proposed[ix]
            r = index.get(ix)
            _require(r is not None and r.kind in _OWNER_KINDS and not r.forward
                     and r.name == spec['name'] and r.size == spec['old_size']
                     and r.field_list == spec['field_list_index'], 'OWNER_IDENTITY')
            _require(names[r.name] == 1 and owners[r.field_list] == 1, 'OWNER_AMBIGUITY')
            _require(0x1000 <= r.field_list < 0x1000 + len(native.rows), 'FIELDLIST_BOUNDS')
            row, fl = native.rows[ix - 0x1000], native.rows[r.field_list - 0x1000]
            _require(_sha(row) == spec['record_sha256'] and
                     _sha(fl) == spec['field_list_sha256'], 'RECORD_PIN_MISMATCH')
            _require(len(row) >= 24 and row.startswith(numeric(r.size), 20), 'ORIGINAL_SIZE')
            count, props, fi, derived, vshape = struct.unpack_from('<HHIII', row, 4)
            _require(props in (0, 0x200) and fi == r.field_list and not derived and not vshape,
                     'OWNER_PROPERTIES')
            _owner_suffix(row, r.size, r.name, props)
            original = [{'name': m['name'], 'type_index': m['type'], 'offset': m['offset']}
                        for m in _members(fl)]
            decoded_members, complete = index.members(r, allow_nested=False)
            _require(complete and count == len(original) and original == [
                {'name': m.name, 'type_index': m.type_index, 'offset': m.offset}
                for m in decoded_members], 'FIELDLIST_DISAGREEMENT')
            _require(len({m['name'] for m in original}) == len(original), 'SOURCE_DUPLICATE_MEMBER')
            desired = spec['members']
            identities = lambda members: [(m['name'], m['type_index']) for m in members]
            if ix == root_index:
                _require(len(desired) == len(original) + 1 and desired[:-1] == original
                         and all(m['type_index'] in _SCALAR for m in original)
                         and desired[-1]['type_index'] in _APPEND, 'ROOT_TAIL_APPEND_ONLY')
            else:
                _require(identities(desired) == identities(original), 'DEPENDENT_MEMBER_IDENTITY')
            a = spec['alignment']
            _geometry(original, r.size, old_width, alignment_by_type, a)
            _geometry(desired, spec['size'], final_width, alignment_by_type, a)
            old_width[ix], final_width[ix], alignment_by_type[ix] = r.size, spec['size'], a
            results.append({'index': ix, 'name': r.name, 'record_sha256': spec['record_sha256'],
                            'field_list_index': r.field_list, 'field_list_sha256': spec['field_list_sha256'],
                            'old_size': r.size, 'size': spec['size'], 'alignment': a,
                            'original_members': original, 'members': desired, 'evidence': spec['evidence']})
    _require(file_sha256(source) == expected_source_sha256, 'SOURCE_DRIFT')
    return {'status': 'READ_ONLY_GROWTH_LAYOUTS_VALIDATED', 'source_sha256': expected_source_sha256,
            'root_index': root_index, 'owner_order': order, 'layouts': results,
            'metadata_sha256': _sha(encode_metadata([proposed[i] for i in sorted(proposed)], _fail,
                                                     integer_bits=64)),
            'observed_owner_edges': inventory['direct_member_owner_edges'],
            'pointer_boundaries': inventory['other_inbound_references'],
            'explicit_holds': inventory['explicit_holds'], 'write_authorized': False,
            'complete_dependency_closure_certified': False, 'native_abi_certified': False,
            'candidate_bytes_generated': False}
