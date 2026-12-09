"""Pass 5g-b: independent read-only differential for one LF_POINTER referent slot.

No CodeView graph rewrite, unknown producer stream rebuilding, native type
semantic equivalence or SEED promotion is proved by this comparator.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from .msf import MSF
from .errors import PdbError


def _fail(code):
    raise PdbError('POINTER_RETARGET_DIFFERENTIAL_' + code)


def _digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for piece in iter(lambda:f.read(1<<20),b''):
            h.update(piece)
    return h.hexdigest()


def _rows(raw, budget=200000):
    if raw is None or len(raw)<56:
        _fail('MISSING_TPI')
    version,head,first,end,size=struct.unpack_from('<5I',raw)
    if version!=20040203 or head!=56 or first!=0x1000 or end<first or end-first>budget or head+size!=len(raw):
        _fail('UNSUPPORTED_TPI_HEADER')
    rows={};pos=head
    for idx in range(first,end):
        if pos+4>len(raw):_fail('BAD_RECORD_FRAMING')
        length,kind=struct.unpack_from('<HH',raw,pos)
        if length<2 or (length+2)%4 or pos+length+2>len(raw):_fail('BAD_RECORD_EXTENT')
        rows[idx]=(pos,kind,raw[pos:pos+length+2]);pos+=length+2
    if pos!=len(raw):_fail('TRAILING_TPI_BYTES')
    return rows


def compare_pointer_retarget(source,candidate,*,pointer_index,old_target_index,new_target_index,
                             max_streams=4096,max_total_bytes=512*1024*1024):
    """Independently check exact same-index LF_POINTER slot and old/new hash.

    All logical streams are compared byte-for-byte. Only a one-field TPI
    replacement and its one indexed-V80 hash entry are permitted. Producer
    symbol, IPI, DBI, PSI and C13 bytes are protected without interpreting them.
    """
    if any(type(i)!=int or not 0x1000<=i<=0xffffffff for i in
           (pointer_index,old_target_index,new_target_index)):
        _fail('INVALID_INDEX')
    if old_target_index==new_target_index:_fail('NO_CHANGE')
    if any(type(x)!=int or x<1 for x in (max_streams,max_total_bytes)):_fail('INVALID_BUDGET')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SAME_SOURCE_CANDIDATE')
    before_hash=_digest(source);after_hash=_digest(candidate)
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)<5 or len(a.streams)>max_streams:
            _fail('STREAM_COUNT_CHANGED')
        for item in (a,b):
            if sum(x for x in (item.stream_size(n) for n in range(len(item.streams))) if x is not None)>max_total_bytes:
                _fail('RESOURCE_BUDGET')
        old=[a.read_stream(i) for i in range(len(a.streams))]
        new=[b.read_stream(i) for i in range(len(b.streams))]
    if old[1]!=new[1]:_fail('PDB_IDENTITY_CHANGED')
    rows_a=_rows(old[2]);rows_b=_rows(new[2])
    if list(rows_a)!=list(rows_b):_fail('TYPE_INDICES_CHANGED')
    if len(rows_a)!=len(rows_b):_fail('TYPE_COUNT_CHANGED')
    if pointer_index not in rows_a or old_target_index not in rows_a or new_target_index not in rows_a:
        _fail('TYPE_INDEX_NOT_PRESENT')
    aoff,akind,araw=rows_a[pointer_index];boff,bkind,braw=rows_b[pointer_index]
    if aoff!=boff or akind!=0x1002 or bkind!=akind or len(araw)!=12 or len(braw)!=12:
        _fail('POINTER_RECORD_SHAPE')
    if struct.unpack_from('<I',araw,4)[0]!=old_target_index or struct.unpack_from('<I',braw,4)[0]!=new_target_index:
        _fail('POINTER_SLOT_CONTENT')
    if braw != araw[:4]+struct.pack('<I',new_target_index)+araw[8:]:
        _fail('POINTER_OTHER_BYTES_CHANGED')
    for idx in rows_a:
        if idx!=pointer_index and rows_a[idx]!=rows_b[idx]:_fail('UNRELATED_TPI_RECORD_CHANGED')
    # Narrow target-family admission: two existing LF_MODIFIER leaves with
    # identical nonreferent bytes. Different pointees are NOT semantically certified.
    _,old_kind,old_row=rows_a[old_target_index]
    _,new_kind,new_row=rows_a[new_target_index]
    if old_kind!=0x1001 or new_kind!=0x1001 or len(old_row)!=12 or len(new_row)!=12 or old_row[8:]!=new_row[8:]:
        _fail('INCOMPATIBLE_MODIFIER_TARGET_FAMILY')
    if old[2][:aoff]!=new[2][:boff] or old[2][aoff+12:]!=new[2][boff+12:]:
        _fail('TPI_OTHER_BYTES_CHANGED')
    hs,aux=struct.unpack_from('<HH',old[2],20)
    hs2,aux2=struct.unpack_from('<HH',new[2],20)
    if hs!=hs2 or aux!=aux2 or hs==0xffff or aux!=0xffff or hs in (0,1,2,3,4) or hs>=len(old):
        _fail('UNSUPPORTED_HASH_STREAM')
    ver,head,first,last,blen=struct.unpack_from('<5I',old[2])
    ver2,head2,first2,last2,blen2=struct.unpack_from('<5I',new[2])
    if (ver,head,first,last,blen)!=(ver2,head2,first2,last2,blen2):
        _fail('TPI_HEADER_CHANGED')
    bucket=struct.unpack_from('<I',old[2],28)[0]
    if not 0x1000<=bucket<=0x40000:_fail('INVALID_BUCKET_COUNT')
    hash_off,hash_len,offset_off,offset_len,adj_off,adj_len=struct.unpack_from('<6i',old[2],32)
    if (hash_off,hash_len,offset_off,offset_len,adj_off,adj_len)!=struct.unpack_from('<6i',new[2],32):
        _fail('HASH_LAYOUT_CHANGED')
    if (hash_off!=0 or hash_len!=len(rows_a)*4 or offset_off!=hash_len or offset_len%8 or
        offset_len<8 or adj_len!=0 or adj_off not in (hash_len,hash_len+offset_len) or
        old[hs] is None or new[hs] is None or len(old[hs])!=hash_len+offset_len or len(new[hs])!=len(old[hs])):
        _fail('INVALID_HASH_LAYOUT')
    record_hash=(zlib.crc32(braw,0xffffffff)^0xffffffff)%bucket
    hash_position=(pointer_index-first)*4
    expected=bytearray(old[hs]);struct.pack_into('<I',expected,hash_position,record_hash)
    if new[hs]!=bytes(expected):_fail('INDEXED_HASH_UPDATE_MISMATCH')
    # Original offset-index remains byte identical because no record changed size.
    for idx in rows_a:
        if rows_a[idx][0]!=rows_b[idx][0]:_fail('RECORD_OFFSETS_CHANGED')
    expected_streams={2}|({hs} if old[hs]!=new[hs] else set())
    changed={idx for idx,(x,y) in enumerate(zip(old,new)) if x!=y}
    if changed!=expected_streams:_fail('UNRELATED_LOGICAL_STREAM_CHANGED')
    if _digest(source)!=before_hash or _digest(candidate)!=after_hash:
        _fail('FILE_CHANGED_DURING_VERIFICATION')
    return dict(status='validated_exact_pointer_referent_differential',
        source_sha256=before_hash,candidate_sha256=after_hash,
        pointer_type_index=pointer_index,original_referent_index=old_target_index,
        candidate_referent_index=new_target_index,
        original_type_record_count=len(rows_a),changed_logical_streams=sorted(changed),
        hash_stream_index=hs,source_identity_stream_preserved=True,
        exact_single_four_byte_type_slot_rewrite=True,
        all_other_tpi_records_byte_identical=True,all_non_target_streams_byte_identical=True,
        tpi_hash_slot_rebuilt=True,no_type_index_relocation=True,
        native_type_semantics_certified=False,full_graph_write_authorized=False,
        seed_promotion_authorized=False)
