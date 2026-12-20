"""Bounded MSF7 TPI V80 hash-stream maintenance (no namespace replacement).

Indexed edits require a 56-byte header, 4-byte hashes, no adjustments and
one existing hash stream. The separate block-start path is reserved for an
isolated structure addition. The general encoder retains the crossing rule.
Prior hash entries are deliberately preserved: producers need not use the same
UDT hash policy. New entries use the standard CodeView V1/JamCRC rules.
"""
import struct
import zlib
from .errors import PdbError

SUPPORTED_VERSION=20040203
HEADER_SIZE=56
INVALID=0xffff


def hash_string_v1(data, *, exact_tail=True):
    """CodeView V1 hash of bytes, including independent word/odd-byte tails.

    ``exact_tail`` is retained for call compatibility with v17; both values
    now select the correct algorithm. Historical byte reproduction uses the
    immutable prior release, not a defective new-record hash mode.
    """
    value=0
    for i in range(0,len(data)//4*4,4):
        value^=struct.unpack_from('<I',data,i)[0]
    tail=data[len(data)//4*4:]
    if len(tail)>=2:
        value^=int.from_bytes(tail[:2],'little')
    if len(tail)%2:
        value^=tail[-1]
    value|=0x20202020
    value^=value>>11
    return (value^(value>>16))&0xffffffff

def record_hash(raw,buckets, *, allow_abi_properties=False, exact_name_hash=True):
    """Hash a complete CodeView record (length prefix included).

    ``exact_name_hash`` is a compatibility keyword; name hashing is always
    corrected. Forward/CRC and property-admission policies are unchanged.
    """
    if len(raw)<4 or struct.unpack_from('<H',raw)[0]+2!=len(raw):
        raise PdbError('Malformed CodeView record for hashing')
    kind=struct.unpack_from('<H',raw,2)[0]
    if kind in (0x1504,0x1505,0x1506,0x1507):
        from .codeview import decode_type
        r=decode_type(0x1000,kind,raw[4:])
        if not r.name:
            raise PdbError('Named CodeView type has no parseable name')
        prop=struct.unpack_from('<H',raw,6)[0]
        # We emit simple unscoped UDTs. Other property combinations require
        # preserving their producer-specific hash and are not authored here.
        if prop in (0,0x200) or (allow_abi_properties and kind in (0x1504,0x1505) and prop == 2):
            return hash_string_v1(r.name.encode('utf-8'),exact_tail=exact_name_hash)%buckets
        if prop not in (0x80,0x280):
            raise PdbError('Unsupported UDT hash options for newly authored record')
    return (zlib.crc32(raw,0xffffffff)^0xffffffff)%buckets

def record_offsets(records,first=0x1000):
    """Sparse entries at first record and every crossed 8 KiB boundary."""
    entries=[];pos=0
    for i,raw in enumerate(records):
        if len(raw)<4 or len(raw)%4 or struct.unpack_from('<H',raw)[0]+2!=len(raw):
            raise PdbError('TPI record framing or alignment unsupported')
        if not entries or (pos+len(raw))//8192>pos//8192:
            entries.append((first+i,pos))
        pos+=len(raw)
    return entries

def inspect(tpi,hash_stream):
    """General writers require the original crossing-record layout."""
    return _inspect(tpi,hash_stream)

def _inspect(tpi,hash_stream, *, single_structure=False):
    """Strictly parse supported header and bounds, return independent metadata.

    Historical hash *values* are not recomputed: this conservatively verifies
    their count/range and maintains them unchanged, without guessing producer
    policy for old records.
    """
    if len(tpi)<HEADER_SIZE:raise PdbError('Indexed TPI header too short')
    ver,head,first,end,nbytes=struct.unpack_from('<5I',tpi)
    hs,aux=struct.unpack_from('<HH',tpi,20)
    key,buckets=struct.unpack_from('<II',tpi,24)
    hv_off,hv_len,io_off,io_len,adj_off,adj_len=struct.unpack_from('<6i',tpi,32)
    if (ver!=SUPPORTED_VERSION or head!=HEADER_SIZE or first!=0x1000 or
            end<first or head+nbytes!=len(tpi) or hs==INVALID or aux!=INVALID or
            key!=4 or not 0x1000<=buckets<=0x40000 or adj_len!=0 or
            hv_off!=0 or hv_len!=4*(end-first) or io_len%8 or io_len<8 or
            io_len>8*(end-first) or io_off!=hv_len or adj_off not in (hv_len,hv_len+io_len) or
            hash_stream is None or len(hash_stream)!=hv_len+io_len):
        raise PdbError('Unsupported indexed TPI header/hash stream layout')
    if any(x<0 for x in (hv_len,io_off,io_len,adj_off)):
        raise PdbError('Negative indexed TPI hash substream extent')
    hashes=[x[0] for x in struct.iter_unpack('<I',hash_stream[:hv_len])]
    if any(x>=buckets for x in hashes):
        raise PdbError('TPI hash outside declared bucket range')
    offsets=list(struct.iter_unpack('<II',hash_stream[io_off:io_off+io_len]))
    from .codeview import parse_tpi
    parsed=parse_tpi(tpi)
    if len(parsed['records'])!=end-first:
        raise PdbError('TPI record count inconsistent')
    pos=head;records=[]
    for r in parsed['records']:
        size=struct.unpack_from('<H',tpi,pos)[0]+2
        records.append(tpi[pos:pos+size]);pos+=size
    if pos!=len(tpi):
        raise PdbError('TPI record extent inconsistent')
    crossing = offsets == record_offsets(records, first)
    block = False
    if not crossing or adj_off == hv_len + io_len:
        matches, _, _, _ = _classify(tpi, first, end-first, memoryview(hash_stream)[io_off:])
        if len(matches) > 1:
            raise PdbError('TPI_SPARSE_AMBIGUOUS_WRITE')
        if not crossing:
            if matches != [_START] or adj_off != hv_len + io_len or buckets != 0x3ffff:
                raise PdbError('TPI sparse index offsets invalid or unsupported')
            if not single_structure:
                raise PdbError('TPI_SPARSE_REQUIRES_ISOLATED_STRUCTURE')
            block = True
    return {'block_starts':block,'hash_stream_index':hs,'bucket_count':buckets,'hashes':hashes,
            'offsets':offsets,'records':records,'record_count':end-first,
            'header_size':head,'hash_aux_stream':aux}

def build(original_tpi,original_hash,rows,replaced_indices=()):
    return _build(original_tpi,original_hash,rows,replaced_indices)

def _build(original_tpi,original_hash,rows,replaced_indices, *, single_structure=False):
    metadata=_inspect(original_tpi,original_hash,single_structure=single_structure)
    old_count=metadata['record_count']
    if len(rows)<old_count:raise PdbError('Indexed TPI cannot lose records')
    changes=set(replaced_indices)
    if any(type(idx)!=int or idx<0x1000 or idx>=0x1000+old_count for idx in changes):
        raise PdbError('Invalid existing type replacement index')
    for i in range(old_count):
        if i+0x1000 not in changes and rows[i]!=metadata['records'][i]:
            raise PdbError('Unexpected change to existing indexed TPI record')
    hashes=metadata['hashes'][:]
    for i,row in enumerate(rows):
        if i>=old_count:hashes.append(record_hash(row,metadata['bucket_count']))
        elif i+0x1000 in changes:hashes[i]=record_hash(row,metadata['bucket_count'])
    if metadata['block_starts']:
        if (replaced_indices or len(rows) != old_count+2 or
                [row[2:4] for row in rows[-2:]] != [b'\x03\x12',b'\x05\x15']):
            raise PdbError('TPI_SPARSE_REQUIRES_ISOLATED_STRUCTURE')
        offsets = _block_offsets(rows)
        if offsets[:len(metadata['offsets'])] != metadata['offsets']:
            raise PdbError('TPI_SPARSE_PREFIX_CHANGED')
    else:
        offsets = record_offsets(rows)
    blob=b''.join(rows)
    updated=bytearray(original_tpi[:HEADER_SIZE])
    struct.pack_into('<II',updated,12,0x1000+len(rows),len(blob))
    hash_bytes=struct.pack('<%dI'%len(hashes),*hashes)
    index_bytes=b''.join(struct.pack('<II',*x) for x in offsets)
    adjust = len(hash_bytes) + (len(index_bytes) if metadata['block_starts'] else 0)
    struct.pack_into('<6i',updated,32,0,len(hash_bytes),len(hash_bytes),len(index_bytes),adjust,0)
    return bytes(updated)+blob,hash_bytes+index_bytes

_CROSSING = '8KiB-boundary'
_START = '8KiB-first-start'
_STRIDE = 'fixed-record-stride=16'

def _frames(tpi, first, total, *, alignment=4):
    pos = HEADER_SIZE
    for i in range(total):
        if pos + 4 > len(tpi):
            raise PdbError('TPI_SPARSE_TRUNCATED_RECORD')
        width = struct.unpack_from('<H', tpi, pos)[0] + 2
        if width < 4 or width % alignment or pos + width > len(tpi):
            raise PdbError('TPI_SPARSE_RECORD_FRAMING')
        yield first + i, pos - HEADER_SIZE, width
        pos += width
    if pos != len(tpi):
        raise PdbError('TPI_SPARSE_TRAILING_RECORD_BYTES')

def _classify(tpi, first, total, table, *, alignment=4):
    """Compare complete schedules in one walk, keeping just the first mismatch per rule."""
    entries = len(table) // 8
    counts = dict.fromkeys((_CROSSING, _START, _STRIDE), 0)
    mismatch = {}
    seen = skipped = exact = 0
    last = -1

    def actual(i):
        if i < entries:
            return struct.unpack_from('<II', table, 8*i)
        return None

    def compare(rule, required):
        pos = counts[rule]
        if rule not in mismatch:
            found = actual(pos)
            if found != required:
                mismatch[rule] = dict(entry=pos, expected=list(required) if required else None,
                                      actual=list(found) if found else None)
        counts[rule] += 1

    stored = actual(0)
    for index, start, width in _frames(tpi, first, total, alignment=alignment):
        pair = index, start
        if stored and stored[0] <= index:
            if stored != pair:
                raise PdbError('TPI_SPARSE_INVALID_RECORD_LOCATION')
            seen += 1
            stored = actual(seen)
        block = start // 8192
        if index == first or (start + width) // 8192 > block:
            compare(_CROSSING, pair)
        if block != last:
            compare(_START, pair)
            skipped += block - last - 1
            last = block
        if (index - first) % 16 == 0:
            compare(_STRIDE, pair)
        if start and start % 8192 == 0:
            exact += 1
    if seen != entries:
        raise PdbError('TPI_SPARSE_INVALID_RECORD_LOCATION')
    for rule in counts:
        if counts[rule] < entries and rule not in mismatch:
            compare(rule, None)
    matches = [rule for rule in counts if rule not in mismatch]
    return matches, mismatch, skipped, exact

def _block_offsets(rows, first=0x1000):
    offsets = []
    pos = 0
    last = -1
    for i, row in enumerate(rows):
        if len(row) < 4 or len(row) % 4 or struct.unpack_from('<H',row)[0] + 2 != len(row):
            raise PdbError('TPI_SPARSE_RECORD_FRAMING')
        block = pos // 8192
        if block != last:
            offsets.append((first + i, pos))
            last = block
        pos += len(row)
    return offsets

def _bounds(size, max_type_bytes, max_records):
    if (type(max_type_bytes) is not int or max_type_bytes < HEADER_SIZE or
            type(max_records) is not int or max_records < 1):
        raise PdbError('TPI_SPARSE_INVALID_BUDGET')
    if size is None or not HEADER_SIZE <= size <= max_type_bytes:
        raise PdbError('TPI_SPARSE_TYPE_SIZE_BUDGET')

def _read_sparse(msf, *, max_type_bytes=64*1024*1024, max_records=1_000_000):
    size = msf.stream_size(2)
    if size is None or size < HEADER_SIZE:
        raise PdbError('TPI_SPARSE_MISSING_TYPE_STREAM')
    _bounds(size, max_type_bytes, max_records)
    header = msf.read_stream_range(2, 0, HEADER_SIZE)
    first, end, extent, sid = struct.unpack_from('<IIIH', header, 8)
    if sid == INVALID or not 5 <= sid < len(msf.streams):
        raise PdbError('TPI_SPARSE_HASH_STREAM_UNAVAILABLE')
    hsize = msf.stream_size(sid)
    if (first != 0x1000 or not 1 <= end-first <= max_records or extent + HEADER_SIZE != size
            or (end-first)*4 > extent or hsize is None or not 4*(end-first)+8 <= hsize <= 12*(end-first)):
        raise PdbError('TPI_SPARSE_HEADER_OR_HASH_LAYOUT_INVALID')
    return inspect_sparse_readonly(msf.read_stream(2), msf.read_stream(sid),
                                   max_type_bytes=max_type_bytes, max_records=max_records)

def inspect_sparse_readonly(tpi, hash_stream, *, max_type_bytes=64*1024*1024,
                            max_records=1_000_000, record_alignment=4):
    """Compare sparse tables against exact record starts. No writer admission."""
    _bounds(None if tpi is None else len(tpi), max_type_bytes, max_records)
    ver,head,first,end,nbytes = struct.unpack_from('<5I',tpi)
    hs,aux,key,buckets = struct.unpack_from('<HHII',tpi,20)
    h_off,h_len,i_off,i_len,a_off,a_len = struct.unpack_from('<6i',tpi,32)
    total = end-first
    if (ver!=SUPPORTED_VERSION or head!=HEADER_SIZE or first!=0x1000 or
            not 1<=total<=max_records or head+nbytes!=len(tpi) or total*4>nbytes or
            hs<5 or hs==INVALID or aux!=INVALID or key!=4 or
            not 0x1000<=buckets<=0x40000 or a_len!=0 or
            h_off!=0 or h_len!=4*total or i_off!=h_len or
            not 8<=i_len<=8*total or i_len%8 or a_off not in (h_len,h_len+i_len) or
            hash_stream is None or len(hash_stream)!=h_len+i_len):
        raise PdbError('TPI_SPARSE_HEADER_OR_HASH_LAYOUT_INVALID')
    data = memoryview(hash_stream)
    if any(v>=buckets for v, in struct.iter_unpack('<I',data[:h_len])):
        raise PdbError('TPI_SPARSE_HASH_VALUE_OUT_OF_RANGE')
    matches, differences, skipped, exact = _classify(tpi, first, total, data[i_off:],
                                                     alignment=record_alignment)
    from .codeview import parse_tpi
    if len(parse_tpi(tpi)['records']) != total:
        raise PdbError('TPI_SPARSE_RECORD_COUNT_MISMATCH')
    unique = len(matches)==1
    scheme = matches[0] if unique else 'UNKNOWN_OR_AMBIGUOUS'
    return dict(status='VALIDATED_READ_ONLY' if unique else 'HELD_AMBIGUOUS_OR_UNSUPPORTED',
                sparse_scheme=scheme, record_stride=16 if scheme==_STRIDE else None,
                matching_schemes=matches, first_differences=differences,
                classification='unique' if unique else 'ambiguous' if matches else 'unsupported',
                skipped_blocks=skipped, exact_boundary_starts=exact, record_count=total,
                entry_count=i_len//8, hash_stream_index=hs, hash_count=total,
                hash_bucket_count=buckets, type_record_bytes=nbytes, exact_record_start_coverage=i_len//8,
                table_matches_8k=_CROSSING in matches, table_matches_block_starts=_START in matches,
                table_matches_stride16=_STRIDE in matches, pairs_strictly_increasing=True,
                all_offsets_exact_record_starts=True, writer_admission=False, source_mutated=False,
                explicit_holds=['READ_ONLY_ALTERNATE_PRODUCER_SCHEME_NOT_WRITABLE',
                                'NO_INDEXED_TPI_HASH_REBUILD_OR_CANDIDATE_CERTIFICATION'])
