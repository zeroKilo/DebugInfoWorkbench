"""V20 P04 first slice: canonical existing-PDB S_GDATA32 additions.

A data symbol carries an evidence-backed name, an existing TypeIndex, a segment
and an offset. The global symbol stream gains an S_GDATA32 record and the GSI
hash is rebuilt canonically over every indexed global family.
"""
import struct

from . import gsi, gsi_producer_audit
from .errors import PdbError
from .pdb_edit_budget import _budget
from .pdb_edit_metadata import _SCALARS

_KEYS = {'name', 'type_index', 'segment', 'offset', 'evidence'}
_KINDS = {'gdata32': 0x110d, 'ldata32': 0x110c, 'gthread32': 0x1113}


def _reject(reason):
    raise PdbError('PDB_EDIT_DATA_SYMBOL_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _section_lengths(dbi):
    """{segment: length} from a standard DBI section map, or None when unparsable."""
    try:
        if len(dbi) < 64:
            return None
        sizes = struct.unpack_from('<8i', dbi, 24)
        if any(n < 0 for n in sizes) or 64 + sum(sizes) != len(dbi):
            return None
        start = 64 + sizes[0] + sizes[1]
        m = dbi[start:start + sizes[2]]
        if len(m) < 4:
            return None
        count, logical = struct.unpack_from('<HH', m)
        if count != logical or len(m) != 4 + 20 * count:
            return None
        out = {}
        for i, row in enumerate(struct.iter_unpack('<HHHHHHII', m[4:]), 1):
            flags, overlay, group, frame, name, cls, offset, length = row
            if flags & 0x200 and length == 0xffffffff:
                continue  # absolute descriptor, not a section
            out[i] = length
        return out
    except struct.error:
        return None

def _normalize_data_symbols(rows, budget=None):
    budget = _budget(budget)
    _require(type(rows) is list and len(rows) <= budget.data_symbol_rows, 'DECLARATION_BUDGET')
    seen = set()
    out = []
    for r in rows:
        _require(type(r) is dict and (set(r) == _KEYS or set(r) == _KEYS | {'kind'}), 'SHAPE')
        kind = r.get('kind', 'gdata32')
        _require(kind in _KINDS, 'KIND')
        name = r['name']
        _require(type(name) is str and 1 <= len(name) <= 128 and name.isascii() and name.isprintable()
                 and '\0' not in name, 'NAME')
        _require(name not in seen, 'DUPLICATE_NAME')
        seen.add(name)
        _require(type(r['type_index']) is int and 0 <= r['type_index'] <= 0xffffffff, 'TYPE_INDEX')
        _require(type(r['segment']) is int and 1 <= r['segment'] <= 0xffff, 'SEGMENT')
        _require(type(r['offset']) is int and 0 <= r['offset'] <= 0xffffffff, 'OFFSET')
        _require(type(r['evidence']) is str and 12 <= len(r['evidence'].strip()) <= 2048, 'EVIDENCE')
        out.append(dict(r, kind=kind))
    return sorted(out, key=lambda r: r['name'])

def _plan_data_symbols(pdb, rows, budget=None):
    budget = _budget(budget)
    normalized = _normalize_data_symbols(rows, budget)
    if not normalized:
        return []
    dbi = pdb.dbi()
    sid, gid = dbi['symbol_stream'], dbi['global_stream']
    _require(sid not in (0xffff, 0, 1, 2, 3, 4) and gid not in (0xffff, 0, 1, 2, 3, 4, sid), 'STREAM_ROLE')
    raw = pdb.msf.read_stream(sid)
    names, counts, pub, total = gsi_producer_audit._symbol_names(raw, budget.census_symbols)
    existing = {value[0] for value in names.values()}
    known = {record.index for record in pdb.tpi()['records']}
    for r in normalized:
        _require(r['name'].encode('ascii') not in existing, 'EXISTING_NAME_COLLISION')
        _require(r['type_index'] in _SCALARS or r['type_index'] in known, 'UNKNOWN_TYPE_INDEX')
    limits = _section_lengths(pdb.msf.read_stream(3))
    if limits is not None:
        for r in normalized:
            _require(r['segment'] in limits and r['offset'] < limits[r['segment']], 'ADDRESS_OUT_OF_SECTION')
    return normalized

def _data_symbol_address_observations(pdb, rows, budget=None):
    """Read-only note of address reuse: never a rejection (MSVC aliases data symbols)."""
    from . import procedures
    raw = pdb.msf.read_stream(pdb.dbi()['symbol_stream'])
    existing = set()
    for a, b, kind in procedures._raw_spans(raw, 1):
        if kind in (0x110d, 0x110c, 0x1113):
            body = raw[a + 4:b]
            if len(body) >= 14:
                existing.add((struct.unpack_from('<H', body, 8)[0], struct.unpack_from('<I', body, 4)[0]))
    publics = {(p.segment, p.offset) for p in pdb.publics()}
    return {'existing_data_symbol_clashes': [r['name'] for r in rows if (r['segment'], r['offset']) in existing],
            'public_address_clashes': [r['name'] for r in rows if (r['segment'], r['offset']) in publics]}

def _data_record(row):
    body = struct.pack('<IIH', row['type_index'], row['offset'], row['segment']) + row['name'].encode('ascii') + b'\0'
    raw = struct.pack('<H', _KINDS[row['kind']]) + body
    raw += b'\0' * ((-len(raw) - 2) % 4)
    return struct.pack('<H', len(raw)) + raw

def _data_symbol_replacements(pdb, rows, budget=None):
    budget = _budget(budget)
    dbi = pdb.dbi()
    sid, gid = dbi['symbol_stream'], dbi['global_stream']
    raw = pdb.msf.read_stream(sid)
    new = bytearray(raw)
    for row in rows:
        new.extend(_data_record(row))
    new = bytes(new)
    blob = gsi.rebuild_indexed(new, max_symbols=budget.candidate_symbols)
    return {sid: new, gid: blob}
