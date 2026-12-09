"""Step 4D: independent byte-level witnesses for *observed* cross-stream TI slots.

Never infer that a complete census of PDB dependencies has been reached. The
source-pinned Step 4A/C inventory supplies candidate coordinates; this module
re-reads the original physical CodeView records independently, verifies their
identity and exact encoded slots, and separates direct TI fields from indirect
S_PROCREF backing relationships. This is a read-only diagnostic, not a writer.
"""
import hashlib
import json
import re
import struct
from collections import Counter

from .errors import PdbError
from . import cross_stream_inventory


_HEX64 = re.compile(r'[0-9a-f]{64}\Z')


def _require(ok, code):
    if not ok:
        raise PdbError('CROSS_STREAM_WITNESS_' + code)


def _digest(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def _record(stream, offset, *, type_stream=False):
    _require(type(offset) is int and offset >= (56 if type_stream else 0),
             'BAD_RECORD_OFFSET')
    _require(offset + 4 <= len(stream), 'RECORD_OUT_OF_RANGE')
    length, kind = struct.unpack_from('<HH', stream, offset)
    _require(length >= 2 and offset + length + 2 <= len(stream),
             'RECORD_TRUNCATED')
    return stream[offset:offset+length+2], kind


def _identity(raw, claimed_sha, code):
    _require(hashlib.sha256(raw).hexdigest() == claimed_sha, code)


def inspect(pdb, *, target_type_indices, expected_source_sha256,
            max_hits=512, max_source_bytes=256*1024*1024,
            max_symbol_bytes=64*1024*1024, max_symbol_records=200000,
            max_type_bytes=64*1024*1024, max_modules=10000):
    """Produce individually witnessed original TI references, *with holds*.

    Requires explicit original SHA-256 and 1..32 distinct original TPI indices.
    `max_hits` caps materialized witnesses, not the inventory's total count;
    truncation is explicitly recorded and never interpreted as complete.
    All fixed-width fields are verified against original raw CodeView records,
    including S_PROCREF's one-based module linkage (not a direct TypeIndex).
    """
    _require(type(expected_source_sha256) is str and
             _HEX64.fullmatch(expected_source_sha256) is not None,
             'INVALID_SOURCE_PIN')
    _require(isinstance(target_type_indices, (tuple, list)) and
             1 <= len(target_type_indices) <= 32 and
             all(type(x) is int and 0x1000 <= x <= 0xffffffff
                 for x in target_type_indices) and
             len(set(target_type_indices)) == len(target_type_indices),
             'INVALID_TARGETS')
    _require(type(max_hits) is int and 0 < max_hits <= 65536,
             'INVALID_HIT_LIMIT')
    _require(_digest(pdb.path) == expected_source_sha256,
             'SOURCE_PIN_MISMATCH')
    original = expected_source_sha256
    inv = cross_stream_inventory.inspect(
        pdb, target_type_indices=sorted(target_type_indices),
        max_hits=max_hits, max_source_bytes=max_source_bytes,
        max_symbol_bytes=max_symbol_bytes,
        max_symbol_records=max_symbol_records,
        max_type_bytes=max_type_bytes, max_modules=max_modules)
    _require(inv['source_sha256'] == original and
             inv['target_type_indices'] == sorted(target_type_indices),
             'INVENTORY_SOURCE_IDENTITY')
    cache = {}

    def raw_stream(sid):
        _require(type(sid) is int and sid >= 0, 'STREAM_ID')
        if sid not in cache:
            raw = pdb.msf.read_stream(sid)
            _require(raw is not None and len(raw) <= max_source_bytes,
                     'STREAM_NOT_AVAILABLE')
            cache[sid] = raw
        return cache[sid]

    witnessed = []
    unique = set()
    by_target = {str(t): {'direct': 0, 'indirect': 0,
                          'direct_streams': []} for t in sorted(target_type_indices)}
    # This is *not* a second parser accepting arbitrary byte-pattern matches.
    # Every hit must be a field located by the existing strict inventory.
    for hit in inv['hits']:
        space = hit['source_space']
        _require(space in ('tpi', 'ipi', 'global_symbol', 'module_symbol'),
                 'UNSUPPORTED_HIT_SPACE')
        sid, begin = hit['stream'], hit['record_offset']
        field, width = hit['field_offset'], hit['field_width']
        key = (space, sid, begin, field)
        _require(key not in unique, 'DUPLICATE_PHYSICAL_FIELD')
        unique.add(key)
        _require(type(field) is int and type(width) is int and width == 4,
                 'UNSUPPORTED_FIELD_WIDTH')
        raw, kind = _record(raw_stream(sid), begin,
                            type_stream=space in ('tpi', 'ipi'))
        _require(field >= 4 and field+4 <= len(raw), 'FIELD_OUT_OF_RECORD')
        _require(struct.unpack_from('<I', raw, field)[0] ==
                 hit['target_type_index'], 'TYPE_SLOT_VALUE_MISMATCH')
        _identity(raw, hit['record_sha256'], 'RECORD_HASH_MISMATCH')
        kind_label = ('0x%04x' % kind)
        if space in ('tpi', 'ipi'):
            _require(hit['record_kind'] == kind_label,
                     'TYPE_RECORD_KIND_MISMATCH')
        else:
            from .cross_stream_inventory import _KINDS
            _require(kind in _KINDS and
                     hit['record_kind'] == _KINDS[kind][0] and
                     field == _KINDS[kind][1], 'SYMBOL_KIND_FIELD_MISMATCH')
        target = str(hit['target_type_index'])
        _require(target in by_target, 'UNREQUESTED_TARGET')
        by_target[target]['direct'] += 1
        by_target[target]['direct_streams'].append(sid)
        witnessed.append({
            'source_space': space, 'stream': sid,
            'module_index': hit['module_index'],
            'record_offset': begin, 'record_kind': hit['record_kind'],
            'field_offset': field, 'field_width': width,
            'target_tpi_index': hit['target_type_index'],
            'record_sha256': hit['record_sha256'],
            'relation': hit['relation'],
            'original_slot_verified': True})

    indirect = []
    indirect_unique = set()
    for dep in inv['indirect_procedure_dependents']:
        gs, go = dep['global_stream'], dep['global_reference_offset']
        ms, mo = dep['module_stream'], dep['module_record_offset']
        key = (gs, go, ms, mo)
        _require(key not in indirect_unique, 'DUPLICATE_INDIRECT_LINK')
        indirect_unique.add(key)
        global_record, global_kind = _record(raw_stream(gs), go)
        module_record, module_kind = _record(raw_stream(ms), mo)
        _require(global_kind == 0x1125 and module_kind in (0x110f, 0x1110),
                 'BAD_INDIRECT_LINK_KINDS')
        _require(len(global_record) >= 14 and len(module_record) >= 32,
                 'TRUNCATED_INDIRECT_LINK')
        _require(struct.unpack_from('<I', global_record, 8)[0] == mo,
                 'INDIRECT_MODULE_OFFSET_MISMATCH')
        _require(struct.unpack_from('<H', global_record, 12)[0] ==
                 dep['module_index'] + 1, 'INDIRECT_IMOD_MISMATCH')
        _require(dep['backing_type_field_offset'] == 28 and
                 struct.unpack_from('<I', module_record, 28)[0] ==
                 dep['backing_tpi_index'], 'INDIRECT_TYPE_MISMATCH')
        _require(hashlib.sha256(global_record).hexdigest() ==
                 dep['global_record_sha256'] and
                 hashlib.sha256(module_record).hexdigest() ==
                 dep['module_record_sha256'], 'INDIRECT_RECORD_HASH_MISMATCH')
        target = str(dep['backing_tpi_index'])
        _require(target in by_target, 'UNREQUESTED_INDIRECT_TARGET')
        by_target[target]['indirect'] += 1
        indirect.append({
            'target_tpi_index': dep['backing_tpi_index'],
            'global_stream': gs, 'global_reference_offset': go,
            'global_record_sha256': dep['global_record_sha256'],
            'module_index': dep['module_index'], 'module_stream': ms,
            'module_record_offset': mo,
            'module_record_sha256': dep['module_record_sha256'],
            'module_type_field_offset': 28,
            'one_based_imod_verified': True,
            'module_offset_verified': True,
            'type_index_is_not_encoded_in_global_reference': True})

    for value in by_target.values():
        value['direct_streams'] = sorted(set(value['direct_streams']))
    _require(len(witnessed) == inv['returned_hits'] and
             len(indirect) == inv['returned_indirect_hits'],
             'INVENTORY_WITNESS_COUNT_MISMATCH')
    truncated = inv['truncated_hits'] or inv['truncated_indirect_hits']
    holds = set(inv['explicit_holds'])
    if truncated: holds.add('TARGET_WITNESS_MATERIALIZATION_TRUNCATED')
    # Explicitly hold all types of dependency the existing inventory does not
    # parse. No source-independent "closure complete" branch exists.
    holds.add('CROSS_STREAM_PRODUCER_WIDE_CLOSURE_UNPROVEN')
    report = {
        'status': 'read_only_witnessed_partial_dependencies',
        'source_sha256': original,
        'target_namespace': 'tpi', 'targets': sorted(target_type_indices),
        'graph_validation': inv['type_graph_validation'],
        'inventory_match_count': inv['match_count'],
        'witnessed_direct_count': len(witnessed),
        'inventory_indirect_match_count': inv['indirect_match_count'],
        'witnessed_indirect_count': len(indirect),
        'all_reported_target_occurrences_witnessed': not truncated,
        'observed_streams': sorted({h['stream'] for h in witnessed}),
        'target_census': by_target,
        'direct_witnesses': witnessed,
        'indirect_witnesses': indirect,
        'uninspected_symbol_streams': inv['counts'].get('unparsed_symbol_streams',0),
        'unknown_symbol_record_kinds': inv['unsupported_symbol_kinds'],
        'producer_holds': sorted(holds),
        'write_authorized': False,
        'whole_pdb_dependency_closure_certified': False,
        'native_abi_certified': False,
        'seed_promotion_authorized': False,
    }
    report['witness_sha256'] = hashlib.sha256(json.dumps(
        report, sort_keys=True, separators=(',',':'), ensure_ascii=True
    ).encode('ascii')).hexdigest()
    _require(_digest(pdb.path) == original, 'SOURCE_CHANGED_DURING_INSPECTION')
    return report
