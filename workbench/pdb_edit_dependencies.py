"""Profile-independent, read-only dependency inventory for existing PDB types.

Physical references are observations, not permission to change native layouts.
Unknown leaves, incomplete field lists and name-only aliases remain held.
"""
from collections import defaultdict, deque
from pathlib import Path
import struct

from . import codeview
from .dependencies import _dependency_order
from .errors import PdbError
from .graph_contract import hashed
from .pdb import PDB
from .util import file_sha256

_AGGREGATES = {codeview.LF_STRUCTURE, codeview.LF_CLASS, codeview.LF_UNION}
_STORAGE = {'field_member', 'field_base', 'udt_fieldlist_index',
            'modifier_referent', 'array_element', 'field_continuation',
            'field_virtual_base', 'field_indirect_virtual_base'}
_COMPLEX = _STORAGE - {'field_member', 'udt_fieldlist_index'}


def _fail(reason):
    raise PdbError('PDB_EDIT_DEPENDENCY_' + reason)

def _alias_candidate_walk(records, inbound, identities, by_index, strict_seen):
    """Explore potential paths without converting name matches into identities.

    This is a separate, entirely held graph. Expand a name group at most once,
    and visit each physical record at most once even when alias paths converge.
    No inferred size changes or ordering of edits is returned.
    """
    seen = set(strict_seen)
    pending = deque(sorted(strict_seen))
    expanded = set()
    groups = []
    refs = []
    while pending:
        target = pending.popleft()
        record = records[target]
        if record.kind in _AGGREGATES and not record.forward and record.name:
            key = (record.kind, record.name)
            if key not in expanded:
                expanded.add(key)
                forward = sorted(i for i in identities[key] if records[i].forward)
                if forward:
                    groups.append({'exact_name': key[1], 'kind': key[0],
                        'complete_indices': sorted(i for i in identities[key] if not records[i].forward),
                        'forward_indices': forward, 'identity_proven': False})
                    for i in forward:
                        if i not in seen:
                            seen.add(i)
                            pending.append(i)
        # The strict walk has already processed its storage edges. These
        # observations concern additional paths reached via held name matches.
        if target in strict_seen:
            continue
        for src, relation, offset in inbound[target]:
            refs.append({'referenced_index': target, 'referencing_index': src,
                         'relation': relation, 'record_byte_offset': offset,
                         'record_sha256': by_index[src].raw_sha256,
                         'storage_path': relation in _STORAGE})
            if relation in _STORAGE and src not in seen:
                seen.add(src)
                pending.append(src)
    return {'status': 'HELD_NAME_ONLY_PATHS', 'identity_proven': False,
            'expanded_name_groups': groups, 'additional_physical_references': refs,
            'possible_additional_aggregates': [{'index': i, 'name': records[i].name,
                'record_sha256': by_index[i].raw_sha256} for i in sorted(seen - strict_seen)
                if records[i].kind in _AGGREGATES and not records[i].forward]}

def _inventory(records, graph, summary, root):
    """Project validated physical TPI slots into a reverse storage walk."""
    nodes = {n.id: n for n in graph.nodes}
    by_index = {n.location.type_index: n for n in graph.nodes}
    if len(by_index) != len(records) or set(by_index) != set(records):
        _fail('RECORD_CENSUS_MISMATCH')
    inbound = defaultdict(list)
    owners = defaultdict(set)
    for edge in graph.edges:
        if edge.semantic_only or edge.state != 'supported' or edge.target_node is None:
            continue
        src = nodes[edge.source_node].location.type_index
        dst = nodes[edge.target_node].location.type_index
        if edge.relation == 'udt_fieldlist_index':
            if records[dst].kind != 0x1203:
                _fail('WRONG_FIELDLIST_KIND')
            owners[dst].add(src)
        inbound[dst].append((src, edge.relation, edge.field_offset))
    for edges in inbound.values():
        edges.sort()
    holds = set()
    # Unknown records anywhere may contain unobserved incoming references.
    if summary['counts'].get('deferred_leaf_records', 0):
        holds.add('UNKNOWN_TPI_LEAVES')
    if summary['counts'].get('fieldlist_unparsed_records', 0):
        holds.add('PARTIALLY_DECODED_FIELDLISTS')
    holds.add('IPI_SYMBOL_PRODUCER_AND_ABI_CLOSURE_NOT_CERTIFIED')
    incomplete = {row['type_index']: row['unparsed_reason'] for row in summary['fieldlist_catalog']
                  if row['unparsed_reason']}
    hold_reasons = {h.id: h.reason for h in graph.holds}
    for i, node in by_index.items():
        if node.state == 'held':
            incomplete[i] = hold_reasons[node.hold_id]
    seen = {root}
    pending = deque([root])
    storage = []
    other = []
    direct = []
    dependencies = {root: set()}
    while pending:
        target = pending.popleft()
        for src, relation, offset in inbound[target]:
            item = {'referenced_index': target, 'referencing_index': src,
                    'relation': relation, 'record_byte_offset': offset,
                    'record_sha256': by_index[src].raw_sha256}
            if relation not in _STORAGE:
                if relation == 'pointer_referent':
                    # CodeView pointer modes 0,1,4 are ordinary pointers or
                    # references. Member pointers and unknown modes stay held.
                    mode = (struct.unpack_from('<I', records[src].payload, 4)[0] >> 5) & 7
                    item['classification'] = 'pointer_boundary' if mode in (0, 1, 4) else 'held_pointer_mode'
                    if item['classification'] != 'pointer_boundary':
                        holds.add('UNSUPPORTED_POINTER_MODE')
                    member_lists = {fl for fl, rel, _ in inbound[src] if rel == 'field_member'}
                    if any(len(owners[fl]) != 1 for fl in member_lists):
                        holds.add('AMBIGUOUS_OR_UNOWNED_POINTER_FIELDLIST')
                    item['direct_member_owners'] = sorted({owner for fl in member_lists
                        if len(owners[fl]) == 1 for owner in owners[fl]
                        if records[owner].kind in _AGGREGATES})
                else:
                    item['classification'] = 'held_other_reference'
                    holds.add('OTHER_REFERENCE_REQUIRES_REVIEW')
                other.append(item)
                continue
            item['classification'] = 'observed_storage_path'
            if relation in _COMPLEX:
                item['classification'] = 'held_complex_storage_path'
                holds.add('COMPLEX_STORAGE_PATH_REQUIRES_LAYOUT_EVIDENCE')
            if relation in ('field_member', 'field_base', 'field_virtual_base', 'field_indirect_virtual_base'):
                if len(owners[src]) != 1 or any(records[i].kind not in _AGGREGATES for i in owners[src]):
                    holds.add('AMBIGUOUS_OR_UNOWNED_FIELDLIST')
                    item['classification'] = 'held_fieldlist_ownership'
                if (relation == 'field_member' and records[target].kind in _AGGREGATES
                        and len(owners[src]) == 1):
                    for owner in sorted(owners[src]):
                        if records[owner].kind not in _AGGREGATES:
                            continue
                        direct.append({'from': target, 'to': owner,
                            'owner_fieldlist_index': src, 'record_byte_offset': offset})
            storage.append(item)
            dependencies.setdefault(src, set()).add(target)
            if src not in seen:
                seen.add(src)
                pending.append(src)
    order, blocked = _dependency_order(dependencies)
    if blocked:
        holds.add('STORAGE_DEPENDENCY_CYCLE')
    impacted = {i for i in seen if records[i].kind in _AGGREGATES and not records[i].forward}
    if any(rel == 'field_continuation' for i in impacted
           for _, rel, _ in inbound.get(records[i].field_list, ())):
        holds.add('SHARED_CONTINUATION_TARGET')
    # Name equality alone (even a single matching forward) is not physical
    # identity. Keep candidate evidence separate from the storage walk.
    identities = defaultdict(list)
    for i, record in records.items():
        if record.kind in _AGGREGATES and record.name:
            identities[(record.kind, record.name)].append(i)
    aliases = []
    groups = {(records[i].kind, records[i].name) for i in impacted if records[i].name}
    for key in sorted(groups):
        indices = identities[key]
        forwards = [i for i in sorted(indices) if records[i].forward]
        if not forwards:
            continue
        aliases.append({'exact_name': key[1], 'kind': key[0],
            'complete_candidates': [{'index': i, 'record_sha256': by_index[i].raw_sha256,
                                     'observed_storage_reachable': i in impacted}
                                    for i in sorted(indices) if not records[i].forward],
            'forward_candidates': [{'index': i, 'record_sha256': by_index[i].raw_sha256,
                                    'observed_inbound_count': len(inbound[i])} for i in forwards],
            'identity_proven': False})
    if aliases:
        holds.add('FORWARD_NAME_CANDIDATES_NOT_PROVEN')
    return {'root_index': root, 'root_name': records[root].name,
        'root_record_sha256': by_index[root].raw_sha256,
        'observed_aggregate_indices': sorted(impacted),
        'observed_aggregate_order': [i for i in order if i in impacted],
        'blocked_record_indices': blocked,
        'aggregate_records': [{'index': i, 'name': records[i].name, 'size': records[i].size,
                              'record_sha256': by_index[i].raw_sha256} for i in sorted(impacted)],
        'storage_reference_paths': storage, 'other_inbound_references': other,
        'direct_member_owner_edges': sorted(direct, key=lambda x: (x['from'], x['to'], x['record_byte_offset'])),
        'forward_name_candidates': aliases,
        'held_forward_candidate_analysis': _alias_candidate_walk(records, inbound, identities, by_index, seen)
            if aliases else None, 'explicit_holds': sorted(holds),
        'tpi_record_count': len(records), 'graph_edge_count': len(graph.edges),
        'reader_counts': dict(summary['counts']),
        'unresolved_tpi_records': [{'index': i, 'record_sha256': by_index[i].raw_sha256,
                                   'reason': incomplete[i]} for i in sorted(incomplete)],
        'graph_snapshot_id': graph.id, 'write_authorized': False,
        'complete_dependency_closure_certified': False, 'native_abi_certified': False,
        'candidate_bytes_generated': False}

def inspect_dependencies(source, *, expected_source_sha256, type_index,
                         max_source_bytes=256*1024*1024, max_records=200000,
                         max_edges=1000000):
    """Discover observed storage paths from one complete aggregate, no shape selector.

    Reopen the pinned source rather than relying on a caller's cached PDB reader.
    Limits bound source bytes and record count before graph creation; the edge
    count is checked after the existing graph reader constructs its snapshot.
    """
    if not hashed(expected_source_sha256):
        _fail('SOURCE_HASH_PIN_REQUIRED')
    if type(type_index) is not int or type_index < 0x1000:
        _fail('INVALID_TYPE_INDEX')
    if any(type(n) is not int or n <= 0 for n in (max_source_bytes, max_records, max_edges)):
        _fail('INVALID_RESOURCE_LIMIT')
    source = Path(source).resolve(strict=True)
    if source.stat().st_size > max_source_bytes:
        _fail('SOURCE_BYTE_BUDGET')
    if file_sha256(source) != expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    with PDB(source) as pdb:
        if len(pdb.msf.streams) <= 2 or pdb.msf.streams[2] is None:
            _fail('TPI_HEADER')
        if pdb.msf.streams[2][0] > max_source_bytes:
            _fail('TPI_BYTE_BUDGET')
        if pdb.msf.stream_size(2) < 56:
            _fail('TPI_HEADER')
        raw = pdb.msf.read_stream_range(2, 0, 56)
        first, end = struct.unpack_from('<II', raw, 8)
        if end < first or end - first > max_records:
            _fail('RECORD_BUDGET')
        records = {r.index: r for r in pdb.tpi()['records']}
        root = records.get(type_index)
        if root is None or root.kind not in _AGGREGATES or root.forward or root.size is None:
            _fail('COMPLETE_AGGREGATE_REQUIRED')
        graph, summary = pdb.reference_graph_tpi()
        if len(graph.edges) > max_edges:
            _fail('EDGE_BUDGET')
        checked = pdb.validate_reference_graph(graph)
        if checked['source_sha256'] != expected_source_sha256:
            _fail('GRAPH_SOURCE_PIN_MISMATCH')
        report = _inventory(records, graph, summary, type_index)
    if file_sha256(source) != expected_source_sha256:
        _fail('SOURCE_CHANGED_DURING_INSPECTION')
    return dict(report, source_sha256=expected_source_sha256, status='READ_ONLY_OBSERVED_DEPENDENCIES')
