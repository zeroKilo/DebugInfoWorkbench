"""GW r0.3 Pass04: bounded READ-ONLY dependency impact for existing-PDB edit intents.

All results are held: graph coverage is not whole producer closure, not a writer
admission, and no positional claim is inferred from a semantic identity edge.
The previous Pass01 plan_edit API and its byte output are intentionally unchanged.
"""
from collections import defaultdict, deque
import hashlib
import json

from .errors import PdbError
from . import codeview
from .generic_edit_plan import EditPlan, _canonical, _require, build_plan
from .util import file_sha256

SCHEMA = 'pe_pdb_workbench.generic_dependency_impact.v1'
SENSITIVE = frozenset(('field_member', 'field_base', 'field_virtual_base',
    'field_indirect_virtual_base', 'array_element', 'udt_source_type'))


def _bounded_int(value, name, limit):
    _require(type(value) is int and 1 <= value <= limit,
             'DEPENDENCY_' + name + '_BUDGET')


def _intent_dependencies(intents):
    """Validate and order explicit new-type dependencies without guessing sizes."""
    producers = {x['intent_id'] for x in intents if x['kind'] in ('udt_add','enum_add')}
    deps = {x['intent_id']: set() for x in intents}
    geometry = []
    for row in intents:
        data = row['data']
        refs = []
        if row['kind'] in ('udt_add','udt_forward_complete'):
            refs += [('field', f['type']) for f in data['fields']]
            refs += [('base', b['type']) for b in data.get('bases', [])]
        if row['kind']=='method_associate':
            refs += [('receiver', data['receiver']), ('return', data['return_type'])]
            refs += [('argument', r) for r in data['arguments']]
        for relation, ref in refs:
            if type(ref) is dict and 'intent_id' in ref:
                target=ref['intent_id']
                _require(target in producers, 'UNRESOLVED_NEW_TYPE_REF')
                deps[row['intent_id']].add(target)
                geometry.append({'intent_id':row['intent_id'], 'depends_on':target,
                                 'relation':relation,'certainty':'DECLARED_ONLY'})
    # Deterministic DFS with explicit cycle rejection, before any PDB processing.
    visiting=set(); finished=set(); order=[]
    def visit(key):
        _require(key not in visiting,'DEPENDENCY_INTENT_CYCLE')
        if key in finished:return
        visiting.add(key)
        for child in sorted(deps[key]):visit(child)
        visiting.remove(key);finished.add(key);order.append(key)
    for key in sorted(deps):visit(key)
    return order, sorted(geometry,key=lambda e:(e['intent_id'],e['depends_on'],e['relation']))


def _census(pdb, targets, max_source_bytes, max_symbol_bytes,
            max_type_bytes, max_symbol_records, max_hits):
    """Independent producer census; all returned holds remain holds."""
    return pdb.inspect_cross_stream_type_dependencies(
        target_type_indices=sorted(targets),max_source_bytes=max_source_bytes,
        max_symbol_bytes=max_symbol_bytes,max_type_bytes=max_type_bytes,
        max_symbol_records=max_symbol_records,max_hits=max_hits,
        max_targets=max(1,len(targets)))


def build_dependency_plan(pdb, *, expected_source_sha256, intents, source_evidence,
                          producer_profile=None, pe_path=None, expected_pe_sha256=None,
                          max_intents=64,max_source_bytes=256*1024*1024,
                          max_graph_nodes=200000,max_graph_edges=1000000,
                          max_inbound_hits=256,max_walk_depth=32,
                          max_symbol_bytes=64*1024*1024,
                          max_type_bytes=64*1024*1024,
                          max_symbol_records=200000):
    """Return digest-protected whole-type graph/producer-observation impact.

    No full-closure certification: PSI/GSI/DBI/indexes, opaque symbol leaves,
    source lines, native ABI and producer rules are never asserted complete.
    """
    for value,name,maximum in (
        (max_graph_nodes,'GRAPH_NODES',2000000),
        (max_graph_edges,'GRAPH_EDGES',4000000),
        (max_inbound_hits,'INBOUND_HITS',100000),
        (max_walk_depth,'WALK_DEPTH',1024),
        (max_symbol_bytes,'SYMBOL_BYTES',1024*1024*1024),
        (max_type_bytes,'TYPE_BYTES',1024*1024*1024),
        (max_symbol_records,'SYMBOL_RECORDS',2000000)):
        _bounded_int(value,name,maximum)
    base = build_plan(pdb,expected_source_sha256=expected_source_sha256,
        intents=intents,source_evidence=source_evidence,producer_profile=producer_profile,
        pe_path=pe_path,expected_pe_sha256=expected_pe_sha256,
        max_intents=max_intents,max_source_bytes=max_source_bytes)
    prior=base.to_dict()
    intents=prior['intents']
    order,declared_edges=_intent_dependencies(intents)
    # Reuse verified byte-level TPI/IPI graph reader, not a second parser.
    snapshot, report=pdb.reference_graph_types()
    _require(report['pdb_sha256']==expected_source_sha256,'DEPENDENCY_GRAPH_STALE_SOURCE')
    _require(len(snapshot.nodes)<=max_graph_nodes and len(snapshot.edges)<=max_graph_edges,
             'DEPENDENCY_GRAPH_RESOURCE_BUDGET')
    node_by_id={n.id:n for n in snapshot.nodes}
    tpi_by_index={n.location.type_index:n for n in snapshot.nodes
                  if n.location.space=='tpi'}
    _require(len(tpi_by_index)==report['tpi_records'],
             'DEPENDENCY_GRAPH_TPI_RECORD_CENSUS_MISMATCH')
    # References must actually exist in original indexed TPI, not merely be >=0x1000.
    existing={}
    selected={}
    for row in intents:
        refs=[];data=row['data']
        if row['kind'] in ('udt_add','udt_forward_complete'):
            refs += [('field',f['type']) for f in data['fields']]
            refs += [('base',b['type']) for b in data.get('bases',[])]
        elif row['kind']=='method_associate':
            refs += [('receiver',data['receiver']),('return',data['return_type'])]
            refs += [('argument',r) for r in data['arguments']]
        for relation, ref in refs:
            if type(ref) is dict and ref.get('namespace')=='TPI':
                ti=ref['index']
                _require(ti in tpi_by_index,'DEPENDENCY_MISSING_TPI_REFERENCE')
                existing.setdefault(row['intent_id'], []).append(
                    {'type_index':ti,'relation':relation,
                     'original_record_sha256':tpi_by_index[ti].raw_sha256,
                     'reader_state':tpi_by_index[ti].state})
    # A noncommittal predicted index order, deterministic independent of input order.
    next_index=max(tpi_by_index,default=0xfff)+1
    allocation={}
    for key in sorted(x['intent_id'] for x in intents
                      if x['kind'] in ('udt_add','enum_add')):
        _require(next_index<=0xffffffff,'DEPENDENCY_TYPEINDEX_OVERFLOW')
        allocation[key]=next_index
        next_index+=1
    # Capture source-pinned *direct* physical inbound edges, plus bounded
    # transitive upstream impact. Never turn name-only edges into physical edges.
    inbound=defaultdict(list)
    for edge in snapshot.edges:
        if edge.state!='supported' or edge.semantic_only or edge.target_node is None:
            continue
        if edge.target_node not in node_by_id or edge.source_node not in node_by_id:
            _require(False,'DEPENDENCY_UNKNOWN_EDGE_ENDPOINT')
        inbound[edge.target_node].append(edge)
    target_indices={r['data']['target']['index'] for r in intents
                    if r['kind'] in ('udt_forward_complete','udt_complete_forward')}
    target_reports=[]
    holds=set(['PRODUCER_WRITER_NOT_CERTIFIED',
               'WHOLE_PRODUCER_INDEX_AND_UNKNOWN_LEAF_CLOSURE_NOT_CERTIFIED',
               'PSI_GSI_DBI_SOURCE_LINE_HASH_REBUILD_NOT_CERTIFIED',
               'NATIVE_ABI_ALIGNMENT_NOT_CERTIFIED'])
    for ti in sorted(target_indices):
        target=tpi_by_index[ti]
        seen={target.id};queue=deque([(target.id,0)]);direct=[];reachable=[]
        max_depth_seen=0; truncated=False
        while queue:
            node_id,depth=queue.popleft()
            if depth>=max_walk_depth:
                if inbound[node_id]:truncated=True
                continue
            for edge in sorted(inbound[node_id],key=lambda e:(e.source_node,e.relation,e.occurrence)):
                parent=node_by_id[edge.source_node]
                if node_id==target.id:
                    direct.append({'source_space':parent.location.space,
                        'source_type_index':parent.location.type_index,
                        'relation':edge.relation,'byte_offset':edge.field_offset,
                        'raw_record_sha256':parent.raw_sha256,
                        'layout_sensitive':edge.relation in SENSITIVE})
                if parent.id not in seen:
                    seen.add(parent.id)
                    if len(seen)>max_graph_nodes:
                        _require(False,'DEPENDENCY_REACHABILITY_RESOURCE_BUDGET')
                    reachable.append({'namespace':parent.location.space,
                                      'index':parent.location.type_index,
                                      'relation':edge.relation,
                                      'raw_record_sha256':parent.raw_sha256})
                    queue.append((parent.id,depth+1))
                    max_depth_seen=max(max_depth_seen,depth+1)
        if truncated:holds.add('TRANSITIVE_WALK_DEPTH_BUDGET_EXHAUSTED')
        if any(x['layout_sensitive'] for x in direct):
            holds.add('TARGET_HAS_SIZE_SENSITIVE_OR_SOURCE_REFERENCES')
        if any(x['source_space']=='ipi' for x in direct):
            holds.add('TARGET_HAS_IPI_REFERENCES')
        _require(len(direct)<=max_graph_edges,'DEPENDENCY_DIRECT_INBOUND_BUDGET')
        target_reports.append({'type_index':ti,'original_record_sha256':target.raw_sha256,
            'source_reader_state':target.state,'direct_inbound_count':len(direct),
            'direct_inbound_preview':sorted(direct,key=lambda x:(x['source_space'],
                    x['source_type_index'] or -1,x['relation'],x['byte_offset']))[:max_inbound_hits],
            'direct_inbound_preview_truncated':len(direct)>max_inbound_hits,
            'upstream_reachable_count':len(reachable),
            'upstream_preview':sorted(reachable,key=lambda x:(x['namespace'],x['index'] or -1,
                    x['relation']))[:max_inbound_hits],
            'upstream_preview_truncated':len(reachable)>max_inbound_hits,
            'walk_depth_observed':max_depth_seen,'walk_depth_truncated':truncated,
            'conversion_closure_certified':False})
    # Explicit original name/forward identities; same name is NOT an alias proof.
    # The joint TPI/IPI graph summary intentionally omits the TPI name catalog;
    # source-codeview decoded records are already cached in this opened PDB.
    source_tpi=pdb.tpi()
    catalog=[]
    for index,record in enumerate(source_tpi['records'],source_tpi['first_index']):
        if record.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE) and record.name:
            catalog.append({'type_index':index,'name':record.name,
                            'kind':'0x%04x'%record.kind,'forward':record.forward})
    ambiguous=[]
    for ti in sorted(target_indices):
        matches=[row for row in catalog if row['type_index']==ti]
        if matches:
            row=matches[0]
            related=[v for v in catalog if v['kind']==row['kind'] and v['name']==row['name']]
            if len(related)>1:
                ambiguous.append({'type_index':ti,'name':row['name'],
                                  'name_only_matches':sorted(v['type_index'] for v in related),
                                  'identity_proven':False})
    if ambiguous:holds.add('FORWARD_COMPLETE_NAME_ONLY_ALIAS_NOT_CERTIFIED')
    # Physical symbol/global/module indexes cannot be inferred from the type graph.
    # Run the producer scan, but propagate every hold and retain prefix bounds.
    _require(len(target_indices)<=32,'DEPENDENCY_TARGET_CENSUS_BUDGET')
    census=_census(pdb,target_indices,max_source_bytes,max_symbol_bytes,
                   max_type_bytes,max_symbol_records,max_inbound_hits)
    _require(census['source_sha256']==expected_source_sha256,
             'DEPENDENCY_PRODUCER_CENSUS_SOURCE_MISMATCH')
    holds.update(census['explicit_holds'])
    holds.add('PRODUCER_CENSUS_EXPLICIT_PARTIAL_SCOPE')
    _require(file_sha256(pdb.path)==expected_source_sha256,
             'DEPENDENCY_SOURCE_CHANGED_DURING_SCAN')
    result={'schema':SCHEMA,'status':'HELD_READ_ONLY_PLAN',
         'base_plan_sha256':base.plan_sha256,
         'source_sha256':expected_source_sha256,
         'intent_execution_order':order,
         'declared_intent_dependency_edges':declared_edges,
         'provisional_new_tpi_indices':allocation,
         'referenced_existing_tpi':{k:sorted(v,key=lambda e:(e['type_index'],e['relation']))
                                    for k,v in sorted(existing.items())},
         'graph':{'snapshot_id':snapshot.id,'tpi_records':report['tpi_records'],
                  'ipi_records':report['ipi_records'],'nodes':len(snapshot.nodes),
                  'edges':len(snapshot.edges),
                  'observed_held_edges':sum(e.state!='supported' for e in snapshot.edges),
                  'observed_held_nodes':sum(n.state!='supported' for n in snapshot.nodes),
                  'no_unknown_leaf_closure_claim':True},
         'targets':target_reports,'forward_aliases_name_only':ambiguous,
         'producer_scan':{'status':census['status'],
             'type_graph_id':census['type_graph_id'],
             'match_count':census['match_count'],
             'returned_hits':census['returned_hits'],
             'truncated_hits':census['truncated_hits'],
             'indirect_match_count':census['indirect_match_count'],
             'returned_indirect_hits':census['returned_indirect_hits'],
             'truncated_indirect_hits':census['truncated_indirect_hits'],
             'module_count':census['module_count'],
             'stream_roles':census['stream_roles'],
             'unsupported_symbol_kinds':census['unsupported_symbol_kinds'],
             'whole_pdb_dependency_closure_certified':False},
         'limits':{'max_intents':max_intents,'max_source_bytes':max_source_bytes,
              'max_graph_nodes':max_graph_nodes,'max_graph_edges':max_graph_edges,
              'max_inbound_hits':max_inbound_hits,'max_walk_depth':max_walk_depth,
              'max_symbol_bytes':max_symbol_bytes,'max_type_bytes':max_type_bytes,
              'max_symbol_records':max_symbol_records},
         'explicit_holds':sorted(holds),
         'writer_admission':False,'candidate_publication_authorized':False,
         'complete_dependency_closure_certified':False,
         'native_abi_certified':False,'original_source_unchanged':True}
    raw=_canonical(result)
    result['plan_sha256']=hashlib.sha256(raw).hexdigest()
    return result
