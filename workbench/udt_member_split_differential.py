"""Independent binary oracle for one existing primitive LF_MEMBER -> two members.

This module deliberately does not import the writer or indexed_tpi. It checks
both physical changed TPI records, complete record index conservation, indexed
V80 hash and sparse-offset bytes, and every unrelated logical MSF stream.
The caller remains responsible for proving native layout semantics.
"""
import hashlib
import struct
from pathlib import Path
from .util import file_sha256
from .errors import PdbError
from .msf import MSF
from .pdb_edit_compare import compare_expected_tpi
from .codeview import LF_CLASS, LF_STRUCTURE, LF_MEMBER
from .types import TypeIndex
from .udt_member_rename_differential import _records, _members

# Independent exact primitive CodeView mappings (type index, storage width).
PRIMITIVES = {
    'int8': (0x68,1), 'uint8': (0x69,1),
    'int16': (0x72,2), 'uint16': (0x73,2),
    'int32': (0x74,4), 'uint32': (0x75,4),
    'int64': (0x76,8), 'uint64': (0x77,8),
    'float32': (0x40,4), 'float64': (0x41,8),
}

def _fail(reason):
    raise PdbError('UDT_MEMBER_SPLIT_DIFFERENTIAL_'+reason)

def _spec(split):
    if type(split) is not dict or set(split)!={'old_name','offset','old_type','parts'}:
        _fail('SPEC_SHAPE')
    old,off,typ,parts=(split[k] for k in ('old_name','offset','old_type','parts'))
    if (type(old) is not str or not old or '\x00' in old or len(old.encode('utf-8'))>128 or
            type(off) is not int or off<0 or off>=0x8000 or typ not in PRIMITIVES or
            type(parts) not in (tuple,list) or len(parts)!=2):
        _fail('SPEC_IDENTITY')
    original=PRIMITIVES[typ]
    if original[1] not in (2,4,8):_fail('OLD_WIDTH')
    requested=[]
    for part in parts:
        if type(part) is not dict or set(part)!={'name','type'}:_fail('PART_SHAPE')
        name,kind=part['name'],part['type']
        if (type(name) is not str or not name or '\x00' in name or
                len(name.encode('utf-8'))>128 or kind not in PRIMITIVES):
            _fail('PART_INVALID')
        requested.append((name,*PRIMITIVES[kind]))
    if (len({r[0] for r in requested})!=2 or
            sum(r[2] for r in requested)!=original[1] or
            any(r[0]==old for r in requested) or
            off+original[1]>0x8000):
        _fail('PART_WIDTH_OR_NAME')
    return old,off,original,requested

def _member_bytes(name,typ,off):
    if off<0 or off>=0x8000:_fail('OFFSET_ENCODING_UNSUPPORTED')
    raw=struct.pack('<HHIH',LF_MEMBER,3,typ,off)+name.encode('utf-8')+b'\x00'
    pad=(-len(raw))%4
    return raw+bytes(range(0xf0+pad,0xf0,-1))

def _expected(original,split):
    old,off,primitive,parts=_spec(split)
    members=_members(original)
    if not members or len({m['name'] for m in members})!=len(members):
        _fail('SOURCE_MEMBERS_AMBIGUOUS')
    matching=[m for m in members if m['name']==old and m['offset']==off]
    if len(matching)!=1 or matching[0]['type']!=primitive[0]:
        _fail('ORIGINAL_MEMBER_NOT_MATCHED')
    names={m['name'] for m in members if m not in matching}
    if any(p[0] in names for p in parts):_fail('NEW_NAME_COLLISION')
    raw=original[4:];payload=[];updated=[]
    for member in members:
        if member is matching[0]:
            at=off
            for name,typ,width in parts:
                payload.append(_member_bytes(name,typ,at))
                updated.append((name,at,typ,width))
                at+=width
        else:
            start=member['member_start'];end=member['next']
            payload.append(raw[start:end])
            sizes=[v[1] for v in PRIMITIVES.values() if v[0]==member['type']]
            if not sizes:_fail('OTHER_MEMBER_NOT_PRIMITIVE')
            updated.append((member['name'],member['offset'],member['type'],sizes[0]))
    spans=sorted((off,off+width) for _,off,_,width in updated)
    for i,(_,end) in enumerate(spans[:-1]):
        if end!=spans[i+1][0]:_fail('CANDIDATE_MEMBER_GAP_OR_OVERLAP')
    body=struct.pack('<H',0x1203)+b''.join(payload)
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_FRAMING')
    return struct.pack('<H',len(body))+body, members, updated

def compare_candidate_udt_member_split(source,candidate,*,type_index,name,split,
                                       max_total_bytes=512*1024*1024):
    if (type(type_index) is not int or type_index<0x1000 or type(name) is not str or
            not name or type(max_total_bytes) is not int or max_total_bytes<1):
        _fail('INVALID_OWNER_OR_BUDGET')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SOURCE_EQUALS_CANDIDATE')
    with MSF(source) as a, MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(s or b'') for s in x+y)>2*max_total_bytes:_fail('RESOURCE_BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY_CHANGED')
    old,meta=_records(x[2]);new,post=_records(y[2])
    if meta['end_index']!=post['end_index'] or len(old)!=len(new):_fail('TYPE_UNIVERSE_CHANGED')
    owner=TypeIndex(meta['records']).get(type_index)
    if owner is None or owner.kind not in (LF_STRUCTURE,LF_CLASS) or owner.forward or owner.name!=name:
        _fail('SOURCE_OWNER_INCOMPLETE_OR_WRONG')
    oi=type_index-0x1000;fi=owner.field_list-0x1000
    if not 0<=oi<len(old) or not 0<=fi<len(old):_fail('OWNER_OR_FIELDLIST_INDEX')
    owners=[r.index for r in meta['records'] if r.kind in (LF_STRUCTURE,LF_CLASS)
            and not r.forward and r.field_list==owner.field_list]
    if owners!=[type_index]:_fail('FIELDLIST_SHARED')
    if len(old[oi])<22:_fail('OWNER_TRUNCATED')
    count,prop,field,deriv,vshape=struct.unpack_from('<HHIII',old[oi],4)
    if prop not in (0,0x200) or field!=owner.field_list or deriv or vshape:
        _fail('OWNER_UNSUPPORTED_PROPERTIES')
    target,original_members,updated=_expected(old[fi],split)
    if count!=len(original_members) or owner.size!=max(off+size for _,off,_,size in updated):
        _fail('SOURCE_COUNT_OR_LAYOUT')
    original_spans=[]
    for member in original_members:
        widths=[width for ti,width in PRIMITIVES.values() if ti==member['type']]
        if len(widths)!=1:_fail('SOURCE_MEMBER_NOT_SUPPORTED_PRIMITIVE')
        original_spans.append((member['offset'],member['offset']+widths[0]))
    original_spans.sort()
    at=0
    for lo,hi in original_spans:
        if lo!=at or hi<=lo or hi>owner.size:
            _fail('SOURCE_LAYOUT_GAP_OVERLAP_OR_BOUNDS')
        at=hi
    if at!=owner.size:_fail('SOURCE_LAYOUT_NOT_COMPLETE')
    if target==old[fi]:_fail('NO_FIELD_CHANGE')
    owner_record=bytearray(old[oi]);struct.pack_into('<H',owner_record,4,count+1)
    expected=list(old);expected[oi]=bytes(owner_record);expected[fi]=target
    if new!=expected:_fail('WRONG_OWNER_FIELDLIST_OR_OTHER_TYPE_RECORD')
    changed_streams = compare_expected_tpi(x, y, old, expected, named={type_index: name},
                                           fieldlists=(owner.field_list,))
    return {'source_sha256':file_sha256(source),
            'candidate_sha256':file_sha256(candidate),
            'owner_index':type_index,'fieldlist_index':owner.field_list,
            'old_member_count':count,'new_member_count':count+1,
            'old_fieldlist_record_bytes':len(old[fi]),'new_fieldlist_record_bytes':len(target),
            'changed_logical_streams':changed_streams,
            'historical_type_indices_retained':True,'unrelated_streams_preserved':True,
            'complete_original_member_geometry_retained':True,
            'independent_full_hash_sparse_binary_oracle':True,'native_abi_certified':False}
