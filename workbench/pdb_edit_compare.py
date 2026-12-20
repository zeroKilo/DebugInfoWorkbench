"""Independent existing-TPI record and logical-stream comparison primitives.

The caller constructs expected rows from the original declarations and its
operation-specific evidence. Never call the native writer or indexed_tpi
encoder to establish the expected candidate bytes.
"""
import struct
import zlib

from .errors import PdbError


def _reject(reason):
    raise PdbError('PDB_EDIT_COMPARE_' + reason)

def _numeric(value):
    if 0 <= value < 0x8000:
        return value.to_bytes(2,'little')
    formats = ((0x8000,1,True),(0x8001,2,True),(0x8003,4,True),(0x8009,8,True)) if value < 0 else ((0x8002,2,False),(0x8004,4,False),(0x800a,8,False))
    for tag,width,signed in formats:
        try:
            return tag.to_bytes(2,'little') + value.to_bytes(width,'little',signed=signed)
        except OverflowError:
            continue
    _reject('NUMERIC_RANGE')

def compare_stream_changes(before, after, allowed):
    """Return actual changed streams only if every other stream is identical."""
    if len(before) != len(after):
        _reject('STREAM_COUNT_CHANGED')
    changed = [i for i, pair in enumerate(zip(before, after)) if pair[0] != pair[1]]
    if any(i not in allowed for i in changed):
        _reject('UNRELATED_STREAM_CHANGED')
    return changed

def _name_hash(name, buckets):
    # Deliberately separate from the writer's CodeView V1 hash implementation.
    data = name.encode('utf-8')
    value = 0
    for pos in range(0, len(data) // 4 * 4, 4):
        value ^= int.from_bytes(data[pos:pos + 4], 'little')
    tail = data[len(data) // 4 * 4:]
    if len(tail) >= 2:
        value ^= int.from_bytes(tail[:2], 'little')
    if len(tail) & 1:
        value ^= tail[-1]
    value |= 0x20202020
    value ^= value >> 11
    return (value ^ (value >> 16)) % buckets

def _sparse_bytes(rows, mode):
    """Predict physical pairs without using the writer's schedule or classifier."""
    result = bytearray()
    position = next_start = 0
    for i, record in enumerate(rows):
        if mode=='starts':
            emit = position >= next_start
            if emit:
                next_start = (position | 8191) + 1
        elif mode=='stride':
            emit = i % 16 == 0
        else:
            emit = not i or len(record) >= 8192 - (position & 8191)
        if emit:
            result.extend(struct.pack('<II', 0x1000+i, position))
        position += len(record)
    return bytes(result)

def _sparse_source(header, raw, original, isolated):
    n = len(original)
    first, end, size = struct.unpack_from('<III', header, 8)
    base, hashes, start, count, adj, n_adj = struct.unpack_from('<6i', header, 32)
    key, buckets = struct.unpack_from('<II', header, 24)
    if (header[:4] != struct.pack('<I',20040203) or first != 4096 or end != first+n
            or size != sum(map(len,original)) or base or hashes != n*4 or start != hashes
            or count<8 or count%8 or count>n*8 or adj not in (start,start+count) or n_adj
            or key!=4 or len(raw)!=start+count or
            any(v>=buckets for v, in struct.iter_unpack('<I',raw[:start]))):
        _reject('SOURCE_HASH_LAYOUT')
    actual = raw[start:]
    crossing = actual == _sparse_bytes(original, 'cross')
    if crossing and adj == start:
        return False
    starts = actual == _sparse_bytes(original, 'starts')
    if int(starts) + int(crossing) + int(actual == _sparse_bytes(original, 'stride')) != 1:
        _reject('SOURCE_SPARSE_AMBIGUOUS_OR_UNSUPPORTED')
    if crossing:
        return False
    if not (isolated and starts and adj==len(raw) and buckets==0x3ffff):
        _reject('SOURCE_SPARSE_LAYOUT_OR_OPERATION')
    return True

def compare_expected_tpi(before, after, original, expected, *, named, fieldlists, appended_count=0,
                         isolated_structure=False):
    """Verify expected existing and explicitly appended rows, header and hashes.

    ``named`` maps physical TypeIndices to independently established UDT names;
    ``fieldlists`` holds physical TypeIndices whose hash is a CRC of the row.
    Both sets must account for exactly the changes in the expected records.
    Historical unchanged hash entries are preserved rather than recomputed.
    """
    if type(appended_count) is not int or appended_count < 0 or len(original) + appended_count != len(expected):
        _reject('TYPE_UNIVERSE_CHANGED')
    named_indices, field_indices = set(named), set(fieldlists)
    observed = {i for i, pair in enumerate(zip(original, expected), 0x1000)
                if pair[0] != pair[1]}
    observed.update(range(0x1000 + len(original), 0x1000 + len(expected)))
    if (not observed or named_indices & field_indices or
            observed != named_indices | field_indices):
        _reject('EXPECTED_CHANGE_SET_MISMATCH')
    if len(before) != len(after) or len(before) < 3 or before[2] is None or len(before[2]) < 56:
        _reject('SOURCE_STREAM_GEOMETRY')
    header = bytearray(before[2][:56])
    if struct.unpack_from('<I', header, 4)[0] != 56:
        _reject('UNSUPPORTED_TPI_HEADER')
    body = b''.join(expected)
    struct.pack_into('<II', header, 12, 0x1000 + len(expected), len(body))
    hs, aux = struct.unpack_from('<HH', header, 20)
    if aux != 0xffff:
        _reject('UNSUPPORTED_AUX_HASH')
    allowed = {2}
    if hs != 0xffff:
        if not 5 <= hs < len(before):
            _reject('HASH_STREAM_UNSUPPORTED')
        allowed.add(hs)
        buckets = struct.unpack_from('<I', header, 28)[0]
        if not 0x1000 <= buckets <= 0x40000:
            _reject('HASH_BUCKETS_INVALID')
        count_bytes = len(original) * 4
        raw_hash = before[hs]
        if raw_hash is None or len(raw_hash) < count_bytes:
            _reject('HASH_TRUNCATED')
        values = bytearray(raw_hash[:count_bytes]) + bytearray(4 * appended_count)
        for index, name in named.items():
            struct.pack_into('<I', values, (index - 0x1000) * 4, _name_hash(name, buckets))
        for index in field_indices:
            crc = (zlib.crc32(expected[index - 0x1000], 0xffffffff) ^ 0xffffffff) % buckets
            struct.pack_into('<I', values, (index - 0x1000) * 4, crc)
        block = _sparse_source(before[2], raw_hash, original, isolated_structure)
        if block and (appended_count!=2 or len(observed)!=2 or
                      expected[-2][2:4]!=b'\x03\x12' or expected[-1][2:4]!=b'\x05\x15'):
            _reject('BLOCK_APPEND_ONLY')
        sparse = _sparse_bytes(expected, 'starts' if block else 'cross')
        adjust = len(values)+len(sparse) if block else len(values)
        struct.pack_into('<6i', header, 32, 0, len(values), len(values), len(sparse), adjust, 0)
        if after[hs] != bytes(values) + bytes(sparse):
            _reject('HASH_OR_SPARSE_OFFSET_MISMATCH')
    if after[2] != bytes(header) + body:
        _reject('TPI_HEADER_OR_RECORD_BYTES_CHANGED')
    return compare_stream_changes(before, after, allowed)
