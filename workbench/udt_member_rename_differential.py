"""Independent exact-binary oracle for variable-length LF_MEMBER name repair.

No writer or indexed_tpi implementation imported. Every historical TPI record
except one pinned field list must retain exact bytes and indices. Verify full
TPI/hash stream bytes including updated indexed sparse offsets.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from .util import file_sha256
from .errors import PdbError
from .msf import MSF
from .codeview import LF_MEMBER, LF_CLASS, LF_STRUCTURE, numeric_leaf, parse_tpi
from .types import TypeIndex

LF_FIELDLIST = 0x1203


def _fail(reason):
    raise PdbError('UDT_MEMBER_RENAME_DIFFERENTIAL_' + reason)


def _records(tpi):
    if len(tpi)<56 or struct.unpack_from('<I',tpi,4)[0]!=56:
        _fail('UNSUPPORTED_TPI_HEADER')
    info=parse_tpi(tpi)
    if info['first_index']!=0x1000 or info['end_index']<0x1000:
        _fail('UNSUPPORTED_TYPE_UNIVERSE')
    rows=[];pos=56
    for _ in range(info['first_index'], info['end_index']):
        if pos+4>len(tpi):_fail('TRUNCATED_RECORD')
        n=struct.unpack_from('<H',tpi,pos)[0]+2
        if n<4 or n%4 or pos+n>len(tpi):_fail('BAD_RECORD_LENGTH')
        rows.append(tpi[pos:pos+n]);pos+=n
    if pos!=len(tpi):_fail('TRAILING_RECORD_BYTES')
    return rows,info


def _members(record):
    if len(record)<12 or struct.unpack_from('<H',record)[0]+2!=len(record) or struct.unpack_from('<H',record,2)[0]!=LF_FIELDLIST:
        _fail('NOT_COMPLETE_FIELDLIST')
    buf=record[4:];pos=0;rows=[]
    while pos<len(buf):
        if pos+10>len(buf):_fail('TRUNCATED_MEMBER')
        leaf,attr,typ=struct.unpack_from('<HHI',buf,pos)
        if (leaf,attr)!=(LF_MEMBER,3):_fail('UNSUPPORTED_MEMBER_LEAF')
        off,start=numeric_leaf(buf,pos+8)
        if type(off) is not int or off<0 or start<=pos+8:_fail('INVALID_OFFSET')
        end=buf.find(b'\0',start)
        if end<start:_fail('MISSING_NAME_TERMINATOR')
        try:name=buf[start:end].decode('utf-8','strict')
        except UnicodeError:_fail('INVALID_NAME_UTF8')
        padding=(-end-1)%4
        if buf[end+1:end+1+padding]!=bytes(range(0xf0+padding,0xf0,-1)):
            _fail('NONCANONICAL_PADDING')
        rows.append({'name':name,'offset':off,'type':typ,'prefix':buf[pos:start],
                     'member_start':pos,'name_end':end,'next':end+1+padding})
        pos=end+1+padding
    if not rows:_fail('EMPTY_FIELDLIST')
    return rows


def _changes(renames):
    if type(renames) not in (tuple,list) or not 1<=len(renames)<=8:
        _fail('RENAME_COUNT')
    result={};new=set()
    for row in renames:
        if type(row) is not dict or set(row)!={'old_name','new_name','offset'}:
            _fail('INVALID_RENAME_SHAPE')
        old,label,off=row['old_name'],row['new_name'],row['offset']
        if (type(old) is not str or type(label) is not str or not old or not label or
            old==label or '\0' in old or '\0' in label or len(old.encode('utf-8'))>128 or
            len(label.encode('utf-8'))>128 or type(off) is not int or off<0):
            _fail('INVALID_NAME_OR_OFFSET')
        if (old,off) in result or label in new:_fail('DUPLICATE_RENAME')
        result[(old,off)]=label;new.add(label)
    return result


def _encoded(original, renames):
    before=_members(original)
    names=[row['name'] for row in before]
    if len(names)!=len(set(names)):_fail('DUPLICATE_SOURCE_NAME')
    desired=_changes(renames)
    emitted=[];matched=set()
    for member in before:
        key=(member['name'],member['offset'])
        newname=desired.get(key,member['name'])
        if key in desired:matched.add(key)
        blob=member['prefix']+newname.encode('utf-8')+b'\0'
        pad=(-len(blob))%4
        emitted.append(blob+bytes(range(0xf0+pad,0xf0,-1)))
    if matched!=set(desired):_fail('UNMATCHED_RENAME')
    final_names=[desired.get((m['name'],m['offset']),m['name']) for m in before]
    if len(final_names)!=len(set(final_names)):_fail('RENAMED_NAME_COLLISION')
    data=struct.pack('<H',LF_FIELDLIST)+b''.join(emitted)
    if len(data)+2>0xffff or (len(data)+2)%4:
        _fail('REPLACEMENT_LENGTH_INVALID')
    return struct.pack('<H',len(data))+data,before


def compare_candidate_udt_member_rename(source,candidate,*,type_index,name,renames,
                                        max_total_bytes=512*1024*1024):
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _fail('BAD_OWNER_IDENTITY')
    if type(max_total_bytes) is not int or max_total_bytes<1:_fail('INVALID_BUDGET')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SOURCE_EQUALS_CANDIDATE')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT_CHANGED')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(z or b'') for z in x+y)>2*max_total_bytes:_fail('BUDGET_EXCEEDED')
    if x[1]!=y[1]:_fail('PDB_IDENTITY_CHANGED')
    old,info=_records(x[2]);updated,post=_records(y[2])
    if info['end_index']!=post['end_index'] or len(old)!=len(updated):
        _fail('TYPE_INDEX_UNIVERSE_CHANGED')
    udt=TypeIndex(info['records']).get(type_index)
    if udt is None or udt.kind not in (LF_CLASS,LF_STRUCTURE) or udt.forward or udt.name!=name:
        _fail('OWNER_NOT_COMPLETE_UDT')
    field=udt.field_list
    owners=[r.index for r in info['records'] if r.kind in (LF_CLASS,LF_STRUCTURE)
            and not r.forward and r.field_list==field]
    if owners!=[type_index]:_fail('FIELDLIST_SHARED_OR_AMBIGUOUS')
    if field<0x1000 or field>=info['end_index']:_fail('BAD_FIELDLIST_INDEX')
    expected_field,before=_encoded(old[field-0x1000],renames)
    if expected_field==old[field-0x1000]:_fail('NO_CHANGE')
    if updated[field-0x1000]!=expected_field:_fail('WRONG_FIELDLIST_REPLACEMENT')
    for i,row in enumerate(old):
        if i!=field-0x1000 and row!=updated[i]:_fail('OTHER_RECORD_CHANGED')
    target_rows=list(old);target_rows[field-0x1000]=expected_field
    expected_tpi=bytearray(x[2][:56]);struct.pack_into('<I',expected_tpi,16,sum(map(len,target_rows)))
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('UNSUPPORTED_AUX_HASH')
    allowed={2}
    if hs!=0xffff:
        if hs<5 or hs>=len(x):_fail('HASH_STREAM_UNSUPPORTED')
        allowed.add(hs)
        buckets=struct.unpack_from('<I',x[2],28)[0]
        if buckets<0x1000 or buckets>0x40000:_fail('HASH_BUCKETS_INVALID')
        original_hash=x[hs]
        count=len(old)
        if len(original_hash)<count*4:_fail('HASH_TRUNCATED')
        slot=(field-0x1000)*4
        values=bytearray(original_hash[:count*4]);digest=(zlib.crc32(expected_field,0xffffffff)^0xffffffff)%buckets
        struct.pack_into('<I',values,slot,digest)
        offsets=[];position=0
        for k,row in enumerate(target_rows):
            if not offsets or (position+len(row))//8192>position//8192:
                offsets.append((0x1000+k,position))
            position+=len(row)
        offsetbytes=b''.join(struct.pack('<II',*r) for r in offsets)
        struct.pack_into('<6i',expected_tpi,32,0,len(values),len(values),len(offsetbytes),len(values),0)
        expected_hash=bytes(values)+offsetbytes
        if y[hs]!=expected_hash:_fail('HASH_OR_SPARSE_OFFSET_MISMATCH')
    else:
        if struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER_UNSUPPORTED')
    if y[2]!=bytes(expected_tpi)+b''.join(target_rows):
        _fail('TPI_HEADER_OR_TYPE_BYTES_CHANGED')
    for idx in range(len(x)):
        if idx not in allowed and x[idx]!=y[idx]:_fail('UNRELATED_STREAM_CHANGED')
    original_sha=file_sha256(source)
    candidate_sha=file_sha256(candidate)
    return {'source_sha256':original_sha,'candidate_sha256':candidate_sha,
            'original_type_index':type_index,'fieldlist_index':field,
            'renamed_members':len(_changes(renames)),
            'old_fieldlist_record_bytes':len(old[field-0x1000]),
            'new_fieldlist_record_bytes':len(expected_field),
            'fieldlist_byte_length_changed':len(expected_field)!=len(old[field-0x1000]),
            'old_tpi_bytes':len(x[2]),'new_tpi_bytes':len(y[2]),
            'changed_logical_streams':[i for i in sorted(allowed) if x[i]!=y[i]],
            'exact_original_record_indices_retained':True,
            'unaffected_type_records_and_streams_identical':True,
            'independent_record_hash_and_sparse_offset_oracle':True,
            'native_abi_certified':False}
