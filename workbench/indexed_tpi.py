"""Bounded MSF7 TPI V80 hash-stream maintenance (no namespace replacement).

Only the LLD-like 56-byte header, 4-byte hashes, absent hash adjustments,
8-byte sparse offset pairs, and one existing hash stream are writable.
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
            io_off!=hv_len or adj_off not in (hv_len,hv_len+io_len) or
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
    if pos!=len(tpi) or offsets!=record_offsets(records,first):
        raise PdbError('TPI sparse index offsets invalid or unsupported')
    return {'hash_stream_index':hs,'bucket_count':buckets,'hashes':hashes,
            'offsets':offsets,'records':records,'record_count':end-first,
            'header_size':head,'hash_aux_stream':aux}


def build(original_tpi,original_hash,rows,replaced_indices=()):
    metadata=inspect(original_tpi,original_hash)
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
    offsets=record_offsets(rows)
    blob=b''.join(rows)
    updated=bytearray(original_tpi[:HEADER_SIZE])
    struct.pack_into('<II',updated,12,0x1000+len(rows),len(blob))
    hash_bytes=struct.pack('<%dI'%len(hashes),*hashes)
    index_bytes=b''.join(struct.pack('<II',*x) for x in offsets)
    struct.pack_into('<6i',updated,32,0,len(hash_bytes),len(hash_bytes),len(index_bytes),len(hash_bytes),0)
    return bytes(updated)+blob,hash_bytes+index_bytes


def inspect_sparse_readonly(tpi, hash_stream, *, max_type_bytes=64*1024*1024,
                            max_records=1_000_000):
    """Bounded alternate producer sparse-offset inspection (NEVER writer admission).

    Recognizes only complete 8KiB-crossing or every-16th-record tables.
    Existing inspect()/build() remain strict and are not called by this mode.
    """
    if (type(max_type_bytes) is not int or max_type_bytes < HEADER_SIZE or
            type(max_records) is not int or max_records < 1):
        raise PdbError('TPI_SPARSE_INVALID_BUDGET')
    if tpi is None or len(tpi) < HEADER_SIZE or len(tpi) > max_type_bytes:
        raise PdbError('TPI_SPARSE_TYPE_SIZE_BUDGET')
    ver,head,first,end,nbytes=struct.unpack_from('<5I',tpi)
    hs,aux=struct.unpack_from('<HH',tpi,20)
    key,buckets=struct.unpack_from('<II',tpi,24)
    h_off,h_len,i_off,i_len,a_off,a_len=struct.unpack_from('<6i',tpi,32)
    total=end-first
    if (ver!=SUPPORTED_VERSION or head!=HEADER_SIZE or first!=0x1000 or
            end<first or total<1 or total>max_records or head+nbytes!=len(tpi) or
            hs==INVALID or aux!=INVALID or key!=4 or
            not 0x1000<=buckets<=0x40000 or a_len!=0 or
            h_off!=0 or h_len!=4*total or i_off!=h_len or
            i_len<8 or i_len%8 or a_off not in (h_len,h_len+i_len) or
            hash_stream is None or len(hash_stream)!=h_len+i_len):
        raise PdbError('TPI_SPARSE_HEADER_OR_HASH_LAYOUT_INVALID')
    hashes=list(struct.iter_unpack('<I',hash_stream[:h_len]))
    if any(value>=buckets for (value,) in hashes):
        raise PdbError('TPI_SPARSE_HASH_VALUE_OUT_OF_RANGE')
    # Independently walk the original type frames: offsets must point to
    # precise record starts, not a plausible prefix of otherwise malformed bytes.
    from .codeview import parse_tpi
    parsed=parse_tpi(tpi)
    if len(parsed['records'])!=total:
        raise PdbError('TPI_SPARSE_RECORD_COUNT_MISMATCH')
    offsets=[];pos=head;records=[]
    for i in range(total):
        if pos+4>len(tpi):raise PdbError('TPI_SPARSE_TRUNCATED_RECORD')
        n=struct.unpack_from('<H',tpi,pos)[0]+2
        if n<4 or n%4 or pos+n>len(tpi):
            raise PdbError('TPI_SPARSE_RECORD_FRAMING')
        offsets.append((first+i,pos-head))
        records.append(tpi[pos:pos+n]);pos+=n
    if pos!=len(tpi):raise PdbError('TPI_SPARSE_TRAILING_RECORD_BYTES')
    pairs=list(struct.iter_unpack('<II',hash_stream[i_off:i_off+i_len]))
    mapping=dict(offsets)
    previous_idx=first-1;previous_offset=-1
    for index,byte_offset in pairs:
        if (not first<=index<end or index<=previous_idx or
                byte_offset<=previous_offset or mapping[index]!=byte_offset):
            raise PdbError('TPI_SPARSE_INVALID_RECORD_LOCATION')
        previous_idx=index;previous_offset=byte_offset
    expected_8k=record_offsets(records,first)
    expected_16=[offsets[k] for k in range(0,total,16)]
    is8=pairs==expected_8k
    is16=pairs==expected_16
    if is8 and not is16:
        scheme='8KiB-boundary';stride=None
    elif is16 and not is8:
        scheme='fixed-record-stride=16';stride=16
    else:
        scheme='UNKNOWN_OR_AMBIGUOUS';stride=None
    return {'status':'VALIDATED_READ_ONLY' if scheme!='UNKNOWN_OR_AMBIGUOUS' else 'HELD_AMBIGUOUS_OR_UNSUPPORTED',
            'sparse_scheme':scheme,'record_stride':stride,'record_count':total,
            'entry_count':len(pairs),'hash_stream_index':hs,'hash_count':len(hashes),
            'hash_bucket_count':buckets,'type_record_bytes':nbytes,
            'exact_record_start_coverage':len(pairs),
            'table_matches_8k':is8,'table_matches_stride16':is16,
            'pairs_strictly_increasing':True,'all_offsets_exact_record_starts':True,
            'writer_admission':False,'source_mutated':False,
            'explicit_holds':['READ_ONLY_ALTERNATE_PRODUCER_SCHEME_NOT_WRITABLE',
                              'NO_INDEXED_TPI_HASH_REBUILD_OR_CANDIDATE_CERTIFICATION']}
