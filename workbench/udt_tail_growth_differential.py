"""Independent read-only exact stream/record oracle for append-one-field UDT growth.

Does not import the writer or indexed TPI builder. Structural candidate proof
is not a native ABI or whole-PDB dependency certification.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from .util import file_sha256
from .errors import PdbError
from .msf import MSF
from .udt_member_rename_differential import _records, _members
from .codeview import LF_STRUCTURE,LF_CLASS,LF_MEMBER
from .types import TypeIndex

PRIMITIVES={'int8':(0x68,1),'uint8':(0x69,1),'int16':(0x72,2),
            'uint16':(0x73,2),'int32':(0x74,4),'uint32':(0x75,4),
            'float32':(0x40,4),'int64':(0x76,8),'uint64':(0x77,8)}


def _fail(message):raise PdbError('UDT_TAIL_GROWTH_DIFFERENTIAL_'+message)


def _member(name,ti,off):
    b=struct.pack('<HHIH',LF_MEMBER,3,ti,off)+name.encode('utf-8')+b'\x00'
    pad=(-len(b))%4
    return b+bytes(range(0xf0+pad,0xf0,-1))


def compare_candidate_udt_tail_growth(source,candidate,*,type_index,name,new_field,
                                      max_total_bytes=512*1024*1024):
    if type(new_field) is not dict or set(new_field)!={'name','type'}:
        _fail('FIELD_SHAPE')
    label,primitive=new_field['name'],new_field['type']
    if (type(label) is not str or not label or '\0' in label or len(label.encode('utf-8'))>128 or
            type(primitive) is not str or primitive not in PRIMITIVES or
            type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name or
            type(max_total_bytes) is not int or max_total_bytes<1):
        _fail('INVALID_ARGUMENT')
    a=Path(source).resolve(strict=True);b=Path(candidate).resolve(strict=True)
    if a==b:_fail('SAME_SOURCE_CANDIDATE')
    with MSF(a) as original,MSF(b) as revised:
        if len(original.streams)!=len(revised.streams) or len(original.streams)>4096:
            _fail('STREAM_COUNT_CHANGED')
        x=[original.read_stream(i) for i in range(len(original.streams))]
        y=[revised.read_stream(i) for i in range(len(revised.streams))]
    if sum(len(s or b'') for s in x+y)>2*max_total_bytes:_fail('BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY_CHANGED')
    old,meta=_records(x[2]);new,post=_records(y[2]);oi=type_index-0x1000
    if meta['end_index']!=post['end_index'] or len(old)!=len(new):
        _fail('TPI_TYPE_UNIVERSE_CHANGED')
    owner=TypeIndex(meta['records']).get(type_index)
    if (owner is None or owner.forward or owner.kind not in (LF_STRUCTURE,LF_CLASS) or
            owner.name!=name or owner.size is None or not 0<owner.size<32768):
        _fail('SOURCE_OWNER_UNSUPPORTED')
    fi=owner.field_list-0x1000
    if not 0<=fi<len(old):_fail('FIELDLIST_INDEX')
    raw_owner=old[oi]
    if len(raw_owner)<23 or struct.unpack_from('<H',raw_owner,20)[0]!=owner.size:
        _fail('SOURCE_OWNER_SIZE_ENCODING')
    count,flags,field,derived,vshape=struct.unpack_from('<HHIII',raw_owner,4)
    if flags not in (0,0x200) or field!=owner.field_list or derived or vshape:
        _fail('OWNER_PROPERTIES')
    members=_members(old[fi])
    if len(members)!=count or label in {m['name'] for m in members}:
        _fail('SOURCE_MEMBERS_OR_COLLISION')
    existing_width={ti:w for ti,w in PRIMITIVES.values()}
    end=0
    for m in sorted(members,key=lambda r:r['offset']):
        width=existing_width.get(m['type'])
        if width is None or m['offset']!=end:_fail('SOURCE_LAYOUT_GAP_OR_COMPLEX')
        end+=width
    if end!=owner.size:_fail('SOURCE_LAYOUT_INCOMPLETE')
    ti,width=PRIMITIVES[primitive];new_size=owner.size+width
    if owner.size%width or new_size>=32768 or count==65535:
        _fail('SIZE_ALIGNMENT_OR_COUNT')
    body=old[fi][2:]+_member(label,ti,owner.size)
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_LENGTH')
    expected_field=struct.pack('<H',len(body))+body
    expected_owner=bytearray(raw_owner)
    struct.pack_into('<H',expected_owner,4,count+1)
    struct.pack_into('<H',expected_owner,20,new_size)
    exp=list(old);exp[fi]=expected_field;exp[oi]=bytes(expected_owner)
    if new!=exp:_fail('OWNER_FIELDLIST_OR_UNRELATED_TYPE_CHANGED')
    hdr=bytearray(x[2][:56]);struct.pack_into('<I',hdr,16,sum(map(len,exp)))
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
    allowed={2}
    if hs!=0xffff:
        if hs<5 or hs>=len(x):_fail('HASH_STREAM_UNSUPPORTED')
        allowed.add(hs)
        bucket=struct.unpack_from('<I',x[2],28)[0]
        if not 0x1000<=bucket<=0x40000:_fail('BUCKET')
        hashed=x[hs];hashlength=len(old)*4
        if hashed is None or len(hashed)<hashlength:_fail('SHORT_HASH')
        values=bytearray(hashed[:hashlength])
        rawname=name.encode('utf-8');value=0
        for offset in range(0,len(rawname)//4*4,4):
            value^=struct.unpack_from('<I',rawname,offset)[0]
        tail=rawname[len(rawname)//4*4:]
        if len(tail)>=2:value^=struct.unpack_from('<H',tail)[0]
        if len(tail)&1:value^=tail[-1]
        value|=0x20202020;value^=value>>11
        digest=(value^(value>>16))%bucket
        struct.pack_into('<I',values,oi*4,digest)
        digest=(zlib.crc32(exp[fi],0xffffffff)^0xffffffff)%bucket
        struct.pack_into('<I',values,fi*4,digest)
        entries=[];position=0
        for i,raw in enumerate(exp):
            if not entries or (position+len(raw))//8192>position//8192:
                entries.append((0x1000+i,position))
            position+=len(raw)
        sparse=b''.join(struct.pack('<II',*e) for e in entries)
        struct.pack_into('<6i',hdr,32,0,len(values),len(values),len(sparse),len(values),0)
        if y[hs]!=bytes(values)+sparse:_fail('HASH_OR_SPARSE_DIFFERENTIAL')
    else:
        if struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER')
    if y[2]!=bytes(hdr)+b''.join(exp):_fail('TPI_BYTE_DIFFERENTIAL')
    for i in range(len(x)):
        if i not in allowed and x[i]!=y[i]:_fail('UNRELATED_STREAM_CHANGED')
    return {'source_sha256':file_sha256(a),
            'candidate_sha256':file_sha256(b),
            'type_index':type_index,'original_size':owner.size,'candidate_size':new_size,
            'field_list_index':owner.field_list,'old_member_count':count,
            'new_member_count':count+1,'changed_logical_streams':[i for i in sorted(allowed) if x[i]!=y[i]],
            'historical_type_indices_retained':True,'unrelated_streams_preserved':True,
            'independent_full_tpi_hash_sparse_oracle':True,
            'whole_pdb_dependency_closure_certified':False,'native_abi_certified':False,
            'seed_promotion_authorized':False}
