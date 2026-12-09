"""Pass 3b: source-verified, fail-closed *observed* transaction-impact analysis.

This reports bounded dependency consequences of graph edit INTENTS. It cannot
perform transactions, certify unmodeled CodeView references, rebuild indexes,
or authorize writing any PDB. All source bytes remain immutable.
"""
from collections import defaultdict, deque

from .errors import PdbError
from .graph_contract import ChangeSet, Snapshot, preflight
from .reference_validator import validate_snapshot

_MAX_NODES = 50000
_MAX_EDGES = 200000


def _error(reason):
    raise PdbError('REFERENCE_IMPACT_' + reason)


def plan_changes(pdb, snapshot, changes, *, max_nodes=_MAX_NODES,
                 max_edges=_MAX_EDGES):
    """Return deterministic source-backed impact/closure diagnostics.

    First perform independent PDB-byte readback. Traverse only supported
    explicitly modeled links. Count and disclose held/unknown boundaries.
    Never claim whole-PDB closure or authorize emission/commit/rollback.
    """
    if not isinstance(snapshot, Snapshot) or not isinstance(changes, ChangeSet):
        _error('INVALID_INPUT_CONTRACT')
    if not all(type(x) is int and x > 0 for x in (max_nodes,max_edges)):
        _error('INVALID_RESOURCE_BUDGET')
    if len(snapshot.nodes)>max_nodes or len(snapshot.edges)>max_edges:
        _error('RESOURCE_BUDGET_EXCEEDED')
    verified = validate_snapshot(pdb, snapshot)
    original = preflight(snapshot, changes)
    nodes = {n.id:n for n in snapshot.nodes}
    edges = {e.id:e for e in snapshot.edges}
    evidence = {e.id:e for e in snapshot.evidence}
    reverse = defaultdict(list)
    outgoing = defaultdict(list)
    held_edges = defaultdict(list)
    for edge in snapshot.edges:
        outgoing[edge.source_node].append(edge)
        if edge.state == 'supported' and edge.target_node is not None:
            reverse[edge.target_node].append(edge)
        else:
            held_edges[edge.source_node].append(edge)
            if edge.target_node is not None:
                held_edges[edge.target_node].append(edge)

    seeds=set(); issues=set(original.reasons)
    affected_streams=set(original.affected_streams)
    operation_types=set()
    proposed_spaces=set()
    for intent in changes.intents:
        operation_types.add(intent.operation)
        if intent.operation=='add_node':
            # Existing raw bytes cannot certify a new, not-yet-serialized record.
            issues.add('NEW_RECORD_NOT_SOURCE_BACKED')
            space=intent.payload.get('target_space')
            if isinstance(space,str):proposed_spaces.add(space)
            if space in ('tpi','ipi'):
                affected_streams.add(2 if space=='tpi' else 4)
            else:
                issues.add('NEW_SYMBOL_STREAM_ALLOCATION_UNKNOWN')
            continue
        if intent.operation=='add_edge':
            src=nodes.get(intent.payload.get('source_node'))
            dst=nodes.get(intent.payload.get('target_node'))
            if src is not None:
                seeds.add(src.id)
                if not set(intent.evidence_ids).intersection(src.evidence_ids):
                    issues.add('INTENT_EVIDENCE_NOT_ANCHORED_TO_SOURCE_NODE')
            if dst is not None:
                seeds.add(dst.id)
                if dst.state!='supported':issues.add('TARGET_UNSUPPORTED_OR_HELD')
            continue
        if intent.operation in ('replace_node','remove_node'):
            subject=nodes.get(intent.subject_id)
            if subject is not None:
                seeds.add(subject.id)
                if not set(intent.evidence_ids).intersection(subject.evidence_ids):
                    issues.add('INTENT_EVIDENCE_NOT_ANCHORED_TO_NODE')
                if intent.operation=='remove_node' and reverse[subject.id]:
                    issues.add('INBOUND_REFERENCES_REQUIRE_REMAP')
                if intent.operation=='remove_node' and outgoing[subject.id]:
                    issues.add('OUTBOUND_REFERENCES_REQUIRE_RECONCILIATION')
        else:
            subject=edges.get(intent.subject_id)
            if subject is not None:
                seeds.add(subject.source_node)
                if subject.target_node is not None:seeds.add(subject.target_node)
                if not set(intent.evidence_ids).intersection(subject.evidence_ids):
                    issues.add('INTENT_EVIDENCE_NOT_ANCHORED_TO_EDGE')
                if intent.operation=='retarget_edge':
                    new=nodes.get(intent.payload.get('target_node'))
                    if new is not None:
                        seeds.add(new.id)
                        if new.state!='supported':issues.add('TARGET_UNSUPPORTED_OR_HELD')

    # The affected set is reverse-reachable from changed nodes: callers and
    # owners that depend on changed definitions. Outbound references of each
    # affected node form an observed boundary, not a completeness certificate.
    affected=set(seeds)
    queue=deque(sorted(seeds))
    inbound_ids=set()
    while queue:
        target=queue.popleft()
        for e in sorted(reverse[target],key=lambda x:x.id):
            inbound_ids.add(e.id)
            if e.source_node not in affected:
                affected.add(e.source_node)
                if len(affected)>max_nodes:
                    _error('TRAVERSAL_RESOURCE_BUDGET_EXCEEDED')
                queue.append(e.source_node)

    outgoing_ids=set()
    boundary_ids=set()
    local_held_ids=set()
    for nid in sorted(affected):
        n=nodes[nid]
        if n.location.stream is not None: affected_streams.add(n.location.stream)
        if n.state!='supported':
            issues.add('PARTIAL_OR_HELD_AFFECTED_NODE')
        for edge in outgoing[nid]:
            outgoing_ids.add(edge.id)
            if edge.target_node is not None and edge.target_node not in affected:
                boundary_ids.add(edge.target_node)
            if edge.state!='supported': local_held_ids.add(edge.id)
        for edge in held_edges[nid]:local_held_ids.add(edge.id)
    if local_held_ids:
        issues.add('LOCAL_HELD_OR_UNRESOLVED_REFERENCE')
    if snapshot.holds:
        issues.add('GLOBAL_UNRESOLVED_REFERENCE_HOLDS')

    # Sparse graph coverage does not prove no cross-stream owner/index uses.
    modeled={n.location.space for n in snapshot.nodes}
    missing=set(('tpi','ipi','global_symbol','module_symbol','public_index'))-modeled
    if 'public_index' not in modeled:
        issues.add('GSI_PSI_PUBLIC_INDEX_NOT_MODELED')
    if missing: issues.add('UNMODELED_REFERENCE_NAMESPACES')
    issues.add('INDEX_HASH_REBUILD_NOT_VERIFIED')
    issues.add('TRANSACTIONAL_ROLLBACK_NOT_IMPLEMENTED')
    issues.add('FULL_REFERENCE_CLOSURE_NOT_CERTIFIED')
    invalidations=set(original.invalidation_domains)
    if 'tpi' in modeled or 'ipi' in modeled:
        invalidations.add('TYPE_INDEX_AND_HASH_METADATA_RECHECK_REQUIRED')
    if modeled & {'module_symbol','global_symbol','raw_stream'}:
        invalidations.add('DBI_GSI_PSI_MODULE_ASSOCIATION_RECHECK_REQUIRED')

    def positions(ids):
        return [dict(node_id=nid,space=nodes[nid].location.space,
                     stream=nodes[nid].location.stream,
                     type_index=nodes[nid].location.type_index,
                     module_index=nodes[nid].location.module)
                for nid in sorted(ids)]

    # Reasons contain both definitive local planning errors and explicit
    # global uncertainty. Only local preflight errors gate graph-only planning.
    fatal = {r for r in issues if r in set(original.reasons) or
             r.startswith('INTENT_EVIDENCE_') or r == 'TARGET_UNSUPPORTED_OR_HELD'}
    return {
        'status':'blocked_graph_planning' if fatal else 'bounded_impact_with_holds',
        'source_sha256':verified['source_sha256'],
        'snapshot_id':snapshot.id,
        'changeset_id':changes.id,
        'graph_integrity':verified['status'],
        'valid_for_graph_planning':not fatal,
        'dependency_closure_certified':False,
        'emission_authorized':False,
        'write_authorized':False,
        'rollback_required':True,
        'rollback_implemented':False,
        'operations':sorted(operation_types),
        'planned_new_node_spaces':sorted(proposed_spaces),
        'reasons':sorted(issues),
        'fatal_reasons':sorted(fatal),
        'seed_nodes':positions(seeds),
        'reverse_dependency_nodes':positions(affected-seeds),
        'affected_nodes':positions(affected),
        'affected_streams':sorted(affected_streams),
        'inbound_edge_ids':sorted(inbound_ids),
        'outbound_edge_ids':sorted(outgoing_ids),
        'outbound_boundary_nodes':positions(boundary_ids),
        'locally_held_edge_ids':sorted(local_held_ids),
        'global_held_node_count':verified['held_nodes'],
        'global_held_edge_count':verified['held_edges'],
        'unmodeled_namespaces':sorted(missing),
        'invalidation_domains':sorted(invalidations),
        'draft_node_ids':sorted(original.draft_node_ids),
        'scope':'bounded observed dependencies only; no complete closure, write or rollback authorization'
    }
