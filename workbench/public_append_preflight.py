"""V5-06. Source-pinned, read-only S_PUB32 append feasibility and producer census.

This module cannot publish a candidate. Source PE coordinate checks do not prove
DBI/CodeView segment binding, and component reader success is never write authority.
"""
import re
from collections import Counter
from pathlib import Path

from .errors import PdbError, WorkbenchError
from .util import file_sha256

_SHA = re.compile(r'[0-9a-f]{64}\Z')
_MAX_U32 = 0xffffffff
_MAX_U16 = 0xffff
_ALLOWED_FLAGS = 0x0f  # CV_PUBSYMFLAGS documented low bits; unrecognized bits are held.


def _require(condition, code):
    if not condition:
        raise PdbError('PUBLIC_APPEND_' + code)


def _pin(value, name):
    _require(type(value) is str and _SHA.fullmatch(value) is not None,
             'INVALID_' + name + '_SHA256')


def _positive(value, limit, name):
    _require(type(value) is int and 1 <= value <= limit, 'INVALID_' + name)


def _entry(row, use_pe):
    allowed = {'name', 'segment', 'offset', 'flags'}
    if use_pe:
        allowed |= {'pe_section_index', 'rva', 'va', 'file_offset', 'section_binding_evidence'}
    _require(type(row) is dict and {'name', 'segment', 'offset', 'flags'} <= set(row)
             and set(row) <= allowed, 'INVALID_SYMBOL_FIELDS')
    name = row['name']
    _require(type(name) is str and 1 <= len(name.encode('utf-8')) <= 1024
             and '\x00' not in name and all(ord(c) >= 32 for c in name),
             'INVALID_SYMBOL_NAME')
    for key, limit in (('segment', _MAX_U16), ('offset', _MAX_U32),
                       ('flags', _MAX_U32)):
        _require(type(row[key]) is int and 0 <= row[key] <= limit,
                 'INVALID_' + key.upper())
    if use_pe:
        _require(type(row.get('pe_section_index')) is int and
                 1 <= row['pe_section_index'] <= _MAX_U16, 'PE_SECTION_INDEX_REQUIRED')
        _require(type(row.get('section_binding_evidence')) is str and
                 bool(row['section_binding_evidence'].strip()) and
                 len(row['section_binding_evidence']) <= 2048,
                 'PE_SECTION_BINDING_EVIDENCE_REQUIRED')
        for key in ('rva', 'file_offset'):
            if key in row:
                _require(type(row[key]) is int and 0 <= row[key] <= _MAX_U32,
                         'INVALID_PE_' + key.upper())
        if 'va' in row:
            _require(type(row['va']) is int and 0 <= row['va'] < (1 << 64),
                     'INVALID_PE_VA')
    return row


def _source_component(component):
    """Read-only source profile: never equate PASS with permission to rebuild."""
    if component['status'] == 'PASS':
        observation = component.get('observations', component)
        return {'status': 'OBSERVED_READ_ONLY',
                'reader_status': component.get('reader_status', component['status']),
                'source_holds': observation.get('explicit_holds', []),
                'writer_admission': False}
    return {'status': 'HELD', 'reason': component.get('reason', 'UNKNOWN_PRODUCER'),
            'observations': component.get('observations'), 'writer_admission': False}


def inspect(pdb, *, expected_source_sha256, symbols, pe_path=None,
            expected_pe_sha256=None, max_source_bytes=256*1024*1024,
            max_symbols=64, max_existing_publics=200000,
            max_existing_symbols=200000, max_pe_bytes=1024*1024*1024):
    """Inspect requested new publics and separate physical producer families.

    Each symbol requires `name`, `segment`, `offset`, `flags`. Optional PE
    mapping additionally requires `pe_section_index` and an explicit caller
    evidence string. `pe_section_index` is NOT derived from `segment`.
    PDB→PE binding remains HELD even when external evidence is supplied,
    because this core reader does not establish independent DBI section closure.
    """
    _pin(expected_source_sha256, 'SOURCE')
    for value, limit, name in (
            (max_source_bytes, 1024*1024*1024, 'SOURCE_BUDGET'),
            (max_symbols, 1024, 'SYMBOL_BUDGET'),
            (max_existing_publics, 1000000, 'PUBLIC_COUNT_BUDGET'),
            (max_existing_symbols, 1000000, 'SYMBOL_COUNT_BUDGET'),
            (max_pe_bytes, 2*1024*1024*1024, 'PE_BUDGET')):
        _positive(value, limit, name)
    _require(type(symbols) in (tuple, list) and 1 <= len(symbols) <= max_symbols,
             'INVALID_BATCH_SIZE')
    _require(pdb.path.is_file() and not pdb.path.is_symlink() and
             pdb.path.stat().st_size <= max_source_bytes, 'SOURCE_UNAVAILABLE_OR_BUDGET')
    _require(file_sha256(pdb.path) == expected_source_sha256, 'STALE_SOURCE_SHA256')
    use_pe = pe_path is not None
    _require((not use_pe and expected_pe_sha256 is None) or use_pe,
             'PE_PIN_WITHOUT_PE_SOURCE')
    if use_pe:
        _pin(expected_pe_sha256, 'PE')
        from .pe import PE
        pe_path = Path(pe_path)
        _require(pe_path.is_file() and not pe_path.is_symlink() and
                 pe_path.stat().st_size <= max_pe_bytes,
                 'PE_UNAVAILABLE_OR_BUDGET')
        _require(file_sha256(pe_path) == expected_pe_sha256, 'STALE_PE_SHA256')
        try:
            pe = PE(pe_path)
            pe._require_amd64()
        except WorkbenchError as exc:
            raise PdbError('PUBLIC_APPEND_UNSUPPORTED_PE:' + str(exc)) from exc
    else:
        pe = None
    submitted = [_entry(row, use_pe) for row in symbols]
    from . import codeview
    # Strict original decoder; never normalize unknown producer bytes.
    census = pdb.inspect_public_symbol_counts(
        expected_source_sha256=expected_source_sha256,
        max_source_bytes=max_source_bytes,
        max_symbols=max_existing_symbols,
        max_publics=max_existing_publics)
    original = pdb.publics()
    _require(len(original) == census['public_symbols'], 'SOURCE_PUBLIC_CENSUS_DISAGREEMENT')
    name_index = Counter(item.name for item in original)
    folded_index = Counter(item.name.casefold() for item in original)
    addr_index = Counter((item.segment, item.offset) for item in original)
    planned_names = Counter(row['name'] for row in submitted)
    planned_folded = Counter(row['name'].casefold() for row in submitted)
    planned_addrs = Counter((row['segment'], row['offset']) for row in submitted)
    rows = []
    for row in submitted:
        reasons=[]; holds=[]; pe_observation=None
        if row['segment'] == 0:
            reasons.append('ZERO_PDB_SEGMENT_NOT_ADMITTED')
        if row['flags'] & ~_ALLOWED_FLAGS:
            reasons.append('UNRECOGNIZED_S_PUB32_FLAGS')
        if name_index[row['name']]:
            reasons.append('EXISTING_PUBLIC_NAME_COLLISION')
        elif folded_index[row['name'].casefold()]:
            reasons.append('EXISTING_PUBLIC_CASEFOLD_COLLISION')
        if addr_index[row['segment'],row['offset']]:
            reasons.append('EXISTING_PUBLIC_ADDRESS_ALIAS')
        if planned_names[row['name']] > 1:
            reasons.append('DUPLICATE_REQUEST_NAME')
        elif planned_folded[row['name'].casefold()] > 1:
            reasons.append('DUPLICATE_REQUEST_CASEFOLD_NAME')
        if planned_addrs[row['segment'],row['offset']] > 1:
            reasons.append('DUPLICATE_REQUEST_ADDRESS_ALIAS')
        if pe is None:
            holds.append('NO_PE_SOURCE_OR_SECTION_BACKING_EVIDENCE')
        else:
            section_index = row['pe_section_index']
            if section_index > len(pe.sections):
                reasons.append('PE_SECTION_INDEX_OUT_OF_RANGE')
            else:
                section = pe.sections[section_index - 1]
                rva = section['rva'] + row['offset']
                observed_va = pe.image_base + rva
                pe_observation = {
                    'pe_section_index': section_index,
                    'pe_section_name': section['name'],
                    'pe_section_rva': section['rva'],
                    'calculated_rva': rva, 'calculated_va': observed_va,
                    'raw_file_backed': False,
                    'section_binding_evidence': row['section_binding_evidence'],
                    'pdb_segment_to_pe_section_independently_verified': False}
                if (rva >= 1 << 32 or row['offset'] >= section['raw_size']):
                    reasons.append('PE_LOCATION_NOT_RAW_FILE_BACKED')
                else:
                    try:
                        runs = list(pe.iter_rva_runs(rva, 1, view='raw'))
                        if len(runs) != 1 or runs[0]['status'] != 'file_backed' or (
                                runs[0]['section'] != section['name']):
                            reasons.append('PE_LOCATION_AMBIGUOUS_OR_UNBACKED')
                        else:
                            pe_observation['raw_file_backed'] = True
                            pe_observation['calculated_file_offset'] = runs[0]['file_offset']
                    except WorkbenchError:
                        reasons.append('PE_LOCATION_UNMAPPABLE')
                for key, calculated in (('rva', rva), ('va', observed_va),
                       ('file_offset',pe_observation.get('calculated_file_offset'))):
                    if key in row and row[key] != calculated:
                        reasons.append('PE_' + key.upper() + '_MISMATCH')
            holds.append('PDB_DBI_TO_PE_SECTION_BINDING_NOT_INDEPENDENTLY_VERIFIED')
        # Lexical and physical conflicts are definite REJECTED; otherwise HELD.
        status = 'REJECTED' if reasons else 'HELD'
        rows.append({'name':row['name'], 'segment':row['segment'],
                     'offset':row['offset'], 'flags':row['flags'],
                     'status':status, 'rejections':sorted(set(reasons)),
                     'holds':sorted(set(holds)), 'pe':pe_observation,
                     'name_collision_count':name_index[row['name']],
                     'address_collision_count':addr_index[row['segment'],row['offset']],
                     'identity_preflight':('REJECTED' if reasons else 'PASS_READ_ONLY'),
                     'writer_admission':False})
    # One source-pinned read-only producer scan; keeps family statuses separate.
    profile = pdb.inspect_candidate_producer_partial(
        max_source_bytes=max_source_bytes,
        max_global_bytes=128*1024*1024,
        max_psi_bytes=128*1024*1024,
        max_gsi_bytes=128*1024*1024,
        max_type_bytes=128*1024*1024,
        max_symbols=max_existing_symbols, max_entries=max_existing_symbols,
        max_publics=max_existing_publics)
    _require(profile['source_sha256']==expected_source_sha256,
             'SOURCE_PROFILE_PIN_MISMATCH')
    families={k:_source_component(v) for k,v in sorted(profile['components'].items())}
    # New public records modify the symbol stream plus PSI hash/address map;
    # GSI and DBI are separately checked for producer/section dependencies.
    global_holds=set(profile['explicit_holds'])
    global_holds.update(('NO_SOURCE_VERIFIED_S_PUB32_PSI_REBUILD_PROFILE',
                         'NO_FULL_DBI_PE_SECTION_CLOSURE',
                         'NO_S_PUB32_WRITER_AUTHORIZATION',
                         'GSI_PSI_DBI_PRODUCER_INDEPENDENT_WRITE_GATES_REQUIRED'))
    if any(v['status']=='HELD' for v in families.values()):
        global_holds.add('ONE_OR_MORE_PRODUCER_COMPONENTS_UNSUPPORTED')
    if pe is not None:
        _require(file_sha256(pe_path)==expected_pe_sha256,'PE_CHANGED_DURING_PREFLIGHT')
    _require(file_sha256(pdb.path)==expected_source_sha256,
             'SOURCE_CHANGED_DURING_PREFLIGHT')
    return {
        'schema':'pe_pdb_workbench.public_append_preflight.v1',
        'status':'HELD_READ_ONLY_PLAN',
        'source_sha256':expected_source_sha256,
        'pe_sha256':expected_pe_sha256 if pe else None,
        'requested_count':len(rows),
        'rejected_count':sum(r['status']=='REJECTED' for r in rows),
        'held_count':sum(r['status']=='HELD' for r in rows),
        'rows':rows,
        'original_publics':len(original),
        'original_symbol_count':census['total_symbol_records'],
        'original_publics_by_section':census['by_section'],
        'physical_producer_families':families,
        'source_producer_index_roles':pdb.dbi(),
        'proposed_changed_stream_roles':['global_symbol_stream','PSI'],
        'independent_preflight_required_roles':['GSI','PSI','DBI','PE_section_binding'],
        'global_holds':sorted(global_holds),
        'pdb_pe_binding_certified':False,
        'producer_rebuild_certified':False,
        'native_abi_certified':False,
        'writer_admission':False,
        'candidate_emitted':False,
        'seed_promotion_authorized':False,
    }
