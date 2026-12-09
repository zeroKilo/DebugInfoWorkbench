"""Pass07 independent raw record framing/field reader; imports no codec/writer."""
import struct
from .errors import PdbError


def _fail(reason):raise PdbError('GENERIC_LEAF_ORACLE_'+reason)


def _number(b,pos):
    if pos+2>len(b):_fail('NUMERIC_TRUNCATED')
    kind=struct.unpack_from('<H',b,pos)[0];pos+=2
    if kind<0x8000:return kind,pos
    formats={0x8000:'b',0x8001:'h',0x8002:'H',0x8003:'i',0x8004:'I',0x8009:'q',0x800a:'Q'}
    if kind not in formats:_fail('NUMERIC_UNKNOWN')
    fmt=formats[kind];size=struct.calcsize('<'+fmt)
    if pos+size>len(b):_fail('NUMERIC_TRUNCATED')
    return struct.unpack_from('<'+fmt,b,pos)[0],pos+size


def _name(b,pos):
    end=b.find(b'\0',pos)
    if end<=pos:_fail('NAME_MISSING')
    try:name=b[pos:end].decode('utf-8','strict')
    except UnicodeError:_fail('NAME_UTF8')
    return name,end+1


def _aligned(b,pos):
    need=(-pos)%4
    if b[pos:pos+need]!=bytes(range(0xf0+need,0xf0,-1)):_fail('ALIGNMENT')
    return pos+need


def raw_record(data):
    if type(data) is not bytes or len(data)<4:_fail('TRUNCATED_RECORD')
    length,kind=struct.unpack_from('<HH',data)
    if length+2!=len(data):_fail('RECORD_LENGTH')
    return kind,data[4:]


def read_fieldlist(data):
    kind,payload=raw_record(data)
    if kind!=0x1203:_fail('NOT_FIELDLIST')
    rows=[];pos=0
    while pos<len(payload):
        if pos+8>len(payload):_fail('FIELD_TRUNCATED')
        leaf,attr,typ=struct.unpack_from('<HHI',payload,pos)
        if leaf not in (0x150d,0x1400):_fail('FIELD_UNSUPPORTED')
        if attr not in (1,2,3):_fail('FIELD_ACCESS')
        offset,end=_number(payload,pos+8)
        if leaf==0x150d:
            name,end=_name(payload,end)
            rows.append({'kind':'member','type_index':typ,'offset':offset,
                         'access':attr,'name':name})
        else:
            rows.append({'kind':'base','type_index':typ,'offset':offset,'access':attr})
        pos=_aligned(payload,end)
    return rows


def read_udt(data):
    kind,p=raw_record(data)
    if kind not in (0x1504,0x1505):_fail('UDT_KIND')
    if len(p)<19:_fail('UDT_TRUNCATED')
    count,props,index,deriv,vshape=struct.unpack_from('<HHIII',p)
    if props or deriv or vshape or index<0x1000:_fail('UDT_UNSUPPORTED_PROPERTIES')
    size,pos=_number(p,16)
    name,pos=_name(p,pos)
    if _aligned(p,pos)!=len(p):_fail('UDT_TRAILING_BYTES')
    return {'kind':'class' if kind==0x1504 else 'structure','name':name,'size':size,
            'fieldlist_index':index,'count':count}


def read_public(data):
    if type(data) is not bytes or len(data)<16:_fail('PUBLIC_TRUNCATED')
    declared,kind=struct.unpack_from('<HH',data)
    if declared+2!=len(data) or kind!=0x110e:_fail('PUBLIC_HEADER')
    flags,offset,segment=struct.unpack_from('<IIH',data,4)
    if flags>3 or not segment:_fail('PUBLIC_VALUE_INVALID')
    name,pos=_name(data,14)
    if data[pos:]!=b'\0'*(len(data)-pos) or len(data)%4:_fail('PUBLIC_PADDING')
    return {'name':name,'segment':segment,'offset':offset,'flags':flags}


def compare_indexed_append(original_tpi,original_hash,candidate_tpi,candidate_hash,
                           *, expected_records):
    """Independent raw header/hash/sparse-index audit, not a writer codec import.

    Supports only canonical 56-byte indexed TPI, original values preserved,
    and new leaves with exact framing. Other producer layouts remain held.
    """
    import zlib
    def _get(tpi,hash_bytes):
        if type(tpi) is not bytes or type(hash_bytes) is not bytes or len(tpi)<56:
            _fail('INDEX_STREAM_MISSING')
        version,head,first,last,size=struct.unpack_from('<5I',tpi)
        hs,aux=struct.unpack_from('<HH',tpi,20)
        key,buckets=struct.unpack_from('<II',tpi,24)
        h_off,h_len,i_off,i_len,a_off,a_len=struct.unpack_from('<6i',tpi,32)
        if (version!=20040203 or head!=56 or first!=0x1000 or last<first
                or head+size!=len(tpi) or hs==0xffff or aux!=0xffff or key!=4
                or not 0x1000<=buckets<=0x40000 or h_off!=0 or
                h_len!=4*(last-first) or i_off!=h_len or i_len<8 or i_len%8
                or a_off!=h_len or a_len!=0 or len(hash_bytes)!=h_len+i_len):
            _fail('INDEX_UNSUPPORTED_PRODUCER')
        frames=[];positions=[];at=56
        for i in range(last-first):
            if at+4>len(tpi):_fail('INDEX_RECORD_TRUNCATED')
            n=struct.unpack_from('<H',tpi,at)[0]+2
            if n<4 or n%4 or at+n>len(tpi):_fail('INDEX_RECORD_FRAMING')
            positions.append(at-56);frames.append(tpi[at:at+n]);at+=n
        if at!=len(tpi):_fail('INDEX_RECORD_TRAILING')
        hashes=[x[0] for x in struct.iter_unpack('<I',hash_bytes[:h_len])]
        if any(x>=buckets for x in hashes):_fail('INDEX_HASH_OUT_OF_RANGE')
        offsetpairs=list(struct.iter_unpack('<II',hash_bytes[h_len:]))
        sparse=[];pos=0
        for i,row in enumerate(frames):
            if not sparse or (pos+len(row))//8192>pos//8192:
                sparse.append((first+i,pos))
            pos+=len(row)
        if offsetpairs!=sparse:_fail('INDEX_SPARSE_MISMATCH')
        return frames,hashes,buckets,hs
    old,old_hash,buckets,stream=_get(original_tpi,original_hash)
    new,new_hash,new_buckets,new_stream=_get(candidate_tpi,candidate_hash)
    if (new_stream!=stream or new_buckets!=buckets or new[:len(old)]!=old
            or new_hash[:len(old_hash)]!=old_hash or
            len(new)-len(old)!=expected_records):
        _fail('INDEX_ORIGINAL_PREFIX_CHANGED')
    def _hash_string(name):
        acc=0
        for i in range(0,len(name)//4*4,4):
            acc^=struct.unpack_from('<I',name,i)[0]
        tail=name[len(name)//4*4:]
        if len(tail)>=2:acc^=struct.unpack_from('<H',tail)[0]
        if len(tail)&1:acc^=tail[-1]
        acc|=0x20202020;acc^=acc>>11
        return (acc^(acc>>16))&0xffffffff
    for row,value in zip(new[len(old):],new_hash[len(old_hash):]):
        leaf,payload=raw_record(row)
        if leaf in (0x1504,0x1505,0x1506,0x1507):
            # For the supported simple unscoped type records, CodeView v1
            # hashes the name. The other property geometries are held.
            props=struct.unpack_from('<H',payload,2)[0]
            if props!=0:_fail('INDEX_UNSUPPORTED_NAMED_PROPERTIES')
            if leaf in (0x1504,0x1505):name=read_udt(row)['name']
            elif leaf==0x1507:
                name,_=_name(payload,12)
            else:_fail('INDEX_UNSUPPORTED_UNION')
            expected=_hash_string(name.encode('utf-8'))%buckets
        else:
            expected=(zlib.crc32(row,0xffffffff)^0xffffffff)%buckets
        if value!=expected:_fail('INDEX_NEW_HASH_MISMATCH')
    return {'status':'INDEPENDENT_INDEXED_APPEND_VERIFIED',
            'original_records_preserved':len(old),'new_records':expected_records,
            'original_hash_values_preserved':len(old_hash),
            'index_stream_id_preserved':True,'sparse_record_offsets_exact':True,
            'writer_admission':False}
