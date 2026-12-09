"""Phase 2C / WB-06: source-pinned, read-only physical procedure identity census.

A matching section/offset alone is never sufficient evidence that a decorated
S_PUB32 and an S_PROCREF/S_[GL]PROC32 name denote the same C++ function.
The existing strict backing/public reader and all writer gates are untouched.
"""
from collections import Counter, defaultdict
import hashlib
import re
import struct

from .errors import PdbError
from . import legacy_procedure_inventory

_HEX = re.compile(r'^[0-9a-f]{64}$')


def _hash_file(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def _physical_record(raw, at, *, expected_kind=None):
    if type(at) is not int or at < 0 or at + 4 > len(raw):
        raise PdbError('PROC_IDENTITY_BAD_PHYSICAL_RECORD_OFFSET')
    length, kind = struct.unpack_from('<HH', raw, at)
    if length < 2 or at + length + 2 > len(raw):
        raise PdbError('PROC_IDENTITY_BAD_PHYSICAL_RECORD_FRAME')
    if expected_kind is not None and kind != expected_kind:
        raise PdbError('PROC_IDENTITY_PHYSICAL_RECORD_KIND_MISMATCH')
    record = raw[at:at + length + 2]
    return {'symbol_kind': kind, 'record_offset': at,
            'record_length': len(record),
            'record_sha256': hashlib.sha256(record).hexdigest()}


def inspect(pdb, *, expected_source_sha256=None, max_source_bytes=256*1024*1024,
            max_global_symbol_bytes=64*1024*1024, max_publics=250000,
            max_references=150000, max_report_entries=1024,
            max_public_candidates_per_address=12):
    """Compare exact original S_PROCREF / module / S_PUB32 coordinates and names.

    The returned observations never grant type rewriting, name demangling,
    native function identity, PSI/GSI rebuilding or public-symbol merging.
    Reports may be truncated *only in displayed entries*, never in counts.
    """
    budgets = (max_source_bytes, max_global_symbol_bytes, max_publics,
               max_references, max_report_entries, max_public_candidates_per_address)
    if any(type(v) is not int or v < 1 for v in budgets):
        raise PdbError('PROC_IDENTITY_INVALID_BUDGET')
    if expected_source_sha256 is not None and (
        type(expected_source_sha256) is not str or
        _HEX.fullmatch(expected_source_sha256) is None):
        raise PdbError('PROC_IDENTITY_INVALID_EXPECTED_SOURCE_SHA256')
    if pdb.path.stat().st_size > max_source_bytes:
        raise PdbError('PROC_IDENTITY_SOURCE_SIZE_BUDGET')
    original = _hash_file(pdb.path)
    if expected_source_sha256 is not None and original != expected_source_sha256:
        raise PdbError('PROC_IDENTITY_STALE_SOURCE_SHA256')
    stream_id = pdb.dbi()['symbol_stream']
    if stream_id == 0xffff or stream_id >= len(pdb.msf.streams):
        raise PdbError('PROC_IDENTITY_NO_GLOBAL_SYMBOL_STREAM')
    stream_size = pdb.msf.stream_size(stream_id)
    if stream_size is None or stream_size > max_global_symbol_bytes:
        raise PdbError('PROC_IDENTITY_GLOBAL_SYMBOL_BUDGET')
    raw = pdb.msf.read_stream(stream_id)
    if raw is None or len(raw) != stream_size:
        raise PdbError('PROC_IDENTITY_GLOBAL_STREAM_READBACK')
    # Reuse the existing physical inventory. Its holds are not patched or hidden.
    old = legacy_procedure_inventory.inspect(
        pdb, max_references=max_references,
        max_symbol_bytes=max_global_symbol_bytes)
    publics = pdb.publics()
    if len(publics) > max_publics:
        raise PdbError('PROC_IDENTITY_PUBLIC_COUNT_BUDGET')
    by_address = defaultdict(list)
    for public in publics:
        physical = _physical_record(raw, public.record_offset, expected_kind=0x110e)
        record_start = public.record_offset
        record_end = record_start + physical['record_length']
        body = raw[record_start+4:record_end]
        terminator = body.find(b'\0', 10)
        if terminator < 10:
            raise PdbError('PROC_IDENTITY_PHYSICAL_PUBLIC_NAME_MISSING')
        raw_name = body[10:terminator]
        try:
            strict_name = raw_name.decode('utf-8', 'strict')
        except UnicodeError:
            strict_name = None
        if strict_name is not None and strict_name != public.name:
            raise PdbError('PROC_IDENTITY_PUBLIC_NAME_READBACK_DISAGREEMENT')
        if struct.unpack_from('<IIH', body, 0) != (public.flags, public.offset, public.segment):
            raise PdbError('PROC_IDENTITY_PUBLIC_LOCATION_READBACK_DISAGREEMENT')
        by_address[(public.segment, public.offset)].append({
            'name': public.name, 'name_valid_utf8': strict_name is not None,
            'raw_name_sha256': hashlib.sha256(raw_name).hexdigest(),
            'decorated_name': public.name.startswith('?') if strict_name is not None else False,
            'section': public.segment, 'section_offset': public.offset,
            'flags': public.flags, **physical})
    counts = Counter()
    entries = []
    module_cache = {}
    for reference in old['entries']:
        ref_physical = _physical_record(raw, reference['reference_offset'],
                                        expected_kind=0x1125)
        result = {'reference_name': reference['name'],
                  'reference_checksum': reference['checksum'],
                  'raw_imod_one_based': reference['raw_imod'],
                  'module_ordinal_zero_based': reference['module_index'],
                  'module_stream': reference['module_stream'],
                  'module_name': reference['module_name'],
                  'module_procedure_offset': reference['module_offset'],
                  'reference': ref_physical,
                  'backing_procedure': None,
                  'public_at_procedure_address': [],
                  'public_candidates_total': 0,
                  'public_candidates_truncated': False}
        backing = reference['backing_procedure']
        if reference['status'] != 'supported' or backing is None:
            state = 'HELD_' + (reference['reason'] or 'UNKNOWN_BACKING')
        else:
            modstream_id = reference['module_stream']
            if modstream_id not in module_cache:
                module_cache[modstream_id] = pdb.msf.read_stream(modstream_id)
            module_data = module_cache[modstream_id]
            if module_data is None:
                raise PdbError('PROC_IDENTITY_BACKING_STREAM_CHANGED')
            backing_physical = _physical_record(
                module_data, reference['module_offset'],
                expected_kind=backing['record_kind'])
            result['backing_procedure'] = {
                'name': backing['name'], 'section': backing['section'],
                'section_offset': backing['offset'], 'length': backing['length'],
                'type_index': backing['type_index'],
                'type_field_stream_offset': backing['type_field_offset'],
                'scope_end_offset': backing['record_end'], **backing_physical}
            choices = by_address.get((backing['section'], backing['offset']), ())
            result['public_candidates_total'] = len(choices)
            result['public_at_procedure_address'] = [dict(c)
                for c in choices[:max_public_candidates_per_address]]
            result['public_candidates_truncated'] = (len(choices) > max_public_candidates_per_address)
            if not choices:
                state = 'HELD_NO_PUBLIC_AT_PROCEDURE_ADDRESS'
            elif len(choices) != 1:
                state = 'HELD_AMBIGUOUS_PUBLIC_ADDRESS'
            elif not choices[0]['name_valid_utf8']:
                state = 'HELD_INVALID_PUBLIC_UTF8'
            elif choices[0]['name'] != reference['name']:
                state = ('HELD_DECORATED_PUBLIC_NAME_MISMATCH' if
                         choices[0]['decorated_name'] else 'HELD_PUBLIC_NAME_MISMATCH')
            else:
                state = 'EXACT_SOURCE_NAME_AND_ADDRESS'
        result['status'] = state
        counts[state] += 1
        if len(entries) < max_report_entries:
            entries.append(result)
    if _hash_file(pdb.path) != original:
        raise PdbError('PROC_IDENTITY_SOURCE_CHANGED_DURING_INSPECTION')
    holds = sum(value for key, value in counts.items() if key.startswith('HELD_'))
    return {
        'schema': 'pe_pdb_workbench.procedure_identity_reconciliation.v1',
        'status': 'PARTIAL_READ_ONLY' if holds else 'SOURCE_EXACT_MATCHES_READ_ONLY',
        'source_sha256': original,
        'global_symbol_stream': stream_id,
        'global_symbol_stream_sha256': hashlib.sha256(raw).hexdigest(),
        'public_count': len(publics),
        'reference_count': old['reference_count'],
        'exact_source_matches': counts.get('EXACT_SOURCE_NAME_AND_ADDRESS', 0),
        'held_references': holds,
        'counts': dict(sorted(counts.items())),
        'entries': entries,
        'entries_returned': len(entries),
        'entries_omitted_by_report_limit': old['reference_count'] - len(entries),
        'all_references_counted': True,
        'read_only': True,
        'write_authorized': False,
        'native_cpp_identity_certified': False,
        'decorated_name_equivalence_inferred': False,
        'source_abi_certified': False,
        'whole_pdb_dependency_closure_certified': False,
        'seed_promotion_authorized': False,
        'strict_procedure_reader_and_writer_gates_unchanged': True,
        'explicit_holds': [
            'SAME_SECTION_AND_OFFSET_ALONE_DOES_NOT_CERTIFY_FUNCTION_IDENTITY',
            'DECORATED_NAMES_ARE_NOT_DEMANGLED_OR_EQUIVALENCE_MAPPED',
            'MISSING_OR_UNSUPPORTED_MODULE_BACKING_CANNOT_BE_SYNTHESIZED',
            'GSI_PSI_C11_C13_AND_ABI_RECONSTRUCTION_NOT_AUTHORIZED',
            'REPORTED_EXACT_NAMES_ARE_SOURCE_RECORD_EQUALITY_NOT_CXX_SEMANTICS',
        ],
    }
