"""Bounded private append declarations for the unified existing-PDB editor.

Only new, nonempty public scalar structures and integral enums. Existing
identities are never reused; producer-specific and ABI closure remain held.
"""
import struct

from . import editing, codeview
from .errors import PdbError
from .pdb_edit_metadata import _SCALARS, _text, _integer
from .pdb_edit_resize import _geometry

# Exact fundamental integer encodings; no pointer, bool or float enum base.
_ENUMS = {editing.BUILTINS[n][0]: (editing.BUILTINS[n][1], n.startswith('int'))
          for n in ('int8','uint8','int16','uint16','int32','uint32','int64','uint64')}


def _reject(reason):
    raise PdbError('PDB_EDIT_ADDITIONS_' + reason)

def _require(condition, reason):
    if not condition:
        _reject(reason)

def _normalize_additions(rows):
    _require(type(rows) is list and len(rows) <= 64, 'DECLARATION_BUDGET')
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
            _require(_integer(r['size'],1,32767) and type(r['alignment']) is int and r['alignment'] in (1,2,4,8), 'SIZE_ALIGNMENT')
            ms = r['members']
            _require(type(ms) is list and 1 <= len(ms) <= 32, 'MEMBER_BUDGET')
            for m in ms:
                _require(type(m) is dict and set(m) == {'name','type_index','offset'} and _text(m['name'],128)
                         and type(m['type_index']) is int and m['type_index'] in _SCALARS
                         and _integer(m['offset'],0,32767), 'MEMBER_SHAPE')
            _require(len({m['name'] for m in ms}) == len(ms), 'MEMBER_COLLISION')
            _geometry(ms,r['size'],_SCALARS,_SCALARS,r['alignment'])
        else:
            base = r['underlying']
            _require(type(base) is int and base in _ENUMS, 'ENUM_BASE')
            width,signed = _ENUMS[base]
            lo,hi = (-(1 << (width*8-1)), (1 << (width*8-1))-1) if signed else (0,(1 << (width*8))-1)
            es = r['enumerators']
            _require(type(es) is list and 1 <= len(es) <= 32, 'ENUMERATOR_BUDGET')
            for e in es:
                _require(type(e) is list and len(e) == 2 and _text(e[0],128) and _integer(e[1],lo,hi), 'ENUMERATOR_VALUE')
            _require(len({e[0] for e in es}) == len(es), 'ENUMERATOR_COLLISION')
        found[r['name']] = r
    return [found[n] for n in sorted(found)]

def _plan_additions(pdb, declarations):
    rows = _normalize_additions(declarations)
    tpi = pdb.tpi()
    names = {r.name for r in tpi['records'] if r.name}
    _require(len(tpi['records']) + 2*len(rows) <= 100000, 'TYPE_RECORD_BUDGET')
    result = []
    for n,r in enumerate(rows):
        _require(r['name'] not in names, 'EXISTING_NAME_COLLISION')
        i = tpi['end_index'] + 2*n
        result.append(dict(r,field_list_index=i,index=i+1))
    return result

def _encode_addition(r):
    if r['kind'] == 'structure':
        fields = [struct.pack('<HHIH',codeview.LF_MEMBER,3,m['type_index'],m['offset']) + editing._text(m['name']) for m in r['members']]
        owner = editing._structure(r['name'],r['size'],r['field_list_index'],len(fields))
    else:
        fields = editing._checked_enum_entries(r['enumerators'],r['underlying'],_ENUMS[r['underlying']][0])
        owner = editing._enum(r['name'],r['underlying'],r['field_list_index'],len(fields))
    return editing._fieldlist(fields),owner
