"""EXPERIMENTAL read-only observed-TPI inbound dependency report for UDT size changes.

This deliberately cannot prove complete MSF/CodeView producer reference closure;
IPI, DBI, module/global symbols and application ABI remain separate holds.
The report never grants write authorization. Candidate writer has independent gates.
"""
from collections import Counter
import hashlib
from .util import file_sha256
from .errors import PdbError
from .typed_source_differential import inspect_source_udt


def inspect_udt_resize_impact(pdb, *, type_index, name, max_nodes=50000,
                              max_edges=200000, max_report_edges=256):
    if (type(type_index) is not int or type_index<0x1000 or type(name) is not str or
            not name or any(type(x) is not int or x<1 for x in
                (max_nodes,max_edges,max_report_edges))):
        raise PdbError('UDT_RESIZE_IMPACT_BAD_REQUEST_OR_BUDGET')
    original=inspect_source_udt(pdb.tpi()['records'],type_index)
    if original['name']!=name:
        raise PdbError('UDT_RESIZE_IMPACT_OWNER_NAME_MISMATCH')
    graph,_=pdb.reference_graph_tpi()
    if len(graph.nodes)>max_nodes or len(graph.edges)>max_edges:
        raise PdbError('UDT_RESIZE_IMPACT_RESOURCE_BUDGET_EXCEEDED')
    validated=pdb.validate_reference_graph(graph)
    sha=validated['source_sha256']
    if sha!=file_sha256(pdb.path):
        raise PdbError('UDT_RESIZE_IMPACT_SOURCE_SHA_MISMATCH')
    targets=[n for n in graph.nodes if n.location.space=='tpi' and
             n.location.type_index==type_index]
    if len(targets)!=1:
        raise PdbError('UDT_RESIZE_IMPACT_AMBIGUOUS_TARGET')
    target=targets[0]
    nodes={n.id:n for n in graph.nodes}
    inbound=sorted((e for e in graph.edges if e.target_node==target.id),
                   key=lambda e:(e.relation,e.source_node,e.id))
    types=Counter(e.relation for e in inbound)
    typed=[]
    for edge in inbound[:max_report_edges]:
        source=nodes.get(edge.source_node)
        typed.append({'relation':edge.relation,'state':edge.state,
                      'source_type_index':source.location.type_index if source else None,
                      'source_stream':source.location.stream if source else None})
    forwards=sorted(r.index for r in pdb.tpi()['records'] if r.forward and
                    r.name==name and r.index!=type_index)
    # Held unknown edges elsewhere may conceal further links. This report
    # is an observed TPI lower bound, never a full absence certificate.
    leaf=not inbound and not forwards
    return {'status':'observed_tpi_leaf' if leaf else 'observed_dependencies_or_aliases',
            'source_sha256':sha,'type_index':type_index,'name':name,
            'original_size':original['size'],'field_list_index':original['field_list_index'],
            'original_layout_evidence':original,
            'observed_inbound_count':len(inbound),
            'observed_inbound_relations':dict(sorted(types.items())),
            'inbound_preview':typed,'inbound_preview_truncated':len(inbound)>len(typed),
            'same_name_forward_indices':forwards,
            'observed_tpi_leaf':leaf,
            'global_graph_hold_count':len(graph.holds),
            'tpi_graph_validated':True,
            'whole_pdb_dependency_closure_certified':False,
            'ipi_symbol_and_producer_references_certified':False,
            'native_abi_certified':False,
            'write_authorized':False,
            'purpose':'observed TPI dependency planning; not an authorization or proof of absent cross-stream references'}
