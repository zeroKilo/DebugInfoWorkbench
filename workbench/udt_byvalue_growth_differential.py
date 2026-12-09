"""Independent exact record/stream proof for paired terminal by-value size growth.

Does not import the transaction or indexed TPI writer. Refuses any other TPI
record, hash, stream, type-index or source identity change.
"""
import hashlib
import struct
import zlib
from pathlib import Path

from .util import file_sha256
from .codeview import LF_CLASS,LF_STRUCTURE,LF_MEMBER
from .errors import PdbError
from .editing import BUILTINS
from .msf import MSF
from .types import TypeIndex
from .udt_member_rename_differential import _records,_members


def _fail(code):raise PdbError('UDT_BYVALUE_GROWTH_DIFFERENTIAL_'+code)


def inspect_pair(records, raw_rows, *, child_index, child_name, parent_index, parent_name,
                 child_forward_index=None):
    index=TypeIndex(records)
    c=index.get(child_index);p=index.get(parent_index)
    if (c is None or p is None or c.forward or p.forward or
            c.kind not in (LF_CLASS,LF_STRUCTURE) or
            p.kind not in (LF_CLASS,LF_STRUCTURE) or
            c.name!=child_name or p.name!=parent_name or
            not 0<c.size<32768 or not 0<p.size<32768):
        _fail('TWO_COMPLETE_ORIGINAL_OWNERS_REQUIRED')
    if any(len([r for r in index.find(name) if not r.forward]) != 1
           for name in (child_name,parent_name)):
        _fail('AMBIGUOUS_COMPLETE_NAMES')
    if c.field_list==p.field_list or c.field_list==0 or p.field_list==0:
        _fail('FIELDLIST_IDENTITY')
    owners=[r for r in records if r.kind in (LF_CLASS,LF_STRUCTURE) and not r.forward]
    if any(len([r for r in owners if r.field_list==fi])!=1
           for fi in (c.field_list,p.field_list)):
        _fail('FIELDLIST_SHARED')
    for item in (c,p):
        raw=raw_rows[item.index-0x1000]
        if len(raw)<23 or struct.unpack_from('<H',raw,20)[0]!=item.size:
            _fail('SIZE_INLINE_ENCODING')
        count,properties,fl,derived,vshape=struct.unpack_from('<HHIII',raw,4)
        if properties not in (0,0x200) or fl!=item.field_list or derived or vshape:
            _fail('OWNER_FLAGS_OR_BASES_UNSUPPORTED')
        if count != len(_members(raw_rows[item.field_list-0x1000])):
            _fail('MEMBER_COUNT')
    child_fields=_members(raw_rows[c.field_list-0x1000]);parent_fields=_members(raw_rows[p.field_list-0x1000])
    primitive_width={v[0]:v[1] for v in BUILTINS.values()}
    at=0
    for m in sorted(child_fields,key=lambda m:m['offset']):
        w=primitive_width.get(m['type'])
        if w is None or m['offset']!=at:_fail('CHILD_GAP_OR_NONSCALAR')
        at+=w
    if at!=c.size:_fail('CHILD_INCOMPLETE')
    # Prefix is exclusively scalar; final member must be this exact child.
    if child_forward_index is not None:
        if (type(child_forward_index) is not int or
                child_forward_index in (child_index,parent_index) or
                child_forward_index<0x1000):
            _fail('INVALID_FORWARD_INDEX')
        alias=index.get(child_forward_index)
        if (alias is None or not alias.forward or alias.kind!=c.kind or
                alias.name!=child_name or alias.field_list not in (0,None) or
                alias.size not in (0,None)):
            _fail('FORWARD_COMPLETE_NAME_KIND_OR_SHAPE')
        candidates=[r for r in index.find(child_name) if r.kind==c.kind]
        if len(candidates)!=2 or {r.index for r in candidates}!={child_forward_index,child_index}:
            _fail('AMBIGUOUS_FORWARD_COMPLETE_IDENTITY')
        forward_raw=raw_rows[child_forward_index-0x1000]
        complete_raw=raw_rows[child_index-0x1000]
        if (len(forward_raw)<24 or len(complete_raw)<24 or
                (struct.unpack_from('<H',forward_raw,6)[0]&0x80)==0 or
                struct.unpack_from('<H',forward_raw,6)[0]&~0x80 !=
                struct.unpack_from('<H',complete_raw,6)[0]):
            _fail('FORWARD_PROPERTIES_MISMATCH')
        if len([r for r in index.find(child_name) if r.kind!=c.kind]):
            _fail('AMBIGUOUS_NAME_ACROSS_UDT_KINDS')
        parent_forwards=[r for r in index.find(parent_name) if r.forward]
        if len(parent_forwards)>1:
            _fail('PARENT_FORWARD_AMBIGUOUS')
        if parent_forwards:
            pf=parent_forwards[0]
            if (pf.kind!=p.kind or pf.field_list not in (0,None) or
                    pf.size not in (0,None)):
                _fail('PARENT_FORWARD_RECORD_SHAPE')
            pr=raw_rows[pf.index-0x1000]
            original_parent=raw_rows[parent_index-0x1000]
            if (len(pr)<24 or (struct.unpack_from('<H',pr,6)[0]&0x80)==0 or
                    (struct.unpack_from('<H',pr,6)[0]&~0x80) !=
                    struct.unpack_from('<H',original_parent,6)[0]):
                _fail('PARENT_FORWARD_PROPERTY_MISMATCH')
    referenced_child=child_forward_index if child_forward_index is not None else child_index
    child_in_parent=[m for m in parent_fields if m['type']==referenced_child]
    if len(child_in_parent)!=1:_fail('NOT_ONE_CHILD_FIELD')
    tail=child_in_parent[0]
    if tail['offset']!=p.size-c.size or tail['name']!=parent_fields[-1]['name']:
        _fail('CHILD_NOT_TERMINAL')
    at=0
    for m in sorted(parent_fields,key=lambda m:m['offset']):
        w=c.size if m['type']==referenced_child else primitive_width.get(m['type'])
        if w is None or m['offset']!=at:_fail('PARENT_GAP_OR_COMPLEX_OR_OVERLAP')
        at+=w
    if at!=p.size:_fail('PARENT_INCOMPLETE')
    return {'child_size':c.size,'parent_size':p.size,
            'child_reference_index':referenced_child,
            'forward_to_complete_mapping_evidence_only':child_forward_index is not None,
            'child_field_index':c.field_list,'parent_field_index':p.field_list,
            'child_count':len(child_fields),'parent_count':len(parent_fields),
            'child_field_name_in_parent':tail['name'],'child_field_offset_in_parent':tail['offset']}


def _v1_name_hash(name,bucket):
    blob=name.encode('utf-8');v=0
    for i in range(0,len(blob)//4*4,4):v^=struct.unpack_from('<I',blob,i)[0]
    tail=blob[len(blob)//4*4:]
    if len(tail)>=2:v^=struct.unpack_from('<H',tail)[0]
    if len(tail)&1:v^=tail[-1]
    v|=0x20202020;v^=v>>11
    return (v^(v>>16))%bucket


def compare_candidate_udt_byvalue_growth(source,candidate,*,child_index,child_name,
                                           parent_index,parent_name,new_field,
                                           child_forward_index=None,max_total_bytes=512*1024*1024):
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
        type(new_field['name']) is not str or not new_field['name'] or
        type(new_field['type']) is not str or new_field['type'] not in BUILTINS):
        _fail('FIELD_REQUEST')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SAME_FILE')
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(v or b'') for v in x+y)>2*max_total_bytes:_fail('BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY')
    old,meta=_records(x[2]);new,post=_records(y[2])
    if len(old)!=len(new) or meta['end_index']!=post['end_index']:_fail('TYPE_UNIVERSE_CHANGED')
    pair=inspect_pair(meta['records'],old,child_index=child_index,child_name=child_name,
                      parent_index=parent_index,parent_name=parent_name,
                      child_forward_index=child_forward_index)
    from .typed_source_differential import inspect_source_udt
    inspect_source_udt(meta['records'],child_index)
    ti,width=BUILTINS[new_field['type']];size=pair['child_size']
    if (size%width or pair['child_field_offset_in_parent']%width or
            size+width>=32768 or pair['parent_size']+width>=32768):
        _fail('ALIGNMENT_OR_SIZE')
    fi=pair['child_field_index']-0x1000;ci=child_index-0x1000;pi=parent_index-0x1000
    fields=_members(old[fi])
    if new_field['name'] in {m['name'] for m in fields} or len(fields)>=65535:_fail('FIELD_COLLISION_OR_COUNT')
    leaf=struct.pack('<HHIH',LF_MEMBER,3,ti,size)+new_field['name'].encode('utf-8')+b'\x00'
    pad=(-len(leaf))%4;leaf+=bytes(range(0xf0+pad,0xf0,-1))
    body=old[fi][2:]+leaf
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELD_LENGTH')
    expected=list(old)
    c=bytearray(old[ci]);p=bytearray(old[pi])
    struct.pack_into('<H',c,4,pair['child_count']+1)
    struct.pack_into('<H',c,20,size+width)
    struct.pack_into('<H',p,20,pair['parent_size']+width)
    expected[ci]=bytes(c);expected[pi]=bytes(p);expected[fi]=struct.pack('<H',len(body))+body
    if new!=expected:_fail('UNEXPECTED_TYPE_RECORD_CHANGE')
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
    allowed={2}
    hdr=bytearray(x[2][:56]);struct.pack_into('<I',hdr,16,sum(map(len,expected)))
    if hs!=0xffff:
        if not 5<=hs<len(x):_fail('HASH_INDEX')
        allowed.add(hs)
        bucket=struct.unpack_from('<I',x[2],28)[0]
        if not 0x1000<=bucket<=0x40000:_fail('BUCKET')
        values=bytearray(x[hs][:len(old)*4]);
        if len(values)!=len(old)*4:_fail('HASH_COUNT')
        for at,name in ((ci,child_name),(pi,parent_name)):
            struct.pack_into('<I',values,at*4,_v1_name_hash(name,bucket))
        struct.pack_into('<I',values,fi*4,(zlib.crc32(expected[fi],0xffffffff)^0xffffffff)%bucket)
        entries=[];off=0
        for j,r in enumerate(expected):
            if not entries or (off+len(r))//8192>off//8192:
                entries.append((j+0x1000,off))
            off+=len(r)
        sparse=b''.join(struct.pack('<II',*entry) for entry in entries)
        struct.pack_into('<6i',hdr,32,0,len(values),len(values),len(sparse),len(values),0)
        if y[hs]!=bytes(values)+sparse:_fail('INDEPENDENT_HASH_OR_SPARSE_DIFFERENTIAL')
    else:
        if struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER')
    if y[2]!=bytes(hdr)+b''.join(expected):_fail('INDEPENDENT_TPI_BYTE_DIFFERENTIAL')
    for i,(before,after) in enumerate(zip(x,y)):
        if i not in allowed and before!=after:_fail('UNRELATED_STREAM_CHANGED')
    return dict(source_sha256=file_sha256(source),
        candidate_sha256=file_sha256(candidate),
        changed_logical_streams=sorted(i for i in allowed if x[i]!=y[i]),
        old_child_size=size,new_child_size=size+width,
        old_parent_size=pair['parent_size'],new_parent_size=pair['parent_size']+width,
        unchanged_parent_fieldlist=True,exact_type_indices_retained=True,
        original_parent_field_reference_index=pair['child_reference_index'],
        forward_resolution_by_evidence_only=child_forward_index is not None,
        independent_full_tpi_hash_sparse_oracle=True,all_other_streams_preserved=True,
        whole_pdb_dependency_closure_certified=False,native_abi_certified=False)
