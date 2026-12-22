"""Shared fixed-size field-list encoder."""
import struct

from . import codeview, editing
from .errors import PdbError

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
                    prefix = (struct.pack('<HHI', codeview.LF_MEMBER, 3, part['type_index']) +
                              editing.numeric(part['offset']))
                leaf = bytes(prefix) + part['name'].encode('utf-8') + b'\0'
                pad = (-len(leaf)) % 4
                pieces.append(leaf + bytes(range(0xf0 + pad, 0xf0, -1)))
        pos = following
    if pos != len(data):
        _reject('SOURCE_FIELDLIST_TRAILING_BYTES')
    body = raw[2:4] + b''.join(pieces)
    # RecordLen excludes the two bytes of the length word.
    if len(body) > 0xffff:
        _reject('FIELDLIST_RECORD_LIMIT')
    return struct.pack('<H', len(body)) + body

def _fieldlist_continued(raws, plan, chain):
    """Rebuild an LF_INDEX chain in place, keeping the fragment member split."""
    out = []
    cursor = 0
    total = len(plan['original_members'])
    for i, raw in enumerate(raws):
        last = i == len(raws) - 1
        payload = raw[4:-8] if not last else raw[4:]
        parsed, ok = codeview.parse_fieldlist(payload, allow_nested=False)
        if not ok:
            _reject('FIELDLIST_CHAIN_PARSE')
        count = len(parsed)
        sub = dict(plan, original_members=plan['original_members'][cursor:cursor + count])
        made = _fieldlist(b'\0\0' + raw[2:4] + payload, sub)
        new_payload = made[4:]
        if not last:
            new_payload += struct.pack('<HHI', 0x1404, 0, chain[i + 1])
        length = len(new_payload) + 2
        if length > 0xffff:
            _reject('FIELDLIST_RECORD_LIMIT')
        out.append(struct.pack('<H', length) + raw[2:4] + new_payload)
        cursor += count
    if cursor != total:
        _reject('FIELDLIST_CHAIN_MEMBER_COUNT')
    return out
