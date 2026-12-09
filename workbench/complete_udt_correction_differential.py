"""Independent binary oracle for same-index complete-UDT scalar corrections.

No encoder, editor, or transaction helper is imported. This module verifies
exactly the caller-declared 4-byte member type slots, stable record indices,
unchanged owner/layout, original hash slots, and unrelated MSF streams.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from .util import file_sha256
from .errors import PdbError
from .msf import MSF
from .codeview import LF_MEMBER, LF_CLASS, LF_STRUCTURE, numeric_leaf, parse_tpi
LF_FIELDLIST=0x1203
from .editing import BUILTINS
from .types import TypeIndex


def _bad(code):raise PdbError('COMPLETE_UDT_DIFFERENTIAL_'+code)


def _sha(path):return file_sha256(Path(path))


def _rows(tpi):
    parsed=parse_tpi(tpi)
    header=struct.unpack_from('<I',tpi,4)[0]
    first=parsed['first_index']; end=parsed['end_index']
    pos=header;records={}
    for index in range(first,end):
        size=struct.unpack_from('<H',tpi,pos)[0]+2
        if size<4 or size%4 or pos+size>len(tpi):_bad('INVALID_TYPE_FRAMING')
        records[index]=tpi[pos:pos+size];pos+=size
    if pos!=len(tpi):_bad('TRAILING_TYPE_BYTES')
    return records, parsed


def _read_fieldlist(raw):
    if len(raw)<12 or struct.unpack_from('<H',raw,2)[0]!=LF_FIELDLIST:
        _bad('FIELDLIST_KIND_INVALID')
    data=raw[4:];pos=0;members=[]
    while pos<len(data):
        if pos+10>len(data):_bad('TRUNCATED_FIELDLIST_MEMBER')
        kind,attr,typ=struct.unpack_from('<HHI',data,pos)
        if kind!=LF_MEMBER or attr!=3:_bad('FIELDLIST_HAS_UNSUPPORTED_LEAVES')
        off,start=numeric_leaf(data,pos+8)
        if type(off) is not int or start<=pos+8:_bad('BAD_MEMBER_OFFSET')
        end=data.find(b'\0',start)
        if end<start:_bad('BAD_MEMBER_NAME')
        try:name=data[start:end].decode('utf-8','strict')
        except UnicodeError:_bad('BAD_MEMBER_NAME_UTF8')
        pad=(-end-1)%4
        if data[end+1:end+1+pad]!=bytes(range(0xf0+pad,0xf0,-1)):
            _bad('NONCANONICAL_MEMBER_PADDING')
        members.append((name,off,typ,pos+8))
        pos=end+1+pad
    return members


def _correction_types(corrections):
    if type(corrections) not in (tuple,list) or not 1<=len(corrections)<=8:
        _bad('CORRECTION_COUNT')
    result={}
    for row in corrections:
        if type(row) is dict:
            if set(row)!={'name','offset','old_type','new_type'}:_bad('CORRECTION_SHAPE')
            label,off,old,new=(row[k] for k in ('name','offset','old_type','new_type'))
            if old not in BUILTINS or new not in BUILTINS:_bad('TYPE_NAME_UNSUPPORTED')
            oldidx,sz=BUILTINS[old];newidx,nsize=BUILTINS[new]
            if sz!=nsize or oldidx==newidx:_bad('WIDTH_CHANGED_OR_SAME_INDEX')
        elif type(row) in (tuple,list) and len(row)==6:
            label,off,oldidx,newidx,old,new=row
            if old not in BUILTINS or new not in BUILTINS or BUILTINS[old][0]!=oldidx or BUILTINS[new][0]!=newidx or BUILTINS[old][1]!=BUILTINS[new][1]:
                _bad('INVALID_NORMALIZED_TYPES')
        else:_bad('CORRECTION_SHAPE')
        if type(label) is not str or not label or type(off) is not int or off<0 or (label,off) in result:
            _bad('DUPLICATE_OR_INVALID_CORRECTION')
        result[(label,off)]=(oldidx,newidx)
    return result


def compare_complete_udt_correction(source,candidate,*,type_index,name,corrections,
                                    max_streams=4096,max_total_bytes=512*1024*1024):
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _bad('INVALID_IDENTITY')
    if type(max_streams) is not int or max_streams<5 or type(max_total_bytes) is not int or max_total_bytes<1:
        _bad('INVALID_LIMITS')
    wanted=_correction_types(corrections)
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_bad('SAME_SOURCE_CANDIDATE')
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>max_streams:
            _bad('STREAM_COUNT_CHANGED')
        before=[a.read_stream(i) for i in range(len(a.streams))]
        after=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(x or b'') for x in before+after)>2*max_total_bytes:
        _bad('STREAM_BUDGET')
    if before[1]!=after[1]:_bad('PDB_IDENTITY_CHANGED')
    srcrows,srcparsed=_rows(before[2]);dstrows,dstparsed=_rows(after[2])
    if tuple(srcrows)!=tuple(dstrows) or len(srcrows)!=len(dstrows):_bad('TYPE_UNIVERSE_CHANGED')
    ti=TypeIndex(srcparsed['records']);row=ti.get(type_index)
    if row is None or row.kind not in (LF_CLASS,LF_STRUCTURE) or row.forward or row.name!=name:
        _bad('ORIGINAL_COMPLETE_UDT_INVALID')
    target=row.field_list
    owners=[r.index for r in srcparsed['records'] if r.kind in (LF_CLASS,LF_STRUCTURE) and not r.forward and r.field_list==target]
    if owners!=[type_index]:_bad('FIELDLIST_NOT_UNIQUELY_OWNED')
    if target not in srcrows:_bad('MISSING_FIELDLIST')
    original=srcrows[target];new=dstrows[target]
    oldmem=_read_fieldlist(original);newmem=_read_fieldlist(new)
    if len(oldmem)!=len(newmem):_bad('MEMBER_COUNT_CHANGED')
    expected=bytearray(original);matched=set()
    for (oldname,oldoff,oldtype,slot),(newname,newoff,newtype,newslot) in zip(oldmem,newmem):
        if (oldname,oldoff,slot)!=(newname,newoff,newslot):_bad('MEMBER_IDENTITY_CHANGED')
        key=(oldname,oldoff)
        if key in wanted:
            if key in matched or (oldtype,newtype)!=wanted[key]:
                _bad('NOT_EXACT_CORRECTION')
            matched.add(key)
            struct.pack_into('<I',expected,slot,newtype)
        elif oldtype!=newtype:_bad('UNDECLARED_MEMBER_TYPE_CHANGED')
    if matched!=set(wanted) or bytes(expected)!=new:_bad('OTHER_FIELDLIST_BYTES_CHANGED')
    if srcrows[type_index]!=dstrows[type_index]:_bad('OWNER_RECORD_CHANGED')
    for idx in srcrows:
        if idx!=target and srcrows[idx]!=dstrows[idx]:_bad('UNRELATED_TYPE_RECORD_CHANGED')
    if before[2][:56]!=after[2][:56] or len(before[2])!=len(after[2]):
        _bad('TPI_HEADER_OR_SIZE_CHANGED')
    hindex,aux=struct.unpack_from('<HH',before[2],20)
    if aux!=0xffff:_bad('UNSUPPORTED_AUX_HASH')
    allowed={2}
    if hindex!=0xffff:
        if hindex<5 or hindex>=len(before):_bad('BAD_HASH_STREAM')
        allowed.add(hindex)
        hashes=before[hindex];next_hash=after[hindex]
        count=len(srcrows);bucket=struct.unpack_from('<I',before[2],28)[0]
        if bucket<0x1000 or bucket>0x40000 or len(hashes)<4*count or len(hashes)!=len(next_hash):
            _bad('HASH_GEOMETRY_CHANGED')
        pos=(target-0x1000)*4
        expect_hash=(zlib.crc32(new,0xffffffff)^0xffffffff)%bucket
        expected_hash=bytearray(hashes);struct.pack_into('<I',expected_hash,pos,expect_hash)
        if next_hash!=bytes(expected_hash):_bad('WRONG_HASH_SLOT_OR_SPARSE_INDEX')
    for index in range(len(before)):
        if index not in allowed and before[index]!=after[index]:
            _bad('UNRELATED_LOGICAL_STREAM_CHANGED')
    if before[2]==after[2]:_bad('NO_TPI_CHANGE')
    return {'source_sha256':_sha(source),'candidate_sha256':_sha(candidate),
            'changed_logical_streams':[i for i in sorted(allowed) if before[i]!=after[i]],
            'type_index':type_index,'fieldlist_index':target,
            'corrected_members':len(matched),'exact_record_byte_differential':True,
            'source_type_indices_preserved':True,'source_geometry_preserved':True,
            'unrelated_logical_streams_byte_identical':True,
            'native_abi_certified':False}
