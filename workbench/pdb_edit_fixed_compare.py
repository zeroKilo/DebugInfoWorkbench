"""Independent fixed-size expected-field reconstruction."""
import struct

from . import codeview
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

def _expected_field_chain(raws, owner, chain):
    """Independent oracle for an LF_INDEX-linked field-list chain with fixed edits."""
    out = []
    cursor = 0
    final_cursor = 0
    edits = {r['original']['offset']: r for r in owner['edits']}
    for i, raw in enumerate(raws):
        last = i == len(raws) - 1
        if not last:
            target = codeview.fieldlist_continuation(raw[4:])
            if target != chain[i + 1]:
                _reject('CHAIN_TARGET')
        payload = raw[4:-8] if not last else raw[4:]
        fake = struct.pack('<H', len(payload) + 2) + raw[2:4] + payload
        members = _members(fake)
        orig = owner['original_members'][cursor:cursor + len(members)]
        cnt = sum(len(edits[m['offset']]['replacement']) if m['offset'] in edits else 1 for m in orig)
        final = owner['desired_members'][final_cursor:final_cursor + cnt]
        sub = dict(owner, original_members=orig, desired_members=final)
        rec = _expected_field(fake, sub)
        body = rec[2:]
        if not last:
            body += struct.pack('<HHI', 0x1404, 0, chain[i + 1])
        if len(body) > 0xffff:
            _reject('CHAIN_FRAGMENT_LENGTH')
        out.append(struct.pack('<H', len(body)) + body)
        cursor += len(members)
        final_cursor += cnt
    if cursor != len(owner['original_members']) or final_cursor != len(owner['desired_members']):
        _reject('CHAIN_MEMBER_COUNT')
    return out
