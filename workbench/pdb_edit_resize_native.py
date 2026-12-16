"""Shared field-list geometry encoder."""
import struct

from . import codeview
from .errors import PdbError
from .pdb_edit_records import append_inline_member

def _reject(reason):
    raise PdbError('PDB_EDIT_RESIZE_NATIVE_' + reason)

def _replace_field(raw, layout):
    data = bytearray(raw[4:])
    pos = 0
    for old, new in zip(layout['original_members'], layout['members']):
        offset, start = codeview.numeric_leaf(data, pos + 8)
        end = data.index(b'\0', start) + 1
        if offset != old['offset']:
            _reject('SOURCE_MEMBER_OFFSET')
        if offset != new['offset']:
            if start != pos + 10 or new['offset'] >= 0x8000:
                _reject('SHIFTED_OFFSET_NOT_INLINE')
            struct.pack_into('<H', data, pos + 8, new['offset'])
        pos = (end + 3) & ~3
    if pos != len(data):
        _reject('SOURCE_MEMBER_FRAMING')
    result = raw[:4] + bytes(data)
    if len(layout['members']) != len(layout['original_members']):
        new = layout['members'][-1]
        result = append_inline_member(result, new['type_index'], new['offset'], new['name'])
    return result
