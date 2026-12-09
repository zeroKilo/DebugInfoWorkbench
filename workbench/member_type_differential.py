"""Independent byte-level comparator for one LF_MEMBER signedness type slot."""
import hashlib
import struct
import zlib
from pathlib import Path
from .msf import MSF
from .errors import PdbError
from .pointer_retarget_differential import _rows
from .reference_graph import _fieldlist_slots


def _bad(code):
    raise PdbError('MEMBER_TYPE_DIFFERENTIAL_'+code)


def _sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for part in iter(lambda:f.read(1<<20),b''):
            h.update(part)
    return h.hexdigest()


def compare_member_type_retarget(source,candidate,*,fieldlist_index,
                                 member_type_byte_offset,old_type_index,new_type_index,
                                 max_streams=4096,max_total_bytes=512*1024*1024):
    if type(fieldlist_index)!=int or fieldlist_index<0x1000 or type(member_type_byte_offset)!=int \
       or member_type_byte_offset<8 or type(old_type_index)!=int or type(new_type_index)!=int \
       or {old_type_index,new_type_index}!={0x74,0x75}:
        _bad('INVALID_OPERATION_DECLARATION')
    a=Path(source).resolve(strict=True);b=Path(candidate).resolve(strict=True)
    if a==b:_bad('SAME_FILE')
    if type(max_streams)!=int or not 4<max_streams<=65536 or \
       type(max_total_bytes)!=int or max_total_bytes<1:_bad('INVALID_BUDGET')
    with MSF(a) as src,MSF(b) as dst:
        if len(src.streams)!=len(dst.streams) or len(src.streams)>max_streams:
            _bad('STREAM_COUNT_CHANGED')
        old=[];new=[]
        for i in range(len(src.streams)):
            a_size=src.stream_size(i);b_size=dst.stream_size(i)
            old.append(src.read_stream(i))
            new.append(dst.read_stream(i))
        if sum(len(v or b'') for v in old+new)>2*max_total_bytes:
            _bad('STREAM_RESOURCE_BUDGET')
    if old[1]!=new[1]:_bad('PDB_IDENTITY_CHANGED')
    head=old[2]
    if head is None or len(head)<56 or new[2] is None or head[:56]!=new[2][:56]:
        _bad('TPI_HEADER_CHANGED')
    srcrows=_rows(old[2]);dstrows=_rows(new[2])
    if list(srcrows)!=list(dstrows) or fieldlist_index not in srcrows:
        _bad('TYPE_INDEX_UNIVERSE_CHANGED')
    _,kind,record=srcrows[fieldlist_index]
    _,kind_b,altered=dstrows[fieldlist_index]
    off=member_type_byte_offset
    if kind!=0x1203 or kind_b!=kind or off+4>len(record):
        _bad('UNSUPPORTED_RECORD_OR_OFFSET')
    slots,reason=_fieldlist_slots(record[4:], allow_nested=False); other,reason_new=_fieldlist_slots(altered[4:], allow_nested=False)
    if reason or reason_new or slots.count(('field_member',off,old_type_index))!=1 or \
       other.count(('field_member',off,new_type_index))!=1:
        _bad('NOT_EXACT_MEMBER_REFERENCE')
    if altered != record[:off]+struct.pack('<I',new_type_index)+record[off+4:]:
        _bad('EXTRA_FIELDLIST_BYTE_CHANGES')
    for idx in srcrows:
        if idx!=fieldlist_index and srcrows[idx][2]!=dstrows[idx][2]:
            _bad('UNRELATED_TPI_RECORD_CHANGED')
    hs,aux=struct.unpack_from('<HH',head,20)
    if hs in (0,1,2,3,4,0xffff) or aux!=0xffff or hs>=len(old):
        _bad('UNSUPPORTED_HASH_PRODUCER')
    if not old[hs] or not new[hs]:_bad('MISSING_HASH_STREAM')
    count=len(srcrows)
    bucket=struct.unpack_from('<I',head,28)[0]
    if bucket<0x1000 or bucket>0x40000:_bad('INVALID_BUCKET_COUNT')
    if len(old[hs])<4*count or len(new[hs])!=len(old[hs]):
        _bad('BAD_HASH_BYTES')
    hpos=(fieldlist_index-0x1000)*4
    expected=(zlib.crc32(altered,0xffffffff)^0xffffffff)%bucket
    if new[hs]!=old[hs][:hpos]+struct.pack('<I',expected)+old[hs][hpos+4:]:
        _bad('HASH_OR_SPARSE_BYTES_CHANGED')
    changed=[i for i,(x,y) in enumerate(zip(old,new)) if x!=y]
    if any(i not in (2,hs) for i in changed) or 2 not in changed:
        _bad('UNRELATED_STREAM_CHANGED')
    return dict(status='exact_member_type_slot_retarget_verified',
                source_sha256=_sha(a),candidate_sha256=_sha(b),
                changed_logical_streams=changed,
                exact_member_slot_verified=True,
                all_other_streams_preserved=True,
                tpi_indices_and_record_lengths_preserved=True,
                indexed_hash_slot_verified=True,full_graph_write_authorized=False,
                native_abi_certified=False,seed_promotion_authorized=False)
