"""Reframe admitted owner sizes and LF_MEMBER offsets, preserving other bytes."""
import struct

from . import codeview, editing
from .errors import PdbError
from .pdb_edit_records import append_member
from .pdb_edit_resize import _owner_suffix

def _reject(reason):
    raise PdbError('PDB_EDIT_RESIZE_NATIVE_' + reason)

def _replace_owner(raw, plan):
    kind, _, props = struct.unpack_from('<HHH', raw, 2)
    suffix = _owner_suffix(raw, plan['old_size'], plan['name'], props)
    header = struct.pack('<H', len(plan['members'])) + raw[6:20]
    return editing.encode_record(kind, header + editing.numeric(plan['size']) + suffix)

def _replace_field(raw, layout):
    data = raw[4:]
    body = bytearray()
    pos = 0
    for old, new in zip(layout['original_members'], layout['members']):
        offset, start = codeview.numeric_leaf(data, pos + 8)
        end = data.index(b'\0', start) + 1
        following = (end + 3) & ~3
        if offset != old['offset']:
            _reject('SOURCE_MEMBER_OFFSET')
        if offset == new['offset']:
            body.extend(data[pos:following])
        else:
            body.extend(data[pos:pos+8])
            body.extend(editing.numeric(new['offset']))
            body.extend(data[start:end])
            body.extend(editing._pad(len(body)))
        pos = following
    if pos != len(data):
        _reject('SOURCE_MEMBER_FRAMING')
    result = editing.encode_record(editing.LF_FIELDLIST, bytes(body))
    if len(layout['members']) != len(layout['original_members']):
        new = layout['members'][-1]
        result = append_member(result, new['type_index'], new['offset'], new['name'])
    return result

def _grow_fieldlist_records(raw, layout, next_index):
    """A growth that overflows one LF_FIELDLIST: rebuild the leaves, split into an LF_INDEX chain.

    Returns [first_record, *appended_records]; appended records take next_index, next_index+1, ...
    """
    data = raw[4:]
    body = bytearray()
    pos = 0
    for old, new in zip(layout['original_members'], layout['members']):
        offset, start = codeview.numeric_leaf(data, pos + 8)
        end = data.index(b'\0', start) + 1
        following = (end + 3) & ~3
        if offset != old['offset']:
            _reject('SOURCE_MEMBER_OFFSET')
        if offset == new['offset']:
            body.extend(data[pos:following])
        else:
            body.extend(data[pos:pos+8])
            body.extend(editing.numeric(new['offset']))
            body.extend(data[start:end])
            body.extend(editing._pad(len(body)))
        pos = following
    if pos != len(data):
        _reject('SOURCE_MEMBER_FRAMING')
    new = layout['members'][-1]
    leaf = (struct.pack('<HHI', codeview.LF_MEMBER, 3, new['type_index']) + editing.numeric(new['offset'])
            + new['name'].encode('utf-8') + b'\0')
    pad = (-len(leaf)) % 4
    body.extend(leaf + bytes(range(0xf0 + pad, 0xf0, -1)))
    leaves = []
    p = 0
    for _ in layout['members']:
        off, start = codeview.numeric_leaf(body, p + 8)
        e = body.index(b'\0', start) + 1
        fol = (e + 3) & ~3
        leaves.append(bytes(body[p:fol]))
        p = fol
    if p != len(body):
        _reject('SOURCE_MEMBER_FRAMING')
    from .pdb_edit_additions import _split_fields
    chunks = _split_fields(leaves)
    if len(chunks) < 2:
        _reject('FIELD_NOT_FRAGMENTED')
    out = []
    for i, chunk in enumerate(chunks):
        payload = b''.join(chunk)
        if i < len(chunks) - 1:
            payload += struct.pack('<HHI', 0x1404, 0, next_index + i)
        out.append(struct.pack('<H', len(payload) + 2) + struct.pack('<H', 0x1203) + payload)
    return out
