"""Shared fixed-size field-list encoder."""
import struct

from . import codeview
from .errors import PdbError
from .pdb_edit_metadata import _SCALARS

def _reject(reason):
    raise PdbError('PDB_EDIT_FIXED_' + reason)

def _fieldlist(raw, plan):
    # The validated source inspector has already checked framing, attributes,
    # original geometry and padding. Preserve untouched physical components.
    data = raw[4:]
    edits = {row['original']['offset']: row for row in plan['edits']}
    pieces = []
    pos = 0
    for member in plan['original_members']:
        offset, name_start = codeview.numeric_leaf(data, pos + 8)
        end = data.index(b'\0', name_start) + 1
        following = (end + 3) & ~3
        if offset != member['offset']:
            _reject('SOURCE_MEMBER_OFFSET')
        row = edits.get(offset)
        if row is None:
            pieces.append(data[pos:following])
        else:
            parts = row['replacement']
            for part in parts:
                if len(parts) == 1:
                    prefix = bytearray(data[pos:name_start])
                    struct.pack_into('<I', prefix, 4, part['type_index'])
                else:
                    # Retain the previously qualified inline numeric split.
                    if part['offset'] + _SCALARS[part['type_index']] > 0x8000:
                        _reject('SPLIT_INLINE_OFFSET_LIMIT')
                    prefix = struct.pack('<HHIH', codeview.LF_MEMBER, 3,
                                         part['type_index'], part['offset'])
                leaf = bytes(prefix) + part['name'].encode('utf-8') + b'\0'
                pad = (-len(leaf)) % 4
                pieces.append(leaf + bytes(range(0xf0 + pad, 0xf0, -1)))
        pos = following
    if pos != len(data):
        _reject('SOURCE_FIELDLIST_TRAILING_BYTES')
    body = raw[2:4] + b''.join(pieces)
    if len(body) + 2 > 0xffff:
        _reject('FIELDLIST_RECORD_LIMIT')
    return struct.pack('<H', len(body)) + body
