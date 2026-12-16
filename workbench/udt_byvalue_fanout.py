"""EXPERIMENTAL coordinated size growth for a complete child and 2-4 leaf parents.

Requires exact original complete TypeIndices and terminal by-value member layouts;
never claims producer-wide, native ABI, IPI or symbol graph closure.
"""
import hashlib
import os
import struct
import tempfile
from pathlib import Path

from .util import file_sha256
from .pdb_edit_source import check_edit_paths, read_edit_tpi
from .pdb_edit_records import append_inline_member, rebuild_same_index_tpi
from . import msf
from .candidate_transaction import _HASH
from .editing import BUILTINS
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_byvalue_fanout_differential import (compare_candidate_udt_byvalue_fanout,
                                              inspect_fanout_pairs,validate_parent_specs)


def _fail(reason):raise PdbError('UDT_BYVALUE_FANOUT_'+reason)

def _sha(path):return file_sha256(Path(path))

def inspect_udt_byvalue_fanout(pdb,*,child_index,child_name,parents):
    """Read-only observed physical fanout. Never grants write permission."""
    parsed=pdb.tpi()['records']
    by_index={r.index:r for r in parsed}
    for idx,name in [(child_index,child_name)]+validate_parent_specs(parents):
        record=by_index.get(idx)
        if record is None or record.name!=name or record.forward:
            _fail('READONLY_ORIGINAL_TYPE_IDENTITY_MISMATCH')
    graph,_=pdb.reference_graph_tpi()
    check=pdb.validate_reference_graph(graph)
    nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
    direct=[]
    for idx in [child_index]+[i for i,_ in validate_parent_specs(parents)]:
        node=nodes.get(idx)
        if node is None:_fail('MISSING_GRAPH_NODE')
        edges=[e for e in graph.edges if e.target_node==node.id and e.state=='supported' and not e.semantic_only]
        direct.append(dict(index=idx,inbound=[dict(source_node=e.source_node,relation=e.relation) for e in edges],
                           incoming_count=len(edges),relations=sorted(e.relation for e in edges)))
    return dict(status='observed_tpi_read_only_fanout',source_sha256=check['source_sha256'],
                child_index=child_index,child_name=child_name,
                requested_parents=[dict(index=i,name=n) for i,n in validate_parent_specs(parents)],
                node_inbound=direct,write_authorized=False,
                producer_stream_dependency_closure_certified=False,native_abi_certified=False)

def publish_udt_byvalue_fanout(source,output,*,expected_source_sha256,child_index,child_name,parents,new_field,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):_fail('BAD_SOURCE_HASH_PIN')
    specs=validate_parent_specs(parents)
    if (type(child_index) is not int or child_index<0x1000 or type(child_name) is not str or
            not child_name or child_index in {i for i,_ in specs} or child_name in {n for _,n in specs}):
        _fail('BAD_CHILD_IDENTITY')
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or '\0' in new_field['name'] or
            len(new_field['name'].encode('utf-8'))>128 or type(new_field['type']) is not str or
            new_field['type'] not in ('int8','uint8','int16','uint16','int32','uint32','float32','int64','uint64')):
        _fail('NEW_SCALAR_FIELD_UNSUPPORTED')
    needed={'declaration','layout','dependent_layout','dependency_review','fanout_review'}
    if (type(evidence) is not dict or set(evidence)!=needed or any(type(v) is not str or
            not v.strip() or len(v.encode('utf-8'))>2048 for v in evidence.values())):
        _fail('EXTERNAL_FANOUT_EVIDENCE_REQUIRED')
    source, output = check_edit_paths(source, output, expected_source_sha256)
    from .pdb import PDB
    with PDB(source) as pdb:
        parsed=pdb.tpi()['records']
        child=inspect_source_udt(parsed,child_index)
        if child['name']!=child_name:_fail('CHILD_NAME_MISMATCH')
        graph,_=pdb.reference_graph_tpi()
        if pdb.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('GRAPH_SOURCE_PIN_MISMATCH')
        nodes={n.location.type_index:n for n in graph.nodes if n.location.space=='tpi'}
        if any(idx not in nodes for idx in [child_index]+[i for i,_ in specs]):
            _fail('GRAPH_MISSING_OWNER')
        inbound=lambda idx:[e for e in graph.edges if e.target_node==nodes[idx].id and e.state=='supported' and not e.semantic_only]
        if any(r.name in {child_name,*[n for _,n in specs]} and r.forward for r in parsed):
            _fail('OWNER_FORWARD_ALIAS_HOLD')
        # Do not interpret a physically targeted held/unsupported edge as absent.
        for check_index in [child_index]+[idx for idx,_ in specs]:
            if any(e.target_node==nodes[check_index].id and not e.semantic_only and
                   e.state!='supported' for e in graph.edges):
                _fail('UNCLASSIFIED_TARGETED_TPI_EDGE')
        if any(inbound(idx) for idx,_ in specs):_fail('PARENT_HAS_INBOUND_TPI_EDGE')
        source_tpi = read_edit_tpi(pdb, parsed)
        source_rows = source_tpi.rows
        rows = list(source_rows)
        pairs=inspect_fanout_pairs(parsed,rows,child_index=child_index,child_name=child_name,parents=parents)
        actual=inbound(child_index)
        if len(actual)!=len(pairs) or any(e.relation!='field_member' for e in actual):
            _fail('CHILD_PHYSICAL_INBOUND_FANOUT_NOT_EXACT')
        fieldlist_node_ids={nodes[p['parent_field_index']].id for p in pairs}
        if {e.source_node for e in actual}!=fieldlist_node_ids:
            _fail('CHILD_INBOUND_FIELDLISTS_NOT_EXACT')
        width_idx,width=BUILTINS[new_field['type']]
        old_size=pairs[0]['child_size']
        if (old_size%width or old_size+width>=0x8000 or any(p['parent_size']+width>=0x8000 or
                p['child_field_offset_in_parent']%width for p in pairs)):
            _fail('CHILD_OR_PARENT_ALIGNMENT_UNSUPPORTED')
        child_fi=pairs[0]['child_field_index']-0x1000
        primitive_alignment={index:width for index,width in BUILTINS.values()}
        child_alignment=max([width]+[primitive_alignment[m['type']] for m in _members(rows[child_fi])])
        for pair in pairs:
            pm=_members(rows[pair['parent_field_index']-0x1000])
            natural=max([child_alignment]+[primitive_alignment[m['type']] for m in pm
                                           if m['type']!=child_index])
            if (pair['parent_size'] % natural or (pair['parent_size']+width) % natural or
                any(m['offset'] % (child_alignment if m['type']==child_index
                    else primitive_alignment[m['type']]) for m in pm)):
                _fail('PARENT_ABI_ALIGNMENT_OR_PADDING_UNSUPPORTED')
        if new_field['name'] in {m['name'] for m in _members(rows[child_fi])}:
            _fail('FIELD_NAME_COLLISION')
        new_field_record = append_inline_member(rows[child_fi], width_idx, old_size, new_field['name'])
        child_row=bytearray(rows[child_index-0x1000]);struct.pack_into('<H',child_row,4,pairs[0]['child_count']+1)
        struct.pack_into('<H',child_row,20,old_size+width)
        rows[child_index-0x1000]=bytes(child_row)
        rows[child_fi]=new_field_record
        for p in pairs:
            row=bytearray(rows[p['parent_index']-0x1000]);struct.pack_into('<H',row,20,p['parent_size']+width)
            rows[p['parent_index']-0x1000]=bytes(row)
        changes_rows = (child_index, pairs[0]['child_field_index']) + tuple(p['parent_index'] for p in pairs)
        changes = rebuild_same_index_tpi(source_tpi, rows, changes_rows)
    fd,tmp=tempfile.mkstemp(prefix='.wb-fanout-',suffix='.pdb',dir=output.parent)
    os.close(fd);candidate=Path(tmp);candidate.unlink()
    try:
        msf.clone_with_replacements(source,candidate,changes)
        proof=compare_candidate_udt_byvalue_fanout(source,candidate,child_index=child_index,
                child_name=child_name,parents=parents,new_field=new_field)
        if proof['source_sha256']!=expected_source_sha256:_fail('INDEPENDENT_SOURCE_PIN')
        with PDB(candidate) as db:
            g,_=db.reference_graph_tpi()
            if db.validate_reference_graph(g)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=proof['candidate_sha256']:
            _fail('PRECOMMIT_RACE')
        os.link(candidate,output)
        return dict(status='disposable_candidate_published',
                operation='EXPERIMENTAL_SAME_INDEX_MULTI_PARENT_TERMINAL_BYVALUE_GROWTH',
                source_sha256=expected_source_sha256,candidate_sha256=proof['candidate_sha256'],
                changed_logical_streams=proof['changed_logical_streams'],child_index=child_index,
                original_child_size=old_size,new_child_size=old_size+width,
                parents=proof['parents'],independent_raw_stream_oracle=True,
                exact_source_type_indices_preserved=True,all_declared_parents_updated_atomically=True,
                unmodeled_producer_stream_references_possible=True,
                whole_pdb_dependency_closure_certified=False,native_abi_certified=False,
                stable_release_approved=False,seed_promotion_authorized=False)
    finally:
        candidate.unlink(missing_ok=True)
