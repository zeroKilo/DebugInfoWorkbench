"""GW r0.3 Pass05: separately observed existing-PDB producer families.

This module NEVER authorizes writes. Named fixture profiles describe **physical
conditions verified from the file**, not permission provided by user assertions.
Future writers must independently implement producer-specific mutation, saved
binary oracle and pinned-transaction admission. In particular, names of profiles
in these reports are not capability tokens.
"""
import hashlib
import struct
from pathlib import Path

from .errors import PdbError
from .generic_edit_plan import EditPlan, INTENT_KINDS, _canonical, _require, _sha
from .util import file_sha256

SCHEMA = 'pe_pdb_workbench.generic_producer_profiles.v1'
CANONICAL_PUBLIC = 'SYNTHETIC_CANONICAL_PSI_V1'
INDEXED_IPI = 'SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1'


def _record_stream(pdb, namespace, index, max_type_bytes):
    raw=pdb.msf.read_stream(index)
    _require(raw is not None and 56 <= len(raw) <= max_type_bytes,
             'PROFILE_'+namespace+'_TYPE_STREAM_BUDGET')
    header=struct.unpack_from('<5I',raw,0)
    head,first,last,record_size=header[1:]
    _require(56 <= head <= len(raw) and first<=last and
             head+record_size <= len(raw), 'PROFILE_'+namespace+'_TYPE_HEADER')
    hs,aux=struct.unpack_from('<HH',raw,20)
    if hs==0xffff:
        # Hashless isn't an indexed stream. An unexplained auxiliary hash index
        # cannot be treated as a certified hashless producer.
        _require(aux==0xffff,'PROFILE_'+namespace+'_HASHLESS_AUX')
        return {'stream':index,'mode':'hashless','record_count':last-first,
                'header_sha256':hashlib.sha256(raw[:head]).hexdigest(),
                'hash_stream':None,'indexed_readback_verified':False}
    _require(hs>=5 and hs<len(pdb.msf.streams) and hs!=index and
             pdb.msf.stream_size(hs) is not None,
             'PROFILE_'+namespace+'_HASH_STREAM_UNAVAILABLE')
    from .indexed_tpi import inspect
    observed=inspect(raw,pdb.msf.read_stream(hs))
    _require(observed['record_count']==last-first,
             'PROFILE_'+namespace+'_INDEXED_RECORD_COUNT')
    return {'stream':index,'mode':'indexed_v80','record_count':last-first,
            'header_sha256':hashlib.sha256(raw[:head]).hexdigest(),
            'hash_stream':hs,'indexed_readback_verified':True}


def _profile_row(name, operation, match, evidence, holds):
    return {'profile':name,'operation':operation,'physical_shape_observed':bool(match),
            'observation_status':'OBSERVED_READ_ONLY' if match else 'HELD_GEOMETRY',
            'evidence':evidence,'explicit_holds':sorted(set(holds)),
            'writer_admission':False,'candidate_publication_authorized':False,
            'original_producer_certified':False}


def inspect(pdb, *, expected_source_sha256, plan=None, max_source_bytes=256*1024*1024,
            max_type_bytes=64*1024*1024, max_symbol_bytes=64*1024*1024,
            max_symbol_records=200000):
    """Independent source-pinned observations for two distinct producer duties.

    A profile may be observed but ALWAYS remains non-writing. Pass08 and later
    must independently prove saved candidate and indexed side effects.
    """
    _sha(expected_source_sha256,'SOURCE')
    for label,val,high in (('SOURCE',max_source_bytes,1024*1024*1024),
                           ('TYPE',max_type_bytes,256*1024*1024),
                           ('SYMBOL',max_symbol_bytes,256*1024*1024),
                           ('SYMBOL_RECORD',max_symbol_records,1000000)):
        _require(type(val) is int and 1<=val<=high,'PROFILE_'+label+'_BUDGET')
    _require(max_type_bytes>=56,'PROFILE_TYPE_BUDGET')
    source=Path(pdb.path)
    _require(source.stat().st_size<=max_source_bytes,'PROFILE_SOURCE_SIZE_BUDGET')
    _require(file_sha256(source)==expected_source_sha256,'PROFILE_STALE_SOURCE')
    if plan is not None:
        snapshot=EditPlan.from_dict(plan).to_dict()
        _require(snapshot['source']['sha256']==expected_source_sha256 and
                 snapshot['source']['bytes']==source.stat().st_size,
                 'PROFILE_PLAN_SOURCE_MISMATCH')
        intent_kinds=sorted({row['kind'] for row in snapshot['intents']})
        plan_digest=snapshot['plan_sha256']
    else:
        intent_kinds=list(INTENT_KINDS)
        plan_digest=None
    dbi=pdb.dbi()
    roles={'global_symbols':dbi['symbol_stream'], 'gsi':dbi['global_stream'],
           'psi':dbi['public_stream']}
    distinct=(len(set(roles.values()))==3 and
              all(5<=sid<len(pdb.msf.streams) and
                  pdb.msf.stream_size(sid) is not None for sid in roles.values()))
    _require(distinct,'PROFILE_UNSUPPORTED_DBI_STREAM_ROLES')
    streams={'TPI':_record_stream(pdb,'TPI',2,max_type_bytes),
             'IPI':_record_stream(pdb,'IPI',4,max_type_bytes)}
    if all(x['hash_stream'] is not None for x in streams.values()):
        _require(streams['TPI']['hash_stream']!=streams['IPI']['hash_stream'],
                 'PROFILE_TYPE_HASH_STREAM_COLLISION')
    original_global=pdb.msf.read_stream(roles['global_symbols'])
    _require(original_global is not None and len(original_global)<=max_symbol_bytes,
             'PROFILE_GLOBAL_SYMBOL_BUDGET')
    original_psi=pdb.msf.read_stream(roles['psi'])
    _require(original_psi is not None and len(original_psi)<=max_symbol_bytes,
             'PROFILE_PSI_BUDGET')
    original_gsi=pdb.msf.read_stream(roles['gsi'])
    _require(original_gsi is not None and len(original_gsi)<=max_symbol_bytes,
             'PROFILE_GSI_BUDGET')
    from .gsi_producer_audit import inspect as gsi_inspect, inspect_profile
    from .psi_producer_audit import inspect as psi_inspect
    gsi_hold=[];psi_hold=[];module_hold=[]
    try:
        gsi=gsi_inspect(pdb,max_global_bytes=max_symbol_bytes,
              max_gsi_bytes=max_symbol_bytes,max_entries=max_symbol_records,
              max_symbols=max_symbol_records)
    except PdbError as exc:
        gsi=None;gsi_hold=['GSI_'+str(exc)]
    try:
        psi=psi_inspect(pdb,max_psi_bytes=max_symbol_bytes,
              max_symbol_bytes=max_symbol_bytes,max_publics=max_symbol_records,
              max_symbols=max_symbol_records,max_source_bytes=max_source_bytes)
    except PdbError as exc:
        psi=None;psi_hold=['PSI_'+str(exc)]
    try:
        module=inspect_profile(pdb,max_type_bytes=max_type_bytes,
              max_modules=10000,max_global_bytes=max_symbol_bytes,
              max_gsi_bytes=max_symbol_bytes,max_entries=max_symbol_records,
              max_symbols=max_symbol_records)
    except PdbError as exc:
        module=None;module_hold=['DBI_MODULE_'+str(exc)]
    # Strict canonical *observations*, not permission to use the legacy writer.
    public_shape=(bool(gsi and psi and module) and
            source.stat().st_size<=1024*1024 and
            psi['symbol_framing']=='packed' and
            psi['zero_section_publics']==0 and
            psi['same_section_address_adjacent_entries']==0 and
            psi['public_symbols']<=32 and
            psi['total_symbol_records']<=64 and
            gsi['symbol_records']==psi['total_symbol_records'])
    ipi_reference_summary=None
    ipi_probe_holds=[]
    if module and streams['TPI']['record_count']<=128 and streams['IPI']['record_count']<=128:
        try:
            _,ipi_reference_summary=pdb.reference_graph_types()
        except PdbError as exc:
            ipi_probe_holds.append('IPI_REFERENCE_GRAPH_'+str(exc))
    source_location_edges=(ipi_reference_summary.get('ipi_reference_relation_slots',{}).
                           get('udt_source_type',0) if ipi_reference_summary else 0)
    ipi_shape=(bool(module) and source.stat().st_size<=1024*1024 and
           streams['TPI']['mode']=='indexed_v80' and
           streams['IPI']['mode']=='indexed_v80' and
           1<=streams['IPI']['record_count']<=128 and
           streams['TPI']['record_count']<=128 and
           source_location_edges>0 and
           not ipi_reference_summary['counts'].get('ipi_unparsed_leaf_records',0))
    # Both profiles have operation-specific duties: PSI identity vs indexed
    # type source-location. They are not interchangeable and do not admit each
    # other's mutations even if both shapes appear in the same compiler PDB.
    public_evidence={'gsi_sha256':hashlib.sha256(original_gsi).hexdigest(),
       'psi_sha256':hashlib.sha256(original_psi).hexdigest(),
       'global_symbols_sha256':hashlib.sha256(original_global).hexdigest(),
       'psi_original_publics':psi['public_symbols'] if psi else None,
       'gsi_indexed_entries':gsi['indexed_entries'] if gsi else None,
       'index_relationship':'PSI public identity/offset; GSI independently read',
       'dbi_module_descriptor_verified':module is not None}
    ipi_evidence={'tpi_mode':streams['TPI']['mode'],'ipi_mode':streams['IPI']['mode'],
       'ipi_record_count':streams['IPI']['record_count'],
       'ipi_hash_stream':streams['IPI']['hash_stream'],
       'ipi_udt_source_type_reference_slots':source_location_edges,
       'ipi_graph_held_edge_count':(ipi_reference_summary.get('edge_states',{}).get('held')
                                    if ipi_reference_summary else None),
       'index_relationship':'indexed TPI+IPI, explicit IPI source-reference closure still required',
       'dbi_module_descriptor_verified':module is not None}
    profiles={
        CANONICAL_PUBLIC:_profile_row(CANONICAL_PUBLIC,'public_append',public_shape,
          public_evidence, gsi_hold+psi_hold+module_hold+[
          'PSI_GSI_DBI_INDEX_REWRITE_NOT_CERTIFIED','PE_SECTION_BINDING_NOT_CERTIFIED']),
        INDEXED_IPI:_profile_row(INDEXED_IPI,'udt_complete_forward',ipi_shape,
          ipi_evidence,module_hold+ipi_probe_holds+[
          'IPI_CROSS_STREAM_SOURCE_LINE_CLOSURE_NOT_CERTIFIED',
          'TPI_IPI_INDEX_REWRITE_NOT_CERTIFIED'])}
    gates=[]
    for kind in intent_kinds:
        candidates=[v for v in profiles.values() if v['operation']==kind]
        matches=[v['profile'] for v in candidates if v['physical_shape_observed']]
        gates.append({'kind':kind,'physical_profile_matches':matches,
                      'status':'HELD_PRODUCER_NEEDS_WRITER_ORACLE' if matches else
                               'HELD_UNPROFILED',
                      'writer_admission':False})
    _require(file_sha256(source)==expected_source_sha256,
             'PROFILE_SOURCE_CHANGED_DURING_SCAN')
    result={'schema':SCHEMA,'status':'HELD_READ_ONLY_PHYSICAL_PROFILES',
            'source_sha256':expected_source_sha256,'source_bytes':source.stat().st_size,
            'plan_sha256':plan_digest,'stream_roles':roles,
            'type_streams':streams,
            'raw_stream_sha256':{'global_symbols':public_evidence['global_symbols_sha256'],
                                 'gsi':public_evidence['gsi_sha256'],
                                 'psi':public_evidence['psi_sha256']},
            'module_observations':{'verified':module is not None,
                'module_count':module['module_count'] if module else None,
                'c11_modules':module['modules_with_c11_lines'] if module else None,
                'c13_bytes':module['c13_total_bytes'] if module else None},
            'profiles':profiles,'operation_gates':gates,
            'explicit_holds':sorted(set(['NO_GENERIC_WRITER_ADMISSION',
                       'ORIGINAL_PRODUCER_STILL_UNCERTIFIED',
                       'UNMODELED_SECTION_CONTRIBUTIONS_AND_PE_BINDING']+
                       gsi_hold+psi_hold+module_hold+ipi_probe_holds)),
            'writer_admission':False,'candidate_publication_authorized':False,
            'original_source_unchanged':True,
            'native_abi_certified':False,'windows_importer_certified':False}
    raw=_canonical(result)
    result['profile_report_sha256']=hashlib.sha256(raw).hexdigest()
    return result
