"""Independent resize expected-field reconstruction."""
from .errors import PdbError
from .udt_member_rename_differential import _members

def _reject(reason):
    raise PdbError('PDB_EDIT_RESIZE_COMPARE_' + reason)

def _inventory(members):
    return [dict(name=m['name'], type_index=m['type'], offset=m['offset']) for m in members]

def _field(raw, layout):
    members = _members(raw)
    if _inventory(members) != layout['original_members']:
        _reject('SOURCE_MEMBERS')
    desired = layout['members']
    body = bytearray(raw[2:4])
    for i, member in enumerate(members):
        after = desired[i]
        if (member['name'], member['type']) != (after['name'], after['type_index']):
            _reject('MEMBER_IDENTITY')
        prefix = member['prefix']
        if member['offset'] != after['offset']:
            if len(prefix) != 10 or not 0 <= after['offset'] < 0x8000:
                _reject('SHIFTED_OFFSET_NOT_INLINE')
            prefix = prefix[:8] + after['offset'].to_bytes(2, 'little')
        body.extend(prefix + after['name'].encode('utf-8') + b'\0')
        body.extend(bytes(0xf0+n for n in range((2-len(body)) % 4, 0, -1)))
    if len(desired) == len(members)+1:
        new = desired[-1]
        body.extend(b'\x0d\x15\x03\x00' + new['type_index'].to_bytes(4, 'little') +
                    new['offset'].to_bytes(2, 'little') + new['name'].encode('utf-8') + b'\0')
        body.extend(bytes(0xf0+n for n in range((2-len(body)) % 4, 0, -1)))
    elif len(desired) != len(members):
        _reject('MEMBER_COUNT')
    if len(body)+2 > 0xffff:
        _reject('FIELDLIST_LENGTH')
    return len(body).to_bytes(2, 'little') + body
