"""Independent resize expected-field reconstruction."""
from .errors import PdbError
from .pdb_edit_compare import _numeric
from .udt_member_rename_differential import _members

def _reject(reason):
    raise PdbError('PDB_EDIT_RESIZE_COMPARE_' + reason)

def _inventory(members):
    return [dict(name=m['name'], type_index=m['type'], offset=m['offset']) for m in members]

def _expected_owner(raw, layout):
    """Derive both frames independently, retaining the pinned type and name bytes."""
    old_size = _numeric(layout['old_size'])
    start = 20 + len(old_size)
    suffix = raw[start:raw.rfind(b'\0')+1]
    if raw[20:start] != old_size or not suffix.startswith(layout['name'].encode('utf-8') + b'\0'):
        _reject('OWNER_IDENTITY_BYTES')
    body = len(layout['members']).to_bytes(2, 'little') + raw[6:20] + _numeric(layout['size']) + suffix
    tail = bytes(0xf0+i for i in range((-len(body)) % 4, 0, -1))
    length = 2 + len(body) + len(tail)
    if length > 0xffff:
        _reject('OWNER_LENGTH')
    return length.to_bytes(2, 'little') + raw[2:4] + body + tail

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
            prefix = prefix[:8] + _numeric(after['offset'])
        body.extend(prefix + after['name'].encode('utf-8') + b'\0')
        body.extend(bytes(0xf0+n for n in range((2-len(body)) % 4, 0, -1)))
    if len(desired) == len(members)+1:
        new = desired[-1]
        body.extend(b'\x0d\x15\x03\x00' + new['type_index'].to_bytes(4, 'little') +
                    _numeric(new['offset']) + new['name'].encode('utf-8') + b'\0')
        body.extend(bytes(0xf0+n for n in range((2-len(body)) % 4, 0, -1)))
    elif len(desired) != len(members):
        _reject('MEMBER_COUNT')
    # RecordLen excludes the two bytes of the length word.
    if len(body) > 0xffff:
        _reject('FIELDLIST_LENGTH')
    return len(body).to_bytes(2, 'little') + body
