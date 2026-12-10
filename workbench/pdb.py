"""PDB stream inspection, with a separate conservative candidate editor."""
import struct
from pathlib import Path
from .msf import MSF
from .codeview import parse_tpi,parse_symbols
from .errors import PdbError

class PDB:
    def __init__(self,path):
        self.path=Path(path)
        self.msf=MSF(path)
        self._tpi=None;self._publics=None;self._type_index=None;self._type_record_views={}

    def info(self):
        data=self.msf.read_stream(1)
        if data is None or len(data)<28:raise PdbError('PDB info stream missing')
        ver,signature,age=struct.unpack_from('<III',data)
        raw=data[12:28]
        return {'version':ver,'signature':signature,'age':age,'guid_bytes':raw.hex(),**self.msf.overview()}

    def tpi(self):
        if self._tpi is None:self._tpi=parse_tpi(self.msf.read_stream(2))
        return self._tpi

    def ipi(self):return parse_tpi(self.msf.read_stream(4))

    def plan_edit(self, *, expected_source_sha256, intents, source_evidence,
                  producer_profile=None, pe_path=None, expected_pe_sha256=None,
                  max_intents=64, max_source_bytes=256*1024*1024):
        """GW Pass01 immutable, source/record-pinned READ-ONLY generic edit plan."""
        from .generic_edit_plan import build_plan
        return build_plan(self, expected_source_sha256=expected_source_sha256,
             intents=intents, source_evidence=source_evidence,
             producer_profile=producer_profile, pe_path=pe_path,
             expected_pe_sha256=expected_pe_sha256,
             max_intents=max_intents,max_source_bytes=max_source_bytes).to_dict()

    def plan_edit_dependencies(self, **options):
        """Pass04: original-pinned read-only graph/producer impact; never writer access."""
        from .generic_dependency_plan import build_dependency_plan
        return build_dependency_plan(self, **options)

    def inspect_generic_candidate_preflight(self, *, plan, pe_path=None,
                                            max_source_bytes=256*1024*1024):
        """Pass06: recheck original pins; no candidate, no writing permission."""
        from .generic_candidate_host import GenericCandidateHost
        return GenericCandidateHost(self.path,plan,pe_path=pe_path,
                     max_source_bytes=max_source_bytes).recheck()

    def integrate_fixture_mixed_candidate(self, output, *, expected_source_sha256, profile):
        """GW Pass08: only two *exact SHA-pinned compiler fixture* mixed edits.

        Not a generic writer and never an admission of an original application PDB.
        """
        from .generic_mixed_candidate import publish_fixture
        return publish_fixture(self.path, output,
             expected_source_sha256=expected_source_sha256,profile=profile)

    def integrate_fixture_forward_completion(self, output, *, expected_source_sha256,
                                               profile, expected_target_record_sha256):
        """GW Pass09: exact test fixture only, same-index forward and by-value owner."""
        from .generic_forward_complete_fixture import publish_fixture
        return publish_fixture(self.path,output,
             expected_source_sha256=expected_source_sha256,profile=profile,
             expected_target_record_sha256=expected_target_record_sha256)

    def assess_fixture_indexed_ipi_forward(self, *, plan, expected_source_sha256):
        """GW Pass10: read-only indexed nonempty-IPI exact-fixture eligibility."""
        from .generic_indexed_ipi_forward import assess
        return assess(self.path,plan=plan,expected_source_sha256=expected_source_sha256)

    def integrate_fixture_indexed_ipi_forward(self, output, *, plan,
                                              expected_source_sha256):
        """GW Pass10: immutable generic-plan bridge to proven V5-10 fixture writer."""
        from .generic_indexed_ipi_forward import publish_fixture
        return publish_fixture(self.path,output,plan=plan,
                               expected_source_sha256=expected_source_sha256)

    def assess_fixture_enum_method(self, *, plan, expected_source_sha256):
        """GW11 read-only exact synthetic enum/method fixture preflight."""
        from .generic_family_fixture import assess
        return assess(self.path,plan=plan,expected_source_sha256=expected_source_sha256)

    def integrate_fixture_enum_method(self, output, *, plan, expected_source_sha256):
        """GW11 candidate-only exact source-pinned enum+method fixture edit."""
        from .generic_family_fixture import publish_fixture
        return publish_fixture(self.path,output,plan=plan,expected_source_sha256=expected_source_sha256)

    def plan_catalog_edits(self, *, catalog, expected_source_sha256, **options):
        """Pass12: strict metadata-catalog importer, source-pinned READ-ONLY impact."""
        from .generic_catalog_import import plan_catalog_edits
        return plan_catalog_edits(self,catalog=catalog,
                   expected_source_sha256=expected_source_sha256,**options)

    def assess_fixture_catalog(self, *, plan, catalog, expected_source_sha256):
        """Pass12 exact-fixture admission inspection; not generalized permission."""
        from .generic_catalog_fixture import assess
        return assess(self.path,plan=plan,catalog=catalog,
                      expected_source_sha256=expected_source_sha256)

    def integrate_fixture_catalog(self, output, *, plan, catalog, expected_source_sha256):
        """Pass12 only: SHA-pinned one-shot 20-intent synthetic fixture candidate."""
        from .generic_catalog_fixture import publish_fixture
        return publish_fixture(self.path,output,plan=plan,catalog=catalog,
                               expected_source_sha256=expected_source_sha256)

    def inspect_type_record_views(self, *, stream='TPI', indices=(),
                                  expected_source_sha256, include_raw=False,
                                  max_source_bytes=256*1024*1024,
                                  max_stream_bytes=128*1024*1024,
                                  max_records=200000, window_bytes=64*1024,
                                  max_selected=32, max_output_bytes=1024*1024):
        """WB-11: pinned read-only bounded TPI/IPI index with lazy record decode.

        Index geometry may be reused within this PDB session only after a
        fresh source-hash check. Original full tpi()/ipi() APIs are unchanged.
        """
        from .type_record_views import TypeRecordViews, _pin, _positive
        _pin(expected_source_sha256)
        if type(stream) is not str or stream not in ('TPI','IPI'):
            raise PdbError('TYPE_VIEW_INVALID_STREAM')
        for label, value, maximum in (
                ('source',max_source_bytes,1024*1024*1024),
                ('stream',max_stream_bytes,512*1024*1024),
                ('records',max_records,2000000),
                ('window',window_bytes,1024*1024)):
            _positive(label,value,maximum)
        key=(stream,expected_source_sha256,max_source_bytes,max_stream_bytes,
             max_records,window_bytes)
        view=self._type_record_views.get(key)
        if view is None:
            view=TypeRecordViews(self,stream=stream,
                expected_source_sha256=expected_source_sha256,
                max_source_bytes=max_source_bytes,max_stream_bytes=max_stream_bytes,
                max_records=max_records,window_bytes=window_bytes)
            self._type_record_views[key]=view
        return view.inspect(indices,include_raw=include_raw,
                            max_selected=max_selected,max_output_bytes=max_output_bytes)

    def dbi(self):
        data=self.msf.read_stream(3)
        if data is None or len(data)<64:raise PdbError('Missing DBI header')
        a=struct.unpack_from('<iIIHHHHHH',data)
        if a[0]!=-1:raise PdbError('Unsupported DBI signature')
        return {'version':a[1],'age':a[2],'global_stream':a[3],
                'public_stream':a[5],'symbol_stream':a[7]}

    def publics(self):
        if self._publics is None:
            idx=self.dbi()['symbol_stream']
            if idx==0xffff:raise PdbError('DBI has no symbol stream')
            self._publics=parse_symbols(self.msf.read_stream(idx))
        return self._publics[0]

    def inspect_public_symbol_counts(self, *, expected_source_sha256=None,
                                     max_source_bytes=256*1024*1024,
                                     max_symbol_bytes=128*1024*1024,
                                     max_symbols=1000000, max_publics=1000000):
        """WB-10: source-pinned allocation-light, read-only global symbol census.

        No Public objects are created and no index/write permission is inferred.
        Full PDB.publics() behavior and cache are deliberately unchanged.
        """
        import hashlib
        from .codeview import count_symbols
        from .util import file_sha256
        for limit in (max_source_bytes,max_symbol_bytes,max_symbols,max_publics):
            if type(limit) is not int or limit<=0:
                raise PdbError('PUBLIC_COUNT_INVALID_BUDGET')
        if expected_source_sha256 is not None:
            if (type(expected_source_sha256) is not str or
                len(expected_source_sha256)!=64 or
                any(c not in '0123456789abcdef' for c in expected_source_sha256)):
                raise PdbError('PUBLIC_COUNT_INVALID_SOURCE_PIN')
        if self.path.stat().st_size>max_source_bytes:
            raise PdbError('PUBLIC_COUNT_SOURCE_SIZE_BUDGET')
        source_sha=file_sha256(self.path)
        if expected_source_sha256 is not None and source_sha!=expected_source_sha256:
            raise PdbError('PUBLIC_COUNT_STALE_SOURCE_SHA256')
        sid=self.dbi()['symbol_stream']
        if sid==0xffff or sid>=len(self.msf.streams):
            raise PdbError('PUBLIC_COUNT_SYMBOL_STREAM_UNAVAILABLE')
        length=self.msf.stream_size(sid)
        if length is None:raise PdbError('PUBLIC_COUNT_SYMBOL_STREAM_UNAVAILABLE')
        if length>max_symbol_bytes:raise PdbError('PUBLIC_COUNT_SYMBOL_STREAM_BUDGET')
        raw=self.msf.read_stream(sid)
        if raw is None:raise PdbError('PUBLIC_COUNT_SYMBOL_STREAM_UNAVAILABLE')
        counts=count_symbols(raw,max_symbols=max_symbols,max_publics=max_publics)
        if file_sha256(self.path)!=source_sha:
            raise PdbError('PUBLIC_COUNT_SOURCE_CHANGED_DURING_INSPECTION')
        return {'schema':'pe_pdb_workbench.public_symbol_counts.v1',
                'status':'read_only_symbol_counts_verified',
                'source_sha256':source_sha,'symbol_stream':sid,
                'symbol_stream_size':len(raw),
                'symbol_stream_sha256':hashlib.sha256(raw).hexdigest(),
                **counts,'public_objects_created':0,
                'full_public_cache_materialized':self._publics is not None,
                'producer_index_verified':False,'write_authorized':False,
                'native_abi_certified':False,'seed_promotion_authorized':False}

    def symbol_record_count(self):
        self.publics()
        return self._publics[1]

    def type_find(self,name,include_forward=True):
        """Lazily index type names once; preserve prior list-returning API."""
        if self._type_index is None:
            from .types import TypeIndex
            self._type_index=TypeIndex(self.tpi()['records'])
        return self._type_index.find(name,include_forward=include_forward)

    def modules(self):
        from .module_symbols import modules
        return modules(self)

    def procedure_references(self, *, require_public=False):
        from .module_symbols import references
        return references(self, require_public=require_public)

    def inspect_generic_producer_profiles(self, **options):
        """GW Pass05 source-pinned read-only physical producer profiles."""
        from .generic_producer_profiles import inspect
        return inspect(self, **options)

    def inspect_producer_geometry(self, **limits):
        """Source-pinned read-only stream/header diagnostics, never a write gate."""
        from .producer_geometry import inspect
        return inspect(self, **limits)

    def inspect_tpi_sparse_offsets(self, **limits):
        """Read-only indexed-TPI sparse producer schemes; never admits writes."""
        from .indexed_tpi import inspect_sparse_readonly
        raw=self.msf.read_stream(2)
        if raw is None or len(raw)<56:raise PdbError('TPI_SPARSE_MISSING_TYPE_STREAM')
        hash_id=struct.unpack_from('<H',raw,20)[0]
        if hash_id==0xffff or hash_id>=len(self.msf.streams):
            raise PdbError('TPI_SPARSE_HASH_STREAM_UNAVAILABLE')
        return inspect_sparse_readonly(raw,self.msf.read_stream(hash_id),**limits)

    def procedure_reference_inventory(self, **limits):
        """Read-only historical S_PROCREF listing with explicit unbacked holds."""
        from .legacy_procedure_inventory import inspect
        return inspect(self, **limits)

    def inspect_procedure_identity_reconciliation(self, **options):
        """WB-06 read-only physical PROCREF/module/PUB32 identity observations."""
        from .procedure_identity import inspect
        return inspect(self, **options)

    def enum_field_audit(self):
        """Read-only type-index and enum-forward dependency diagnostics."""
        from .enum_diagnostics import audit_type_fields
        return audit_type_fields(self.tpi()['records'])

    def native_layout_audit(self):
        """Read-only per-UDT field/base/enum/bitfield/virtual geometry holds."""
        from . import layout_audit
        return layout_audit.audit(self.tpi()['records'])

    def reference_graph_tpi(self, *, producer='unknown', provenance='workbench PDB input'):
        """Read-only evidence-bounded TPI graph; no PDB mutation or ABI claims."""
        from .reference_graph import build_tpi
        return build_tpi(self, producer=producer, provenance=provenance)

    def reference_graph_types(self, *, producer='unknown', provenance='workbench PDB input'):
        """Read-only joint TPI/IPI graph; producer-specific scope links held."""
        from .reference_graph import build_types
        return build_types(self, producer=producer, provenance=provenance)

    def reference_graph_symbols(self, *, producer='unknown',
                                provenance='workbench PDB input', require_public=False):
        """Read-only TPI/IPI + source-backed DBI/module/global procedure graph."""
        from .reference_graph_symbols import build_symbols
        return build_symbols(self, producer=producer, provenance=provenance,
                             require_public=require_public)

    def inspect_public_symbol_append_plan(self, **options):
        """V5-06 source-pinned read-only new S_PUB32 planning; no writer admission."""
        from .public_append_preflight import inspect
        return inspect(self, **options)

    def integrate_public_symbol_append(self, output, *, expected_source_sha256,
                                       symbols, producer_profile, evidence):
        """V5-07 synthetic-only guarded S_PUB32 append candidate transaction."""
        from .public_append_transaction import publish
        return publish(self.path, output, expected_source_sha256=expected_source_sha256,
                       symbols=symbols, producer_profile=producer_profile,
                       evidence=evidence)

    def compare_candidate_public_symbol_append(self, candidate, *, symbols,
                                               expected_source_sha256=None):
        """Independently read-back the PSI/hash/address and symbol delta."""
        from .public_append_differential import compare
        return compare(self.path,candidate,symbols=symbols,
                       expected_source_sha256=expected_source_sha256)

    def inspect_producer_public_index(self, **budgets):
        """Source PSI hash/address geometry only; never a write permission."""
        from .psi_producer_audit import inspect
        return inspect(self, **budgets)

    def integrate_synthetic_ipi_forward_batch(self, output, *, expected_source_sha256,
                                              producer_profile, targets, evidence):
        """V5-10 pinned compiler-fixture-only, nonempty IPI disposable candidate."""
        from .synthetic_ipi_forward_transaction import publish
        return publish(self.path, output,
            expected_source_sha256=expected_source_sha256,
            producer_profile=producer_profile, targets=targets,evidence=evidence)

    def compare_candidate_synthetic_ipi_forward_batch(self, candidate, *,
                                                      expected_source_sha256,targets,producer_profile):
        """Independent physical MSF/TPI/IPI differential for V5-10 fixture."""
        from .synthetic_ipi_forward_differential import compare
        return compare(self.path,candidate,targets=targets,
                       expected_source_sha256=expected_source_sha256,
                       producer_profile=producer_profile)

    def inspect_complete_to_forward_plan(self, **options):
        """V5-05 source-pinned exact-target read-only downgrade impact."""
        from .complete_to_forward_plan import inspect
        return inspect(self, **options)

    def inspect_cross_stream_type_dependencies(self, **options):
        """Step 4A bounded physical TypeIndex census; never a write gate."""
        from .cross_stream_inventory import inspect
        return inspect(self, **options)

    def inspect_scoped_cross_stream_dependencies(self, **options):
        """WB-07 source-pinned partial cross-stream inspection; never write admission."""
        from .cross_stream_scoped import inspect
        return inspect(self, **options)

    def inspect_cross_stream_dependency_witness(self, **options):
        """Step 4D source-pinned physical TI witness; no write admission."""
        from .cross_stream_witness import inspect
        return inspect(self, **options)

    def validate_reference_graph(self, snapshot, *, require_complete=False):
        """Re-read and verify a source-pinned graph; never authorize PDB writes."""
        from .reference_validator import validate_snapshot
        return validate_snapshot(self, snapshot, require_complete=require_complete)

    def plan_reference_change(self, snapshot, changes, *, max_nodes=50000, max_edges=200000):
        """Source-backed bounded edit-impact report; never commits or writes."""
        from .reference_impact import plan_changes
        return plan_changes(self, snapshot, changes, max_nodes=max_nodes, max_edges=max_edges)

    def check_reference_transaction(self, snapshot, changes, *, index_maps=None,
                                    stream_rebuilds=None, draft_assignments=None,
                                    max_nodes=50000, max_edges=200000):
        """Audit declared index/stream prerequisites without PDB mutation."""
        from .reference_preconditions import inspect_transaction
        return inspect_transaction(self, snapshot, changes, index_maps=index_maps,
                stream_rebuilds=stream_rebuilds, draft_assignments=draft_assignments,
                max_nodes=max_nodes, max_edges=max_edges)

    def integrate_tpi_append(self, output, *, expected_source_sha256, name, size, fields):
        """Pass 5a: pinned, validated, atomic publication of a bounded structure candidate."""
        from .candidate_transaction import publish_single_structure
        return publish_single_structure(self.path, output, expected_source_sha256=expected_source_sha256,
                                        name=name, size=size, fields=fields)

    def integrate_forward_completion(self, output, *, expected_source_sha256, name,
                                     type_index, size, fields):
        """Pass 5b: validated, atomic same-index forward completion candidate."""
        from .forward_transaction import publish_forward_completion
        return publish_forward_completion(self.path, output,
            expected_source_sha256=expected_source_sha256, name=name,
            type_index=type_index, size=size, fields=fields)

    def integrate_enum_forward_completion(self, output, *, expected_source_sha256,
                                         name, type_index, enumerators, underlying, evidence):
        """Pass 5c: same-index LF_ENUM forward completion and candidate readback."""
        from .enum_transaction import publish_enum_forward_completion
        return publish_enum_forward_completion(self.path, output,
            expected_source_sha256=expected_source_sha256,name=name,
            type_index=type_index,enumerators=enumerators,
            underlying=underlying,evidence=evidence)

    def compare_candidate_tpi_append(self, candidate, **options):
        """Independent, bounded old/new MSF/TPI append differential; never promotes."""
        from .candidate_differential import compare_tpi_append
        return compare_tpi_append(self.path, candidate, **options)

    def compare_candidate_forward_completion(self, candidate, *, type_index, **options):
        """Independent same-index UDT-forward differential; no writer authorization."""
        from .candidate_differential import compare_forward_completion
        return compare_forward_completion(self.path, candidate, type_index=type_index, **options)

    def compare_candidate_procedure_association(self, candidate, *, name, section, offset,
                                                module_index, type_index, length, **options):
        """Independent one-procedure association differential; never writes a PDB."""
        from .candidate_differential import compare_procedure_association
        return compare_procedure_association(self.path, candidate, name=name, section=section,
               offset=offset, module_index=module_index, type_index=type_index, length=length, **options)

    def compare_candidate_enum_forward_completion(self, candidate, *, type_index, enumerators, **options):
        """Read-only exact one-enum-forward candidate differential."""
        from .candidate_operation_extra import compare_enum_forward_completion
        return compare_enum_forward_completion(self.path,candidate,type_index=type_index,
                                               enumerators=enumerators,**options)

    def integrate_direct_procedure_type_patch(self, output, *, expected_source_sha256,
                                              name, section, offset, return_type,
                                              parameters=(), evidence=()):
        """Pass 5d: pinned, verified, atomic primitive direct-procedure candidate."""
        from .direct_procedure_transaction import publish_direct_procedure_type_patch
        return publish_direct_procedure_type_patch(self.path, output,
            expected_source_sha256=expected_source_sha256, name=name,
            section=section, offset=offset, return_type=return_type,
            parameters=parameters, evidence=evidence)

    def compare_candidate_direct_procedure_type_patch(self, candidate, *, name, section,
                                                      offset, type_index, **options):
        """Read-only exact untyped S_[GL]PROC32 slot-patch differential."""
        from .candidate_operation_extra import compare_direct_procedure_type_patch
        return compare_direct_procedure_type_patch(self.path,candidate,name=name,
                     section=section,offset=offset,type_index=type_index,**options)

    def integrate_procedure_batch_association(self, output, *, expected_source_sha256,
                                              associations, return_type, parameters=(),
                                              signature_evidence=()):
        """Pass 5e: verified atomic multi-public shared-primitive signature candidate."""
        from .batch_transaction import publish_procedure_batch_association
        return publish_procedure_batch_association(self.path, output,
            expected_source_sha256=expected_source_sha256, associations=associations,
            return_type=return_type, parameters=parameters,
            signature_evidence=signature_evidence)

    def integrate_heterogeneous_member_batch(self, output, *, expected_source_sha256,
                                             associations):
        """V5-03: verified atomic 1–4 new near64 member associations."""
        from .heterogeneous_member_batch import publish
        return publish(self.path, output, expected_source_sha256=expected_source_sha256,
                       associations=associations)

    def compare_candidate_heterogeneous_member_batch(self, candidate, *, associations):
        """Independent saved-PDB member and symbol-stream differential."""
        from .heterogeneous_member_differential import compare
        return compare(self.path, candidate, associations=associations)

    def compare_candidate_procedure_batch_association(self, candidate, *, associations, **options):
        """Read-only canonical multi-public/module-procedure candidate differential."""
        from .candidate_operation_extra import compare_procedure_batch_association
        return compare_procedure_batch_association(self.path,candidate,
                                                   associations=associations,**options)

    def integrate_producer_module_slot_batch(self, output, *, expected_source_sha256,
                                            associations, return_type, parameters=(),
                                            signature_evidence=()):
        """Step 4E: bounded producer-preserving module procedure signature batch."""
        from .producer_module_batch import publish
        return publish(self.path, output, expected_source_sha256=expected_source_sha256,
                       associations=associations, return_type=return_type,
                       parameters=parameters,signature_evidence=signature_evidence)

    def compare_candidate_producer_module_slot_batch(self, candidate, *, associations,
                                                     type_index, **limits):
        """Independent raw MSF, TPI/hash and exact module-slot differential."""
        from .producer_module_batch_differential import compare
        return compare(self.path, candidate, associations=associations,
                       type_index=type_index, **limits)

    def integrate_producer_module_type_slot(self, output, *, expected_source_sha256,
                                           name, section, offset, return_type,
                                           parameters=(), evidence=()):
        """Pass 5f: atomic producer-preserving existing S_PROCREF module slot."""
        from .producer_module_transaction import publish_producer_module_type_slot
        return publish_producer_module_type_slot(self.path, output,
            expected_source_sha256=expected_source_sha256, name=name, section=section,
            offset=offset, return_type=return_type, parameters=parameters,
            evidence=evidence)

    def compare_candidate_producer_module_type_slot(self, candidate, *, name,
                                                   section, offset, type_index,
                                                   **options):
        """Read-only producer module type-slot differential, without index rebuild."""
        from .producer_module_differential import compare_producer_module_type_slot
        return compare_producer_module_type_slot(self.path,candidate,name=name,
            section=section,offset=offset,type_index=type_index,**options)

    def integrate_pointer_referent_retarget(self, output, *, expected_source_sha256,
                                          pointer_index, old_target_index,
                                          new_target_index, evidence=()):
        """Pass 5g-b: exact existing LF_POINTER referent candidate, no relocation."""
        from .pointer_retarget_transaction import publish_pointer_retarget
        return publish_pointer_retarget(self.path, output,
            expected_source_sha256=expected_source_sha256,
            pointer_index=pointer_index, old_target_index=old_target_index,
            new_target_index=new_target_index, evidence=evidence)

    def compare_candidate_pointer_referent_retarget(self, candidate, *,
                                                    pointer_index,old_target_index,
                                                    new_target_index,**options):
        """Independently verify a one-slot indexed-TPI pointer candidate."""
        from .pointer_retarget_differential import compare_pointer_retarget
        return compare_pointer_retarget(self.path,candidate,
            pointer_index=pointer_index,old_target_index=old_target_index,
            new_target_index=new_target_index,**options)

    def inspect_resource_envelope(self, **options):
        """Pass 6c immutable size and producer preflight; does not admit writers."""
        from .resource_envelope import inspect_source
        return inspect_source(self.path, **options)

    def integrated_candidate_capabilities(self, operation=None):
        """Pass 6b read-only evidence matrix, NOT a source-specific edit grant."""
        from .capability_matrix import integrated_capabilities
        return integrated_capabilities(operation)

    def inspect_candidate_producer(self, **limits):
        """Pass 6b actual producer byte profile, holding all writer admission."""
        from .capability_matrix import producer_readonly_capabilities
        return producer_readonly_capabilities(self, **limits)

    def inspect_candidate_producer_partial(self, **limits):
        """Phase 1B WB-03: original component PASS/HELD; never admits writing."""
        from .producer_partial import inspect
        return inspect(self, **limits)

    def inspect_producer_global_index(self, **options):
        """Bounded read-only compiler GSI verification; never enables GSI rebuilding."""
        from .gsi_producer_audit import inspect
        return inspect(self, **options)

    def inspect_producer_compatibility(self, **options):
        """Read-only GSI, TPI/IPI hash and DBI module-line compatibility profile."""
        from .gsi_producer_audit import inspect_profile
        return inspect_profile(self, **options)

    def type_count(self):return len(self.tpi()['records'])

    def close(self):self.msf.close()

    def __enter__(self):return self

    def __exit__(self,*_):self.close()

    def integrate_member_type_retarget(self, output, *, expected_source_sha256,
                                      fieldlist_index, member_type_byte_offset,
                                      old_type_index, new_type_index, evidence=()):
        """EXPERIMENTAL: source-pinned same-index LF_MEMBER int32/uint32 edit."""
        from .member_type_transaction import publish_member_type_retarget
        return publish_member_type_retarget(self.path, output,
            expected_source_sha256=expected_source_sha256,
            fieldlist_index=fieldlist_index,member_type_byte_offset=member_type_byte_offset,
            old_type_index=old_type_index,new_type_index=new_type_index,evidence=evidence)

    def compare_candidate_member_type_retarget(self, candidate, *, fieldlist_index,
                                               member_type_byte_offset,
                                               old_type_index,new_type_index, **options):
        from .member_type_differential import compare_member_type_retarget
        return compare_member_type_retarget(self.path,candidate,
            fieldlist_index=fieldlist_index,member_type_byte_offset=member_type_byte_offset,
            old_type_index=old_type_index,new_type_index=new_type_index,**options)

    def integrate_complete_udt_correction(self, output, *, expected_source_sha256,
                                          type_index, name, corrections, evidence):
        """EXPERIMENTAL same-index complete UDT primitive slot corrections (no relocation)."""
        from .complete_udt_correction import publish_complete_udt_correction
        return publish_complete_udt_correction(self.path, output,
            expected_source_sha256=expected_source_sha256,type_index=type_index,
            name=name,corrections=corrections,evidence=evidence)

    def compare_candidate_complete_udt_correction(self, candidate, *, type_index,
                                                   name, corrections):
        from .complete_udt_correction_differential import compare_complete_udt_correction
        return compare_complete_udt_correction(self.path,candidate,type_index=type_index,
                                               name=name,corrections=corrections)

    def integrate_udt_member_rename(self, output, *, expected_source_sha256,
                                    type_index, name, renames, evidence):
        """EXPERIMENTAL same-index variable-length LF_MEMBER name repair."""
        from .udt_member_rename import publish_udt_member_rename
        return publish_udt_member_rename(self.path,output,
            expected_source_sha256=expected_source_sha256,type_index=type_index,
            name=name,renames=renames,evidence=evidence)

    def compare_candidate_udt_member_rename(self, candidate, *, type_index, name, renames):
        from .udt_member_rename_differential import compare_candidate_udt_member_rename
        return compare_candidate_udt_member_rename(self.path,candidate,
            type_index=type_index,name=name,renames=renames)

    def inspect_udt_resize_impact(self, *, type_index, name, **limits):
        """Read-only observed TPI inbound links; no whole-PDB closure claim."""
        from .udt_resize_impact import inspect_udt_resize_impact
        return inspect_udt_resize_impact(self,type_index=type_index,name=name,**limits)

    def inspect_udt_resize_dependency_paths(self, *, type_index, name, **limits):
        """EXPERIMENTAL read-only classification of observed inbound TPI paths."""
        from .udt_dependency_paths import inspect_udt_resize_dependency_paths
        return inspect_udt_resize_dependency_paths(self,type_index=type_index,
                                                    name=name,**limits)

    def inspect_udt_forward_mapping(self, *, forward_index, complete_index):
        """Read-only exact forward/complete source pair; never write authority."""
        from .udt_forward_mapping import inspect_udt_forward_mapping
        return inspect_udt_forward_mapping(self,forward_index=forward_index,
                                           complete_index=complete_index)

    def integrate_udt_byvalue_growth(self, output, *, expected_source_sha256,
                                    child_index, child_name, parent_index, parent_name,
                                    new_field, evidence, child_forward_index=None):
        """EXPERIMENTAL paired terminal by-value owner growth, disposable candidate."""
        from .udt_byvalue_growth import publish_udt_byvalue_growth
        return publish_udt_byvalue_growth(self.path, output,
            expected_source_sha256=expected_source_sha256,
            child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,
            new_field=new_field,evidence=evidence,
            child_forward_index=child_forward_index)

    def compare_candidate_udt_byvalue_growth(self, candidate, *, child_index,
                                             child_name, parent_index, parent_name,
                                             new_field, child_forward_index=None):
        """Independent raw TPI/hash/sparse differential for paired owner growth."""
        from .udt_byvalue_growth_differential import compare_candidate_udt_byvalue_growth
        return compare_candidate_udt_byvalue_growth(self.path, candidate,
            child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,new_field=new_field,
            child_forward_index=child_forward_index)

    def inspect_udt_byvalue_fanout(self, *, child_index, child_name, parents):
        """Read-only physical inbound fanout inventory; not write permission."""
        from .udt_byvalue_fanout import inspect_udt_byvalue_fanout
        return inspect_udt_byvalue_fanout(self,child_index=child_index,
                child_name=child_name,parents=parents)

    def integrate_udt_byvalue_fanout(self, output, *, expected_source_sha256,
                                    child_index, child_name, parents, new_field, evidence):
        """EXPERIMENTAL 2-4 terminal by-value parents, disposable candidate."""
        from .udt_byvalue_fanout import publish_udt_byvalue_fanout
        return publish_udt_byvalue_fanout(self.path,output,
                expected_source_sha256=expected_source_sha256,
                child_index=child_index,child_name=child_name,parents=parents,
                new_field=new_field,evidence=evidence)

    def compare_candidate_udt_byvalue_fanout(self, candidate, *, child_index,
                                              child_name, parents, new_field):
        from .udt_byvalue_fanout_differential import compare_candidate_udt_byvalue_fanout
        return compare_candidate_udt_byvalue_fanout(self.path,candidate,
                child_index=child_index,child_name=child_name,
                parents=parents,new_field=new_field)

    def inspect_udt_byvalue_chain(self, *, child_index, child_name,
                                  parent_index, parent_name, grandparent_index, grandparent_name):
        """Read-only original TPI physical three-owner dependency chain."""
        from .udt_byvalue_chain import inspect_udt_byvalue_chain
        return inspect_udt_byvalue_chain(self,child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def integrate_udt_byvalue_chain(self, output, *, expected_source_sha256,
                                    child_index, child_name, parent_index, parent_name,
                                    grandparent_index, grandparent_name, new_field, evidence):
        """Experimental source-pinned three-owner terminal by-value size candidate."""
        from .udt_byvalue_chain import publish_udt_byvalue_chain
        return publish_udt_byvalue_chain(self.path,output,
            expected_source_sha256=expected_source_sha256,
            child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name,
            new_field=new_field,evidence=evidence)

    def compare_candidate_udt_byvalue_chain(self, candidate, *, child_index, child_name,
                                             parent_index, parent_name,
                                             grandparent_index, grandparent_name, new_field):
        from .udt_byvalue_chain_differential import compare_candidate_udt_byvalue_chain
        return compare_candidate_udt_byvalue_chain(self.path,candidate,child_index=child_index,
            child_name=child_name,parent_index=parent_index,parent_name=parent_name,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name,new_field=new_field)

    def inspect_udt_dependency_dag(self, *, expected_source_sha256, profile,
                                   child_index, child_name, parents, new_field,
                                   chain_parent_index=None, grandparent_index=None,
                                   grandparent_name=None):
        """WB-15: strict pinned read-only owner DAG plan; never writer admission."""
        from .udt_dependency_dag import inspect_udt_dependency_dag
        return inspect_udt_dependency_dag(self,
            expected_source_sha256=expected_source_sha256,profile=profile,
            child_index=child_index,child_name=child_name,parents=parents,
            new_field=new_field,chain_parent_index=chain_parent_index,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def coordinate_udt_dependency_dag_candidate(self, output, *, expected_source_sha256,
                profile, child_index, child_name, parents, new_field, evidence,
                chain_parent_index=None, grandparent_index=None, grandparent_name=None):
        """EXPERIMENTAL guarded delegate, never general graph-writing authority."""
        from .udt_dependency_adapter import coordinate_udt_dependency_dag_candidate
        return coordinate_udt_dependency_dag_candidate(self.path, output,
                expected_source_sha256=expected_source_sha256, profile=profile,
                child_index=child_index, child_name=child_name, parents=parents,
                new_field=new_field, evidence=evidence,
                chain_parent_index=chain_parent_index,
                grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def inspect_udt_byvalue_branch_chain(self, *, child_index, child_name, parents,
                                         chain_parent_index, grandparent_index, grandparent_name):
        """Read-only original two-way by-value fanout plus terminal grandparent."""
        from .udt_byvalue_branch_chain import inspect_udt_byvalue_branch_chain
        return inspect_udt_byvalue_branch_chain(self,child_index=child_index,child_name=child_name,
            parents=parents,chain_parent_index=chain_parent_index,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def integrate_udt_byvalue_branch_chain(self, output, *, expected_source_sha256,
                                           child_index, child_name, parents,
                                           chain_parent_index, grandparent_index,
                                           grandparent_name, new_field, evidence):
        """EXPERIMENTAL four-owner coordinated structural candidate."""
        from .udt_byvalue_branch_chain import publish_udt_byvalue_branch_chain
        return publish_udt_byvalue_branch_chain(self.path,output,
            expected_source_sha256=expected_source_sha256,child_index=child_index,
            child_name=child_name,parents=parents,chain_parent_index=chain_parent_index,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name,
            new_field=new_field,evidence=evidence)

    def compare_candidate_udt_byvalue_branch_chain(self, candidate, *, child_index,
                                                    child_name, parents, chain_parent_index,
                                                    grandparent_index, grandparent_name, new_field):
        from .udt_byvalue_branch_chain_differential import compare_candidate_udt_byvalue_branch_chain
        return compare_candidate_udt_byvalue_branch_chain(self.path,candidate,
            child_index=child_index,child_name=child_name,parents=parents,
            chain_parent_index=chain_parent_index,grandparent_index=grandparent_index,
            grandparent_name=grandparent_name,new_field=new_field)

    def integrate_udt_tail_growth(self, output, *, expected_source_sha256,
                                  type_index, name, new_field, evidence,
                                  allow_observed_pointer_only=False):
        """EXPERIMENTAL leaf-only same-index scalar UDT size growth candidate."""
        from .udt_tail_growth import publish_udt_tail_growth
        return publish_udt_tail_growth(self.path,output,
            expected_source_sha256=expected_source_sha256,type_index=type_index,
            name=name,new_field=new_field,evidence=evidence,
            allow_observed_pointer_only=allow_observed_pointer_only)

    def compare_candidate_udt_tail_growth(self, candidate, *, type_index,
                                          name, new_field):
        """Independent exact changed-record/stream differential for leaf tail growth."""
        from .udt_tail_growth_differential import compare_candidate_udt_tail_growth
        return compare_candidate_udt_tail_growth(self.path,candidate,
            type_index=type_index,name=name,new_field=new_field)

    def integrate_udt_member_split(self, output, *, expected_source_sha256,
                                   type_index, name, split, evidence):
        """EXPERIMENTAL one original scalar member -> two complete adjacent fields."""
        from .udt_member_split import publish_udt_member_split
        return publish_udt_member_split(self.path, output,
            expected_source_sha256=expected_source_sha256, type_index=type_index,
            name=name,split=split,evidence=evidence)

    def compare_candidate_udt_member_split(self, candidate, *, type_index, name, split):
        """Independent full binary same-index field-count reconstruction oracle."""
        from .udt_member_split_differential import compare_candidate_udt_member_split
        return compare_candidate_udt_member_split(self.path,candidate,
            type_index=type_index,name=name,split=split)

    def integrate_typed_vmt_batch(self, output, *, expected_source_sha256, tables):
        """WB-16 guarded new 1-4 complete x64 method-pointer table candidate."""
        from .typed_vmt_transaction import publish_typed_vmt_batch
        return publish_typed_vmt_batch(self.path,output,
            expected_source_sha256=expected_source_sha256,tables=tables)

    def compare_candidate_typed_vmt_batch(self,candidate,*,tables,expected_indices):
        """Separate raw CodeView append-only VMT table binary oracle."""
        from .typed_vmt_differential import compare_typed_vmt_batch
        return compare_typed_vmt_batch(self.path,candidate,tables=tables,
            expected_indices=expected_indices)

    def integrate_tpi_typed_append(self, output, *, expected_source_sha256, name, size, fields, evidence):
        """EXPERIMENTAL candidate append of by-value original complete UDT fields."""
        from .typed_source_transaction import publish_typed_source_append
        return publish_typed_source_append(self.path,output,
            expected_source_sha256=expected_source_sha256,name=name,size=size,
            fields=fields,evidence=evidence)

    def compare_candidate_tpi_typed_append(self,candidate,*,name,size,fields,
                                            expected_new_index,expected_source_udts):
        """Independent exact-index readback for the source-typed append candidate."""
        from .typed_source_differential import compare_typed_source_append
        return compare_typed_source_append(self.path,candidate,name=name,size=size,
            fields=fields,expected_new_index=expected_new_index,
            expected_source_udts=expected_source_udts)

    def integrate_dependency_batch(self, output, *, expected_source_sha256, structures, enums=(),
                                   allow_transitive_source_udts=False,source_forward_mappings=None,
                                   source_layout_witnesses=None,allow_source_tail_padding=False):
        """EXPERIMENTAL append-only, source-pinned mutually dependent UDTs."""
        from .batch_type_transaction import publish_dependency_batch
        return publish_dependency_batch(self.path,output,
            expected_source_sha256=expected_source_sha256,structures=structures,enums=enums,
            allow_transitive_source_udts=allow_transitive_source_udts,
            source_forward_mappings=source_forward_mappings,
            source_layout_witnesses=source_layout_witnesses,
            allow_source_tail_padding=allow_source_tail_padding)

    def inspect_source_udt_closure(self,index,*,forward_mappings=None,layout_witnesses=None,
                                 allow_tail_padding=False,max_depth=8,max_nodes=64):
        from .transitive_source_layout import inspect_source_udt_closure
        return inspect_source_udt_closure(self.tpi()['records'],index,
            forward_mappings=forward_mappings,layout_witnesses=layout_witnesses,
            allow_tail_padding=allow_tail_padding,max_depth=max_depth,max_nodes=max_nodes)

    def compare_candidate_dependency_batch(self, candidate, *, structures,
                                           expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None,
                                           allow_transitive_source_udts=False,source_forward_mappings=None,
                                           source_layout_witnesses=None,allow_source_tail_padding=False):
        from .batch_type_differential import compare_dependency_batch
        return compare_dependency_batch(self.path,candidate,structures=structures,
            expected_indices=expected_indices,expected_pointers=expected_pointers,
            enums=enums,expected_enums=expected_enums,expected_source_udts=expected_source_udts,
            allow_transitive_source_udts=allow_transitive_source_udts,
            source_forward_mappings=source_forward_mappings,source_layout_witnesses=source_layout_witnesses,
            allow_source_tail_padding=allow_source_tail_padding)


def open(path):return PDB(path)

def edit(source):
    from .editing import Editor
    return Editor(source)

def edit_capabilities(source):
    """Conservative editor capability/hold report; never edits the source."""
    try:
        editor=edit(source)
    except PdbError as exc:
        return {'status':'unsupported','reason':str(exc),'candidate_only':True,
                'fresh_namespace_replacement':False,'slot_preserving_namespace_replacement':False,'ipi_remapping':False,'same_index_complete_repair':False,'unknown_enum_underlying_repair':False,'bitfield_authoring':False}
    indexed=editor.indexed_metadata is not None
    return {'status':'supported','tpi_mode':'indexed_append_v80' if indexed else 'hashless_append',
            'candidate_only':True,'append_types':True,'supported_forward_completion':True,
            'existing_indices_preserved':True,'enum_forward_completion':True,'hash_stream':editor.indexed_metadata['hash_stream_index'] if indexed else None,
            'fresh_namespace_replacement':False,'slot_preserving_namespace_replacement':indexed,'ipi_remapping':False,
            'same_index_complete_repair':True,'pointer_only_forward_downgrade':True,'unknown_enum_underlying_repair':True,'bitfield_authoring':True,'native_layout_audit':True,'seed_release_gate_report':True,'full_reference_graph_remapping':False,'mixed_procedure_link_transaction':False,'third_party_import_verified':False}

def assess_namespace_replacement(source, graph_tpi, mapping, *, evidence):
    """Assess bounded complete indexed-TPI replacement with fixed external type slots."""
    from .namespace_replacement import assess_namespace_replacement as assess
    return assess(source, graph_tpi, mapping, evidence=evidence)

def replace_type_namespace(source, graph_tpi, mapping, candidate, *, evidence):
    """Write only a validated candidate; no index compaction or IPI relocation."""
    from .namespace_replacement import replace_namespace
    return replace_namespace(source, graph_tpi, mapping, candidate, evidence=evidence)
