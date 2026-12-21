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


def _reject(reason):
    raise PdbError('PDB_EDIT_DATA_SYMBOL_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _normalize_data_symbols(rows, budget=None):
    budget = _budget(budget)
    _require(type(rows) is list and len(rows) <= budget.public_rows, 'DECLARATION_BUDGET')
    seen = set()
    out = []
    for r in rows:
        _require(type(r) is dict and set(r) == _KEYS, 'SHAPE')
        name = r['name']
        _require(type(name) is str and 1 <= len(name) <= 128 and name.isascii() and name.isprintable()
                 and '\0' not in name, 'NAME')
        _require(name not in seen, 'DUPLICATE_NAME')
        seen.add(name)
        _require(type(r['type_index']) is int and 0 <= r['type_index'] <= 0xffffffff, 'TYPE_INDEX')
        _require(type(r['segment']) is int and 1 <= r['segment'] <= 0xffff, 'SEGMENT')
        _require(type(r['offset']) is int and 0 <= r['offset'] <= 0xffffffff, 'OFFSET')
        _require(type(r['evidence']) is str and 12 <= len(r['evidence'].strip()) <= 2048, 'EVIDENCE')
        out.append(dict(r))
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
    return normalized

def _data_record(row):
    body = struct.pack('<IIH', row['type_index'], row['offset'], row['segment']) + row['name'].encode('ascii') + b'\0'
    raw = struct.pack('<H', 0x110d) + body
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
