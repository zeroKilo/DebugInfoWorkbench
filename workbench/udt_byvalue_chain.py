"""Experimental source-pinned same-index three-owner by-value chain growth."""
import hashlib
import os
import struct
import tempfile
from pathlib import Path
from .util import file_sha256
from . import codeview,indexed_tpi,msf
from .candidate_transaction import _HASH
from .editing import BUILTINS
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_byvalue_chain_differential import (inspect_chain,
    compare_candidate_udt_byvalue_chain)


def _fail(message):raise PdbError('UDT_BYVALUE_CHAIN_'+message)
def _sha(p):return file_sha256(Path(p))


def inspect_udt_byvalue_chain(pdb,*,child_index,child_name,
                              parent_index,parent_name,grandparent_index,grandparent_name):
    """Physical inbound evidence inventory only; never permits edits."""
    graph,_=pdb.reference_graph_tpi()
    report=pdb.validate_reference_graph(graph)
    nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
    original=pdb.tpi()['records']
    raw=pdb.msf.read_stream(2)
    hs=struct.unpack_from('<H',raw,20)[0]
    if hs!=0xffff:
        records=list(indexed_tpi.inspect(raw,pdb.msf.read_stream(hs))['records'])
    else:
        pos=56;records=[]
        while pos<len(raw):
            length=struct.unpack_from('<H',raw,pos)[0]+2
            if length<4 or length%4 or pos+length>len(raw):_fail('BAD_HASHLESS_FRAMING')
            records.append(raw[pos:pos+length]);pos+=length
    shape=inspect_chain(original,records,child_index=child_index,child_name=child_name,
                        parent_index=parent_index,parent_name=parent_name,
                        grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    inbound=[]
    for index in (child_index,parent_index,grandparent_index):
        if index not in nodes:_fail('MISSING_GRAPH_NODE')
        target=nodes[index].id
        edges=[e for e in graph.edges if e.target_node==target and not e.semantic_only]
        inbound.append(dict(index=index,edges=[dict(source_node=e.source_node,relation=e.relation,
                                                    state=e.state) for e in edges],count=len(edges)))
    return dict(status='read_only_terminal_three_owner_chain',source_sha256=report['source_sha256'],
                owner_indices=[child_index,parent_index,grandparent_index],
                owner_sizes=[shape['child_size'],shape['parent_size'],shape['grandparent_size']],
                physical_inbound=inbound,write_authorized=False,
                producer_stream_dependency_closure_certified=False,native_abi_certified=False)


def publish_udt_byvalue_chain(source,output,*,expected_source_sha256,
       child_index,child_name,parent_index,parent_name,grandparent_index,grandparent_name,
       new_field,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('SOURCE_SHA_PIN_REQUIRED')
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or '\0' in new_field['name'] or
            len(new_field['name'].encode('utf-8'))>128 or type(new_field['type']) is not str or
            new_field['type'] not in ('int8','uint8','int16','uint16','int32','uint32','float32','int64','uint64')):
        _fail('NEW_FIELD_SHAPE')
    required={'declaration','layout','dependent_layout','dependency_review','chain_review'}
    if (type(evidence) is not dict or set(evidence)!=required or any(type(v) is not str or
            not v.strip() or len(v.encode('utf-8'))>2048 for v in evidence.values())):
        _fail('EXTERNAL_CHAIN_EVIDENCE_REQUIRED')
    for idx,name in ((child_index,child_name),(parent_index,parent_name),
                     (grandparent_index,grandparent_name)):
        if type(idx) is not int or idx<0x1000 or type(name) is not str or not name:
            _fail('OWNER_IDENTITY')
    if len({child_index,parent_index,grandparent_index})!=3 or len({child_name,parent_name,grandparent_name})!=3:
        _fail('DUPLICATE_OWNER_IDENTITY')
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_PIN')
    from .pdb import PDB
    with PDB(source) as pdb:
        decoded=pdb.tpi()['records']
        graph,_=pdb.reference_graph_tpi()
        if pdb.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('GRAPH_SOURCE_PIN')
        nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
        ids=(child_index,parent_index,grandparent_index)
        if any(idx not in nodes for idx in ids):_fail('MISSING_GRAPH_NODE')
        if any(r.forward and r.name in (child_name,parent_name,grandparent_name) for r in decoded):
            _fail('FORWARD_ALIAS_HOLD')
        raw=pdb.msf.read_stream(2)
        hash_index,aux=struct.unpack_from('<HH',raw,20)
        if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
        if hash_index!=0xffff:
            if not 5<=hash_index<len(pdb.msf.streams):_fail('HASH_STREAM_OUT_OF_RANGE')
            raw_hash=pdb.msf.read_stream(hash_index)
            records=list(indexed_tpi.inspect(raw,raw_hash)['records'])
        else:
            if struct.unpack_from('<I',raw,4)[0]!=56:_fail('HASHLESS_HEADER')
            pos=56;records=[]
            while pos<len(raw):
                length=struct.unpack_from('<H',raw,pos)[0]+2
                if length<4 or length%4 or pos+length>len(raw):_fail('HASHLESS_RECORD_FRAMING')
                records.append(raw[pos:pos+length]);pos+=length
        if len(records)!=len(decoded):_fail('ORIGINAL_TPI_COUNT')
        shape=inspect_chain(decoded,records,child_index=child_index,child_name=child_name,
                  parent_index=parent_index,parent_name=parent_name,
                  grandparent_index=grandparent_index,grandparent_name=grandparent_name)
        inspect_source_udt(decoded,child_index)
        # Exact observed physical chain, no other supported OR held targets.
        for ix,expected_field in ((child_index,shape['parent_field_index']),
                    (parent_index,shape['grandparent_field_index']),(grandparent_index,None)):
            target=nodes[ix].id
            edges=[e for e in graph.edges if e.target_node==target and not e.semantic_only]
            if expected_field is None:
                if edges:_fail('GRANDPARENT_HAS_INBOUND')
            elif len(edges)!=1 or edges[0].state!='supported' or edges[0].relation!='field_member' or \
                    edges[0].source_node!=nodes[expected_field].id:
                _fail('INBOUND_PATH_NOT_EXACT')
        width_index,width=BUILTINS[new_field['type']]
        old_size=shape['child_size'];fi=shape['child_field_index']-0x1000
        primitive={index:width for index,width in BUILTINS.values()}
        fields=_members(records[fi])
        if new_field['name'] in {m['name'] for m in fields}:_fail('NEW_FIELD_COLLISION')
        if (old_size%width or shape['child_field_offset_in_parent']%width or
                (shape['child_field_offset_in_parent']+shape['middle_field_offset_in_grandparent'])%width or
                any(n+width>=32768 for n in (old_size,shape['parent_size'],shape['grandparent_size']))):
            _fail('OWNER_ALIGNMENT_OR_SIZE')
        child_align=max([width]+[primitive[m['type']] for m in fields])
        pm=_members(records[shape['parent_field_index']-0x1000])
        parent_align=max([child_align]+[primitive[m['type']] for m in pm if m['type']!=child_index])
        gm=_members(records[shape['grandparent_field_index']-0x1000])
        grand_align=max([parent_align]+[primitive[m['type']] for m in gm if m['type']!=parent_index])
        for size,alignment in ((old_size,child_align),(shape['parent_size'],parent_align),
                    (shape['grandparent_size'],grand_align)):
            if size%alignment or (size+width)%alignment:_fail('NATURAL_ALIGNMENT_OR_PADDING')
        if any(m['offset']%(child_align if m['type']==child_index else primitive[m['type']]) for m in pm):
            _fail('PARENT_MEMBER_ALIGNMENT')
        if any(m['offset']%(parent_align if m['type']==parent_index else primitive[m['type']]) for m in gm):
            _fail('GRAND_MEMBER_ALIGNMENT')
        leaf=struct.pack('<HHIH',codeview.LF_MEMBER,3,width_index,old_size)+new_field['name'].encode('utf-8')+b'\0'
        padding=(-len(leaf))%4
        leaf+=bytes(range(0xf0+padding,0xf0,-1))
        body=records[fi][2:]+leaf
        if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_LENGTH')
        for ix,old in ((child_index,old_size),(parent_index,shape['parent_size']),
                       (grandparent_index,shape['grandparent_size'])):
            row=bytearray(records[ix-0x1000]);struct.pack_into('<H',row,20,old+width)
            if ix==child_index:struct.pack_into('<H',row,4,shape['child_count']+1)
            records[ix-0x1000]=bytes(row)
        records[fi]=struct.pack('<H',len(body))+body
        if hash_index!=0xffff:
            changed=(child_index,parent_index,grandparent_index,shape['child_field_index'])
            new_tpi,new_hash=indexed_tpi.build(raw,raw_hash,records,changed)
            changes={2:new_tpi,hash_index:new_hash}
        else:
            header=bytearray(raw[:56]);struct.pack_into('<I',header,16,sum(map(len,records)))
            changes={2:bytes(header)+b''.join(records)}
    handle,tmp=tempfile.mkstemp(prefix='.wb-chain-',suffix='.pdb',dir=output.parent)
    os.close(handle);temp=Path(tmp);temp.unlink()
    try:
        msf.clone_with_replacements(source,temp,changes)
        proof=compare_candidate_udt_byvalue_chain(source,temp,child_index=child_index,
              child_name=child_name,parent_index=parent_index,parent_name=parent_name,
              grandparent_index=grandparent_index,grandparent_name=grandparent_name,new_field=new_field)
        if proof['source_sha256']!=expected_source_sha256:_fail('INDEPENDENT_SOURCE_PIN')
        with PDB(temp) as candidate:
            cg,_=candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(cg)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH')
        if _sha(source)!=expected_source_sha256 or _sha(temp)!=proof['candidate_sha256']:
            _fail('PRECOMMIT_SOURCE_OR_CANDIDATE_CHANGED')
        result=dict(proof,status='disposable_candidate_published',
           operation='EXPERIMENTAL_TERMINAL_THREE_OWNER_BYVALUE_CHAIN_GROWTH',
           independent_raw_stream_oracle=True,source_pinned=True,
           all_three_owners_coordinated=True,stable_release_approved=False,
           seed_promotion_authorized=False)
        os.link(temp,output)
        return result
    finally:
        temp.unlink(missing_ok=True)
