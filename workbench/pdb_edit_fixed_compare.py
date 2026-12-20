"""Independent fixed-size expected-field reconstruction."""
from .errors import PdbError
from .pdb_edit_compare import _numeric
from .udt_member_rename_differential import _members

def _reject(reason):
    raise PdbError('PDB_EDIT_FIXED_COMPARE_' + reason)

def _expected_field(raw, owner):
    members = _members(raw)
    actual = [{'name': m['name'], 'offset': m['offset'], 'type_index': m['type']} for m in members]
    if actual != owner['original_members']:
        _reject('ORIGINAL_MEMBER_INVENTORY')
    changes = {r['original']['offset']: r for r in owner['edits']}
    data = raw[4:]
    expected = bytearray(raw[2:4])
    final = []
    for member, old in zip(members, actual):
        row = changes.get(old['offset'])
        if row is None:
            expected.extend(data[member['member_start']:member['next']])
            final.append(old)
            continue
        if row['original'] != old:
            _reject('ORIGINAL_MEMBER_PIN')
        for part in row['replacement']:
            # Write the independent expected leaf from the old prefix, or
            # reconstruct the numeric offset for a split.
            expected.extend(b'\x0d\x15\x03\x00')
            expected.extend(part['type_index'].to_bytes(4, 'little'))
            if len(row['replacement']) == 1:
                expected.extend(member['prefix'][8:])
            else:
                expected.extend(_numeric(part['offset']))
            expected.extend(part['name'].encode('utf-8') + b'\0')
            pad = (2 - len(expected)) % 4
            expected.extend(bytes(0xf0 + n for n in range(pad, 0, -1)))
            final.append(part)
    if final != owner['desired_members'] or len(expected) > 0xffff:
        _reject('EXPECTED_LAYOUT_OR_LENGTH')
    return len(expected).to_bytes(2, 'little') + expected
