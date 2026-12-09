"""Pass 3c: bounded, source-backed candidate-transaction declaration audit.

This is a PRE-SERIALIZATION diagnostic, not a writer or a commitment protocol.
Index mappings and rebuild declarations are untrusted proposed values. Complete
CodeView reference closure, emitted stream bytes, hash-index rebuilds, GSI/PSI
consistency, round-trip validation and rollback require later independent proof.
"""
from collections import defaultdict
import re

from .errors import PdbError
from .graph_contract import Snapshot, ChangeSet
from .reference_impact import plan_changes

_INDEX_MAX = 0xffffffff
_CANON_INT = re.compile(r'(?:0|[1-9][0-9]*)\Z', re.ASCII)
_TYPE_SPACES = ('tpi', 'ipi')


def _bad(s):
    raise PdbError('REFERENCE_PRECONDITION_' + s)


def _mapping(value, label, *, max_entries):
    if value is None:
        return {}
    if type(value) is not dict or len(value) > max_entries:
        _bad('INVALID_' + label + '_MAP')
    for key in value:
        if type(key) is not str or not key or len(key) > (90 if label == 'DRAFT' else 32):
            _bad('INVALID_' + label + '_KEY')
    return value


def _number(s, label):
    if type(s) is not str or not _CANON_INT.fullmatch(s):
        _bad('NONCANONICAL_' + label)
    val = int(s)
    if val > _INDEX_MAX:
        _bad('OUT_OF_RANGE_' + label)
    return val


def _index(val):
    if type(val) is not int or val < 0x1000 or val > _INDEX_MAX:
        _bad('INVALID_TARGET_TYPE_INDEX')
    return val


def inspect_transaction(pdb, snapshot, changes, *, index_maps=None,
                        stream_rebuilds=None, draft_assignments=None,
                        max_nodes=50000, max_edges=200000):
    """Assess *declared* type-index maps and stream-rebuild obligations.

    No declarations or input bytes are modified. Unrecognized mapping syntax
    raises PdbError rather than being silently coerced; incomplete but properly
    formatted declarations produce explicit block reasons. This API always
    refuses binary serialization and rollback authorization.
    """
    if not isinstance(snapshot, Snapshot) or not isinstance(changes, ChangeSet):
        _bad('INVALID_GRAPH_OR_CHANGESET')
    # Performs the independently verified original-byte readback and existing
    # mutation preflight; malformed/stale source cannot bypass these gates.
    impact = plan_changes(pdb, snapshot, changes,
                          max_nodes=max_nodes, max_edges=max_edges)
    limits = len(snapshot.nodes) + len(changes.intents)
    index_maps = _mapping(index_maps, 'INDEX', max_entries=2)
    stream_rebuilds = _mapping(stream_rebuilds, 'STREAM', max_entries=limits)
    draft_assignments = _mapping(draft_assignments, 'DRAFT', max_entries=limits)
    if any(space not in _TYPE_SPACES for space in index_maps):
        _bad('UNKNOWN_TYPE_INDEX_SPACE')
    if any(type(index_maps[s]) is not dict or len(index_maps[s]) > limits
           for s in index_maps):
        _bad('INVALID_TYPE_INDEX_MAPPING')

    nodes_by_id = {node.id:node for node in snapshot.nodes}
    original = {space:{} for space in _TYPE_SPACES}
    for node in snapshot.nodes:
        loc = node.location
        if loc.space in _TYPE_SPACES:
            if loc.type_index in original[loc.space]:
                _bad('DUPLICATE_SOURCE_TYPE_INDEX')
            original[loc.space][loc.type_index] = node.id

    required = {space:set() for space in _TYPE_SPACES}
    for info in impact['affected_nodes'] + impact['outbound_boundary_nodes']:
        if info['space'] in _TYPE_SPACES and info['type_index'] is not None:
            required[info['space']].add(info['type_index'])
    # Any explicitly modeled incoming/outgoing type operand touching affected
    # records must also be accounted for. Held and unmodeled operands stay holds.
    affected_ids = {n['node_id'] for n in impact['affected_nodes']}
    for edge in snapshot.edges:
        if edge.source_node not in affected_ids and edge.target_node not in affected_ids:
            continue
        if edge.source_node in nodes_by_id:
            loc = nodes_by_id[edge.source_node].location
            if loc.space in _TYPE_SPACES:
                required[loc.space].add(loc.type_index)
        if edge.target_node in nodes_by_id:
            loc = nodes_by_id[edge.target_node].location
            if loc.space in _TYPE_SPACES:
                required[loc.space].add(loc.type_index)

    declared = {space:{} for space in _TYPE_SPACES}
    problems = set(impact['fatal_reasons'])
    for space, mapping in index_maps.items():
        for source_text, target in mapping.items():
            src = _number(source_text, 'TYPE_INDEX_KEY')
            if src < 0x1000:
                _bad('PRIMITIVE_SOURCE_TYPE_INDEX')
            dst = _index(target)
            if src not in original[space]:
                problems.add('INDEX_MAP_UNKNOWN_SOURCE:' + space + ':' + str(src))
            declared[space][src] = dst

    missing={space:sorted(required[space] - set(declared[space]))
             for space in _TYPE_SPACES}
    for space in _TYPE_SPACES:
        if missing[space]:
            problems.add('MISSING_REQUIRED_INDEX_MAP:' + space)

    # Collision test considers the *entire observed original index universe*;
    # an unchanged source record implicitly keeps its index, so an edited record
    # cannot steal that value even when the user declares only a partial map.
    collisions=[]
    for space in _TYPE_SPACES:
        reverse = defaultdict(list)
        for src in original[space]:
            reverse[declared[space].get(src, src)].append(src)
        for dest, sources in sorted(reverse.items()):
            if len(sources)>1:
                collisions.append({'space':space,'target_index':dest,
                                   'original_indices':sorted(sources)})
    if collisions:
        problems.add('TYPE_INDEX_COLLISION_WITH_OBSERVED_SOURCE')

    required_streams = set(impact['affected_streams'])
    declared_streams={}
    for source_text, mode in stream_rebuilds.items():
        src = _number(source_text, 'STREAM_KEY')
        if type(mode) is not str or mode not in ('rebuild','preserve'):
            _bad('INVALID_STREAM_REBUILD_MODE')
        declared_streams[src] = mode
        if src not in required_streams:
            problems.add('STREAM_DECLARATION_OUTSIDE_OBSERVED_IMPACT:' + str(src))
        if src in required_streams and mode!='rebuild':
            problems.add('IMPACTED_STREAM_CANNOT_BE_PRESERVED:' + str(src))
    missing_streams=sorted(s for s in required_streams
                           if declared_streams.get(s)!='rebuild')
    if missing_streams:
        problems.add('MISSING_REQUIRED_STREAM_REBUILD')

    draft_specs={}
    known_drafts=set(impact['draft_node_ids'])
    for draft_id, spec in draft_assignments.items():
        if draft_id not in known_drafts:
            problems.add('UNKNOWN_DRAFT_ID')
            continue
        if type(spec) is not dict or set(spec)!=set(('space','type_index')):
            _bad('INVALID_DRAFT_SPECIFICATION')
        if spec['space'] not in _TYPE_SPACES:
            _bad('UNSUPPORTED_DRAFT_INDEX_SPACE')
        type_idx=_index(spec['type_index'])
        draft_specs[draft_id]={'space':spec['space'], 'type_index':type_idx}
    missing_drafts=sorted(known_drafts-set(draft_specs))
    if missing_drafts:
        problems.add('DRAFT_INDEX_NOT_ASSIGNED')
    for draft_id, spec in draft_specs.items():
        if spec['type_index'] in set(declared[spec['space']].values()) | set(original[spec['space']]):
            # If a known old record explicitly vacates its original slot, that
            # original numeric value can be reused only after complete closure;
            # do not assume such proof in Pass 3c.
            problems.add('DRAFT_INDEX_OCCUPIED_OR_UNPROVEN')
        if sum(1 for d in draft_specs.values() if d==spec)>1:
            problems.add('DRAFT_INDEX_COLLISION')

    global_barriers = {
        'COMPLETE_CROSS_STREAM_REFERENCE_CLOSURE_NOT_PROVEN',
        'UNMODELED_GSI_PSI_AND_SYMBOL_FAMILIES',
        'EMITTED_CANDIDATE_RECORD_BYTES_NOT_AVAILABLE',
        'SERIALIZED_INDEX_HASH_AND_STREAM_REBUILD_NOT_VERIFIED',
        'INDEPENDENT_POST_SERIALIZATION_READBACK_REQUIRED',
        'ATOMIC_COMMIT_AND_ROLLBACK_NOT_IMPLEMENTED',
    }
    if impact['global_held_node_count'] or impact['global_held_edge_count']:
        global_barriers.add('UNRESOLVED_SOURCE_GRAPH_HOLDS')
    if impact['unmodeled_namespaces']:
        global_barriers.add('UNMODELED_GRAPH_NAMESPACES')
    # The first Boolean is about completeness of *declarations* for observed
    # relationships only. Never present it as proof of mutation correctness.
    declarations_complete=(bool(impact['valid_for_graph_planning']) and
        not problems and all(not x for x in missing.values()) and
        not missing_streams and not missing_drafts)
    return {
        'schema':'workbench.reference_transaction_preconditions.v1',
        'source_sha256':impact['source_sha256'],
        'snapshot_id':snapshot.id,
        'changeset_id':changes.id,
        'graph_integrity':impact['graph_integrity'],
        'valid_for_graph_planning':impact['valid_for_graph_planning'],
        'declarations_cover_observed_impact':declarations_complete,
        'source_graph_holds':{'nodes':impact['global_held_node_count'],
                              'edges':impact['global_held_edge_count']},
        'required_type_index_slots':{s:sorted(required[s]) for s in _TYPE_SPACES},
        'declared_type_index_maps':{s:{str(k):v for k,v in sorted(declared[s].items())}
                                    for s in _TYPE_SPACES},
        'missing_type_index_slots':missing,
        'index_collisions':collisions,
        'required_stream_rebuilds':sorted(required_streams),
        'declared_stream_rebuilds':{str(k):v for k,v in sorted(declared_streams.items())},
        'missing_stream_rebuilds':missing_streams,
        'draft_assignments':{k:draft_specs[k] for k in sorted(draft_specs)},
        'missing_draft_assignments':missing_drafts,
        'observed_streams':sorted({n.location.stream for n in snapshot.nodes
                                   if n.location.stream is not None}),
        'reported_affected_streams':impact['affected_streams'],
        'local_declaration_blockers':sorted(problems),
        'independent_proof_barriers':sorted(global_barriers),
        'required_followup_validation':[
            'complete CodeView edge/hold closure including GSI and PSI',
            'source-to-candidate type index maps and changed slot readback',
            'old/new per-stream content hashes and sparse index regeneration',
            'module symbol and public index consistency after serialization',
            'independent readback of candidate MSF/PDB and writer rollback test'],
        'candidate_bytes_verified':False,
        'complete_dependency_closure_certified':False,
        'preconditions_fully_satisfied':False,
        'serializer_eligible':False,
        'write_authorized':False,
        'atomic_commit_verified':False,
        'rollback_implemented':False,
        'scope':'observed map and rebuild declarations only; no binary edit authority',
    }
