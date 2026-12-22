"""Bounded private append declarations for the unified existing-PDB editor.

Only new, nonempty public scalar structures and integral enums. Existing
identities are never reused; producer-specific and ABI closure remain held.
"""
import struct

from . import editing, codeview
from .errors import PdbError
from .pdb_edit_metadata import _SCALARS, _text, _integer
from .pdb_edit_resize import _geometry
from .pdb_edit_budget import _budget

# Exact fundamental integer encodings; no pointer, bool or float enum base.
_ENUMS = {editing.BUILTINS[n][0]: (editing.BUILTINS[n][1], n.startswith('int'))
          for n in ('int8','uint8','int16','uint16','int32','uint32','int64','uint64')}

# Padded leaf bytes that fit one LF_FIELDLIST fragment. A non-final fragment
# also carries the 8-byte LF_INDEX leaf: 65524 + 8 <= 0xfffd payload bytes.
_MAX_FIELD_CHUNK = 65524
_MAX_FIELD_LAST = 65532


def _reject(reason):
    raise PdbError('PDB_EDIT_ADDITIONS_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _normalize_additions(rows, budget=None):
    budget = _budget(budget)
    _require(type(rows) is list and len(rows) <= budget.addition_rows, 'DECLARATION_BUDGET')
    found = {}
    for r in rows:
        _require(type(r) is dict and r.get('kind') in ('structure','enum'), 'KIND')
        kind = r['kind']
        keys = {'kind','name','evidence'} | ({'size','alignment','members'} if kind == 'structure' else {'underlying','enumerators'})
        _require(set(r) == keys and _text(r['name'],512), 'DECLARATION_SHAPE')
        _require(type(r['evidence']) is dict and set(r['evidence']) == {'declaration','layout'} and
                 all(_text(v,2048) for v in r['evidence'].values()), 'EVIDENCE_REQUIRED')
        _require(r['name'] not in found, 'DUPLICATE_DECLARATION')
        if kind == 'structure':
            _require(_integer(r['size'],1,(1<<64)-1) and type(r['alignment']) is int and r['alignment'] in (1,2,4,8), 'SIZE_ALIGNMENT')
            ms = r['members']
            _require(type(ms) is list and 1 <= len(ms) <= budget.type_members, 'MEMBER_BUDGET')
            for m in ms:
                _require(type(m) is dict and set(m) == {'name','type_index','offset'} and _text(m['name'],128)
                         and type(m['type_index']) is int and 0 <= m['type_index'] <= 0xffffffff
                         and (m['type_index'] in _SCALARS or m['type_index'] >= 0x1000)
                         and _integer(m['offset'],0,(1<<64)-1), 'MEMBER_SHAPE')
            _require(len({m['name'] for m in ms}) == len(ms), 'MEMBER_COLLISION')
            if all(m['type_index'] in _SCALARS for m in ms):
                _geometry(ms,r['size'],_SCALARS,_SCALARS,r['alignment'])
        else:
            base = r['underlying']
            _require(type(base) is int and base in _ENUMS, 'ENUM_BASE')
            width,signed = _ENUMS[base]
            lo,hi = (-(1 << (width*8-1)), (1 << (width*8-1))-1) if signed else (0,(1 << (width*8))-1)
            es = r['enumerators']
            _require(type(es) is list and 1 <= len(es) <= budget.enum_values, 'ENUMERATOR_BUDGET')
            for e in es:
                _require(type(e) is list and len(e) == 2 and _text(e[0],128) and _integer(e[1],lo,hi), 'ENUMERATOR_VALUE')
            _require(len({e[0] for e in es}) == len(es), 'ENUMERATOR_COLLISION')
        # LF_FIELDLIST uses a 16-bit record length. Longer lists are split
        # into LF_INDEX-linked fragments by the canonical addition writer.
        if kind == 'structure':
            lengths = (9 + len(editing.numeric(m['offset'])) + len(m['name'].encode('utf-8')) for m in ms)
        else:
            lengths = (5 + len(editing.numeric(e[1])) + len(e[0].encode('utf-8')) for e in es)
        _require(all((n + 3) & ~3 <= _MAX_FIELD_LAST for n in lengths), 'FIELDLIST_LENGTH_UNSUPPORTED')
        found[r['name']] = r
    return [found[n] for n in sorted(found)]

def _addition_fields(r):
    """Return the unpadded field leaves of one addition declaration."""
    if r['kind'] == 'structure':
        return [struct.pack('<HHI', codeview.LF_MEMBER, 3, m['type_index']) +
                editing.numeric(m['offset']) + editing._text(m['name']) for m in r['members']]
    return editing._checked_enum_entries(r['enumerators'], r['underlying'], _ENUMS[r['underlying']][0])

def _split_fields(fields):
    """Greedy LF_FIELDLIST fragmentation.

    While the remaining leaves exceed the 65532-byte final-chunk capacity, a
    chunk takes leaves up to 65524 padded bytes and ends with an 8-byte LF_INDEX.
    """
    sizes = [(len(leaf) + 3) & ~3 for leaf in fields]
    _require(all(size <= _MAX_FIELD_LAST for size in sizes), 'FIELDLIST_LENGTH_UNSUPPORTED')
    total = sum(sizes)
    chunks = []
    start = 0
    while total > _MAX_FIELD_LAST:
        used = 0
        stop = start
        while stop < len(fields) and used + sizes[stop] <= _MAX_FIELD_CHUNK:
            used += sizes[stop]
            stop += 1
        _require(stop > start, 'FIELDLIST_LENGTH_UNSUPPORTED')
        chunks.append(fields[start:stop])
        total -= used
        start = stop
    chunks.append(fields[start:])
    return chunks

def _fragment_count(fields):
    return len(_split_fields(fields))

def _shape_of(type_index, index, depth=0):
    """(width, alignment) of an existing source TPI value type.

    Scalars use the fundamental widths; LF_POINTER width comes from its
    attributes; LF_ARRAY size from the record and alignment from its element;
    LF_MODIFIER passes through to its underlying type.
    """
    if type_index in _SCALARS:
        return _SCALARS[type_index], _SCALARS[type_index]
    _require(depth <= 8, 'UNSUPPORTED_MEMBER_STORAGE')
    record = index.get(type_index)
    _require(record is not None, 'UNKNOWN_MEMBER_TYPE')
    if record.kind == editing.LF_POINTER:
        _require(len(record.payload) >= 8, 'UNSUPPORTED_MEMBER_STORAGE')
        width = (struct.unpack_from('<I', record.payload, 4)[0] >> 13) & 0x3f
        _require(width in (1, 2, 4, 8), 'UNSUPPORTED_MEMBER_STORAGE')
        return width, width
    if record.kind == editing.LF_ARRAY:
        _require(len(record.payload) >= 10, 'UNSUPPORTED_MEMBER_STORAGE')
        element = struct.unpack_from('<I', record.payload, 0)[0]
        size, _ = codeview.numeric_leaf(record.payload, 8)
        _require(size is not None and size > 0, 'UNSUPPORTED_MEMBER_STORAGE')
        _, alignment = _shape_of(element, index, depth + 1)
        return size, alignment
    if record.kind == editing.LF_MODIFIER:
        _require(len(record.payload) >= 8, 'UNSUPPORTED_MEMBER_STORAGE')
        return _shape_of(struct.unpack_from('<I', record.payload, 0)[0], index, depth + 1)
    _reject('UNSUPPORTED_MEMBER_STORAGE')

def _member_shapes(members, index):
    widths, alignments = {}, {}
    for m in members:
        t = m['type_index']
        if t in _SCALARS:
            widths[t] = alignments[t] = _SCALARS[t]
        else:
            widths[t], alignments[t] = _shape_of(t, index)
    return widths, alignments

def _plan_additions(pdb, declarations, budget=None, *, offset=0):
    budget = _budget(budget)
    rows = _normalize_additions(declarations, budget)
    tpi = pdb.tpi()
    index = {record.index: record for record in tpi['records']}
    for r in rows:
        if r['kind'] == 'structure':
            widths, alignments = _member_shapes(r['members'], index)
            _geometry(r['members'], r['size'], widths, alignments, r['alignment'])
    names = {r.name for r in tpi['records'] if r.name}
    counts = [_fragment_count(_addition_fields(r)) for r in rows]
    _require(len(tpi['records']) + offset + sum(count + 1 for count in counts) <= budget.candidate_tpi_records, 'TYPE_RECORD_BUDGET')
    result = []
    cursor = tpi['end_index'] + offset
    for n,r in enumerate(rows):
        _require(r['name'] not in names, 'EXISTING_NAME_COLLISION')
        result.append(dict(r,field_list_index=cursor,index=cursor+counts[n],fragment_count=counts[n]))
        cursor += counts[n] + 1
    return result

def _encode_addition(r):
    """Return ([LF_FIELDLIST fragments], owner record) for one addition.

    A field list longer than one 16-bit CodeView record is split into LF_INDEX
    linked fragments. Each non-final fragment ends with LF_INDEX (0x1404,
    reserved 0, target = index of the next fragment).
    """
    fields = _addition_fields(r)
    chunks = _split_fields(fields)
    records = []
    for number, chunk in enumerate(chunks):
        payload = b''
        for leaf in chunk:
            payload += leaf
            payload += editing._pad(len(payload))
        if number + 1 < len(chunks):
            payload += struct.pack('<HHI', 0x1404, 0, r['field_list_index'] + number + 1)
        records.append(editing.encode_record(editing.LF_FIELDLIST, payload))
    if r['kind'] == 'structure':
        owner = editing._structure(r['name'],r['size'],r['field_list_index'],len(fields))
    else:
        owner = editing._enum(r['name'],r['underlying'],r['field_list_index'],len(fields))
    return records,owner
