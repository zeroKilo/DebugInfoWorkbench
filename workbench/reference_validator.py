"""Pass 3a: independent, read-only CodeView reference-graph readback validation.

Re-reads original PDB bytes; never trusts a graph's source/edge assertions as
proof of rewrite safety. Supported indexed slots are checked against the
encoded target. Holds remain holds. No serializer or editor depends on this
module, and a positive report NEVER authorizes binary emission.
"""
from collections import Counter, defaultdict
import hashlib
import struct

from . import module_symbols
from .errors import PdbError
from .graph_contract import Snapshot, snapshot_of


def _fail(code):
    raise PdbError('REFERENCE_VALIDATOR_' + code)

def _kind(raw):
    if len(raw) < 4 or struct.unpack_from('<H', raw, 0)[0] != len(raw) - 2:
        _fail('BAD_RECORD_FRAMING')
    return struct.unpack_from('<H', raw, 2)[0]

def _check_signature(node, raw, edges, nodes, node_raw, holds, evidence):
    """Independently verify argument edges and unresolved prototype evidence."""
    if node.state != 'partial' or node.hold_id is None:
        _fail('SIGNATURE_HOLD_MISSING')
    if node.record_kind == '0x1201':
        if len(raw) < 8:
            _fail('ARGLIST_HEADER')
        n, = struct.unpack_from('<I', raw, 4)
        if len(raw) != 8 + n * 4 or len(edges) != n:
            _fail('ARGLIST_COVERAGE')
        positions = set()
        for edge in edges:
            i = edge.occurrence
            if edge.relation != 'argument' or edge.target_space != 'tpi' or i >= n or i in positions:
                _fail('ARGLIST_POSITION')
            positions.add(i)
            off = 8 + i * 4
            ti, = struct.unpack_from('<I', raw, off)
            if not any((evidence[x].record_byte_start, evidence[x].record_byte_width) == (off,4)
                       for x in edge.evidence_ids):
                _fail('ARGLIST_EVIDENCE')
            if ti >= 0x1000:
                if edge.state != 'supported' or edge.field_offset != off:
                    _fail('ARGLIST_INDEXED_ARGUMENT')
            elif (edge.state != 'held' or not edge.semantic_only or edge.target_node is not None
                  or holds[edge.hold_id].reason != 'PRIMITIVE_TYPE_INDEX:0x%x' % ti
                  or (ti == 0 and i != n-1)):
                _fail('ARGLIST_PRIMITIVE_HOLD')
        return
    method = node.record_kind == '0x1009'
    rel, off, size = ('method_arguments',20,28) if method else ('procedure_arguments',12,16)
    links = [edge for edge in edges if edge.relation == rel]
    if (len(raw) != size or len(links) != 1 or links[0].state != 'supported'
            or links[0].field_offset != off or links[0].occurrence):
        _fail('SIGNATURE_LIST_EDGE')
    target = nodes[links[0].target_node]
    arg = node_raw[target.id]
    if target.record_kind != '0x1201' or len(arg) < 8:
        _fail('SIGNATURE_LIST_HEADER')
    declared, = struct.unpack_from('<H', raw, off-2)
    actual, = struct.unpack_from('<I', arg, 4)
    if actual != declared:
        if (method or declared or raw[4:8] == bytes(4) or raw[8:10] not in (b'\0\0',b'\x07\0')
                or arg[4:] != struct.pack('<II',1,0)
                or holds[node.hold_id].reason != 'SIGNATURE_ZERO_COUNT_NO_TYPE_ABI_UNRESOLVED'):
            _fail('SIGNATURE_COUNT_EVIDENCE')

def validate_snapshot(pdb, graph, *, require_complete=False):
    """Revalidate the *supplied* graph against immutable input PDB bytes.

    This API is intentionally separate from graph construction, so a caller
    can validate a previously obtained snapshot and detect stale/changed
    source bytes, a poisoned edge, or a broken module reference. Returns an
    evidence-bounded deterministic dictionary, not a binary rewrite permit.

    `require_complete=True` is a fail-closed gate for future transactional
    work. It rejects ANY node/edge holds; it still cannot authorize writes.
    """
    if not isinstance(graph, Snapshot):
        _fail('INVALID_SNAPSHOT_TYPE')
    try:
        checked = snapshot_of(graph.sources, graph.evidence, graph.holds,
                              graph.nodes, graph.edges)
    except (ValueError, TypeError, AttributeError) as exc:
        raise PdbError('REFERENCE_VALIDATOR_INVALID_SNAPSHOT: ' + str(exc)) from exc
    if graph.id != checked.id or len(graph.sources) != 1:
        _fail('NONCANONICAL_OR_MULTISOURCE_SNAPSHOT')
    source = graph.sources[0]
    digest = hashlib.sha256()
    with pdb.path.open('rb') as f:
        for block in iter(lambda:f.read(1 << 20), b''):
            digest.update(block)
    file_hash = digest.hexdigest()
    if source.pdb_sha256 != file_hash:
        _fail('SOURCE_HASH_MISMATCH')
    stream_cache = {}
    def stream(index):
        if index not in stream_cache:
            value = pdb.msf.read_stream(index)
            if value is None:
                _fail('MISSING_STREAM')
            stream_cache[index] = value
        return stream_cache[index]

    # Preserve type-index/stream separation, including equivalent numeric
    # type indices in distinct TPI/IPI namespaces.
    type_bases = {}
    for space, index in (('tpi', 2), ('ipi', 4)):
        if any(n.location.space == space for n in graph.nodes):
            raw = stream(index)
            if len(raw) < 56:
                _fail('TRUNCATED_TYPE_STREAM')
            header = struct.unpack_from('<I', raw, 4)[0]
            first, end = struct.unpack_from('<II', raw, 8)
            byte_size = struct.unpack_from('<I', raw, 16)[0]
            if header < 56 or header + byte_size > len(raw) or first > end:
                _fail('TYPE_STREAM_HEADER_INVALID')
            type_bases[space] = (header, header + byte_size, first, end)
    node_raw = {}
    nodes = {n.id:n for n in graph.nodes}
    evid = {e.id:e for e in graph.evidence}
    # Snapshot validation already checked unique edge identities. Resolve
    # primitive holds without scanning every edge again for each argument.
    edges_by_id = {e.id:e for e in graph.edges}
    holds = {h.id:h for h in graph.holds}
    mods = None
    for node in graph.nodes:
        loc = node.location
        if loc.stream is None or loc.record_offset is None:
            _fail('NODE_MISSING_PHYSICAL_POSITION')
        raw_stream = stream(loc.stream)
        if loc.record_offset + node.raw_size > len(raw_stream):
            _fail('NODE_OUTSIDE_STREAM')
        raw = raw_stream[loc.record_offset:loc.record_offset + node.raw_size]
        if hashlib.sha256(raw).hexdigest() != node.raw_sha256:
            _fail('NODE_HASH_MISMATCH')
        if loc.space in ('tpi', 'ipi'):
            expected_stream = 2 if loc.space == 'tpi' else 4
            if loc.stream != expected_stream:
                _fail('WRONG_TYPE_STREAM')
            begin, limit, first, end = type_bases[loc.space]
            if not begin <= loc.record_offset < limit or loc.record_offset + node.raw_size > limit:
                _fail('TYPE_RECORD_OUTSIDE_DECLARED_REGION')
            if loc.type_index is None or not first <= loc.type_index < end:
                _fail('TYPE_INDEX_OUTSIDE_HEADER')
            if node.record_kind != '0x%04x' % _kind(raw):
                _fail('TYPE_LEAF_KIND_MISMATCH')
        elif loc.space in ('module_symbol', 'global_symbol'):
            leaf = _kind(raw)
            if loc.space == 'module_symbol' and leaf not in (0x110f, 0x1110):
                _fail('WRONG_BACKING_PROCEDURE_LEAF')
            if loc.space == 'module_symbol' and node.record_kind != '0x%04x' % leaf:
                _fail('BACKING_PROCEDURE_KIND_MISMATCH')
            if loc.space == 'global_symbol' and (leaf != module_symbols.S_PROCREF or
                                                  node.record_kind != 'S_PROCREF'):
                _fail('WRONG_GLOBAL_PROCEDURE_LEAF')
        elif loc.space == 'raw_stream':
            if loc.stream != 3 or node.record_kind != 'DBI_MODULE_DESCRIPTOR':
                _fail('UNSUPPORTED_RAW_STREAM_NODE')
            if mods is None:
                mods = module_symbols.modules(pdb)
            table = stream(3)
            if len(table) < 64:
                _fail('TRUNCATED_DBI_MODULE_TABLE')
            table_end = 64 + struct.unpack_from('<I',table,24)[0]
            if table_end > len(table):
                _fail('DBI_MODULE_TABLE_OUTSIDE_STREAM')
            all_offsets = [_module_offset(pdb,i) for i in range(len(mods))]
            if loc.record_offset not in all_offsets:
                _fail('NONCANONICAL_MODULE_DESCRIPTOR_OFFSET')
            i = all_offsets.index(loc.record_offset)
            descriptor_end = all_offsets[i+1] if i+1<len(all_offsets) else table_end
            if node.raw_size != descriptor_end - loc.record_offset:
                _fail('MODULE_DESCRIPTOR_SPAN_MISMATCH')
        else:
            _fail('UNSUPPORTED_NODE_SPACE')
        for evidence_id in node.evidence_ids:
            ev = evid[evidence_id]
            if (ev.record_sha256 != node.raw_sha256 or
                    ev.record_byte_start + ev.record_byte_width > len(raw) or
                    ev.byte_origin != 'raw_record' or
                    (ev.record_locator is not None and ev.record_locator != node.id)):
                _fail('NODE_EVIDENCE_NOT_SOURCE_BACKED')
        node_raw[node.id] = raw

    # Type offsets must be the complete, ordered record inventory. Detect
    # omitted or reordered nodes even if all remaining edge targets resolve.
    for space, (begin, limit, first, end) in type_bases.items():
        indexed = {n.location.type_index:n for n in graph.nodes
                   if n.location.space == space}
        if len(indexed) != end - first or set(indexed) != set(range(first, end)):
            _fail('TYPE_NODE_INVENTORY_INCOMPLETE')
        position = begin
        for idx in range(first, end):
            item = indexed[idx]
            if item.location.record_offset != position:
                _fail('TYPE_RECORD_OFFSET_MISMATCH')
            position += item.raw_size
        if position != limit:
            _fail('TYPE_RECORD_EXTENT_MISMATCH')

    # Every piece of evidence used by nodes, edges or holds must refer to
    # exactly those original bytes. Never accept only matching arbitrary hash.
    bound_evidence = set()
    for node in graph.nodes:
        bound_evidence.update(node.evidence_ids)
    counts = Counter()
    outgoing = defaultdict(list)
    for edge in graph.edges:
        n = nodes[edge.source_node]
        raw = node_raw[edge.source_node]
        outgoing[edge.source_node].append(edge)
        for evid_id in edge.evidence_ids:
            ev = evid[evid_id]
            if (ev.record_sha256 != n.raw_sha256 or
                    ev.record_byte_start + ev.record_byte_width > len(raw) or
                    ev.byte_origin != 'raw_record' or
                    (ev.record_locator is not None and ev.record_locator != n.id)):
                _fail('EDGE_EVIDENCE_NOT_SOURCE_BACKED')
            bound_evidence.add(evid_id)
        if edge.state != 'supported':
            counts['held_or_partial_edges'] += 1
            continue
        if edge.semantic_only or edge.byte_origin != 'raw_record':
            _fail('SUPPORTED_EDGE_LACKS_ENCODED_SLOT')
        if edge.field_width not in (2,4):
            _fail('UNSUPPORTED_EDGE_FIELD_WIDTH')
        if not any(evid[eid].record_byte_start == edge.field_offset and
                   evid[eid].record_byte_width == edge.field_width
                   for eid in edge.evidence_ids):
            _fail('SUPPORTED_EDGE_EVIDENCE_POSITION_MISMATCH')
        target = nodes[edge.target_node]
        tl = target.location
        val = int.from_bytes(raw[edge.field_offset:edge.field_offset + edge.field_width], 'little')
        sl = n.location
        if sl.space in ('tpi','ipi'):
            if edge.field_width != 4 or tl.space not in ('tpi','ipi') or val != tl.type_index:
                _fail('TYPE_EDGE_INDEX_DISAGREEMENT')
            # The supported ID record subset has known destination leaf roles.
            if sl.space == 'ipi':
                leaf = int(n.record_kind, 16)
                target_leaf = int(target.record_kind,16)
                if edge.relation == 'function_signature' and (leaf not in (0x1601,0x1602) or target_leaf not in (0x1008,0x1009)):
                    _fail('IPI_FUNCTION_TARGET_KIND_MISMATCH')
                if edge.relation == 'udt_source_type' and (leaf != 0x1606 or target_leaf not in (0x1504,0x1505,0x1506,0x1507,0x1519)):
                    _fail('IPI_SOURCE_UDT_KIND_MISMATCH')
                if edge.relation in ('udt_source_string','string_parent','buildinfo_item') and target_leaf != 0x1605:
                    _fail('IPI_STRING_TARGET_KIND_MISMATCH')
            if sl.space == 'tpi' and edge.relation in ('procedure_arguments','method_arguments') and int(target.record_kind,16) != 0x1201:
                _fail('TPI_ARGUMENT_LIST_TARGET_KIND_MISMATCH')
            if edge.relation == 'field_nested_type':
                # Validate the native nested declaration slot without treating
                # it as an instance field or resolving a forward by name.
                if (sl.space != 'tpi' or tl.space != 'tpi' or
                        int(n.record_kind,16) != 0x1203 or edge.field_offset < 8 or
                        struct.unpack_from('<HH',raw,edge.field_offset-4) != (0x1510,0)):
                    _fail('TPI_NESTED_TYPE_SLOT_MISMATCH')
            if sl.space == 'tpi' and edge.relation == 'field_continuation' and int(target.record_kind,16) != 0x1203:
                _fail('TPI_FIELD_CONTINUATION_TARGET_KIND_MISMATCH')
        elif sl.space == 'module_symbol':
            if edge.relation != 'procedure_type' or tl.space != 'tpi' or edge.field_width != 4 or val != tl.type_index:
                _fail('MODULE_SIGNATURE_DISAGREEMENT')
            if int(target.record_kind,16) not in (0x1008,0x1009):
                _fail('MODULE_SIGNATURE_WRONG_TARGET_KIND')
        elif sl.space == 'global_symbol':
            if edge.relation == 'backing_procedure':
                if tl.space != 'module_symbol' or edge.field_width != 4 or val != tl.record_offset:
                    _fail('BACKING_PROCEDURE_LINK_DISAGREEMENT')
            elif edge.relation == 'dbi_module':
                if tl.space != 'raw_stream' or edge.field_width != 2:
                    _fail('MODULE_DESCRIPTOR_LINK_DISAGREEMENT')
                if mods is None:
                    mods = module_symbols.modules(pdb)
                normalized = module_symbols.decode_imod(val, len(mods))
                if (mods[normalized].index != normalized or
                        tl.record_offset != _module_offset(pdb, normalized)):
                    _fail('MODULE_DESCRIPTOR_LINK_DISAGREEMENT')
            else:
                _fail('UNKNOWN_GLOBAL_SYMBOL_RELATION')
        else:
            _fail('UNSUPPORTED_SUPPORTED_EDGE_SOURCE')
        counts['supported_edges'] += 1

    for n in graph.nodes:
        if n.location.space == 'tpi' and n.record_kind in ('0x1008','0x1009','0x1201'):
            _check_signature(n, node_raw[n.id], outgoing.get(n.id, ()), nodes, node_raw, holds, evid)

    for hold in graph.holds:
        # A hold cannot point to arbitrary evidence from another record even
        # if that evidence has the same PDB provenance.
        subject = nodes.get(hold.subject_id)
        if subject is None:
            subject_edge = edges_by_id.get(hold.subject_id)
            if subject_edge is None:
                _fail('HOLD_SUBJECT_NOT_FOUND')
            subject = nodes[subject_edge.source_node]
        raw = node_raw[subject.id]
        for evid_id in hold.evidence_ids:
            ev = evid[evid_id]
            if (ev.record_sha256 != subject.raw_sha256 or
                    ev.record_byte_start + ev.record_byte_width > len(raw) or
                    ev.byte_origin != 'raw_record' or
                    (ev.record_locator is not None and ev.record_locator != subject.id)):
                _fail('HOLD_EVIDENCE_NOT_SOURCE_BACKED')
            bound_evidence.add(evid_id)
    if set(evid) != bound_evidence:
        _fail('UNUSED_OR_UNTRACKED_EVIDENCE')
    # Ensure each global proc has exactly one descriptor and backing edge,
    # and the backing procedure belongs to the same module index and stream.
    for node in graph.nodes:
        if node.location.space != 'global_symbol':
            continue
        es = outgoing[node.id]
        by_relation = {r: [e for e in es if e.state=='supported' and e.relation==r]
                       for r in ('backing_procedure','dbi_module')}
        if any(len(v) != 1 for v in by_relation.values()) or len(es) != 2:
            _fail('INCOMPLETE_GLOBAL_PROCEDURE_CLOSURE')
        backing = nodes[by_relation['backing_procedure'][0].target_node]
        descriptor = nodes[by_relation['dbi_module'][0].target_node]
        raw = node_raw[node.id]
        if mods is None:
            mods = module_symbols.modules(pdb)
        imod = struct.unpack_from('<H',raw,12)[0]
        idx = module_symbols.decode_imod(imod,len(mods))
        if (backing.location.module != idx or backing.location.stream != mods[idx].stream or
                descriptor.location.record_offset != _module_offset(pdb,idx)):
            _fail('GLOBAL_PROCEDURE_OWNER_DISAGREEMENT')
    if any(n.location.space in ('raw_stream', 'global_symbol', 'module_symbol')
           for n in graph.nodes):
        if mods is None:
            mods = module_symbols.modules(pdb)
        descriptors = {n.location.record_offset:n for n in graph.nodes
                       if n.location.space == 'raw_stream'}
        expected_offsets = {_module_offset(pdb,i) for i in range(len(mods))}
        if set(descriptors) != expected_offsets:
            _fail('DBI_MODULE_INVENTORY_INCOMPLETE')
        refs = module_symbols.references(pdb)
        global_positions = {n.location.record_offset for n in graph.nodes
                            if n.location.space == 'global_symbol'}
        if global_positions != {r.reference_offset for r in refs} or len(global_positions) != len(refs):
            _fail('GLOBAL_PROCEDURE_INVENTORY_INCOMPLETE')
        expected_backing = {(r.module_index,r.module_stream,r.module_offset) for r in refs}
        actual_backing = {(n.location.module,n.location.stream,n.location.record_offset)
                          for n in graph.nodes if n.location.space == 'module_symbol'}
        if expected_backing != actual_backing:
            _fail('BACKING_PROCEDURE_INVENTORY_INCOMPLETE')
    for node in graph.nodes:
        if node.location.space != 'module_symbol':
            continue
        es = outgoing[node.id]
        if len(es) != 1 or es[0].relation != 'procedure_type':
            _fail('INCOMPLETE_BACKING_TYPE_CLOSURE')
    held_nodes = sum(n.state != 'supported' for n in graph.nodes)
    held_edges = sum(e.state != 'supported' for e in graph.edges)
    if require_complete and (held_nodes or held_edges):
        _fail('UNRESOLVED_HOLDS')
    return {
        'status':'validated_with_holds' if held_nodes or held_edges else 'validated_bounded',
        'source_sha256':file_hash,
        'snapshot_id':graph.id,
        'checked_nodes':len(graph.nodes),
        'checked_evidence':len(graph.evidence),
        'checked_edges':len(graph.edges),
        'supported_edges':counts['supported_edges'],
        'held_nodes':held_nodes,
        'held_edges':held_edges,
        'checked_streams':sorted(stream_cache),
        'write_authorized':False,
        'scope':'read-only source-byte-backed graph integrity; not semantic ABI, index rebuilding or PDB emission'
    }

def _module_offset(pdb, module_index):
    from .public_procedures import _module_header_offset
    return _module_header_offset(pdb.msf.read_stream(3),module_index)
