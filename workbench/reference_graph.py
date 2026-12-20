"""Evidence-bounded TPI graph adapter (architecture Pass 2a / 2b / 2c).

Graph contracts intentionally retain read/write intent types, but this adapter
never edits source bytes or authorizes serialization. No implicit IPI links,
ABI completeness, unknown field-list leaves or forward/complete equivalence.
"""
from collections import Counter, defaultdict
import hashlib
import struct

from .util import file_sha256
from . import codeview
from .errors import PdbError
from .graph_contract import (Source, Location, Evidence, Hold, Node, Edge,
                             snapshot_of)

_SHA = lambda b: hashlib.sha256(b).hexdigest()
_UDT = frozenset((0x1504, 0x1505, 0x1506, 0x1507, 0x1519))
_DIRECT = {0x1001: 'modifier_referent', 0x1002: 'pointer_referent'}
_FIELD_LEAVES = frozenset((codeview.LF_MEMBER, codeview.LF_BCLASS,
    codeview.LF_VBCLASS, codeview.LF_IVBCLASS, codeview.LF_VFUNCTAB,
    codeview.LF_ONEMETHOD,
    0x150e, 0x1502, 0x1404))


def _vtshape_descriptors(raw):
    """Validate LF_VTSHAPE bytes only: descriptors are *not* TypeIndices.

    A shape does not encode an object vfptr offset, method layout, or class ABI.
    Framing uses count:u16, ceil(count/2) descriptor bytes and canonical LF_PAD.
    """
    payload=raw[4:]
    if len(payload)<2:
        raise PdbError('TPI_GRAPH_VTSHAPE_SHORT')
    count=struct.unpack_from('<H',payload)[0]
    end=2+(count+1)//2
    if end>len(payload):
        raise PdbError('TPI_GRAPH_VTSHAPE_TRUNCATED')
    if any((byte & 15)>7 or (byte>>4)>7 for byte in payload[2:end]):
        raise PdbError('TPI_GRAPH_VTSHAPE_INVALID_DESCRIPTOR')
    trailing=payload[end:]
    if trailing and trailing not in (b'\xf1',b'\xf2\xf1',b'\xf3\xf2\xf1'):
        raise PdbError('TPI_GRAPH_VTSHAPE_INVALID_PADDING')
    return count

def _fieldlist_slots(payload, *, allow_nested=True):
    """Return (relation, raw-record byte offset, target) and optional hold.

    Decode only common fully bounded field-list subrecords. Numeric leaves and
    names supply subrecord extents; their values never certify an ABI layout.
    The original field-list record is the coordinate origin, hence +4.
    An unrecognized leaf stops the walk with an explicit shape hold, rather
    than guessing its length or resuming at apparent padding bytes.
    """
    slots = []
    pos = 0
    while pos < len(payload):
        if payload[pos] >= 0xf0:
            # CodeView alignment pad bytes are 0xf1..0xf3, with decreasing
            # encoded values. Treat other 0xf* tokens as unknown.
            marker = payload[pos]
            if marker not in (0xf1, 0xf2, 0xf3) or pos + (marker - 0xf0) > len(payload):
                return slots, 'FIELDLIST_UNKNOWN_PADDING_AT:%d' % pos
            width = marker - 0xf0
            if payload[pos:pos+width] != bytes(range(marker, 0xf0, -1)):
                return slots, 'FIELDLIST_INVALID_PADDING_AT:%d' % pos
            pos += width
            continue
        if pos + 2 > len(payload):
            return slots, 'FIELDLIST_TRUNCATED_LEAF_AT:%d' % pos
        kind = struct.unpack_from('<H', payload, pos)[0]
        if kind == codeview.LF_NESTTYPE and allow_nested:
            try:
                typ, _, end = codeview._nested_type_entry(payload, pos)
            except PdbError as exc:
                return slots, '%s@%d' % (exc,pos)
            if not typ:
                raise PdbError('TPI_GRAPH_NESTTYPE_NO_TYPE')
            slots.append(('field_nested_type', 4 + pos + 4, typ))
            pos=end
            continue
        if kind not in _FIELD_LEAVES:
            return slots, 'FIELDLIST_UNSUPPORTED_SUBLEAF:0x%04x@%d' % (kind,pos)
        if kind == codeview.LF_VFUNCTAB:
            if pos + 8 > len(payload):
                return slots, 'FIELDLIST_TRUNCATED_VFUNCTAB_AT:%d' % pos
            reserved, typ = struct.unpack_from('<HI',payload,pos+2)
            if reserved:
                return slots, 'FIELDLIST_VFUNCTAB_RESERVED_NONZERO_AT:%d' % pos
            slots.append(('field_vfunctab', 4 + pos + 4, typ))
            pos += 8
        elif kind == codeview.LF_ONEMETHOD:
            # Leaf(2), method attributes(2), TPI signature(4), optional
            # introducing virtual vbase offset(4), NUL name, LF_PAD bytes.
            # Attribute mprop 4/6 uniquely requires the vbase operand; never
            # invent vfptr/object offsets from this dispatch slot.
            if pos + 9 > len(payload):
                return slots, 'FIELDLIST_TRUNCATED_ONEMETHOD_AT:%d' % pos
            attr, typ = struct.unpack_from('<HI', payload, pos+2)
            mprop = (attr >> 2) & 7
            if mprop == 7 or attr & ~0x03ff:
                return slots, 'FIELDLIST_UNSUPPORTED_ONEMETHOD_ATTR:0x%04x@%d' % (attr,pos)
            introducing = mprop in (4,6)
            name_start = pos + (12 if introducing else 8)
            if name_start >= len(payload):
                return slots, 'FIELDLIST_TRUNCATED_ONEMETHOD_AT:%d' % pos
            end = payload.find(b'\x00',name_start)
            if end <= name_start:
                return slots, 'FIELDLIST_UNTERMINATED_ONEMETHOD_AT:%d' % pos
            try:
                payload[name_start:end].decode('utf-8','strict')
            except UnicodeError:
                return slots, 'FIELDLIST_INVALID_ONEMETHOD_NAME_AT:%d' % pos
            slots.append(('field_one_method',4 + pos + 4,typ))
            pos=end+1
        elif kind == 0x1404: # LF_INDEX continuation
            # LF_INDEX ends this fragment. The reserved uint16 precedes
            # the TypeIndex, whose graph coordinate includes the record header.
            if pos % 4 or pos + 8 != len(payload):
                raise PdbError('TPI_GRAPH_CONTINUATION_EXTENT')
            reserved, target = struct.unpack_from('<HI', payload, pos + 2)
            if reserved or target < 0x1000:
                raise PdbError('TPI_GRAPH_INVALID_CONTINUATION')
            slots.append(('field_continuation', 4 + pos + 4, target))
            pos += 8
        elif kind in (codeview.LF_VBCLASS,codeview.LF_IVBCLASS):
            if pos + 12 > len(payload):
                return slots, 'FIELDLIST_TRUNCATED_VBASE_AT:%d' % pos
            base, vbptr = struct.unpack_from('<II',payload,pos+4)
            value, nextpos = codeview.numeric_leaf(payload,pos+12)
            displacement, end = codeview.numeric_leaf(payload,nextpos)
            if value is None or displacement is None or end <= nextpos:
                return slots, 'FIELDLIST_BAD_VBASE_NUMERIC_AT:%d' % pos
            prefix = 'field_virtual_base' if kind==codeview.LF_VBCLASS else 'field_indirect_virtual_base'
            slots.append((prefix,4 + pos + 4,base))
            slots.append(('field_virtual_base_pointer',4 + pos + 8,vbptr))
            pos=end
        elif kind in (codeview.LF_MEMBER,codeview.LF_BCLASS,0x150e):
            if pos+8>len(payload):
                return slots, 'FIELDLIST_TRUNCATED_MEMBER_AT:%d' % pos
            typ=struct.unpack_from('<I',payload,pos+4)[0]
            if kind==codeview.LF_BCLASS:
                value,end=codeview.numeric_leaf(payload,pos+8)
                if value is None or end<=pos+8:
                    return slots, 'FIELDLIST_BAD_BASE_NUMERIC_AT:%d' % pos
                name=None;relation='field_base'
            elif kind==codeview.LF_MEMBER:
                value,end=codeview.numeric_leaf(payload,pos+8)
                if value is None or end<=pos+8:
                    return slots, 'FIELDLIST_BAD_MEMBER_NUMERIC_AT:%d' % pos
                name=payload.find(b'\x00',end)
                relation='field_member'
            else:
                name=payload.find(b'\x00',pos+8)
                relation='field_static_member'
            if name is not None:
                if name < (end if kind==codeview.LF_MEMBER else pos+8):
                    return slots,'FIELDLIST_UNTERMINATED_NAME_AT:%d'%pos
                end=name+1
            slots.append((relation,4 + pos + 4,typ))
            pos=end
        else: # LF_ENUMERATE (no type slot)
            if pos+4>len(payload):
                return slots,'FIELDLIST_TRUNCATED_ENUMERATE_AT:%d'%pos
            value,end=codeview.numeric_leaf(payload,pos+4)
            if value is None or end<=pos+4:
                return slots,'FIELDLIST_BAD_ENUMERATE_NUMERIC_AT:%d'%pos
            name=payload.find(b'\x00',end)
            if name<end:
                return slots,'FIELDLIST_UNTERMINATED_ENUMERATE_AT:%d'%pos
            pos=name+1
    return slots,None



# Signedness/ABI semantics are deliberately not derived from record-kind alone.
# The slot coordinates below are zero-based offsets from the *entire* CodeView
# record (length + kind + payload), not from the payload or TPI stream.
_ARG_LIST = 0x1201
_PROCEDURE = 0x1008
_MFUNCTION = 0x1009

def _argument_count(raw):
    """Check physical length without expanding a shared list for every caller."""
    if len(raw) < 8:
        raise PdbError('TPI_GRAPH_SHORT_ARGLIST')
    count, = struct.unpack_from('<I', raw, 4)
    if len(raw) != 8 + count * 4:
        raise PdbError('TPI_GRAPH_ARGLIST_LENGTH_MISMATCH')
    return count

def _signature_slots(kind, raw, record_by_index, *, details=None):
    """Read physical slots and the count encoded by this record.

    Every list is visited independently by both graph and scoped scans. Decode
    its elements once. Check each procedure's own count against the shared list
    without making a claim about the prototype, variadic arguments or ABI.
    """
    if kind == _ARG_LIST:
        count = _argument_count(raw)
        indices = list(struct.unpack_from('<%dI' % count, raw, 8))
        if 0 in indices[:-1]:
            raise PdbError('TPI_GRAPH_NONTERMINAL_NO_TYPE')
        if details is not None:
            details['argument_type_indices'] = indices
        return [('argument', 8 + 4*i, index) for i, index in enumerate(indices)], count
    if kind not in (_PROCEDURE, _MFUNCTION):
        raise PdbError('TPI_GRAPH_NOT_SIGNATURE_LEAF')
    if len(raw) != (28 if kind == _MFUNCTION else 16):
        raise PdbError('TPI_GRAPH_SIGNATURE_LENGTH_MISMATCH')
    if kind == _PROCEDURE:
        ret, call, flags, count, args = struct.unpack_from('<IBBHI', raw, 4)
        slots = [('procedure_return', 4, ret), ('procedure_arguments', 12, args)]
    else:
        ret, owner, this, call, flags, count, args, adjust = struct.unpack_from('<IIIBBHIi', raw, 4)
        slots = [('procedure_return', 4, ret), ('method_owner', 8, owner),
                 ('method_this', 12, this), ('method_arguments', 20, args)]
    argrow = record_by_index.get(args)
    if argrow is None:
        raise PdbError('TPI_GRAPH_SIGNATURE_MISSING_ARGLIST:0x%x' % args)
    if argrow[2] != _ARG_LIST:
        raise PdbError('TPI_GRAPH_SIGNATURE_WRONG_ARGLIST_KIND:0x%x' % args)
    argcount = _argument_count(argrow[3])
    terminal = bool(argcount and argrow[3][-4:] == bytes(4))
    # Observed on ordinary near C and near stdcall procedures. Preserve the
    # one physical T_NOTYPE entry. The same list can also be counted as one.
    if argcount != count and not (kind == _PROCEDURE and ret and call in (0, 7)
                                  and not flags and count == 0 and argcount == 1 and terminal):
        raise PdbError('TPI_GRAPH_SIGNATURE_ARGCOUNT_MISMATCH')
    if details is not None:
        details.update(argument_list_index=args, argument_list_count=argcount,
                       terminal_no_type=terminal, counts_match=count == argcount)
    return slots, count

def _raw_rows(data, parsed):
    """Pair existing CodeView decoding with the original record framing/offsets."""
    if data is None or len(data) < 56:
        raise PdbError('TPI_GRAPH_MISSING_STREAM')
    first, last = parsed['first_index'], parsed['end_index']
    header, size = struct.unpack_from('<II', data, 4)[0], struct.unpack_from('<I', data, 16)[0]
    if header < 56 or header + size > len(data) or last - first != len(parsed['records']):
        raise PdbError('TPI_GRAPH_INVALID_BOUNDS')
    pos = header
    result = []
    for idx, decoded in zip(range(first, last), parsed['records']):
        if pos + 4 > len(data):
            raise PdbError('TPI_GRAPH_TRUNCATED_RECORD')
        record_len, kind = struct.unpack_from('<HH', data, pos)
        end = pos + 2 + record_len
        if record_len < 2 or end > header + size or decoded.index != idx or decoded.kind != kind:
            raise PdbError('TPI_GRAPH_FRAMING_MISMATCH')
        raw = data[pos:end]
        if raw[4:] != decoded.payload:
            raise PdbError('TPI_GRAPH_DECODER_MISMATCH')
        result.append((idx, pos, kind, raw, decoded))
        pos = end
    if pos != header + size:
        raise PdbError('TPI_GRAPH_RECORD_EXTENT_MISMATCH')
    return result

def _udt_name(raw, kind, decoded):
    """Identity only: never mistake an undecodable name for a verified UDT."""
    minimum = 12 if kind == 0x1507 else 8 if kind == 0x1506 else 16
    if len(raw) - 4 < minimum or not decoded.name:
        raise PdbError('TPI_GRAPH_INVALID_NAMED_TYPE')
    # Require strict Unicode and a real nul-terminated name, not replacement
    # decoding. Some UDTs also have trailing unique names; not inferred here.
    payload = raw[4:]
    if kind == 0x1507:
        start = 12
    else:
        _, start = codeview.numeric_leaf(payload, minimum)
    if start > len(payload) or b'\x00' not in payload[start:]:
        raise PdbError('TPI_GRAPH_UNTERMINATED_NAME')
    try:
        actual = payload[start:].split(b'\x00', 1)[0].decode('utf-8', 'strict')
    except UnicodeError as exc:
        raise PdbError('TPI_GRAPH_INVALID_NAME_ENCODING') from exc
    if not actual or actual != decoded.name:
        raise PdbError('TPI_GRAPH_NAME_DECODER_MISMATCH')
    return actual

def build_tpi(pdb, *, producer='unknown', provenance='workbench PDB input'):
    """Return (Snapshot, summary) for *TPI stream 2 only*.

    An existing open workbench.pdb.PDB is required. Physical type indices are
    source-specific; primitive CodeView indices remain held external operands.
    Named UDTs are identified, not ABI- or layout-certified. Forward candidates
    are held name-only relations, never writable equivalences.
    """
    src = Source(file_sha256(pdb.path), producer, provenance)
    raw_tpi = pdb.msf.read_stream(2)
    parsed = pdb.tpi()  # existing, unchanged CodeView reader
    rows = _raw_rows(raw_tpi, parsed)
    locations = {idx: Location(src.id, 'tpi', stream=2, type_index=idx,
                               record_offset=off)
                 for idx, off, _, _, _ in rows}
    evidence, holds, nodes, edges = [], [], [], []
    identities = defaultdict(lambda: {'forward': [], 'complete': []})
    counts = Counter()
    udt_catalog = []
    fieldlist_catalog = []
    signature_catalog = []
    vtshape_catalog = []
    row_index = {row[0]: row for row in rows}
    continuations = {}

    def make_hold(kind, subject_id, reason, evid):
        hold = Hold(src.id, kind, subject_id, reason, (evid.id,))
        holds.append(hold)
        return hold

    def link(loc, relation, raw, offset, target, ordinal):
        if offset + 4 > len(raw) or struct.unpack_from('<I', raw, offset)[0] != target:
            raise PdbError('TPI_GRAPH_INVALID_TYPE_SLOT')
        # Every slot in a large field list shares the same record digest.
        ev = Evidence(src.id, 'TPI raw record '+relation, record_digest, offset, 4, record_locator=loc.id)
        evidence.append(ev)
        if target < 0x1000:
            # Primitives are intentionally not manufactured as indexed nodes.
            provisional = Edge(loc.id, relation, 'tpi', None, 'held', (ev.id,),
                               semantic_only=True, hold_id='pending', occurrence=ordinal)
            hold = make_hold('external_dependency', provisional.id,
                             'PRIMITIVE_TYPE_INDEX:0x%x'%target, ev)
            edge = Edge(loc.id, relation, 'tpi', None, 'held', (ev.id,),
                        semantic_only=True, hold_id=hold.id, occurrence=ordinal)
            counts['primitive_holds'] += 1
        else:
            dst = locations.get(target)
            if dst is None:
                raise PdbError('TPI_GRAPH_DANGLING_INDEX:0x%x'%target)
            edge = Edge(loc.id, relation, 'tpi', dst.id, 'supported',
                        (ev.id,), offset, 4, 'raw_record', occurrence=ordinal)
            counts['indexed_edges'] += 1
        edges.append(edge)

    for idx, off, kind, raw, decoded in rows:
        loc = locations[idx]
        record_digest = _SHA(raw)
        ev = Evidence(src.id, 'framed original TPI record 0x%x'%idx,
                      record_digest, 0, len(raw), record_locator=loc.id)
        evidence.append(ev)
        hold = None
        if kind in _UDT:
            name = _udt_name(raw, kind, decoded)
            identities[(kind, name)]['forward' if decoded.forward else 'complete'].append(idx)
            udt_catalog.append({'name':name, 'kind':'0x%04x'%kind,
                                'type_index':idx, 'node_id':loc.id,
                                'forward':bool(decoded.forward),
                                'layout_certified':False})
            # The record's name, property and index are supported; a complete
            # UDT's ABI and by-value fields are not established in Pass 2a.
            if not decoded.forward:
                hold = make_hold('unsupported_geometry', loc.id,
                                 'UDT_LAYOUT_NOT_CERTIFIED_PASS2A', ev)
            counts['udt_forward' if decoded.forward else 'udt_complete'] += 1
        elif kind in (_ARG_LIST, _PROCEDURE, _MFUNCTION):
            details = {}
            slots, arity = _signature_slots(kind, raw, row_index, details=details)
            ordinals = Counter()
            for relation, byte_off, target in slots:
                link(loc, relation, raw, byte_off, target, ordinals[relation])
                ordinals[relation] += 1
            signature_catalog.append({'type_index': idx, 'node_id': loc.id,
                'kind': '0x%04x' % kind, 'arity': arity,
                'reference_slots': len(slots), 'signature_abi_certified': False, **details})
            reason = 'SIGNATURE_ABI_NOT_CERTIFIED_PASS2C'
            if details.get('counts_match') is False:
                reason = 'SIGNATURE_ZERO_COUNT_NO_TYPE_ABI_UNRESOLVED'
                counts['zero_count_no_type_procedures'] += 1
            hold = make_hold('unsupported_geometry', loc.id, reason, ev)
            counts['signature_records'] += 1
            counts['signature_reference_slots'] += len(slots)
            if kind == _ARG_LIST: counts['argument_list_records'] += 1
            elif kind == _PROCEDURE: counts['procedure_records'] += 1
            else: counts['member_function_records'] += 1
        elif kind == codeview.LF_VTSHAPE:
            count = _vtshape_descriptors(raw)
            vtshape_catalog.append({'type_index':idx, 'node_id':loc.id,
                'descriptor_count':count, 'reference_slots':0,
                'vfptr_instance_offset_certified':False})
            hold = make_hold('unsupported_geometry',loc.id,
                    'VTSHAPE_DESCRIPTOR_NOT_NATIVE_LAYOUT_PROOF',ev)
            counts['vtshape_records'] += 1
            counts['vtshape_descriptors'] += count
        elif kind == 0x1203:  # LF_FIELDLIST
            slots, reason = _fieldlist_slots(raw[4:])
            ordinals = Counter()
            for relation, byte_off, target in slots:
                if relation == 'field_continuation':
                    if target not in row_index or row_index[target][2] != 0x1203:
                        raise PdbError('TPI_GRAPH_CONTINUATION_TARGET')
                    continuations[idx] = target
                link(loc, relation, raw, byte_off, target, ordinals[relation])
                ordinals[relation] += 1
                counts['fieldlist_reference_slots'] += 1
            fieldlist_catalog.append({'type_index':idx, 'node_id':loc.id,
                 'parsed_reference_slots':len(slots),'unparsed_reason':reason,
                 'layout_certified':False})
            hold = make_hold('unsupported_geometry',loc.id,
                             reason or 'FIELDLIST_LAYOUT_NOT_CERTIFIED_PASS2B',ev)
            counts['fieldlist_records'] += 1
            if reason: counts['fieldlist_unparsed_records'] += 1
        elif kind == 0x1503:  # LF_ARRAY element and index type slots
            if len(raw) < 12:
                raise PdbError('TPI_GRAPH_SHORT_ARRAY_RECORD')
            link(loc,'array_element',raw,4,struct.unpack_from('<I',raw,4)[0],0)
            link(loc,'array_index',raw,8,struct.unpack_from('<I',raw,8)[0],0)
            hold=make_hold('unsupported_geometry',loc.id,
                           'ARRAY_DIMENSIONS_NOT_CERTIFIED_PASS2B',ev)
            counts['array_records'] += 1
        elif kind in _DIRECT:
            if len(raw) < (10 if kind == 0x1001 else 12):
                raise PdbError('TPI_GRAPH_SHORT_REFERENCE_RECORD')
            link(loc, _DIRECT[kind], raw, 4, struct.unpack_from('<I', raw, 4)[0], 0)
            counts['direct_reference_records'] += 1
        else:
            hold = make_hold('unknown_leaf', loc.id,
                             'TPI_LEAF_NOT_MIGRATED_PASS2A:0x%04x'%kind, ev)
            counts['deferred_leaf_records'] += 1
        # LF_FIELDLIST details are purposefully out of scope; only its *direct
        # index field* on a named UDT can currently become a bounded graph edge.
        if kind in _UDT and not decoded.forward:
            field_at = 12 if kind == 0x1507 else 8
            field_idx = struct.unpack_from('<I', raw, field_at)[0]
            if field_idx:
                link(loc, 'udt_fieldlist_index', raw, field_at, field_idx, 0)
            if kind == 0x1507:
                under = struct.unpack_from('<I', raw, 8)[0]
                link(loc, 'enum_underlying_index', raw, 8, under, 0)
        nodes.append(Node(loc, '0x%04x'%kind,
                          'partial' if hold and kind in (_UDT | {0x1203, 0x1503, _ARG_LIST, _PROCEDURE, _MFUNCTION, codeview.LF_VTSHAPE}) else 'held' if hold else 'supported',
                          record_digest, len(raw), (ev.id,), hold.id if hold else None))

    # Each list has at most one final continuation. Follow each edge once,
    # including chains that are not reachable from an aggregate root.
    finished = set()
    for current in continuations:
        path = set()
        while current in continuations and current not in finished:
            if current in path:
                raise PdbError('TPI_GRAPH_CONTINUATION_CYCLE')
            path.add(current)
            current = continuations[current]
        finished.update(path)

    for (kind, name), groups in sorted(identities.items()):
        for idx in groups['forward']:
            candidate = (groups['complete'][0] if len(groups['complete']) == 1
                         and len(groups['forward']) == 1 else None)
            loc = locations[idx]
            raw = rows[idx - parsed['first_index']][3]
            ev = Evidence(src.id, 'forward name-only candidate '+name,
                          _SHA(raw), 0, len(raw), record_locator=loc.id)
            evidence.append(ev)
            pending = Edge(loc.id, 'forward_name_candidate', 'tpi',
                           locations[candidate].id if candidate is not None else None,
                           'held', (ev.id,), semantic_only=True, hold_id='pending')
            reason = ('NAME_ONLY_NOT_PROVEN_SAME_UDT' if candidate is not None else
                      'NO_UNIQUE_COMPLETE_UDT_NAME_MATCH')
            hold = make_hold('ambiguous_identity', pending.id, reason, ev)
            edges.append(Edge(loc.id, 'forward_name_candidate', 'tpi',
                              pending.target_node, 'held', (ev.id,),
                              semantic_only=True, hold_id=hold.id))
            counts['forward_identity_holds'] += 1
    snap = snapshot_of((src,), evidence, holds, nodes, edges)
    summary = {'pdb_sha256': src.pdb_sha256,
               'source_id': src.id, 'stream': 2,
               'tpi_records': len(rows),
               'node_states': dict(sorted(Counter(n.state for n in snap.nodes).items())),
               'edge_states': dict(sorted(Counter(e.state for e in snap.edges).items())),
               'counts': dict(sorted(counts.items())),
               'udt_identity_catalog': sorted(udt_catalog, key=lambda x: (x['name'], x['kind'], x['type_index'])),
               'fieldlist_catalog': sorted(fieldlist_catalog, key=lambda x: x['type_index']),
               'vtshape_catalog': sorted(vtshape_catalog, key=lambda x: x['type_index']),
               'signature_catalog': sorted(signature_catalog, key=lambda x: x['type_index']),
               'snapshot_id': snap.id,
               'write_authorized': False,
               'scope': 'TPI direct, field-list, array and bounded signature/argument-list slots; no IPI, ABI certification or writes'}
    return snap, summary


# Bounded IPI ID records (Pass 2d). Index-space semantics for nonzero
# LF_FUNC_ID/LF_MFUNC_ID scopes depend on the producer and are HELD. Every
# encoded slot retains its exact source position, including held scopes.
_IPI_FUNC = frozenset((0x1601, 0x1602))
_IPI_BUILDINFO = 0x1603
_IPI_STRING_ID = 0x1605
_IPI_UDT_SRC_LINE = 0x1606


def _ipi_padding(tail):
    """Accept only standard CodeView descending padding, not arbitrary bytes."""
    return tail in (b'', b'\xf1', b'\xf2\xf1', b'\xf3\xf2\xf1')

def _ipi_name(payload, start):
    """Verify terminated string and strict padding; name is not ABI evidence."""
    if start >= len(payload):
        raise PdbError('IPI_GRAPH_TRUNCATED_NAME')
    end = payload.find(b'\0', start)
    if end < start:
        raise PdbError('IPI_GRAPH_UNTERMINATED_NAME')
    if not _ipi_padding(payload[end + 1:]):
        raise PdbError('IPI_GRAPH_INVALID_NAME_PADDING')
    try:
        name = payload[start:end].decode('utf-8', 'strict')
    except UnicodeError as exc:
        raise PdbError('IPI_GRAPH_INVALID_NAME_ENCODING') from exc
    return name

def _ipi_slots(kind, raw):
    """Return bounded (relation, byte offset, target space, index, scope hold).

    The output uses offsets from the start of the full CodeView record. The
    metadata is not sufficient to interpret producer-specific function scopes
    or source-line/build provenance semantics.
    """
    payload = raw[4:]
    if kind in _IPI_FUNC:
        if len(payload) < 9:
            raise PdbError('IPI_GRAPH_TRUNCATED_FUNCTION_ID')
        _ipi_name(payload, 8)
        scope, typ = struct.unpack_from('<II', payload)
        slots = [('function_signature', 8, 'tpi', typ, False)]
        if scope:
            slots.append(('function_scope', 4, 'tpi', scope, True))
        return slots
    if kind == _IPI_UDT_SRC_LINE:
        if len(payload) != 12:
            raise PdbError('IPI_GRAPH_INVALID_UDT_SRC_LINE_LENGTH')
        typ, src, line = struct.unpack('<III', payload)
        return [('udt_source_type', 4, 'tpi', typ, False),
                ('udt_source_string', 8, 'ipi', src, False)]
    if kind == _IPI_BUILDINFO:
        if len(payload) < 2:
            raise PdbError('IPI_GRAPH_TRUNCATED_BUILDINFO')
        count = struct.unpack_from('<H', payload)[0]
        finish = 2 + count * 4
        if finish > len(payload) or not _ipi_padding(payload[finish:]):
            raise PdbError('IPI_GRAPH_INVALID_BUILDINFO_LENGTH')
        return [('buildinfo_item', 6 + 4*n, 'ipi',
                 struct.unpack_from('<I', payload, 2 + 4*n)[0], False)
                for n in range(count)]
    if kind == _IPI_STRING_ID:
        if len(payload) < 5:
            raise PdbError('IPI_GRAPH_TRUNCATED_STRING_ID')
        parent = struct.unpack_from('<I', payload)[0]
        _ipi_name(payload, 4)
        return [('string_parent', 4, 'ipi', parent, False)] if parent else []
    return None

def build_types(pdb, *, producer='unknown', provenance='workbench PDB input'):
    """Return a combined TPI + IPI source-backed, non-writable graph.

    Keeps TPI and IPI node identities and original record indices distinct;
    reuses existing bounded TPI graph, validated PDB stream readers and the
    generic graph contract. Only independently evidenced IPI leaf families are
    parsed. Caller MUST NOT use this result to emit or rewrite PDB data.
    """
    tpi_snapshot, tpi_report = build_tpi(pdb, producer=producer, provenance=provenance)
    source = tpi_snapshot.sources[0]
    raw_ipi = pdb.msf.read_stream(4)
    rows = _raw_rows(raw_ipi, pdb.ipi())
    # This is read-only header evidence, not an index reconstruction gate.
    # Some test read wrappers deliberately do not expose the stream directory:
    # report that scope as uninspected rather than asserting a false PASS.
    declared_hash = struct.unpack_from('<H', raw_ipi, 20)[0]
    stream_directory = getattr(pdb.msf, 'streams', None)
    stream_count = len(stream_directory) if stream_directory is not None else None
    if declared_hash == 0xffff:
        hash_status = 'HASHLESS'
    elif stream_count is None:
        hash_status = 'UNINSPECTED_STREAM_DIRECTORY'
    elif declared_hash >= stream_count or stream_directory[declared_hash] is None:
        hash_status = 'HASH_STREAM_OUT_OF_RANGE'
    else:
        hash_status = 'HASH_STREAM_PRESENT_UNCERTIFIED'
    ipi_producer = {'declared_hash_stream': declared_hash,
                    'msf_stream_count': stream_count,
                    'hash_status': hash_status,
                    'writer_admission': False}
    ipi_locations = {idx: Location(source.id, 'ipi', stream=4,
                             type_index=idx, record_offset=off)
                     for idx, off, _, _, _ in rows}
    tpi_locations = {n.location.type_index: n.location
                     for n in tpi_snapshot.nodes}
    locations = {'ipi': ipi_locations, 'tpi': tpi_locations}
    evidence = list(tpi_snapshot.evidence)
    holds = list(tpi_snapshot.holds)
    nodes = list(tpi_snapshot.nodes)
    edges = list(tpi_snapshot.edges)
    counts = Counter()
    catalog = []
    leaf_counts = Counter()
    namespace_slots = Counter()
    relation_counts = Counter()
    tpi_kinds = {n.location.type_index: int(n.record_kind, 16)
                 for n in tpi_snapshot.nodes}
    ipi_kinds = {idx: kind for idx, _, kind, _, _ in rows}

    def held_edge(loc, relation, space, dest, raw, position, ordinal, reason):
        ev = Evidence(source.id, 'IPI raw record '+relation, _SHA(raw), position, 4, record_locator=loc.id)
        evidence.append(ev)
        candidate = Edge(loc.id, relation, space, dest.id if dest else None,
                         'held', (ev.id,), position, 4, 'raw_record',
                         hold_id='pending', occurrence=ordinal)
        h = Hold(source.id, 'unsupported_producer', candidate.id, reason, (ev.id,))
        holds.append(h)
        edges.append(Edge(loc.id, relation, space, dest.id if dest else None,
                          'held', (ev.id,), position, 4, 'raw_record',
                          hold_id=h.id, occurrence=ordinal))
        counts['ipi_producer_scope_holds'] += 1

    for idx, offset, kind, raw, decoded in rows:
        leaf_counts['0x%04x'%kind] += 1
        loc = ipi_locations[idx]
        ev = Evidence(source.id, 'framed original IPI record 0x%x' % idx,
                      _SHA(raw), 0, len(raw), record_locator=loc.id)
        evidence.append(ev)
        slots = _ipi_slots(kind, raw)
        if slots is None:
            h = Hold(source.id, 'unknown_leaf', loc.id,
                     'IPI_LEAF_NOT_MIGRATED_PASS2D:0x%04x' % kind, (ev.id,))
            holds.append(h)
            nodes.append(Node(loc, '0x%04x' % kind, 'held', _SHA(raw),
                              len(raw), (ev.id,), h.id))
            counts['ipi_unsupported_leaf_records'] += 1
            catalog.append({'type_index': idx, 'node_id': loc.id,
                            'kind': '0x%04x' % kind, 'state': 'held',
                            'reference_slots': 0})
            continue
        # These records identify source/build data and functions, but even
        # valid relationships do not certify semantic or ABI completeness.
        h = Hold(source.id, 'unsupported_geometry', loc.id,
                 'IPI_SEMANTICS_NOT_CERTIFIED_PASS2D', (ev.id,))
        holds.append(h)
        nodes.append(Node(loc, '0x%04x' % kind, 'partial', _SHA(raw),
                          len(raw), (ev.id,), h.id))
        ordinals = Counter()
        for relation, position, space, target, scope_hold in slots:
            namespace_slots[space] += 1
            relation_counts[relation] += 1
            if position + 4 > len(raw) or struct.unpack_from('<I', raw, position)[0] != target:
                raise PdbError('IPI_GRAPH_INVALID_TYPE_SLOT')
            dest = locations[space].get(target)
            ordinal = ordinals[relation]
            ordinals[relation] += 1
            if scope_hold:
                # The independent Clang/LLD fixture interprets this as a TPI
                # index; that behavior is NOT assumed for arbitrary producers.
                held_edge(loc, relation, space, dest, raw, position, ordinal,
                          'FUNC_SCOPE_PRODUCER_INDEX_SPACE_UNCERTIFIED')
            elif target < 0x1000:
                # Preserve raw evidence for primitive/sentinel operands.
                held_edge(loc, relation, space, None, raw, position, ordinal,
                          'PRIMITIVE_OR_SENTINEL_INDEX:0x%x' % target)
                counts['ipi_primitive_holds'] += 1
            else:
                if dest is None:
                    raise PdbError('IPI_GRAPH_DANGLING_%s_INDEX:0x%x' %
                                   (space.upper(), target))
                # A present index is not sufficient when the leaf requires a
                # specific target record family. Reject wrong-kind edges.
                if relation == 'function_signature' and tpi_kinds[target] not in (_PROCEDURE, _MFUNCTION):
                    raise PdbError('IPI_GRAPH_WRONG_SIGNATURE_KIND:0x%x' % target)
                if relation == 'udt_source_type' and tpi_kinds[target] not in _UDT:
                    raise PdbError('IPI_GRAPH_WRONG_UDT_KIND:0x%x' % target)
                if relation in ('udt_source_string', 'buildinfo_item', 'string_parent') and ipi_kinds[target] != _IPI_STRING_ID:
                    raise PdbError('IPI_GRAPH_WRONG_STRING_KIND:0x%x' % target)
                reference = Evidence(source.id, 'IPI raw record '+relation,
                                     _SHA(raw), position, 4, record_locator=loc.id)
                evidence.append(reference)
                edges.append(Edge(loc.id, relation, space, dest.id, 'supported',
                                  (reference.id,), position, 4, 'raw_record',
                                  occurrence=ordinal))
                counts['ipi_indexed_edges'] += 1
            counts['ipi_reference_slots'] += 1
        counts['ipi_supported_leaf_records'] += 1
        catalog.append({'type_index': idx, 'node_id': loc.id,
                        'kind': '0x%04x' % kind, 'state': 'partial',
                        'reference_slots': len(slots)})
    result = snapshot_of((source,), evidence, holds, nodes, edges)
    summary = {'pdb_sha256': source.pdb_sha256, 'source_id': source.id,
               'streams': (2, 4), 'tpi_records': tpi_report['tpi_records'],
               'ipi_records': len(rows), 'counts': dict(sorted(counts.items())),
               'ipi_catalog': catalog,
               'ipi_leaf_counts': dict(sorted(leaf_counts.items())),
               'ipi_producer': ipi_producer,
               'ipi_reference_namespace_slots': dict(sorted(namespace_slots.items())),
               'ipi_reference_relation_slots': dict(sorted(relation_counts.items())),
               'node_states': dict(sorted(Counter(n.state for n in result.nodes).items())),
               'edge_states': dict(sorted(Counter(e.state for e in result.edges).items())),
               'snapshot_id': result.id, 'tpi_snapshot_id': tpi_snapshot.id,
               'write_authorized': False,
               'scope': 'Bounded TPI and IPI type nodes, function ID signature links, '
                        'UDT-source, string-parent and build-info links; function '
                        'scopes producer-held, other ABI/symbol semantics uncertified'}
    return result, summary
