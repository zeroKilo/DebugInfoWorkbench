"""Private source-pinned edit staging and read-only fixed-size member planning.

This draft is not a native writer or a public editing API. Its plans describe
requested final layouts, not producer qualification or permission to publish.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct

from . import codeview
from .editing import BUILTINS
from .errors import PdbError
from .pdb_edit_budget import _budget, _check_stream_budget, _DEFAULT_BUDGET
from .metadata_primitives import _RowStore, canonical_utf8, encode_metadata, load_metadata
from .pdb import PDB
from .pdb_edit_source import read_edit_tpi
from .typed_source_differential import inspect_source_udt
from .types import TypeIndex
from .util import file_sha256

SCHEMA = 'workbench.pdb.edit_metadata.v1'
_MAX_BYTES = _DEFAULT_BUDGET.metadata_bytes
_MAX_EDITS = _DEFAULT_BUDGET.fixed_rows
_MAX_SOURCE_BYTES = _DEFAULT_BUDGET.source_bytes
_MAX_RECORDS = _DEFAULT_BUDGET.tpi_records
_HASH = re.compile(r'[0-9a-f]{64}')
# Deliberately exclude pointer encodings and bool corrections. Width is not
# evidence for C++ meaning; these are only the bounded scalar layout rules.
_SCALARS = {index: width for name, (index, width) in BUILTINS.items()
            if not name.startswith('cv_64p')}
_SPLIT_TYPES = {BUILTINS[name][0] for name in ('int8', 'uint8', 'int16', 'uint16',
                'int32', 'uint32', 'int64', 'uint64', 'float32', 'float64')}
_BOOL = BUILTINS['bool8'][0]


def _reject(reason):
    raise PdbError('PDB_EDIT_METADATA_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _sha(raw):
    return hashlib.sha256(raw).hexdigest()

def _hash(value):
    return type(value) is str and _HASH.fullmatch(value) is not None

def _shape(value, keys, reason):
    _require(type(value) is dict and set(value) == set(keys), reason)

def _integer(value, low, high):
    return type(value) is int and low <= value <= high

def _text(value, limit):
    return (type(value) is str and bool(value.strip()) and '\0' not in value
            and len(value.encode('utf-8')) <= limit)

def _member(row):
    _shape(row, ('name', 'offset', 'type_index'), 'MEMBER_SHAPE')
    _require(_text(row['name'], 128), 'MEMBER_NAME')
    _require(_integer(row['offset'], 0, 65535), 'MEMBER_OFFSET')
    _require(type(row['type_index']) is int and row['type_index'] in _SCALARS, 'MEMBER_TYPE')
    return _SCALARS[row['type_index']]

def _validate_row(row):
    _shape(row, ('target', 'original', 'replacement', 'evidence'), 'EDIT_SHAPE')
    target = row['target']
    _shape(target, ('type_index', 'name', 'record_sha256', 'field_list_index',
                    'field_list_sha256'), 'TARGET_SHAPE')
    _require(_integer(target['type_index'], 0x1000, 0xffffffff) and
             _integer(target['field_list_index'], 0x1000, 0xffffffff), 'TARGET_INDEX')
    _require(_text(target['name'], 512), 'TARGET_NAME')
    _require(_hash(target['record_sha256']) and _hash(target['field_list_sha256']), 'TARGET_HASH')
    evidence = row['evidence']
    _shape(evidence, ('declaration', 'layout'), 'EVIDENCE_SHAPE')
    _require(all(_text(v, 2048) for v in evidence.values()), 'EVIDENCE_REQUIRED')
    original, parts = row['original'], row['replacement']
    width = _member(original)
    _require(type(parts) is list and 1 <= len(parts) <= 2, 'REPLACEMENT_COUNT')
    at = original['offset']
    for part in parts:
        size = _member(part)
        _require(part['offset'] == at, 'REPLACEMENT_GEOMETRY')
        at += size
    _require(at == original['offset'] + width and at <= 65536, 'REPLACEMENT_WIDTH')
    _require(len({p['name'] for p in parts}) == len(parts), 'REPLACEMENT_NAME_COLLISION')
    _require(parts != [original], 'NO_CHANGE')
    if len(parts) == 2:
        _require(original['type_index'] in _SPLIT_TYPES and
                 all(p['type_index'] in _SPLIT_TYPES for p in parts) and
                 original['name'] not in {p['name'] for p in parts}, 'SPLIT_UNSUPPORTED')
    elif parts[0]['type_index'] != original['type_index']:
        _require(_BOOL not in (parts[0]['type_index'], original['type_index']), 'BOOL_CORRECTION_UNSUPPORTED')
    return target['type_index'], original['offset']

def _encode(value):
    return encode_metadata(value, _reject, integer_bits=64)


class _EditMetadata:
    """Single-threaded draft store; exact replays are idempotent."""
    def __init__(self, source, *, expected_source_sha256, budget=None):
        self._budget = _budget(budget)
        _require(_hash(expected_source_sha256), 'SOURCE_HASH')
        self._source = Path(source).resolve(strict=True)
        self._digest = expected_source_sha256
        self._check_source()
        self._header = {'schema': canonical_utf8(SCHEMA), 'source_sha256': canonical_utf8(self._digest)}
        self._store = _RowStore(('edits',))
        self._base_bytes = len(self.snapshot())

    def _check_source(self):
        _require(self._source.is_file() and self._source.stat().st_size <= self._budget.source_bytes, 'SOURCE_BUDGET')
        _require(file_sha256(self._source) == self._digest, 'SOURCE_DRIFT')

    def fragment(self, edits):
        """Seal locally authored rows; source/layout validation remains separate."""
        payload = {'schema': SCHEMA, 'source_sha256': self._digest, 'edits': edits}
        raw = _encode(payload)
        _require(len(raw) <= self._budget.metadata_bytes, 'BYTE_BUDGET')
        detached = json.loads(raw)
        sealed = {**detached, 'manifest': {'payload_sha256': _sha(raw)}}
        _require(len(_encode(sealed)) <= self._budget.metadata_bytes, 'BYTE_BUDGET')
        return sealed

    def add_metadata(self, document, *, expected_sha256=None):
        """Stage a sealed document atomically, accepting paths or dictionaries."""
        if isinstance(document, (str, Path)):
            if expected_sha256 is not None:
                _require(_hash(expected_sha256), 'INPUT_HASH')
            document = load_metadata(document, self._budget.metadata_bytes, _reject, expected_sha256=expected_sha256)
        else:
            _require(expected_sha256 is None, 'INPUT_HASH_REQUIRES_PATH')
        raw = _encode(document)
        _require(len(raw) <= self._budget.metadata_bytes, 'BYTE_BUDGET')
        doc = json.loads(raw)
        _require(type(doc) is dict, 'DOCUMENT_SHAPE')
        _shape(doc, ('schema', 'source_sha256', 'manifest', 'edits') if 'edits' in doc else
               ('schema', 'source_sha256', 'manifest'), 'DOCUMENT_SHAPE')
        _require(doc['schema'] == SCHEMA, 'SCHEMA')
        _require(doc['source_sha256'] == self._digest, 'SOURCE_PIN')
        manifest = doc.pop('manifest')
        _shape(manifest, ('payload_sha256',), 'MANIFEST_SHAPE')
        _require(manifest['payload_sha256'] == _sha(_encode(doc)), 'MANIFEST_MISMATCH')
        edits = doc.get('edits', [])
        _require(type(edits) is list and len(edits) <= self._budget.fixed_rows, 'ROW_BUDGET')
        batch = self._store.batch()
        # A separate owner pin check prevents inconsistent fragments referring
        # to different versions of the same original type/field list.
        targets = {key[0]: json.loads(value)['target'] for key, value in self._store.rows['edits'].items()}
        seen = set()
        for row in edits:
            key = _validate_row(row)
            _require(key not in seen, 'DUPLICATE_ROW')
            seen.add(key)
            _require(targets.setdefault(key[0], row['target']) == row['target'], 'OWNER_PIN_CONFLICT')
            batch.add('edits', key, _encode(row), _reject)
        _require(self._store.count + batch.count_delta <= self._budget.fixed_rows, 'ROW_BUDGET')
        _require(batch.projected_size(self._base_bytes) <= self._budget.metadata_bytes, 'BYTE_BUDGET')
        self._check_source()
        batch.commit()
        return batch.count_delta

    def revision(self):
        return self._store.snapshot_token(self._header, self._budget.metadata_bytes, _reject)[0]

    def snapshot(self):
        return self._store.snapshot_token(self._header, self._budget.metadata_bytes, _reject, materialize=True)[1]

    def validate(self, *, single_structure=False):
        """Check physical source pins and final fixed-size layouts; emit nothing."""
        self._check_source()
        revision = self.revision()
        grouped = defaultdict(list)
        for raw in self._store.ordered_rows().get('edits', []):
            row = json.loads(raw)
            grouped[row['target']['type_index']].append(row)
        plans = []
        with PDB(self._source) as pdb:
            _check_stream_budget(pdb.msf, self._budget, _reject)
            size = pdb.msf.stream_size(2)
            _require(size is not None and size <= self._budget.source_bytes, 'TPI_BUDGET')
            tpi = pdb.msf.read_stream_range(2, 0, min(size, 56))
            # Bound record count before the graph and decoded inventory.
            _require(len(tpi) >= 56, 'TPI_HEADER')
            first, end = struct.unpack_from('<II', tpi, 8)
            _require(first == 0x1000 and first <= end <= first + self._budget.tpi_records, 'TPI_RECORD_BUDGET')
            graph, _ = pdb.reference_graph_tpi()
            _require(len(graph.edges) <= self._budget.dependency_edges, 'EDGE_BUDGET')
            _require(pdb.validate_reference_graph(graph)['source_sha256'] == self._digest, 'SOURCE_GRAPH')
            records = pdb.tpi()['records']
            native = read_edit_tpi(pdb, records, single_structure=single_structure and not grouped)
            index = TypeIndex(records)
            owners = defaultdict(list)
            for record in records:
                if record.kind in (codeview.LF_STRUCTURE, codeview.LF_CLASS, codeview.LF_UNION) and not record.forward:
                    owners[record.field_list].append(record.index)
            continuation_targets = {e.target_node for e in graph.edges if e.relation == 'field_continuation'}
            continued = {n.location.type_index for n in graph.nodes if n.id in continuation_targets}
            for owner, edits in sorted(grouped.items()):
                target = edits[0]['target']
                info = inspect_source_udt(records, owner)
                field = info['field_list_index']
                _require(info['name'] == target['name'] and field == target['field_list_index'], 'OWNER_IDENTITY')
                _require(owners[field] == [owner] and field not in continued, 'SHARED_FIELDLIST')
                _require(_sha(native.rows[owner - first]) == target['record_sha256'] and
                         _sha(native.rows[field - first]) == target['field_list_sha256'], 'RECORD_PIN_MISMATCH')
                chain = index._fieldlist_chain(field)
                if chain is not None and len(chain) > 1:
                    members, complete = index.members(index.get(owner), allow_nested=False,
                                                      follow_continuations=True)
                else:
                    chain = None
                    members, complete = index.members(index.get(owner), allow_nested=False)
                _require(complete, 'FIELDLIST_INCOMPLETE')
                prior = [{'name': m.name, 'offset': m.offset, 'type_index': m.type_index} for m in members]
                by_offset = {r['original']['offset']: r for r in edits}
                actual = {m['offset']: m for m in prior}
                _require(all(actual.get(off) == r['original'] for off, r in by_offset.items()), 'ORIGINAL_MEMBER_MISMATCH')
                final = [part for m in prior for part in (by_offset[m['offset']]['replacement']
                         if m['offset'] in by_offset else [m])]
                _require(len({m['name'] for m in final}) == len(final), 'FINAL_NAME_COLLISION')
                _require(len(final) <= 65535, 'FINAL_MEMBER_COUNT')
                row = {'target': target, 'size': info['size'], 'original_members': prior,
                       'desired_members': final, 'edits': edits}
                if chain is not None:
                    row['field_list_chain'] = chain
                    row['field_list_chain_pins'] = [_sha(native.rows[ix - first]) for ix in chain]
                plans.append(row)
        self._check_source()
        _require(self.revision() == revision, 'REVISION_DRIFT')
        return {'status': 'FIXED_SIZE_EDIT_PLAN_CHECKED', 'source_sha256': self._digest,
                'revision': revision, 'edit_count': self._store.count, 'owners': plans,
                'authorizes_native_output': False, 'native_abi_certified': False,
                'independent_verification': False}
