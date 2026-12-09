"""Pass 6b: evidence-scoped integrated PDB candidate capability registry.

This is a compatibility *description*, not a writer admission oracle. The
operation's existing transactional preflight is always authoritative. A
producer readback can NEVER promote an operation to writable by itself.
"""
import copy
import hashlib
from pathlib import Path

from .gsi_producer_audit import inspect_profile
from .errors import PdbError

_SCHEMA = 'pe_pdb_workbench.integrated_capabilities.v1'
_GLOBAL_HOLDS = (
    'NO_GENERAL_CROSS_STREAM_TYPE_INDEX_RELOCATION',
    'NO_GENERAL_GSI_PSI_DBI_C13_RECONSTRUCTION',
    'NO_NATIVE_CPP_SEMANTIC_OR_ABI_CERTIFICATION',
    'NO_IDA_GUI_IMPORT_CERTIFICATION',
    'NO_AUTOMATIC_SEED_PROMOTION',
    'FEEDBACK_012_DECORATED_NAME_PUBLIC_IDENTITY_UNRESOLVED',
)
_COMMON = {
    'source_sha256_pinned': True,
    'read_only_source_candidate_validation': True,
    'atomic_no_overwrite_publication': True,
    'candidate_only': True,
    'full_graph_write_authorized': False,
    'native_abi_certified': False,
    'seed_promotion_authorized': False,
}

# Source eligibility means the *dedicated writer* must independently establish
# all conditions below, not that this descriptive matrix establishes them.
_ROWS = (
    dict(id='5a_tpi_struct_append',pass_id='5a',api='integrate_tpi_append',
         comparison='compare_candidate_tpi_append',
         source_record='new LF_STRUCTURE + LF_FIELDLIST',
         source_eligibility='No existing same-name conflict; complete gap-free 1..32 primitive scalar fields, size 1..65536; supported hashless or indexed V80 TPI',
         differential='Pass 4a original TPI history and all non-TPI streams preserved',
         changed_stream_families=('TPI 2','existing indexed TPI hash when present'),
         compiler_evidence='Read-only original compiler sources plus synthetic append cases; original input unchanged',
         producer_writes='TPI append, supported existing hash update only',
         holds=('NO_EXISTING_TYPE_REPLACEMENT','NO_NATIVE_LAYOUT_PROOF')),
    dict(id='5b_udt_forward_complete',pass_id='5b',api='integrate_forward_completion',
         comparison='compare_candidate_forward_completion',
         source_record='existing LF_STRUCTURE/LF_CLASS forward; appended LF_FIELDLIST',
         source_eligibility='Unique same-name/index forward, no supported inbound type edges, 1..32 complete primitive fields, size 1..65536',
         differential='Pass 4b exactly one same-index UDT replacement + one fieldlist append',
         changed_stream_families=('TPI 2','existing indexed TPI hash when present'),
         compiler_evidence='Nine frozen originals retained; test-created controlled forward sources are disposable',
         producer_writes='Existing TPI forward slot + supported existing hash update only',
         holds=('KNOWN_INBOUND_FORWARD_EDGES_REJECTED','NO_GENERAL_REFERENCE_REMAP')),
    dict(id='5c_enum_forward_complete',pass_id='5c',api='integrate_enum_forward_completion',
         comparison='compare_candidate_enum_forward_completion',
         source_record='existing LF_ENUM forward; appended LF_FIELDLIST/LF_ENUMERATE',
         source_eligibility='Unique original enum forward properties 0x80/0x280, same integral primitive underlying, 1..32 representable named values and external evidence',
         differential='Pass 4c exact same-index enum/underlying and all historical records except selected forward',
         changed_stream_families=('TPI 2','existing indexed TPI hash when present'),
         compiler_evidence='Nine frozen originals retained; many test-created forward envelopes, not native producer forwards',
         producer_writes='Existing TPI enum forward slot + supported existing hash update only',
         holds=('NO_UNDERLYING_TYPE_REPLACEMENT','ENUMERATOR_SEMANTICS_EXTERNALLY_EVIDENCED')),
    dict(id='5d_direct_procedure_slot',pass_id='5d',api='integrate_direct_procedure_type_patch',
         comparison='compare_candidate_direct_procedure_type_patch',
         source_record='original single untyped S_GPROC32 or S_LPROC32',
         source_eligibility='Exact unique name/section/offset global direct procedure with zero type index, no S_PROCREF/public-module association; 0..16 primitive params',
         differential='Pass 4c exact original direct procedure four-byte type slot and two appended procedure type records',
         changed_stream_families=('TPI 2','existing DBI global symbol stream','existing indexed TPI hash when present'),
         compiler_evidence='Nine original typed fixtures immutable; disposable synthetic untyped direct record added for testing',
         producer_writes='One existing direct global procedure slot, no new symbol records',
         holds=('NO_ORIGINAL_TYPED_SLOT_OVERWRITE','NO_PROCEDURE_RANGE_OR_ABI_PROOF')),
    dict(id='5e_canonical_procedure_batch',pass_id='5e',api='integrate_procedure_batch_association',
         comparison='compare_candidate_procedure_batch_association',
         source_record='2..100 existing S_PUB32 identities, new S_[GL]PROC32/S_PROCREF with shared LF_PROCEDURE',
         source_eligibility='Canonical GSI/PSI and line-free modules only; distinct exact public identities/ranges and module ownership, primitive near-C shared signature',
         differential='Pass 4c batch differential reconstructs S_PROCREF, GSI, DBI module extents and preserves PSI exact bytes',
         changed_stream_families=('TPI 2','DBI 3','existing global symbol and GSI streams','selected module symbol streams','existing indexed TPI hash when present'),
         compiler_evidence='Canonical synthetic batches admitted; nine original mixed-family compiler producer inputs rejected',
         producer_writes='Canonical GSI/DBI/module association only; no C11/C13 writer',
         holds=('MIXED_FAMILY_PRODUCER_REJECTED','C11_C13_LINE_MODULES_REJECTED','EXTERNAL_FUNCTION_RANGE_ABI_REQUIRED')),
    dict(id='5f_existing_producer_module_slot',pass_id='5f',api='integrate_producer_module_type_slot',
         comparison='compare_candidate_producer_module_type_slot',
         source_record='existing untyped S_PROCREF-backed S_[GL]PROC32, exact matching S_PUB32',
         source_eligibility='Unique exact public name/section/offset for selected existing reference; zero original module type slot; producer GSI/TPI/IPI and C11/C13 extents read-only verified; 0..16 primitive params',
         differential='Independent producer module differential; exactly one original four-byte slot plus two TPI records',
         changed_stream_families=('TPI 2','selected existing module stream','existing indexed TPI hash when present'),
         compiler_evidence='Nine real compiler originals already typed and rejected; nine disposable copies with zeroed type slots admitted',
         producer_writes='Producer GSI, PSI, DBI, IPI and line bytes byte-preserved; only existing module type slot and TPI/hash change',
         holds=('NO_TYPED_COMPILER_SLOT_OVERWRITE','DECORATED_NAME_EXACT_PUBLIC_IDENTITY_REQUIRED','NO_PRODUCER_INDEX_OR_LINE_REBUILD')),
    dict(id='5gb_pointer_referent_slot',pass_id='5g-b',api='integrate_pointer_referent_retarget',
         comparison='compare_candidate_pointer_referent_retarget',
         source_record='one existing 12-byte LF_POINTER referent TypeIndex, old/new 12-byte LF_MODIFIER records',
         source_eligibility='Indexed V80 TPI, exact original pointer referent and matching modifier suffixes; refuse duplicate resulting raw pointer record; external semantic evidence',
         differential='Independent exact four-byte existing pointer referent differential, TPI hash and full-stream preservation',
         changed_stream_families=('TPI 2','existing indexed TPI hash'),
         compiler_evidence='Three frozen compiler originals have disposable eligible pairs; six originals held; no native referent equivalence claimed',
         producer_writes='One same-index existing pointer operand and indexed TPI hash only',
         holds=('NO_HASHLESS_POINTER_RETARGET','NO_REFERENT_SEMANTIC_EQUIVALENCE','NO_INDEX_RELOCATION')),
)


def integrated_capabilities(operation=None):
    """Return isolated JSON-ready evidence registry; no PDB inspected or written.

    A returned row records the verified *family*; admission remains solely with
    that family's pinned writer. Never use this report as a source-specific gate.
    """
    if operation is not None and (type(operation) is not str or
                                   operation not in {r['id'] for r in _ROWS}):
        raise ValueError('Unknown integrated candidate operation')
    rows = [copy.deepcopy(x) for x in _ROWS if operation is None or x['id']==operation]
    return dict(schema=_SCHEMA,status='DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION',
                operation_count=len(rows),integrated_candidate_families=rows,
                common_guards=copy.deepcopy(_COMMON),
                global_holds=list(_GLOBAL_HOLDS),
                legacy_editor_scope='SEPARATE: low-level Editor and namespace-replacement APIs are not promoted by this integrated-family matrix',
                producer_profile_grants_write_permission=False,
                source_specific_eligibility_proven=False)


def producer_readonly_capabilities(pdb, **limits):
    """Inspect real original bytes and report producer *read* scope, never writes.

    This deliberately does not attempt to infer an operation's eligibility from
    a successfully decoded producer GSI, PSI, type stream or module line extent.
    """
    path=Path(pdb.path)
    def digest():
        h=hashlib.sha256()
        with open(path,'rb') as stream:
            for part in iter(lambda:stream.read(1<<20),b''):
                h.update(part)
        return h.hexdigest()
    before=digest()
    data=inspect_profile(pdb, **limits)
    after=digest()
    if before!=after:
        raise PdbError('CAPABILITY_MATRIX_SOURCE_CHANGED_DURING_INSPECTION')
    return dict(schema='pe_pdb_workbench.producer_capabilities.v1',
                status='PRODUCER_READBACK_ONLY',source_sha256=before,
                producer_readback=data,integrated_families=list(x['id'] for x in _ROWS),
                all_family_admissions='NOT_TESTED_BY_PRODUCER_READBACK',
                canonical_rebuild_authorized=False,producer_profile_grants_write_permission=False,
                full_graph_write_authorized=False,seed_promotion_authorized=False,
                feedback_012_public_identity_resolved=False,
                explicit_holds=list(_GLOBAL_HOLDS))
