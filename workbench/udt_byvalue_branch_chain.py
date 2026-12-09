"""Experimental combined two-parent fanout and one-level by-value chain growth.

Changes only child fieldlist/owner and three dependent owner size records.
Original source physical TPI inbound paths must be exactly the three declared
by-value edges. All other native/producer dependencies remain unproven.
"""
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
from .udt_byvalue_branch_chain_differential import (
    inspect_branch_chain,compare_candidate_udt_byvalue_branch_chain,_alignment)


def _fail(reason):raise PdbError('UDT_BRANCH_CHAIN_'+reason)
def _sha(path):return file_sha256(Path(path))


def _raw_rows(pdb):
    raw=pdb.msf.read_stream(2)
    hs,aux=struct.unpack_from('<HH',raw,20)
    if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
    if hs!=0xffff:
        if not 5<=hs<len(pdb.msf.streams):_fail('HASH_INDEX_UNSUPPORTED')
        hraw=pdb.msf.read_stream(hs)
        rows=list(indexed_tpi.inspect(raw,hraw)['records'])
    else:
        if struct.unpack_from('<I',raw,4)[0]!=56:_fail('HASHLESS_HEADER')
        hraw=None;rows=[];pos=56
        while pos<len(raw):
            if pos+2>len(raw):_fail('HASHLESS_TRAILING_BYTES')
            n=struct.unpack_from('<H',raw,pos)[0]+2
            if n<4 or n%4 or pos+n>len(raw):_fail('HASHLESS_FRAMING')
            rows.append(raw[pos:pos+n]);pos+=n
    return raw,hs,hraw,rows


def inspect_udt_byvalue_branch_chain(pdb,*,child_index,child_name,parents,
                            chain_parent_index,grandparent_index,grandparent_name):
    parsed=pdb.tpi()['records'];raw,hs,hraw,rows=_raw_rows(pdb)
    shape=inspect_branch_chain(parsed,rows,child_index=child_index,child_name=child_name,
         parents=parents,chain_parent_index=chain_parent_index,
         grandparent_index=grandparent_index,grandparent_name=grandparent_name)
    graph,_=pdb.reference_graph_tpi();check=pdb.validate_reference_graph(graph)
    nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
    observed=[]
    for idx in shape['owner_indices']:
        node=nodes.get(idx)
        if node is None:_fail('MISSING_GRAPH_NODE')
        edges=[e for e in graph.edges if e.target_node==node.id and not e.semantic_only]
        observed.append(dict(index=idx,edges=[dict(source_node=e.source_node,relation=e.relation,state=e.state)
                              for e in edges],count=len(edges)))
    return dict(status='read_only_combined_branch_chain',source_sha256=check['source_sha256'],
                owner_indices=shape['owner_indices'],physical_inbound=observed,
                indexed_hash_stream=hs if hs!=0xffff else None,write_authorized=False,
                producer_stream_dependency_closure_certified=False,native_abi_certified=False)


def publish_udt_byvalue_branch_chain(source,output,*,expected_source_sha256,
                            child_index,child_name,parents,chain_parent_index,
                            grandparent_index,grandparent_name,new_field,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('SOURCE_HASH_PIN_REQUIRED')
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
         type(new_field['name']) is not str or not new_field['name'] or '\0' in new_field['name'] or
         len(new_field['name'].encode('utf-8'))>128 or type(new_field['type']) is not str or
         new_field['type'] not in ('int8','uint8','int16','uint16','int32','uint32','float32','int64','uint64')):
        _fail('NEW_PRIMITIVE_FIELD_SHAPE')
    needed={'declaration','layout','dependent_layout','dependency_review','fanout_review','chain_review'}
    if (type(evidence) is not dict or set(evidence)!=needed or any(type(v) is not str or
           not v.strip() or len(v.encode('utf-8'))>2048 for v in evidence.values())):
        _fail('EXTERNAL_EVIDENCE_REQUIRED')
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_PIN')
    from .pdb import PDB
    with PDB(source) as pdb:
        parsed=pdb.tpi()['records']
        graph,_=pdb.reference_graph_tpi()
        if pdb.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_HASH_CHANGED')
        raw,hs,hraw,rows=_raw_rows(pdb)
        if len(parsed)!=len(rows):_fail('TPI_RECORD_COUNT_MISMATCH')
        shape=inspect_branch_chain(parsed,rows,child_index=child_index,child_name=child_name,
             parents=parents,chain_parent_index=chain_parent_index,
             grandparent_index=grandparent_index,grandparent_name=grandparent_name)
        inspect_source_udt(parsed,child_index)
        identities={child_name,*[name for _,name in shape['specs']],grandparent_name}
        if any(row.forward and row.name in identities for row in parsed):
            _fail('FORWARD_ALIAS_HOLD')
        nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
        if any(i not in nodes for i in shape['owner_indices']+shape['field_indices']):
            _fail('ORIGINAL_GRAPH_NODE_MISSING')
        expected={child_index:{nodes[p['parent_field_index']].id for p in shape['pairs']},
                  chain_parent_index:{nodes[shape['chain']['grandparent_field_index']].id},
                  grandparent_index:set()}
        expected.update({p['parent_index']:set() for p in shape['pairs'] if p['parent_index']!=chain_parent_index})
        for ix,field_nodes in expected.items():
            target=nodes[ix].id
            edges=[e for e in graph.edges if e.target_node==target and not e.semantic_only]
            if (len(edges)!=len(field_nodes) or any(e.state!='supported' or
                   e.relation!='field_member' or e.source_node not in field_nodes for e in edges) or
                   {e.source_node for e in edges}!=field_nodes):
                _fail('EXACT_ORIGINAL_PHYSICAL_INBOUND_CLOSURE_REQUIRED')
        index,width=BUILTINS[new_field['type']]
        _alignment(shape,rows,new_field)
        fi=shape['child_field_index']-0x1000;old_size=shape['child_size']
        leaf=struct.pack('<HHIH',codeview.LF_MEMBER,3,index,old_size)+new_field['name'].encode('utf-8')+b'\0'
        pad=(-len(leaf))%4;leaf+=bytes(range(0xf0+pad,0xf0,-1))
        body=rows[fi][2:]+leaf
        if len(body)+2>65535 or (len(body)+2)%4:_fail('FIELDLIST_SIZE')
        rows[fi]=struct.pack('<H',len(body))+body
        sizes={child_index:old_size,grandparent_index:shape['chain']['grandparent_size']}
        sizes.update({p['parent_index']:p['parent_size'] for p in shape['pairs']})
        for ix,size in sizes.items():
            r=bytearray(rows[ix-0x1000]);struct.pack_into('<H',r,20,size+width)
            if ix==child_index:struct.pack_into('<H',r,4,shape['child_count']+1)
            rows[ix-0x1000]=bytes(r)
        if hs!=0xffff:
            changed=list(sizes)+[shape['child_field_index']]
            new_tpi,new_hash=indexed_tpi.build(raw,hraw,rows,changed)
            replacements={2:new_tpi,hs:new_hash}
        else:
            header=bytearray(raw[:56]);struct.pack_into('<I',header,16,sum(map(len,rows)))
            replacements={2:bytes(header)+b''.join(rows)}
    handle,tmp=tempfile.mkstemp(prefix='.wb-branch-chain-',suffix='.pdb',dir=output.parent)
    os.close(handle);tmp_path=Path(tmp);tmp_path.unlink()
    try:
        msf.clone_with_replacements(source,tmp_path,replacements)
        proof=compare_candidate_udt_byvalue_branch_chain(source,tmp_path,
             child_index=child_index,child_name=child_name,parents=parents,
             chain_parent_index=chain_parent_index,grandparent_index=grandparent_index,
             grandparent_name=grandparent_name,new_field=new_field)
        if proof['source_sha256']!=expected_source_sha256:_fail('INDEPENDENT_SOURCE_HASH_MISMATCH')
        with PDB(tmp_path) as candidate:
            g,_=candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(g)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_VALIDATION')
        if _sha(source)!=expected_source_sha256 or _sha(tmp_path)!=proof['candidate_sha256']:
            _fail('PRECOMMIT_SOURCE_OR_CANDIDATE_CHANGED')
        os.link(tmp_path,output)
        return dict(proof, status='disposable_candidate_published',
                    operation='EXPERIMENTAL_UDT_BRANCH_CHAIN_4_OWNER',
                    independent_raw_stream_oracle=True,stable_release_approved=False,
                    seed_promotion_authorized=False)
    finally:
        tmp_path.unlink(missing_ok=True)
