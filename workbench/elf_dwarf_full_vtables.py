"""Full physical primary-table types, reusing the admitted R06A evidence.

This is explicit reconstruction, not discovery or an assertion of compiler DIE
identity.  The R06A validator must have checked the null header and relocations.
The R04B object planner must have admitted the exact physical global storage.
"""
from .elf_dwarf_metadata import DwarfMetadataError, _identifier, _evidence


def fail(code):
    raise DwarfMetadataError('ELF_R06B_'+code)


def plan(document, doc, tables, objects, symbols):
    rows = document['full_vtables']
    if not isinstance(rows, list) or len(rows) != len(tables):
        fail('FULL_TABLE_COVERAGE_MISMATCH')
    types = {t['id']: t for t in doc['types'] if t['state'] == 'RETAIN_COMPLETE'}
    table_by_owner = {t['owner']: t for t in tables}
    object_by_id = {o['id']: o for o in objects}
    reserved = {t[k] for t in tables for k in ('owner', 'table_type', 'pointer_type')}
    owners, used_types, used_objects = set(), set(), set()
    result = []
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {'owner', 'object_id', 'full_type', 'evidence'}
                or not all(_identifier(row[k]) for k in ('owner', 'object_id', 'full_type'))
                or not _evidence(row['evidence'])):
            fail('FULL_TABLE_CONTRACT_INVALID')
        owner, objid, tid = row['owner'], row['object_id'], row['full_type']
        if owner in owners or objid in used_objects or tid in used_types:
            fail('FULL_TABLE_DUPLICATE_IDENTITY')
        t = table_by_owner.get(owner)
        if t is None:
            fail('FULL_TABLE_OWNER_UNKNOWN')
        sym = symbols[t['symbol_id']]
        obj = object_by_id.get(objid)
        if (obj is None or obj['symbol_id'] != t['symbol_id'] or obj['type'] != tid
                or obj['address'] != sym['address'] or obj['size'] != sym['size']
                or obj['namespace'] is not None):
            fail('FULL_TABLE_OBJECT_MISMATCH')
        full = types.get(tid, {})
        if (tid in reserved or full.get('kind') != 'struct' or full.get('bases')
                or 'vfptr' in full or full.get('size') != sym['size']):
            fail('FULL_TABLE_TYPE_INVALID')
        fields = full['fields']
        if len(fields) != len(t['slots']) + 2:
            fail('FULL_TABLE_FIELD_COUNT')
        if any(f['access'] != 'public' or 'bit_size' in f for f in fields):
            fail('FULL_TABLE_FIELD_LAYOUT')
        # Canonical semantic names, exact header widths and conservative opaque
        # null RTTI pointer, not a claim of an identified RTTI object type.
        off, rtti = fields[:2]
        offset_type = types.get(off['type'], {})
        rtti_type = types.get(rtti['type'], {})
        if (off['name'] != 'offset_to_top' or off['offset'] != 0
                or offset_type.get('kind') != 'base' or offset_type.get('encoding') != 'signed'
                or offset_type.get('size') != 4):
            fail('OFFSET_TO_TOP_TYPE_INVALID')
        if (rtti['name'] != 'rtti' or rtti['offset'] != 4 or rtti_type.get('kind') != 'pointer'
                or rtti_type.get('size') != 4 or rtti_type.get('target', False) is not None):
            fail('RTTI_POINTER_TYPE_INVALID')
        for f, slot in zip(fields[2:], t['slots']):
            if (f['name'] != slot['field'] or f['type'] != slot['type']
                    or f['offset'] != 8 + slot['offset']):
                fail('FULL_TABLE_SLOT_MISMATCH')
        owners.add(owner); used_types.add(tid); used_objects.add(objid)
        result.append(dict(owner=owner, object_id=objid, full_type=tid,
                           symbol_id=t['symbol_id'], address=obj['address'], size=obj['size'],
                           address_point=t['address_point'], address_point_type=t['table_type'],
                           header=[dict(name=off['name'],offset=0,type=off['type'],value=0),
                                   dict(name=rtti['name'],offset=4,type=rtti['type'],value=0)],
                           slots=[dict(index=s['index'],offset=8+s['offset'],type=s['type'],method=s['method']) for s in t['slots']],
                           evidence=row['evidence']))
    return result
