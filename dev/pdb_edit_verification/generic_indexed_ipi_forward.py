"""GW r0.3 Pass10: typed-plan bridge to the existing indexed-IPI fixture writer.

No new CodeView serializer or self-certified producer profile is introduced.
A read-only generic EditPlan is NEVER a write authorization. The only adapter
that can publish delegates to the independently verified V5-10 writer, with
an exact source fingerprint, exact target set, bounded resources and a second
independent saved-binary oracle. Original-game producers remain HELD.
"""
from pathlib import Path

from workbench.errors import PdbError
from workbench.generic_edit_plan import EditPlan
from workbench.generic_candidate_host import GenericCandidateHost
from workbench.synthetic_ipi_forward_differential import PROFILE as LEGACY_PROFILE, compare
from workbench.synthetic_ipi_forward_transaction import publish as legacy_publish
from workbench.util import file_sha256

SCHEMA = 'pe_pdb_workbench.gw_r03_indexed_ipi_forward.v1'
FIXTURE_SOURCE_SHA256 = '32429554db325823fba17ac1cc2872ab8cdb317ec9c9b0138163e568d1c597af'
ADAPTER_FAMILY = 'GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1'
# Two existing complete, deliberately unreferenced scratch structures only.
# Neither indexed IPI source locations nor pre-existing by-value consumers may
# silently become eligible. Additional targets require a *new independent gate*.
ALLOWED_INDICES = (0x100d, 0x100f)
IPI_SOURCE_INDICES = (0x1006, 0x1009)
EVIDENCE = ('Fixture-specific synthetic producer assessment. Complete-to-forward '
            'is restricted to original unreferenced scratch UDTs in exact indexed '
            'nonempty-IPI test PDB, not original application PDBs.')


def _reject(reason):
    raise PdbError('GW10_INDEXED_IPI_' + reason)

def _validate(source, plan, expected_source_sha256):
    source = Path(source).resolve(strict=True)
    if type(expected_source_sha256) is not str or expected_source_sha256 != FIXTURE_SOURCE_SHA256:
        _reject('HELD_UNADMITTED_PRODUCER')
    snapshot = EditPlan.from_dict(plan).to_dict()  # verifies original immutable plan digest
    if snapshot['source']['sha256'] != expected_source_sha256:
        _reject('SOURCE_PLAN_PIN_MISMATCH')
    if snapshot['pe'] is not None:
        _reject('PE_DEPENDENCY_NOT_CERTIFIED')
    profile = snapshot['producer_profile']
    if profile != {'family':ADAPTER_FAMILY,
                   'source_sha256':FIXTURE_SOURCE_SHA256,
                   'operations':['udt_complete_forward']}:
        _reject('PROFILE_MUST_BE_EXACT_SYNTHETIC_FIXTURE')
    if (snapshot['status']!='HELD_READ_ONLY_PLAN' or
            snapshot['writer_admission'] is not False or
            snapshot['candidate_publication_authorized'] is not False or
            any(x['write_admitted'] is not False for x in snapshot['operation_gates'])):
        _reject('PLAN_MUST_REMAIN_READ_ONLY')
    intents = snapshot['intents']
    if not (1<=len(intents)<=len(ALLOWED_INDICES)):
        _reject('INTENT_COUNT_BUDGET')
    chosen=[]
    for intent in intents:
        if (intent['kind']!='udt_complete_forward' or
                set(intent['data'])!={'target'}):
            _reject('UNSUPPORTED_INTENT_FAMILY')
        target=intent['data']['target']
        if target['index'] in IPI_SOURCE_INDICES:
            _reject('IPI_SOURCE_LINE_TARGET_CANNOT_BE_REMOVED')
        if target['index'] not in ALLOWED_INDICES:
            _reject('HELD_INBOUND_OR_UNPROVEN_TYPE_DEPENDENCIES')
        if target['index'] in [t['type_index'] for t in chosen]:
            _reject('DUPLICATE_TARGET')
        chosen.append({'type_index':target['index'],
                       'kind':target['kind'],
                       'name':target['name'],
                       'raw_record_sha256':target['record_sha256']})
    # The original read-only plan *still* has no writer rights; this verifies
    # its source and exact raw-record pins immediately before a separately
    # admitted fixture-specific operation.
    host=GenericCandidateHost(source,plan,max_source_bytes=256*1024,
                              max_candidate_bytes=256*1024,max_streams=64)
    host.recheck()
    if file_sha256(source)!=FIXTURE_SOURCE_SHA256:
        _reject('STALE_SOURCE_PIN')
    return source,sorted(chosen,key=lambda x:x['type_index']),snapshot['plan_sha256']

def assess(source, *, plan, expected_source_sha256):
    """Verify fixture eligibility. Does NOT grant generic writer permission."""
    source,targets,digest=_validate(source,plan,expected_source_sha256)
    return {'schema':SCHEMA,'status':'EXACT_FIXTURE_CANDIDATE_ONLY',
            'source_sha256':FIXTURE_SOURCE_SHA256,'plan_sha256':digest,
            'selected_type_indices':[r['type_index'] for r in targets],
            'ipi_nonempty_indexed_profile':'REQUIRED_AND_RECHECKED_BY_LEGACY_WRITER',
            'general_producer_writer_admitted':False,
            'plan_writer_admission':False,
            'explicit_holds':['ORIGINAL_PRODUCER_UNVERIFIED',
                'IPI_HASH16_AND_SOURCE_LINE_REPAIR_UNSUPPORTED',
                'INBOUND_BYVALUE_AND_ALIAS_REWRITES_UNSUPPORTED',
                'WINDOWS_IDA_AND_NATIVE_ABI_NOT_CERTIFIED']}

def publish_fixture(source, output, *, plan, expected_source_sha256):
    """One exact-fixture candidate using the original V5 transaction/oracle."""
    source,targets,digest=_validate(source,plan,expected_source_sha256)
    legacy_profile={'name':LEGACY_PROFILE,
        'source_sha256':FIXTURE_SOURCE_SHA256,
        'ipi_udt_source_type_indices':list(IPI_SOURCE_INDICES),
        'compiler_fixture_provenance':EVIDENCE}
    result=legacy_publish(source,output,
        expected_source_sha256=FIXTURE_SOURCE_SHA256,
        producer_profile=legacy_profile,targets=targets,evidence=EVIDENCE)
    # Independently re-read the *published* file. The underlying transaction
    # had already required its own independent oracle before publication.
    readback=compare(source,output,targets=targets,
        expected_source_sha256=FIXTURE_SOURCE_SHA256,
        producer_profile=legacy_profile)
    if (result['candidate_sha256'] != readback['candidate_sha256'] or
            readback['converted_type_indices'] != [t['type_index'] for t in targets] or
            readback['changed_logical_streams'] != [2,9]):
        _reject('POSTPUBLICATION_ORACLE_DISAGREEMENT')
    return {'schema':SCHEMA,'status':'VERIFIED_SYNTHETIC_FIXTURE_CANDIDATE',
            'plan_sha256':digest,'source_sha256':FIXTURE_SOURCE_SHA256,
            'candidate_sha256':readback['candidate_sha256'],
            'converted_type_indices':readback['converted_type_indices'],
            'changed_logical_streams':readback['changed_logical_streams'],
            'original_type_indices_preserved':True,
            'original_ipi_and_indexes_preserved':True,
            'independent_saved_binary_oracle':True,
            'one_candidate_not_chained_edits':True,
            'generic_writer_admitted':False,
            'original_producer_admitted':False,
            'native_abi_certified':False,
            'external_ida_certified':False}
