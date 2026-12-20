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
