"""Independent raw MSF/TPI/hash oracle for a strictly terminal three-owner chain.

Does not import the transaction, indexed TPI writer, or publisher. This is a
structural candidate check only, NOT whole-PDB/ABI dependency certification.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from .util import file_sha256
from .codeview import LF_MEMBER, LF_CLASS, LF_STRUCTURE
from .editing import BUILTINS
from .errors import PdbError
from .msf import MSF
from .types import TypeIndex
from .udt_member_rename_differential import _records, _members
from .udt_byvalue_growth_differential import inspect_pair, _v1_name_hash
from .typed_source_differential import inspect_source_udt


def _fail(msg):
    raise PdbError('UDT_BYVALUE_CHAIN_DIFFERENTIAL_' + msg)


def _identity(index, name):
    if type(index) is not int or index < 0x1000 or type(name) is not str or not name or '\0' in name:
        _fail('IDENTITY')


def inspect_chain(parsed, rows, *, child_index, child_name,
                  parent_index, parent_name, grandparent_index, grandparent_name):
    ids=(child_index,parent_index,grandparent_index)
    names=(child_name,parent_name,grandparent_name)
    for ix,n in zip(ids,names):_identity(ix,n)
    if len(set(ids))!=3 or len(set(names))!=3:_fail('DUPLICATE_IDENTITIES')
    first=inspect_pair(parsed,rows,child_index=child_index,child_name=child_name,
                       parent_index=parent_index,parent_name=parent_name)
    t=TypeIndex(parsed)
    parent=t.get(parent_index);gp=t.get(grandparent_index)
    if (gp is None or gp.forward or gp.kind not in (LF_STRUCTURE,LF_CLASS) or
            gp.name!=grandparent_name or not 0<gp.size<32768):_fail('GRANDPARENT_COMPLETE_IDENTITY')
    if len([r for r in t.find(grandparent_name) if not r.forward])!=1:_fail('GRANDPARENT_AMBIGUOUS')
    if any(r.forward and r.name in names for r in parsed):_fail('FORWARD_ALIAS')
    fields=(first['child_field_index'],first['parent_field_index'],gp.field_list)
    if not gp.field_list or len(set(fields))!=3:_fail('FIELDLIST_SHARED')
    if len([r for r in parsed if r.kind in (LF_CLASS, LF_STRUCTURE) and not r.forward and
            r.field_list==gp.field_list])!=1:_fail('GRANDPARENT_FIELDLIST_NOT_UNIQUE')
    raw=rows[grandparent_index-0x1000]
    if len(raw)<23 or struct.unpack_from('<H',raw,20)[0]!=gp.size:_fail('GRANDPARENT_SIZE_INLINE')
    count,props,field,derived,vshape=struct.unpack_from('<HHIII',raw,4)
    if props not in (0,0x200) or field!=gp.field_list or derived or vshape:
        _fail('GRANDPARENT_FLAGS')
    gm=_members(rows[gp.field_list-0x1000])
    if len(gm)!=count or not gm:_fail('GRANDPARENT_COUNT')
    embedded=[m for m in gm if m['type']==parent_index]
    if len(embedded)!=1 or gm[-1]!=embedded[0]:_fail('GRANDPARENT_TERMINAL_PARENT')
    at=0;primitive={v[0]:v[1] for v in BUILTINS.values()}
    for m in gm:
        w=parent.size if m['type']==parent_index else primitive.get(m['type'])
        if w is None or m['offset']!=at:_fail('GRANDPARENT_GAP_OR_COMPLEX')
        at+=w
    if at!=gp.size:_fail('GRANDPARENT_NOT_COMPLETE')
    # Both the middle and grandparent must be complete, terminal, nonoverlapping.
    return dict(first,child_index=child_index,child_name=child_name,
                parent_index=parent_index,parent_name=parent_name,
                grandparent_index=grandparent_index,grandparent_name=grandparent_name,
                grandparent_size=gp.size,grandparent_field_index=gp.field_list,
                grandparent_count=count,middle_field_offset_in_grandparent=embedded[0]['offset'])


def compare_candidate_udt_byvalue_chain(source,candidate,*,child_index,child_name,
        parent_index,parent_name,grandparent_index,grandparent_name,new_field,
        max_total_bytes=512*1024*1024):
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or '\0' in new_field['name'] or
            type(new_field['type']) is not str or new_field['type'] not in BUILTINS):_fail('FIELD_REQUEST')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SAME_SOURCE')
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(v or b'') for v in x+y)>2*max_total_bytes:_fail('BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY')
    old,meta=_records(x[2]);new,post=_records(y[2])
    if len(old)!=len(new) or meta['end_index']!=post['end_index']:_fail('TYPE_UNIVERSE')
    shape=inspect_chain(meta['records'],old,child_index=child_index,child_name=child_name,
          parent_index=parent_index,parent_name=parent_name,
          grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    inspect_source_udt(meta['records'],child_index)
    type_index,width=BUILTINS[new_field['type']]
    size=shape['child_size']
    fi=shape['child_field_index']-0x1000
    fields=_members(old[fi]);primitive={k:v for k,v in BUILTINS.values()}
    if new_field['name'] in {m['name'] for m in fields}:_fail('MEMBER_COLLISION')
    if (size%width or shape['child_field_offset_in_parent']%width or
            (shape['child_field_offset_in_parent']+shape['middle_field_offset_in_grandparent'])%width or
            any(z+width>=32768 for z in (size,shape['parent_size'],shape['grandparent_size']))):
        _fail('WIDTH_OR_ALIGNMENT')
    child_align=max([width]+[primitive[m['type']] for m in fields])
    pm=_members(old[shape['parent_field_index']-0x1000])
    parent_align=max([child_align]+[primitive[m['type']] for m in pm if m['type']!=child_index])
    gm=_members(old[shape['grandparent_field_index']-0x1000])
    grand_align=max([parent_align]+[primitive[m['type']] for m in gm if m['type']!=parent_index])
    for ix,alignment in ((size,child_align),(shape['parent_size'],parent_align),
                         (shape['grandparent_size'],grand_align)):
        if ix%alignment or (ix+width)%alignment:_fail('IMPLICIT_PADDING_HOLD')
    if any(m['offset']%(child_align if m['type']==child_index else primitive[m['type']])
            for m in pm):_fail('MIDDLE_MEMBER_ALIGNMENT')
    if any(m['offset']%(parent_align if m['type']==parent_index else primitive[m['type']])
            for m in gm):_fail('GRAND_MEMBER_ALIGNMENT')
    leaf=struct.pack('<HHIH',LF_MEMBER,3,type_index,size)+new_field['name'].encode('utf-8')+b'\0'
    pad=(-len(leaf))%4
    leaf+=bytes(range(0xf0+pad,0xf0,-1))
    body=old[fi][2:]+leaf
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_LENGTH')
    expected=list(old)
    for ix,old_size in ((child_index,size),(parent_index,shape['parent_size']),
                        (grandparent_index,shape['grandparent_size'])):
        row=bytearray(old[ix-0x1000]);struct.pack_into('<H',row,20,old_size+width)
        if ix==child_index:struct.pack_into('<H',row,4,shape['child_count']+1)
        expected[ix-0x1000]=bytes(row)
    expected[fi]=struct.pack('<H',len(body))+body
    if new!=expected:_fail('UNEXPECTED_TYPE_RECORD')
    for ix in (shape['parent_field_index'],shape['grandparent_field_index']):
        if new[ix-0x1000]!=old[ix-0x1000]:_fail('PARENT_FIELDLIST_CHANGED')
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('AUX_HASH')
    allowed={2};header=bytearray(x[2][:56]);struct.pack_into('<I',header,16,sum(map(len,expected)))
    if hs!=0xffff:
        if not 5<=hs<len(x):_fail('HASH_INDEX')
        allowed.add(hs);buckets=struct.unpack_from('<I',x[2],28)[0]
        if not 0x1000<=buckets<=0x40000:_fail('HASH_BUCKETS')
        values=bytearray(x[hs][:len(old)*4])
        if len(values)!=len(old)*4:_fail('HASH_RECORD_COUNT')
        for ix,name in ((child_index,child_name),(parent_index,parent_name),
                        (grandparent_index,grandparent_name)):
            struct.pack_into('<I',values,(ix-0x1000)*4,_v1_name_hash(name,buckets))
        struct.pack_into('<I',values,fi*4,(zlib.crc32(expected[fi],0xffffffff)^0xffffffff)%buckets)
        entries=[];offset=0
        for j,record in enumerate(expected):
            if not entries or (offset+len(record))//8192>offset//8192:
                entries.append((j+0x1000,offset))
            offset+=len(record)
        sparse=b''.join(struct.pack('<II',*r) for r in entries)
        struct.pack_into('<6i',header,32,0,len(values),len(values),len(sparse),len(values),0)
        if y[hs]!=bytes(values)+sparse:_fail('HASH_SPARSE_DIFF')
    elif struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER')
    if y[2]!=bytes(header)+b''.join(expected):_fail('TPI_BYTES')
    for ix,(a,b) in enumerate(zip(x,y)):
        if ix not in allowed and a!=b:_fail('UNRELATED_STREAM_CHANGED')
    return dict(status='independent_three_owner_chain_oracle_pass',
                source_sha256=file_sha256(source),
                candidate_sha256=file_sha256(candidate),
                changed_logical_streams=sorted(ix for ix in allowed if x[ix]!=y[ix]),
                indices=[child_index,parent_index,grandparent_index],
                original_sizes=[size,shape['parent_size'],shape['grandparent_size']],
                candidate_sizes=[size+width,shape['parent_size']+width,shape['grandparent_size']+width],
                parent_fieldlists_preserved=True,original_type_indices_preserved=True,
                independent_full_tpi_hash_sparse_oracle=True,all_unrelated_streams_preserved=True,
                whole_pdb_dependency_closure_certified=False,native_abi_certified=False)
