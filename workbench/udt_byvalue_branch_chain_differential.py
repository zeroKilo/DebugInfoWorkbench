"""Independent byte oracle for one two-way fanout with one terminal grandparent.

Never imports the publishing writer or indexed TPI generator. This checks only
physical source/candidate MSF/TPI/hash changes, not external native ABI truth.
"""
import hashlib
import struct
import zlib
from pathlib import Path

from .util import file_sha256
from .codeview import LF_MEMBER
from .editing import BUILTINS
from .errors import PdbError
from .msf import MSF
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _records, _members
from .udt_byvalue_fanout_differential import inspect_fanout_pairs, validate_parent_specs
from .udt_byvalue_chain_differential import inspect_chain
from .udt_byvalue_growth_differential import _v1_name_hash


def _fail(message):
    raise PdbError('UDT_BRANCH_CHAIN_DIFFERENTIAL_'+message)


def inspect_branch_chain(parsed, rows, *, child_index, child_name, parents,
                         chain_parent_index, grandparent_index, grandparent_name):
    specs=validate_parent_specs(parents)
    if type(chain_parent_index) is not int or chain_parent_index not in {i for i,_ in specs}:
        _fail('CHAIN_PARENT_MUST_BE_ONE_OF_FANOUT')
    chain_parent_name=dict(specs)[chain_parent_index]
    if (grandparent_index in {child_index,*[i for i,_ in specs]} or
            grandparent_name in {child_name,*[n for _,n in specs]}):
        _fail('OWNER_IDENTITY_COLLISION')
    pairs=inspect_fanout_pairs(parsed, rows, child_index=child_index,
                               child_name=child_name, parents=parents)
    chain=inspect_chain(parsed, rows,child_index=child_index,child_name=child_name,
                       parent_index=chain_parent_index,parent_name=chain_parent_name,
                       grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    if (chain['child_field_index']!=pairs[0]['child_field_index'] or
            chain['parent_field_index']!=next(p for p in pairs if p['parent_index']==chain_parent_index)['parent_field_index']):
        _fail('CHAIN_AND_FANOUT_FIELDLIST_CONFLICT')
    owner_indices=[child_index]+[i for i,_ in specs]+[grandparent_index]
    field_indices=[pairs[0]['child_field_index']]+[p['parent_field_index'] for p in pairs]+[chain['grandparent_field_index']]
    if len(set(owner_indices+field_indices))!=8:
        _fail('SHARED_OWNER_OR_FIELDLIST')
    return dict(pairs=pairs,chain=chain,specs=specs,owner_indices=owner_indices,
                field_indices=field_indices,child_size=pairs[0]['child_size'],
                child_field_index=pairs[0]['child_field_index'],
                child_count=pairs[0]['child_count'])


def _alignment(shape, rows, new_field):
    width_idx,width=BUILTINS[new_field['type']]
    primitive={idx:sz for idx,sz in BUILTINS.values()}
    old=shape['child_size']; chain=shape['chain']; specs=shape['specs'];pairs=shape['pairs']
    if (old%width or old+width>=0x8000 or
            any(p['parent_size']+width>=0x8000 or p['child_field_offset_in_parent']%width for p in pairs) or
            chain['grandparent_size']+width>=0x8000):
        _fail('INLINE_WIDTH_OR_OFFSET_ALIGNMENT')
    members=_members(rows[shape['child_field_index']-0x1000])
    if new_field['name'] in {m['name'] for m in members}:
        _fail('DUPLICATE_NEW_FIELD_NAME')
    child_align=max([width]+[primitive[m['type']] for m in members])
    parent_align={}
    for p in pairs:
        ms=_members(rows[p['parent_field_index']-0x1000])
        alignment=max([child_align]+[primitive[m['type']] for m in ms if m['type']!=chain['child_index']])
        if p['parent_size']%alignment or (p['parent_size']+width)%alignment:
            _fail('PARENT_IMPLICIT_PADDING_HOLD')
        if any(m['offset']%(child_align if m['type']==chain['child_index'] else primitive[m['type']]) for m in ms):
            _fail('MISALIGNED_PARENT_FIELDS')
        parent_align[p['parent_index']]=alignment
    gpms=_members(rows[chain['grandparent_field_index']-0x1000])
    ga=max([parent_align[chain['parent_index']]] + [primitive[m['type']] for m in gpms if m['type']!=chain['parent_index']])
    if chain['grandparent_size']%ga or (chain['grandparent_size']+width)%ga:
        _fail('GRANDPARENT_IMPLICIT_PADDING_HOLD')
    if any(m['offset']%(parent_align[chain['parent_index']] if m['type']==chain['parent_index'] else primitive[m['type']]) for m in gpms):
        _fail('GRANDPARENT_MEMBER_MISALIGNMENT')
    if (chain['child_field_offset_in_parent']+chain['middle_field_offset_in_grandparent'])%width:
        _fail('CHAIN_ABSOLUTE_FIELD_ALIGNMENT')
    if old%child_align or (old+width)%child_align:
        _fail('CHILD_IMPLICIT_PADDING_HOLD')
    return width_idx,width


def compare_candidate_udt_byvalue_branch_chain(source,candidate,*,child_index,child_name,
         parents,chain_parent_index,grandparent_index,grandparent_name,new_field,
         max_total_bytes=512*1024*1024):
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
          type(new_field['name']) is not str or not new_field['name'] or '\0' in new_field['name'] or
          len(new_field['name'].encode('utf-8'))>128 or type(new_field['type']) is not str or
          new_field['type'] not in BUILTINS):
        _fail('NEW_FIELD_SHAPE')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SAME_SOURCE')
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(blob or b'') for blob in x+y)>2*max_total_bytes:_fail('RESOURCE_BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY_CHANGED')
    before,meta=_records(x[2]);after,post=_records(y[2])
    if len(before)!=len(after) or meta['end_index']!=post['end_index']:_fail('TYPE_UNIVERSE_CHANGED')
    shape=inspect_branch_chain(meta['records'],before,child_index=child_index,child_name=child_name,
         parents=parents,chain_parent_index=chain_parent_index,
         grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    inspect_source_udt(meta['records'],child_index)
    ix,width=_alignment(shape,before,new_field)
    fi=shape['child_field_index']-0x1000;oldsize=shape['child_size'];chain=shape['chain']
    leaf=struct.pack('<HHIH',LF_MEMBER,3,ix,oldsize)+new_field['name'].encode('utf-8')+b'\0'
    pad=(-len(leaf))%4;leaf+=bytes(range(0xf0+pad,0xf0,-1))
    body=before[fi][2:]+leaf
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_TOO_LARGE')
    expected=list(before)
    expected[fi]=struct.pack('<H',len(body))+body
    sizes={child_index:oldsize,grandparent_index:chain['grandparent_size']}
    sizes.update({p['parent_index']:p['parent_size'] for p in shape['pairs']})
    for t,size in sizes.items():
        row=bytearray(before[t-0x1000]);struct.pack_into('<H',row,20,size+width)
        if t==child_index:struct.pack_into('<H',row,4,shape['child_count']+1)
        expected[t-0x1000]=bytes(row)
    if after!=expected:_fail('UNEXPECTED_ORIGINAL_TPI_RECORD_MUTATION')
    for idx in shape['field_indices'][1:]:
        if before[idx-0x1000]!=after[idx-0x1000]:_fail('PARENT_FIELDLIST_MUTATION')
    header=bytearray(x[2][:56]);struct.pack_into('<I',header,16,sum(map(len,expected)))
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
    allowed={2}
    if hs!=0xffff:
        if not 5<=hs<len(x):_fail('HASH_STREAM_OUT_OF_RANGE')
        allowed.add(hs);buckets=struct.unpack_from('<I',x[2],28)[0]
        if not 0x1000<=buckets<=0x40000:_fail('HASH_BUCKETS')
        values=bytearray(x[hs][:len(before)*4])
        if len(values)!=len(before)*4:_fail('HASH_COUNT')
        for t,name in [(child_index,child_name)]+shape['specs']+[(grandparent_index,grandparent_name)]:
            struct.pack_into('<I',values,(t-0x1000)*4,_v1_name_hash(name,buckets))
        struct.pack_into('<I',values,fi*4,(zlib.crc32(expected[fi],0xffffffff)^0xffffffff)%buckets)
        sparse=[];offset=0
        for j,row in enumerate(expected):
            if not sparse or (offset+len(row))//8192>offset//8192:
                sparse.append((j+0x1000,offset))
            offset+=len(row)
        sparse_bytes=b''.join(struct.pack('<II',*e) for e in sparse)
        struct.pack_into('<6i',header,32,0,len(values),len(values),len(sparse_bytes),len(values),0)
        if y[hs]!=bytes(values)+sparse_bytes:_fail('INDEXED_HASH_AND_SPARSE_MUTATION')
    elif struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER')
    if y[2]!=bytes(header)+b''.join(expected):_fail('TPI_STREAM_DIFFERENTIAL')
    for j,(a,b) in enumerate(zip(x,y)):
        if j not in allowed and a!=b:_fail('UNRELATED_STREAM_CHANGED')
    return dict(status='independent_four_owner_branch_chain_oracle_pass',
         source_sha256=file_sha256(source),
         candidate_sha256=file_sha256(candidate),
         changed_logical_streams=sorted(j for j in allowed if x[j]!=y[j]),
         owner_indices=shape['owner_indices'],original_sizes=sizes,
         candidate_sizes={t:n+width for t,n in sizes.items()},
         historical_type_indices_preserved=True,parent_fieldlists_preserved=True,
         raw_indexed_hash_sparse_verified=True,all_unrelated_streams_preserved=True,
         native_abi_certified=False,whole_pdb_dependency_closure_certified=False)
