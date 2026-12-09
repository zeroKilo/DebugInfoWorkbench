"""EXPERIMENTAL read-only source-pinned TPI reverse dependency path classifier.

An observed pointer indirection is not a whole-PDB absence certificate. This
adapter deliberately refuses to grant write authority or infer native ABI from
CodeView edge kinds; unknown/held geometry remains visible and bounded.
"""
from collections import Counter, defaultdict, deque
import struct

from .errors import PdbError
from .udt_resize_impact import inspect_udt_resize_impact


_STORAGE = frozenset(('field_member', 'field_base', 'array_element'))
_POINTER = 'pointer_referent'
_TRANSPARENT = frozenset(('modifier_referent', 'udt_fieldlist_index',
                          'field_continuation'))
_NONINSTANCE = frozenset(('field_nested_type', 'field_static_member', 'enum_underlying_index',
                           'array_index'))
_SIGNATURE = frozenset(('argument', 'procedure_return', 'procedure_arguments',
                        'method_owner', 'method_this', 'method_arguments',
                        'field_vfunctab', 'field_virtual_base',
                        'field_indirect_virtual_base', 'field_virtual_base_pointer'))


def _category(edge, source_node, raw_records):
    """Classify *record geometry* only. Do not infer native source semantics."""
    if edge.state != 'supported' or edge.semantic_only:
        return 'unresolved'
    if edge.relation == _POINTER:
        # For x64 Windows the *declared* pointer width must actually be 8.
        # Recognize plain mode only; references/member pointers remain ABI holds.
        ti = source_node.location.type_index
        r = raw_records.get(ti)
        if r is None or r.kind != 0x1002 or len(r.payload) != 8:
            return 'unresolved'
        attribute = struct.unpack_from('<I', r.payload, 4)[0]
        width = (attribute >> 13) & 0x3f
        mode = (attribute >> 5) & 7
        return 'pointer_indirection' if width == 8 and mode == 0 else 'unresolved'
    if edge.relation in _STORAGE:
        return 'value_storage'
    if edge.relation in _TRANSPARENT:
        return 'transparent'
    if edge.relation in _NONINSTANCE:
        return 'metadata_reference'
    if edge.relation in _SIGNATURE:
        return 'signature_unproven'
    return 'unresolved'


def inspect_udt_resize_dependency_paths(pdb, *, type_index, name,
                                        max_nodes=50000, max_edges=200000,
                                        max_states=20000, max_depth=20,
                                        max_report_paths=128):
    """Classify observed reverse TPI routes with a strict traversal budget.

    A route passing through LF_POINTER *before* any value-storage edge is
    pointer-indirected for this original type. An LF_MEMBER, LF_BCLASS, or
    LF_ARRAY edge encountered first is size-sensitive. Other source symbols,
    IPI/DBI streams, native ABI and unparsed leaves are NOT certified.
    """
    if any(type(x) is not int or x < 1 for x in
           (max_states, max_depth, max_report_paths)):
        raise PdbError('UDT_DEPENDENCY_PATHS_INVALID_BUDGET')
    if max_depth > 256 or max_states > 200000 or max_report_paths > 4096:
        raise PdbError('UDT_DEPENDENCY_PATHS_UNBOUNDED_BUDGET')
    base = inspect_udt_resize_impact(pdb, type_index=type_index, name=name,
                                    max_nodes=max_nodes, max_edges=max_edges,
                                    max_report_edges=min(max_report_paths,256))
    graph, _ = pdb.reference_graph_tpi()
    nodes = {n.id: n for n in graph.nodes}
    targets = [n for n in graph.nodes if n.location.space == 'tpi' and
               n.location.type_index == type_index]
    if len(targets) != 1:
        raise PdbError('UDT_DEPENDENCY_PATHS_AMBIGUOUS_TARGET')
    reverse = defaultdict(list)
    for e in graph.edges:
        if e.target_node is not None:
            reverse[e.target_node].append(e)
    for rows in reverse.values():
        rows.sort(key=lambda e:(nodes[e.source_node].location.type_index,
                                e.relation,e.id))
    raw_records = {r.index:r for r in pdb.tpi()['records']}
    start = targets[0].id
    # Paths are evidence examples, not an enumeration of every possible source
    # language use. Deduplicate states by physical node + impact semantics.
    queue = deque([(start, False, False, False, 0, (type_index,), ())])
    visited = set()
    samples = []
    states = Counter()
    terminal_count = 0
    direct = Counter()
    for edge in reverse[start]:
        direct[_category(edge,nodes[edge.source_node],raw_records)] += 1
    while queue:
        node_id, pointer, storage, unknown, depth, path, relations = queue.popleft()
        key = (node_id, pointer, storage, unknown)
        if key in visited:
            continue
        visited.add(key)
        if len(visited) > max_states:
            raise PdbError('UDT_DEPENDENCY_PATHS_STATE_BUDGET_EXCEEDED')
        parents = reverse.get(node_id, ())
        if not parents or depth >= max_depth:
            terminal_count += 1
            if depth >= max_depth and parents:
                unknown = True
            category = ('value_storage' if storage else
                        'unresolved' if unknown else
                        'pointer_indirection' if pointer else
                        'metadata_only' if depth else 'no_observed_inbound')
            states[category] += 1
            if len(samples) < max_report_paths:
                samples.append({'type_indices_target_to_source':list(path),
                                'relations_target_to_source':list(relations),
                                'classification':category,
                                'truncated_by_depth':bool(depth>=max_depth and parents)})
            continue
        for e in parents:
            parent = nodes[e.source_node]
            kind = _category(e,parent,raw_records)
            # A pointer encountered on the way *out* from a target protects
            # only subsequent storage usage; it cannot erase a prior by-value
            # dependency on the same route.
            pointer2 = pointer or kind == 'pointer_indirection'
            storage2 = storage or (kind == 'value_storage' and not pointer)
            unknown2 = unknown or kind in ('unresolved','signature_unproven')
            queue.append((parent.id,pointer2,storage2,unknown2,depth+1,
                          path+(parent.location.type_index,),relations+(e.relation,)))
    if not terminal_count:
        raise PdbError('UDT_DEPENDENCY_PATHS_EMPTY_TRAVERSAL')
    # Forward aliases remain an explicit hold even if other sampled paths
    # are only pointer-indirected.
    if base['same_name_forward_indices']:
        states['forward_alias_hold'] = len(base['same_name_forward_indices'])
    impact = ('observed_value_storage' if states['value_storage'] else
              'observed_unresolved' if (states['unresolved'] or states['forward_alias_hold']) else
              'observed_pointer_only' if states['pointer_indirection'] and not states['metadata_only'] else
              'observed_metadata_or_pointer' if states['metadata_only'] else
              'no_observed_inbound')
    return {
        'status':'read_only_dependency_classification',
        'source_sha256':base['source_sha256'],
        'type_index':type_index,'name':name,
        'original_size':base['original_size'],
        'observed_inbound_count':base['observed_inbound_count'],
        'observed_direct_categories':dict(sorted(direct.items())),
        'observed_reverse_state_categories':dict(sorted(states.items())),
        'observed_route_state_count':terminal_count,
        'analyzed_state_count':len(visited),
        'path_samples':samples,
        'path_samples_truncated':terminal_count>len(samples),
        'same_name_forward_indices':base['same_name_forward_indices'],
        'global_graph_hold_count':base['global_graph_hold_count'],
        'observed_impact_classification':impact,
        'pointer_storage_width_verified_on_observed_plain_pointer_edges': True,
        'full_tpi_dependency_closure_certified':False,
        'ipi_symbol_and_producer_references_certified':False,
        'native_abi_certified':False,
        'write_authorized':False,
        'scope':'bounded observed TPI graph routes only; no cross-stream or native ABI proof',
    }
