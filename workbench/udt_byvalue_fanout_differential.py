"""Independent raw binary oracle: one complete child and 2-4 terminal by-value owners.

No transaction, indexed TPI editor, or graph writer imported here. This proves
only enumerated source/candidate MSF streams, exact TPI records/hash geometry.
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
from .udt_byvalue_growth_differential import inspect_pair, _v1_name_hash
from .udt_member_rename_differential import _records, _members


def _fail(reason):
    raise PdbError('UDT_BYVALUE_FANOUT_DIFFERENTIAL_' + reason)


def validate_parent_specs(parents):
    if type(parents) not in (tuple,list) or not 2<=len(parents)<=4:
        _fail('PARENT_COUNT_2_TO_4')
    checked=[]
    for entry in parents:
        if (type(entry) is not dict or set(entry)!={'index','name'} or
                type(entry['index']) is not int or entry['index']<0x1000 or
                type(entry['name']) is not str or not entry['name'] or
                '\0' in entry['name'] or len(entry['name'].encode('utf-8'))>128):
            _fail('PARENT_ENTRY_SHAPE')
        checked.append((entry['index'],entry['name']))
    if len(set(checked))!=len(checked) or len({x[0] for x in checked})!=len(checked) or len({x[1] for x in checked})!=len(checked):
        _fail('DUPLICATE_PARENT_IDENTITY')
    return sorted(checked)


def inspect_fanout_pairs(records, rows, *, child_index, child_name, parents):
    result=[]
    for index,name in validate_parent_specs(parents):
        p=inspect_pair(records,rows,child_index=child_index,child_name=child_name,
                       parent_index=index,parent_name=name)
        result.append(dict(p,parent_index=index,parent_name=name))
    if len({p['parent_field_index'] for p in result})!=len(result):
        _fail('PARENT_FIELDLIST_ALIAS')
    if len({p['child_field_index'] for p in result})!=1:
        _fail('CHILD_FIELDLIST_IDENTITY')
    return result


def compare_candidate_udt_byvalue_fanout(source,candidate,*,child_index,child_name,parents,new_field,max_total_bytes=512*1024*1024):
    if (type(child_index) is not int or child_index<0x1000 or
            type(child_name) is not str or not child_name or
            type(new_field) is not dict or set(new_field)!={'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or
            type(new_field['type']) is not str or new_field['type'] not in BUILTINS):
        _fail('REQUEST_SHAPE')
    source=Path(source).resolve(strict=True);candidate=Path(candidate).resolve(strict=True)
    if source==candidate:_fail('SAME_SOURCE_AND_CANDIDATE')
    with MSF(source) as a,MSF(candidate) as b:
        if len(a.streams)!=len(b.streams) or len(a.streams)>4096:_fail('STREAM_COUNT')
        x=[a.read_stream(i) for i in range(len(a.streams))]
        y=[b.read_stream(i) for i in range(len(b.streams))]
    if sum(len(v or b'') for v in x+y)>2*max_total_bytes:_fail('BUDGET')
    if x[1]!=y[1]:_fail('PDB_IDENTITY')
    original,metadata=_records(x[2]);revised,post=_records(y[2])
    if len(original)!=len(revised) or metadata['end_index']!=post['end_index']:_fail('TYPE_UNIVERSE_CHANGED')
    specs=validate_parent_specs(parents)
    if child_index in {i for i,_ in specs} or child_name in {n for _,n in specs}:_fail('CHILD_PARENT_COLLISION')
    pairs=inspect_fanout_pairs(metadata['records'],original,child_index=child_index,child_name=child_name,parents=parents)
    from .typed_source_differential import inspect_source_udt
    inspect_source_udt(metadata['records'],child_index)
    width_index,width=BUILTINS[new_field['type']]
    child_size=pairs[0]['child_size'];fi=pairs[0]['child_field_index']-0x1000;ci=child_index-0x1000
    if (child_size%width or any(p['child_field_offset_in_parent']%width or
           p['parent_size']+width>=32768 for p in pairs) or child_size+width>=32768):
        _fail('ALIGNMENT_OR_INLINE_SIZE')
    # No implicit compiler padding is authored in this operation. Infer the
    # natural alignment envelope conservatively from every original field.
    primitive_alignment={index:width for index,width in BUILTINS.values()}
    child_align=max(primitive_alignment[m['type']] for m in _members(original[fi]))
    child_align=max(child_align,width)
    for p in pairs:
        pm=_members(original[p['parent_field_index']-0x1000])
        align=max([child_align]+[primitive_alignment[m['type']] for m in pm
                                 if m['type']!=child_index])
        if p['parent_size']%align or (p['parent_size']+width)%align:
            _fail('PARENT_NATURAL_ALIGNMENT_REQUIRES_PADDING')
        if any(m['offset'] % (child_align if m['type']==child_index
                 else primitive_alignment[m['type']]) for m in pm):
            _fail('PARENT_MEMBER_MISALIGNED')
    if new_field['name'] in {m['name'] for m in _members(original[fi])}:
        _fail('NEW_FIELD_NAME_COLLISION')
    leaf=struct.pack('<HHIH',LF_MEMBER,3,width_index,child_size)+new_field['name'].encode('utf-8')+b'\0'
    pad=(-len(leaf))%4
    leaf+=bytes(range(0xf0+pad,0xf0,-1))
    body=original[fi][2:]+leaf
    if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_LENGTH')
    expected=list(original)
    c=bytearray(original[ci]);struct.pack_into('<H',c,4,pairs[0]['child_count']+1)
    struct.pack_into('<H',c,20,child_size+width)
    expected[ci]=bytes(c)
    expected[fi]=struct.pack('<H',len(body))+body
    for p in pairs:
        ix=p['parent_index']-0x1000
        row=bytearray(original[ix]);struct.pack_into('<H',row,20,p['parent_size']+width)
        expected[ix]=bytes(row)
        if revised[p['parent_field_index']-0x1000]!=original[p['parent_field_index']-0x1000]:
            _fail('PARENT_FIELDLIST_CHANGED')
    if revised!=expected:_fail('UNEXPECTED_TPI_RECORD_CHANGE')
    header=bytearray(x[2][:56]);struct.pack_into('<I',header,16,sum(map(len,expected)))
    hs,aux=struct.unpack_from('<HH',x[2],20)
    if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
    allowed={2}
    if hs!=0xffff:
        if not 5<=hs<len(x):_fail('HASH_INDEX')
        allowed.add(hs)
        buckets=struct.unpack_from('<I',x[2],28)[0]
        if not 0x1000<=buckets<=0x40000:_fail('BUCKETS')
        values=bytearray(x[hs][:len(original)*4])
        if len(values)!=len(original)*4:_fail('HASH_LENGTH')
        for idx,name in [(child_index,child_name)]+specs:
            struct.pack_into('<I',values,(idx-0x1000)*4,_v1_name_hash(name,buckets))
        struct.pack_into('<I',values,fi*4,(zlib.crc32(expected[fi],0xffffffff)^0xffffffff)%buckets)
        offsets=[];pos=0
        for j,r in enumerate(expected):
            if not offsets or (pos+len(r))//8192>pos//8192:
                offsets.append((j+0x1000,pos))
            pos+=len(r)
        sparse=b''.join(struct.pack('<II',*v) for v in offsets)
        struct.pack_into('<6i',header,32,0,len(values),len(values),len(sparse),len(values),0)
        if y[hs]!=bytes(values)+sparse:_fail('HASH_AND_SPARSE_DIFFERENTIAL')
    else:
        if struct.unpack_from('<I',x[2],4)[0]!=56:_fail('HASHLESS_HEADER')
    if y[2]!=bytes(header)+b''.join(expected):_fail('TPI_STREAM_DIFFERENTIAL')
    for ix,(before,after) in enumerate(zip(x,y)):
        if ix not in allowed and before!=after:_fail('UNRELATED_STREAM_CHANGED')
    return dict(source_sha256=file_sha256(source),
                candidate_sha256=file_sha256(candidate),
                changed_logical_streams=sorted(i for i in allowed if x[i]!=y[i]),
                original_child_size=child_size,new_child_size=child_size+width,
                parents=[dict(index=p['parent_index'],name=p['parent_name'],
                        original_size=p['parent_size'],new_size=p['parent_size']+width,
                        child_field_offset=p['child_field_offset_in_parent'],
                        original_child_reference_index=p['child_reference_index']) for p in pairs],
                preserved_parent_fieldlists=True,original_type_indices_preserved=True,
                independent_full_tpi_hash_sparse_oracle=True,
                all_unrelated_streams_preserved=True,
                whole_pdb_dependency_closure_certified=False,native_abi_certified=False)
