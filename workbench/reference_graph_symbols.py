"""Pass 2e: bounded DBI module / global S_PROCREF / procedure graph.

All node identities are source-pinned and stream-qualified. Raw on-disk
S_PROCREF.imod is one-based; public Python module ordinals are zero-based.
The graph is strictly observational and does NOT authorize graph-based writes,
public-index reconstruction, ABI certification or arbitrary module symbol kinds.
"""
from collections import Counter
import hashlib
import struct

from . import module_symbols, procedures, public_procedures
from .errors import PdbError
from .graph_contract import Location, Evidence, Hold, Node, Edge, snapshot_of
from .reference_graph import build_types

_SHA = lambda raw: hashlib.sha256(raw).hexdigest()
_SIGNATURES = frozenset((0x1008, 0x1009))


def build_symbols(pdb, *, producer='unknown', provenance='workbench PDB input',
                  require_public=False):
    """Return (Snapshot, summary) for bounded TPI + IPI + module procedures.

    DBI module descriptors, global S_PROCREF and exact S_[GL]PROC32 backing
    records are modeled in distinct namespaces. Every supported edge has a
    checked source byte coordinate; unsupported semantics remain explicit holds.
    """
    types, type_summary = build_types(pdb, producer=producer, provenance=provenance)
    source = types.sources[0]
    evidence, holds, nodes, edges = (list(types.evidence), list(types.holds),
                                    list(types.nodes), list(types.edges))
    dbi = pdb.msf.read_stream(3)
    if dbi is None or len(dbi) < 64:
        raise PdbError('SYMBOL_GRAPH_MISSING_DBI')
    mods = module_symbols.modules(pdb)
    refs = module_symbols.references(pdb, require_public=require_public)
    symidx = pdb.dbi()['symbol_stream']
    globals_data = pdb.msf.read_stream(symidx)
    if globals_data is None:
        raise PdbError('SYMBOL_GRAPH_MISSING_GLOBAL_SYMBOLS')
    type_locations = {n.location.type_index:n.location for n in types.nodes
                      if n.location.space == 'tpi'}
    type_kinds = {n.location.type_index:int(n.record_kind,16) for n in types.nodes
                  if n.location.space == 'tpi'}
    descriptor_locs = {}
    backing_locs = {}
    global_catalog = []
    module_catalog = []
    counts = Counter()

    def add_node(loc, raw, leaf, state, reason, description):
        ev = Evidence(source.id, description, _SHA(raw), 0, len(raw), record_locator=loc.id)
        evidence.append(ev)
        hold = Hold(source.id, 'unsupported_geometry', loc.id, reason, (ev.id,))
        holds.append(hold)
        nodes.append(Node(loc, leaf, state, _SHA(raw), len(raw), (ev.id,), hold.id))
        return ev

    def add_link(src, dst, relation, record, offset, width, claim):
        if offset < 0 or offset + width > len(record):
            raise PdbError('SYMBOL_GRAPH_EDGE_OUTSIDE_RECORD')
        ev = Evidence(source.id, claim, _SHA(record), offset, width, record_locator=src.id)
        evidence.append(ev)
        edges.append(Edge(src.id, relation, dst.space, dst.id, 'supported',
                          (ev.id,), offset, width, 'raw_record'))
        counts['supported_symbol_edges'] += 1

    # The original DBI descriptor bytes are evidence, not fabricated modules.
    module_table_end = 64 + struct.unpack_from('<I', dbi, 24)[0]
    for mod in mods:
        start = public_procedures._module_header_offset(dbi, mod.index)
        end = (public_procedures._module_header_offset(dbi, mod.index+1)
               if mod.index+1 < len(mods) else module_table_end)
        if not 64 <= start < end <= module_table_end:
            raise PdbError('SYMBOL_GRAPH_BAD_MODULE_DESCRIPTOR_EXTENT')
        raw = dbi[start:end]
        if mod.index > 0xffff-1 or mod.stream < 0:
            raise PdbError('SYMBOL_GRAPH_INVALID_MODULE_ORDINAL')
        loc = Location(source.id, 'raw_stream', stream=3, record_offset=start)
        add_node(loc, raw, 'DBI_MODULE_DESCRIPTOR', 'partial',
                 'DBI_METADATA_ONLY_PASS2E',
                 'raw DBI module descriptor zero-based ordinal %d' % mod.index)
        descriptor_locs[mod.index] = loc
        module_catalog.append({'module_index':mod.index, 'raw_imod':mod.index+1,
                               'descriptor_offset':start, 'module_stream':mod.stream,
                               'symbol_bytes':mod.symbol_bytes, 'node_id':loc.id})
        counts['dbi_module_descriptors'] += 1

    # A backed procedure may have more than one global reference. Do not
    # duplicate its node/type edge or manufacture distinct ownership.
    for ref in refs:
        if ref.module_index not in descriptor_locs:
            raise PdbError('SYMBOL_GRAPH_MISSING_DBI_OWNER')
        module_data = pdb.msf.read_stream(ref.module_stream)
        if module_data is None:
            raise PdbError('SYMBOL_GRAPH_MISSING_MODULE_STREAM')
        proc_length = struct.unpack_from('<H', module_data, ref.module_offset)[0]
        proc_end = ref.module_offset + 2 + proc_length
        raw_proc = module_data[ref.module_offset:proc_end]
        if (proc_length < 2 or proc_end > len(module_data) or
                struct.unpack_from('<H', raw_proc, 2)[0] != ref.record_kind or
                len(raw_proc) < 40):
            raise PdbError('SYMBOL_GRAPH_BAD_BACKING_PROCEDURE')
        proc_loc = Location(source.id, 'module_symbol', stream=ref.module_stream,
                            module=ref.module_index, record_offset=ref.module_offset,
                            segment=ref.section, section_offset=ref.offset)
        key = (ref.module_index, ref.module_stream, ref.module_offset)
        if key not in backing_locs:
            add_node(proc_loc, raw_proc, '0x%04x' % ref.record_kind,
                     'partial', 'PROCEDURE_ABI_AND_SCOPE_REWRITE_NOT_CERTIFIED',
                     'raw S_[GL]PROC32 backing procedure')
            backing_locs[key] = proc_loc
            if struct.unpack_from('<I', raw_proc, 28)[0] != ref.type_index:
                raise PdbError('SYMBOL_GRAPH_TYPE_SLOT_DISAGREES_WITH_READER')
            if ref.type_index < 0x1000:
                ev = Evidence(source.id, 'raw module procedure primitive type',
                              _SHA(raw_proc), 28, 4, record_locator=proc_loc.id)
                evidence.append(ev)
                candidate = Edge(proc_loc.id, 'procedure_type', 'tpi', None,
                                 'held', (ev.id,), semantic_only=True,
                                 hold_id='pending')
                hold = Hold(source.id, 'external_dependency', candidate.id,
                            'PRIMITIVE_PROCEDURE_TYPE:0x%x' % ref.type_index,
                            (ev.id,))
                holds.append(hold)
                edges.append(Edge(proc_loc.id, 'procedure_type', 'tpi', None,
                                  'held', (ev.id,), semantic_only=True,
                                  hold_id=hold.id))
                counts['primitive_type_holds'] += 1
            else:
                target = type_locations.get(ref.type_index)
                if target is None:
                    raise PdbError('SYMBOL_GRAPH_DANGLING_PROCEDURE_TYPE:0x%x' % ref.type_index)
                if type_kinds[ref.type_index] not in _SIGNATURES:
                    raise PdbError('SYMBOL_GRAPH_WRONG_PROCEDURE_TYPE_KIND:0x%x' % ref.type_index)
                add_link(proc_loc, target, 'procedure_type', raw_proc, 28, 4,
                         'exact module procedure type-index field')
            counts['backing_procedures'] += 1
        elif backing_locs[key].id != proc_loc.id:
            raise PdbError('SYMBOL_GRAPH_BACKING_IDENTITY_CONFLICT')

        glob_len = struct.unpack_from('<H', globals_data, ref.reference_offset)[0]
        glob_end = ref.reference_offset + 2 + glob_len
        raw_global = globals_data[ref.reference_offset:glob_end]
        if (glob_len < 12 or glob_end > len(globals_data) or
                struct.unpack_from('<H', raw_global, 2)[0] != module_symbols.S_PROCREF or
                len(raw_global) < 15):
            raise PdbError('SYMBOL_GRAPH_BAD_GLOBAL_REF_FRAMING')
        raw_imod = struct.unpack_from('<H', raw_global, 12)[0]
        raw_modoff = struct.unpack_from('<I', raw_global, 8)[0]
        if (module_symbols.decode_imod(raw_imod,len(mods)) != ref.module_index or
                raw_modoff != ref.module_offset):
            raise PdbError('SYMBOL_GRAPH_GLOBAL_REF_DISAGREES_WITH_READER')
        glob_loc = Location(source.id, 'global_symbol', stream=symidx,
                            record_offset=ref.reference_offset,
                            segment=ref.section, section_offset=ref.offset)
        add_node(glob_loc, raw_global, 'S_PROCREF', 'partial',
                 'GSI_PSI_INDEX_ROLES_NOT_CERTIFIED_PASS2E',
                 'raw global S_PROCREF at original symbol-stream offset')
        add_link(glob_loc, backing_locs[key], 'backing_procedure',
                 raw_global, 8, 4, 'raw S_PROCREF backing module symbol offset')
        add_link(glob_loc, descriptor_locs[ref.module_index], 'dbi_module',
                 raw_global, 12, 2, 'raw S_PROCREF one-based DBI imod')
        global_catalog.append({'name':ref.name, 'global_stream':symidx,
                               'reference_offset':ref.reference_offset,
                               'raw_imod':raw_imod, 'module_index':ref.module_index,
                               'module_stream':ref.module_stream,
                               'module_offset':ref.module_offset,
                               'type_index':ref.type_index,
                               'reference_node_id':glob_loc.id,
                               'backing_node_id':backing_locs[key].id})
        counts['global_procedure_refs'] += 1

    snapshot = snapshot_of((source,), evidence, holds, nodes, edges)
    report = {
        'pdb_sha256':source.pdb_sha256,
        'source_id':source.id,
        'type_graph_id':types.id,
        'snapshot_id':snapshot.id,
        'counts':dict(sorted(counts.items())),
        'node_states':dict(sorted(Counter(n.state for n in snapshot.nodes).items())),
        'edge_states':dict(sorted(Counter(e.state for e in snapshot.edges).items())),
        'module_catalog':module_catalog,
        'procedure_catalog':global_catalog,
        'public_identity_required':bool(require_public),
        'write_authorized':False,
        'scope':'Read-only TPI/IPI, exact DBI module descriptors, global S_PROCREF, '
                'backing S_[GL]PROC32, and bounded TPI procedure-type links; '
                'no automatic GSI/PSI semantics, ABI rewriting or binary emission'}
    return snapshot, report
