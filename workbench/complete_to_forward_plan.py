"""V5-05: bounded, source-pinned *read-only* complete-UDT forward impact plans.

This module only joins independently decoded evidence; it does not invoke an
Editor, make CodeView records, repair producer indexes, or authorize writing.
Every caller-selected record is identified by its ORIGINAL raw record digest.
"""
from collections import Counter, defaultdict
import hashlib
import re
import struct

from .errors import PdbError
from . import codeview, reference_graph
from .util import file_sha256

_SHA = re.compile(r'[0-9a-f]{64}\Z')
_CLASS_LEAVES = frozenset((codeview.LF_CLASS, codeview.LF_STRUCTURE))
_SIZE_SENSITIVE = frozenset(('field_member', 'field_base', 'field_virtual_base',
    'field_indirect_virtual_base', 'array_element', 'argument', 'procedure_return'))
_PROVENANCE = frozenset(('udt_source_type',))


def _require(ok, reason):
    if not ok:
        raise PdbError('FORWARD_PLAN_' + reason)


def _allow_record_padding(tail):
    return tail in (b'', b'\xf1', b'\xf2\xf1', b'\xf3\xf2\xf1')


def _unique_name(record):
    """Parse an optional unique CodeView name without guessing its grammar."""
    payload = record.payload
    props = struct.unpack_from('<H', payload, 2)[0]
    if props & ~0x0280:
        return None, 'UNSUPPORTED_UDT_PROPERTY_BITS'
    size, pos = codeview.numeric_leaf(payload, 16)
    _require(size is not None and pos >= 18 and pos < len(payload), 'MALFORMED_UDT_SIZE')
    primary_end = payload.find(b'\x00', pos)
    _require(primary_end > pos, 'MALFORMED_UDT_NAME')
    primary = payload[pos:primary_end].decode('utf-8', 'strict')
    _require(primary == record.name, 'SOURCE_NAME_MISMATCH')
    if props & 0x200:
        unique_end = payload.find(b'\x00', primary_end+1)
        _require(unique_end > primary_end+1, 'MALFORMED_UDT_UNIQUE_NAME')
        unique = payload[primary_end+1:unique_end].decode('utf-8', 'strict')
        _require(_allow_record_padding(payload[unique_end+1:]), 'UDT_UNIQUE_TRAILING_BYTES')
        return unique, None
    _require(_allow_record_padding(payload[primary_end+1:]), 'UDT_NAME_TRAILING_BYTES')
    return None, None


def inspect(pdb, *, targets, expected_source_sha256, max_source_bytes=256*1024*1024,
            max_hits=1024, max_targets=16, max_symbol_records=200000):
    """Report exact physical evidence and holds for caller-selected TPI UDTs.

    ``targets``: 1..16 dicts with type_index, kind (integer CodeView leaf),
    name, raw_record_sha256 and evidence (opaque nonempty caller string).
    The caller owns all native-layout and source semantic decisions.
    The returned plan is NEVER an editor admission token or writer preflight.
    """
    _require(type(expected_source_sha256) is str and
             _SHA.fullmatch(expected_source_sha256) is not None, 'BAD_SOURCE_PIN')
    for n, limit in ((max_source_bytes, 1024*1024*1024),
                     (max_hits, 100000), (max_targets, 32),
                     (max_symbol_records, 2000000)):
        _require(type(n) is int and 1 <= n <= limit, 'INVALID_RESOURCE_BUDGET')
    _require(type(targets) in (tuple,list) and 1 <= len(targets) <= max_targets,
             'INVALID_TARGET_COUNT')
    _require(pdb.path.stat().st_size <= max_source_bytes, 'SOURCE_SIZE_BUDGET')
    _require(file_sha256(pdb.path) == expected_source_sha256,
             'STALE_SOURCE_SHA256')
    allowed = {'type_index','kind','name','raw_record_sha256','evidence'}
    indexed = {}
    for row in targets:
        _require(type(row) is dict and set(row) == allowed, 'INVALID_TARGET_SHAPE')
        index = row['type_index']
        _require(type(index) is int and index>=0x1000, 'INVALID_TYPE_INDEX')
        _require(index not in indexed, 'DUPLICATE_TARGET_INDEX')
        _require(type(row['kind']) is int and row['kind'] in _CLASS_LEAVES,
                 'UNSUPPORTED_TARGET_LEAF')
        _require(type(row['name']) is str and bool(row['name']) and
                 len(row['name'].encode('utf-8')) <= 1024 and '\x00' not in row['name'],
                 'INVALID_TARGET_NAME')
        _require(type(row['raw_record_sha256']) is str and
                 _SHA.fullmatch(row['raw_record_sha256']) is not None,
                 'INVALID_TARGET_DIGEST')
        _require(type(row['evidence']) is str and
                 1 <= len(row['evidence']) <= 4096 and row['evidence'].strip(),
                 'MISSING_CALLER_EVIDENCE')
        indexed[index] = row
    raw_tpi = pdb.msf.read_stream(2)
    _require(raw_tpi is not None and len(raw_tpi) <= max_source_bytes,
             'TPI_SOURCE_BUDGET')
    rows = reference_graph._raw_rows(raw_tpi, pdb.tpi())
    by_idx = {rec[0]:rec for rec in rows}
    _require(set(indexed) <= set(by_idx), 'TARGET_INDEX_MISSING')
    by_name = defaultdict(list)
    fieldlist_owners = defaultdict(list)
    for idx, _, kind, raw, decoded in rows:
        if kind in _CLASS_LEAVES and decoded.name:
            by_name[(kind, decoded.name)].append(idx)
            if not decoded.forward and decoded.field_list:
                fieldlist_owners[decoded.field_list].append(idx)
    checked = []
    offset_to_type_index={r[1]:r[0] for r in rows}
    for idx, target in sorted(indexed.items()):
        _, offset, kind, raw, decoded = by_idx[idx]
        _require(kind == target['kind'], 'TARGET_LEAF_MISMATCH')
        _require(decoded.name == target['name'], 'TARGET_NAME_MISMATCH')
        _require(not decoded.forward, 'TARGET_ALREADY_FORWARD')
        _require(hashlib.sha256(raw).hexdigest()==target['raw_record_sha256'],
                 'TARGET_RAW_RECORD_SHA256_MISMATCH')
        reference_graph._udt_name(raw, kind, decoded)
        unique, unique_hold = _unique_name(decoded)
        holds=[]
        if unique_hold:holds.append(unique_hold)
        same_name = by_name[kind,decoded.name]
        if len(same_name)!=1:
            holds.append('SAME_NAME_CLASS_FORWARD_ALIAS_OR_DUPLICATE')
        # The complete record's existing class count/fields may change, but
        # the impact plan makes no assertion that a native geometry is wrong.
        checked.append({'type_index':idx,'name':decoded.name,
            'kind':'0x%04x'%kind,'record_offset':offset,
            'raw_record_length':len(raw),'raw_record_sha256':target['raw_record_sha256'],
            'original_size':decoded.size,'original_fieldlist':decoded.field_list,
            'source_unique_name':unique, 'same_kind_name_indices':sorted(same_name),
            'caller_evidence':target['evidence'], 'structural_holds':holds})
    # The inventory itself is strictly bounded. It explicitly preserves
    # unknown record families, opaque C11/C13 and producer-index holds.
    scan = pdb.inspect_cross_stream_type_dependencies(
        target_type_indices=sorted(indexed),max_source_bytes=max_source_bytes,
        max_symbol_records=max_symbol_records,max_hits=max_hits)
    _require(scan['source_sha256']==expected_source_sha256, 'CENSUS_SOURCE_MISMATCH')
    global_holds = set(scan['explicit_holds'])
    global_holds.add('NO_VERIFIED_COMPLETE_TO_FORWARD_WRITER_PROFILE')
    global_holds.add('TPI_IPI_GSI_PSI_DBI_C11_C13_PRODUCER_CLOSURE_NOT_CERTIFIED')
    if scan['truncated_hits'] or scan['truncated_indirect_hits']:
        global_holds.add('DEPENDENCY_HIT_OUTPUT_TRUNCATED')
    if len(rows) != scan['type_records']['tpi']:
        raise PdbError('FORWARD_PLAN_TPI_CENSUS_DISAGREEMENT')
    # Independently re-read every materialized physical reference slot. The
    # inventory supplies the framing; this pass compares actual original
    # CodeView bytes and hashes, not merely the inventory's own statements.
    stream_cache={}
    for hit in scan['hits']:
        sid=hit['stream']
        if sid not in stream_cache:
            source_stream=pdb.msf.read_stream(sid)
            _require(source_stream is not None, 'REFERENCED_STREAM_MISSING')
            stream_cache[sid]=source_stream
        data=stream_cache[sid]
        start=hit['record_offset']
        _require(0 <= start <= len(data)-4, 'REFERENCED_RECORD_OFFSET')
        length=struct.unpack_from('<H',data,start)[0]
        end=start+length+2
        _require(length >= 2 and end <= len(data), 'REFERENCED_RECORD_EXTENT')
        raw=data[start:end]
        field=hit['field_offset']
        _require(field >= 4 and field+4 <= len(raw), 'REFERENCED_FIELD_EXTENT')
        _require(hashlib.sha256(raw).hexdigest()==hit['record_sha256'],
                 'REFERENCED_RECORD_SHA256_MISMATCH')
        _require(struct.unpack_from('<I',raw,field)[0]==hit['target_type_index'],
                 'REFERENCED_TYPE_INDEX_MISMATCH')
        hit['independent_original_slot_verified']=True
    for target in checked:
        idx=target['type_index']
        incoming=[x for x in scan['hits'] if x['target_type_index']==idx]
        indirect=[x for x in scan['indirect_procedure_dependents']
                  if x['backing_tpi_index']==idx]
        direct_holds=set(target.pop('structural_holds'))
        relations=Counter(x['relation'] for x in incoming)
        for entry in incoming:
            if entry['relation'] in _SIZE_SENSITIVE:
                direct_holds.add('SIZE_SENSITIVE_OR_BY_VALUE_DEPENDENCY_OBSERVED')
            if entry['relation'] in _PROVENANCE:
                direct_holds.add('IPI_SOURCE_LOCATION_ASSOCIATION_REQUIRES_REVIEW')
            if entry['source_space']=='tpi' and entry['relation']=='field_member':
                src = offset_to_type_index.get(entry['record_offset'])
                entry['potential_fieldlist_owners']=sorted(fieldlist_owners.get(src,()))
        if indirect:
            direct_holds.add('INDIRECT_PROCEDURE_TYPE_DEPENDENCY_OBSERVED')
        target.update({'observed_inbound_count':len(incoming),
            'observed_inbound_relations':dict(sorted(relations.items())),
            'observed_direct_hits':incoming,'observed_indirect_procedure_hits':indirect,
            'target_holds':sorted(direct_holds),
            'layout_and_alias_clear_for_review':not bool(direct_holds),
            'write_authorized':False})
    _require(file_sha256(pdb.path)==expected_source_sha256,
             'SOURCE_CHANGED_DURING_PLAN')
    return {'schema':'pe_pdb_workbench.complete_to_forward_impact.v1',
        'status':'HELD_READ_ONLY_PLAN','source_sha256':expected_source_sha256,
        'target_namespace':'TPI','targets':checked,
        'target_count':len(checked),
        'observed_match_count':scan['match_count'],
        'observed_indirect_match_count':scan['indirect_match_count'],
        'physical_hits_returned':scan['returned_hits'],
        'physical_hits_truncated':scan['truncated_hits'],
        'stream_roles':scan['stream_roles'],
        'ipi_hash_profile':scan['ipi_hash_profile'],
        'module_count':scan['module_count'],
        'opaque_line_bytes':scan['opaque_line_bytes'],
        'unparsed_symbol_kinds':scan['unsupported_symbol_kinds'],
        'global_holds':sorted(global_holds),
        'producer_specific_writer_profile':None,
        'conversion_candidate_emitted':False,
        'complete_dependency_closure_certified':False,
        'native_abi_certified':False,
        'writer_admission':False,'seed_promotion_authorized':False}
