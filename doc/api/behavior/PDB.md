# PDB — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/PDB.md) · [Runnable inspection examples](../../../examples/api_reference_pdb_inspection.py) · [Runnable generation examples](../../../examples/api_reference_pdb_generation.py)

Start with [PDB concepts](../../concepts/PDB.md) and [CodeView](../../concepts/CODEVIEW.md). This page covers read-only inspection, fresh x64 generation, existing-PDB transactions, specialized planning operations and the separate x86 assembly path within the documented profile limits.

Use `with PDB(path) as db:` for filesystem paths and `with ctx.pdb.open(name) as db:` in tasks. The bundled fixture contains two publics, five global symbol records and twelve TPI records: these are different counts. A section-relative address is not a virtual address. A decoded graph or report is not a write permit.

For new PDBs, the sequence is **source evidence → stamped metadata → preflight → in-memory candidate → save to a new path → independent verification**. A stamp hashes an assertion; it does not prove its truth. Type and item allocation are separate, and intermediate streams are not PDBs. Use the existing builders rather than manually assembling intermediate streams unless implementing a qualified producer. The generation examples create exact pinned metadata from the bundled source and readback facts. The neutral reconstructed label for eight initialization bytes is not a source-level global or proof of original linkage. The examples share the setup in their linked scripts; they do not execute the fixture executable.

The [producer diagnostics examples](../../../examples/api_reference_pdb_diagnostics.py) examine original physical producer components, cross-stream witnesses and bounded edit-impact planning. They distinguish strict and partial producer checks, and include intentional rejection controls for unsupported layouts and stale record pins.

The [planning and append examples](../../../examples/api_reference_pdb_planning.py) use the bundled compiler fixture, a synthetic scalar structure appended to a separate candidate, and a second candidate embedding that exact complete type. Generic edit plans are always held; the narrow append transactions have separate explicit validation and never imply general writer admission.

The [completion and dependency examples](../../../examples/api_reference_pdb_completion.py) create synthetic forward records on a disposable copy of the bundled native PDB, then demonstrate same-index completion and append-only mutually linked types.

The [specialized transaction examples](../../../examples/api_reference_pdb_specialized.py) stage an explicitly synthetic complete UDT and modifier/pointer records, then demonstrate four independent same-index corrections on separate candidates. Complete UDT correction and member renaming expose direct comparators but no dedicated task-context comparator; use `ctx.pdb.open` for those direct read-only comparisons.

The [bounded resize examples](../../../examples/api_reference_pdb_resize.py) use six distinct synthetic staged PDBs for leaf growth, member split, direct containment, fanout, chain and branch-chain. They also delegate all four DAG profiles. No original ABI claims are made.

The [procedure and symbol association examples](../../../examples/api_reference_pdb_associations.py) distinguish direct untyped slots, existing module slots, canonical public appends, shared-signature batches and heterogeneous member associations. Four source/candidate pairs use a compiler-derived fixture and pass LLVM 19.1.7 full readback; the historical hand-built canonical fixture used by the other three candidates fails external readback on both original and edited files. Those latter examples demonstrate bounded internal transaction contracts only, not qualified native PDB output.

The [fixture and plan examples](../../../examples/api_reference_pdb_fixtures.py) distinguish immutable declarations, exact-fixture writers and negative public controls for historical fixtures not distributed with this public edition. The mixed and catalog examples use the bundled exact source; rejection controls do not establish positive writer acceptance.

The [MSF, typed VMT and x86 assembly examples](../../../examples/api_reference_pdb_final.py) finish this reference. Raw MSF controls are not native PDBs. The x86 positive example regenerates a one-function compiler fixture when clang-cl and lld-link are available; the invalid-plan control always runs.

## `ctx.pdb.assess_fixture_catalog`
Check exact GW12 fixed 20-intent fixture catalog and regenerated held plan.

**Signature:** `ctx.pdb.assess_fixture_catalog(source_name, catalog_name, *, plan, expected_source_sha256)`

[Implementation](../../../workbench/context.py#L288) · [Declared signature](../inventory/PDB.md#ctxpdbassess_fixture_catalog)

**Inputs:** source_name and catalog_name: archive members; plan: exact recomputed catalog plan, expected_source_sha256: pinned fixture digest.

**Returns:** Status EXACT_SYNTHETIC_20_INTENT_ELIGIBLE, intent_count, catalog_sha256 and profile; writer_admission_via_plan=False.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Read-only.

**Example:**

```python
r = ctx.pdb.assess_fixture_catalog("minimal.pdb", "catalog.json", plan=catalog_plan, expected_source_sha256=pin)
assert r["intent_count"] == 20 and not r["writer_admission_via_plan"]
```



## `ctx.pdb.assess_fixture_enum_method`
Assess GW11 exact enum and near64 member fixture adapter.

**Signature:** `ctx.pdb.assess_fixture_enum_method(source_name, *, plan, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L497) · [Declared signature](../inventory/PDB.md#ctxpdbassess_fixture_enum_method)

**Inputs:** source_name: archived PDB; plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Fixture eligibility report including plan_sha256 and fixture-only admission fields.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: ctx.pdb.assess_fixture_enum_method("minimal.pdb", plan=plan, expected_source_sha256=pin))
```



## `ctx.pdb.assess_fixture_indexed_ipi_forward`
Assess GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `ctx.pdb.assess_fixture_indexed_ipi_forward(name, *, plan, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L473) · [Declared signature](../inventory/PDB.md#ctxpdbassess_fixture_indexed_ipi_forward)

**Inputs:** source_name: archived PDB; plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Fixture eligibility report including selected_type_indices and explicit_holds.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: ctx.pdb.assess_fixture_indexed_ipi_forward("minimal.pdb", plan=plan, expected_source_sha256=pin))
```



## `ctx.pdb.assess_namespace_replacement`
Assess fixed-slot indexed TPI namespace replacement.

**Signature:** `ctx.pdb.assess_namespace_replacement(source_name, graph_name, mapping, *, evidence)`

[Implementation](../../../workbench/context.py#L849) · [Declared signature](../inventory/PDB.md#ctxpdbassess_namespace_replacement)

**Inputs:** source_name and graph_name: archived PDB and TPI stream; mapping: bijection fresh integer TypeIndex to original integer TypeIndex; evidence: source, abi, mapping strings and indices mapping for changed records.

**Returns:** status ready with mapping, changed_indices and stream roles, or held with holds reasons.

**Errors and limitations:** Requires every slot, matching kind/name/size/forward identity, supported leaf references and per-changed-index evidence. Example uses empty map as negative control.

**Side effects:** Read-only, no publication.

**Example:**

```python
r = ctx.pdb.assess_namespace_replacement("minimal.pdb", "graph.tpi", {}, evidence=ns_evidence)
assert r["status"] == "held"
```



## `ctx.pdb.build_fresh_pdb_g3`
Build a fresh native x64 PDB from base metadata without a donor PDB. Task wrapper for [`fresh_pdb_g3.build`](#workbenchfresh_pdb_g3build).

**Signature:** `ctx.pdb.build_fresh_pdb_g3(metadata_name, pe_name, *, compiler=None)`

**Scope:** `experimental` · [Implementation](../../../workbench/context.py#L248) · [Declared signature](../inventory/PDB.md#ctxpdbbuild_fresh_pdb_g3)

**Inputs:** metadata_name, pe_name: input ZIP member names. compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Produces an empty IPI stream; use the IPI builder for explicit item identities. The legacy v1 control passes structural readback and LLVM type/public/global/section readback but LLVM 19.1.7 rejects its full module dump (stream too short). The same behavior is reproduced on the frozen runtime. Prefer a qualified modern base profile for new tasks; the v16 base-only control passes the full dump. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert isinstance(ctx.pdb.build_fresh_pdb_g3("legacy.json", "minimal.exe"), g3.Candidate)
```




## `ctx.pdb.build_fresh_pdb_ipi`
Build a fresh x64 PDB with linked direct-TPI procedures and indexed IPI identities. Task wrapper for [`fresh_pdb_ipi.build`](#workbenchfresh_pdb_ipibuild).

**Signature:** `ctx.pdb.build_fresh_pdb_ipi(metadata_name, pe_name, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L224) · [Declared signature](../inventory/PDB.md#ctxpdbbuild_fresh_pdb_ipi)

**Inputs:** metadata_name, pe_name: input ZIP member names. compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Uses an explicit IPI v1/v2/v3 envelope; does not infer item identities from public names. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert isinstance(ctx.pdb.build_fresh_pdb_ipi("ipi.json", "minimal.exe"), g3.Candidate)
```




## `ctx.pdb.build_fresh_pdb_parameters`
Build a fresh PDB with source-backed name-only S_LOCAL parameter records. Task wrapper for [`fresh_pdb_parameters.build`](#workbenchfresh_pdb_parametersbuild).

**Signature:** `ctx.pdb.build_fresh_pdb_parameters(metadata_name, pe_name, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L231) · [Declared signature](../inventory/PDB.md#ctxpdbbuild_fresh_pdb_parameters)

**Inputs:** metadata_name, pe_name: input ZIP member names. compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** No parameter storage or live-range records are synthesized. Preserves optional IPI linkage. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert isinstance(ctx.pdb.build_fresh_pdb_parameters("params.json", "minimal.exe"), g3.Candidate)
```




## `ctx.pdb.build_fresh_type_plan`
Allocate a deterministic standalone TPI stream and metadata identity crosswalk. Task wrapper for [`fresh_type_plan.build`](#workbenchfresh_type_planbuild).

**Signature:** `ctx.pdb.build_fresh_type_plan(metadata_name, pe_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L238) · [Declared signature](../inventory/PDB.md#ctxpdbbuild_fresh_type_plan)

**Inputs:** metadata_name, pe_name: input ZIP member names. Use the exact envelope required by the direct API.

**Returns:** TypePlan(report, tpi_bytes). Report includes identity_crosswalk, signatures, field/base edges, public_bindings, held identities, hashes/counts, status=G2_STANDALONE_TPI_ONLY and authorizes_pdb_writing=False.

**Errors and limitations:** Re-admits metadata; rejects unsupported or unavailable types and inconsistent facts. Raw TPI has no indexed PDB container or module/identity streams. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert isinstance(ctx.pdb.build_fresh_type_plan("legacy.json", "minimal.exe"), tp.TypePlan)
```




## `ctx.pdb.check_reference_transaction`
Audit proposed index mappings, stream rebuild declarations and draft assignments against observed graph impact. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.check_reference_transaction(name, snapshot, changes, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L568) · [Declared signature](../inventory/PDB.md#ctxpdbcheck_reference_transaction)

**Inputs:** Input member name first; snapshot and changes as for plan_reference_change; index_maps=None or mapping of tpi/ipi to canonical decimal-string original indices and integer destination indices; stream_rebuilds=None or decimal-string stream IDs mapped to rebuild/preserve; draft_assignments=None or draft IDs mapped to planned slots; max_nodes=50000, max_edges=200000.

**Returns:** Dict: declarations_cover_observed_impact, required/declared/missing index slots and stream rebuilds, index_collisions, draft_assignments/missing_draft_assignments, local_declaration_blockers, independent_proof_barriers, required_followup_validation and false serializer_eligible/write_authorized/atomic_commit_verified.

**Errors and limitations:** Malformed declarations raise PdbError. Missing declarations and collisions with unchanged original indices produce blockers. Even complete declared coverage is not proof of actual serialized bytes or rollback. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.check_reference_transaction("minimal.pdb", snapshot, changes)
assert not r["serializer_eligible"] and not r["write_authorized"]
```




## `ctx.pdb.compare_candidate_dependency_batch`
Read back an append-only dependency batch using independent exact native record checks. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_dependency_batch(source_name, candidate_name, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1170) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_dependency_batch)

**Inputs:** source_name and candidate_name: immutable input archive members; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types. expected_indices and expected_pointers: exact name-to-index maps for all structures and referenced pointer targets; expected_enums: exact enum map when present; expected_source_udts: optional exact index-to-provenance mapping.

**Returns:** Dict: status=verified_append_only_dependent_type_batch, hashes, appended_records, array/bitfield/enum counts, source type indices, changed streams and exact record/reference verification flags.

**Errors and limitations:** PdbError for incorrect declarations or index inventories, changed historical records, unexpected new records, invalid native layouts or mismatching provenance. No native ABI or general write authorization.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_dependency_batch("minimal.pdb", "batch.pdb", structures=structures, expected_indices=batch_report["new_type_indices"], expected_pointers=batch_report["pointer_type_indices"])
assert r["appended_records"] == 6 and r["exact_member_and_pointer_references"]
```




## `ctx.pdb.compare_candidate_direct_procedure_type_patch`
Independently verify the declared saved-record differential for: Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record.

**Signature:** `ctx.pdb.compare_candidate_direct_procedure_type_patch(source_name, candidate_name, *, name, section, offset, type_index, **options)`

[Implementation](../../../workbench/context.py#L688) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_direct_procedure_type_patch)

**Inputs:** source_name and candidate_name: input archive PDB members. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, type_index, source_type_slot_byte_offset and exact changed-stream proof.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_direct_procedure_type_patch("direct-source.pdb", "direct-candidate.pdb", **checks['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```




## `ctx.pdb.compare_candidate_enum_forward_completion`
Independently verify one same-index enum completion and its exact ordered enumerators. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_enum_forward_completion(source_name, candidate_name, *, type_index, enumerators, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L660) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_enum_forward_completion)

**Inputs:** source_name and candidate_name: immutable input archive members; type_index: original enum index; enumerators: caller supplied nonempty list/tuple of up to 65535 distinct (name, integer) pairs; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_operation_differential, scope=ONE_SAME_INDEX_ENUM_FORWARD, hashes, completed_type_index, enum_name, underlying and field-list indices, enumerator count, preserved historical records and holds.

**Errors and limitations:** PdbError for wrong values/order, changed underlying type or identity, invalid appended field list, unexpected logical stream changes or budget. Does not certify original source semantics.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_enum_forward_completion("forwards.pdb", "enum.pdb", type_index=enum_index, enumerators=enum_args["enumerators"])
assert r["enumerator_count"] == 2 and r["completed_type_index"] == enum_index
```




## `ctx.pdb.compare_candidate_forward_completion`
Compare a same-index UDT forward completion with the original independently of the writer. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_forward_completion(source_name, candidate_name, *, type_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L645) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_forward_completion)

**Inputs:** source_name and candidate_name: immutable input archive members; type_index: original forward index; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_forward_completion_differential, completed identity, native_size_declared, TPI counts, appended and preserved record counts, hash mode, changed streams and explicit holds.

**Errors and limitations:** PdbError for changed original identity/properties/unique name, invalid completion, unexpected stream changes or resource limits. Structural check does not independently certify field layout or full cross-stream reference closure.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_forward_completion("forwards.pdb", "udt.pdb", type_index=udt_index)
assert r["same_index_identity_preserved"] and not r["native_layout_verified"]
```




## `ctx.pdb.compare_candidate_heterogeneous_member_batch`
Independently verify the declared saved-record differential for: Associate one to four existing publics with independently declared nonstatic near64 member methods.

**Signature:** `ctx.pdb.compare_candidate_heterogeneous_member_batch(source_name, candidate_name, *, associations)`

[Implementation](../../../workbench/context.py#L731) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_heterogeneous_member_batch)

**Inputs:** source_name: original archive member; candidate_name: input archive member if present, otherwise task output. associations: original rows augmented by each exact appended type_index, preserving owner, receiver and signature expectations.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and method_count, association_count, candidate/source type counts, every_method_owner_and_receiver_independently_decoded.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_heterogeneous_member_batch("member-source.pdb", "member-candidate.pdb", **checks['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```




## `ctx.pdb.compare_candidate_member_type_retarget`
Independently compare the original PDB with a candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `ctx.pdb.compare_candidate_member_type_retarget(source_name, candidate_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L880) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_member_type_retarget)

**Inputs:** source_name and candidate_name: immutable archive members; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: exact_member_type_slot_retarget_verified, hashes, changed streams, exact_member_slot_verified, all_other_streams_preserved, tpi_indices_and_record_lengths_preserved and indexed_hash_slot_verified; no ABI or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = ctx.pdb.compare_candidate_member_type_retarget("staged.pdb", "member.pdb", **member_args)
assert r["exact_member_slot_verified"] and r["tpi_indices_and_record_lengths_preserved"]
```




## `ctx.pdb.compare_candidate_pointer_referent_retarget`
Independently compare the original PDB with a candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `ctx.pdb.compare_candidate_pointer_referent_retarget(source_name, candidate_name, *, pointer_index, old_target_index, new_target_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L819) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_pointer_referent_retarget)

**Inputs:** source_name and candidate_name: immutable archive members; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: validated_exact_pointer_referent_differential, pointer_type_index, original/candidate_referent_index, original_type_record_count, hashes, changed streams, hash_stream_index, exact_single_four_byte_type_slot_rewrite, tpi_hash_slot_rebuilt and no_type_index_relocation; no native semantic or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = ctx.pdb.compare_candidate_pointer_referent_retarget("staged.pdb", "pointer.pdb", **pointer_args)
assert r["exact_single_four_byte_type_slot_rewrite"] and r["no_type_index_relocation"]
```




## `ctx.pdb.compare_candidate_procedure_association`
Independently compare one canonical public-to-module procedure/S_PROCREF association staged using Editor.

**Signature:** `ctx.pdb.compare_candidate_procedure_association(source_name, candidate_name, *, name, section, offset, module_index, type_index, length, **options)`

[Implementation](../../../workbench/context.py#L651) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_procedure_association)

**Inputs:** source_name and candidate_name: archived PDB members; name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. module_index: zero-based owning module; type_index: appended procedure index; length: positive exact extent. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed logical streams and exact appended procedure/reference observations.

**Errors and limitations:** PdbError on noncanonical module/index geometry, wrong type, identity or stream differential. The integrated shared-signature batch writer requires at least two rows; use the documented Editor association for a single row. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication.

**Example:**

```python
r = ctx.pdb.compare_candidate_procedure_association("batch-source.pdb", "single-candidate.pdb", **checks["single"])
assert r["candidate_sha256"] == file_sha256(candidates["single"])
```




## `ctx.pdb.compare_candidate_procedure_batch_association`
Independently verify the declared saved-record differential for: Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature.

**Signature:** `ctx.pdb.compare_candidate_procedure_batch_association(source_name, candidate_name, *, associations, **options)`

[Implementation](../../../workbench/context.py#L740) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_procedure_batch_association)

**Inputs:** source_name and candidate_name: input archive PDB members. associations: rows with name, section, offset, module_index, length, appended type_index; comparison allows 1–256 rows. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and source/candidate type counts, module streams, wire module numbers, new reference observations and exact stream differential.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_procedure_batch_association("batch-source.pdb", "batch-candidate.pdb", **checks['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```




## `ctx.pdb.compare_candidate_producer_module_slot_batch`
Independently verify the declared saved-record differential for: Fill two to four existing zero module procedure slots with one shared primitive signature.

**Signature:** `ctx.pdb.compare_candidate_producer_module_slot_batch(source_name, candidate_name, *, associations, type_index, **limits)`

[Implementation](../../../workbench/context.py#L765) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_producer_module_slot_batch)

**Inputs:** source_name and candidate_name: input archive PDB members. associations: two to four exact dictionaries with name, section, offset, module_index, reference_offset (no evidence field); type_index: shared appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and public_anchor_count, module_streams, exact_module_byte_oracle_passed, original_GSI_PSI_DBI_IPI_C13_preserved.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_producer_module_slot_batch("slots-source.pdb", "slots-candidate.pdb", **checks['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```




## `ctx.pdb.compare_candidate_producer_module_type_slot`
Independently verify the declared saved-record differential for: Fill one existing zero procedure type slot in an original S_PROCREF-backed module.

**Signature:** `ctx.pdb.compare_candidate_producer_module_type_slot(source_name, candidate_name, *, name, section, offset, type_index, **options)`

[Implementation](../../../workbench/context.py#L791) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_producer_module_type_slot)

**Inputs:** source_name and candidate_name: input archive PDB members. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, module_stream, module_type_slot_offset and producer preservation flags.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_producer_module_type_slot("slot-source.pdb", "slot-candidate.pdb", **checks['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```




## `ctx.pdb.compare_candidate_public_symbol_append`
Independently verify the declared saved-record differential for: Append public names and update the PSI in the admitted small synthetic canonical producer.

**Signature:** `ctx.pdb.compare_candidate_public_symbol_append(source_name, candidate_name, *, symbols, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L429) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_public_symbol_append)

**Inputs:** source_name: original archive member; candidate_name: input archive member if present, otherwise task output. symbols: same exact expected rows; expected_source_sha256: optional original digest.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and candidate_publics, source/candidate SHA-256, changed logical streams, PSI validation.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_public_symbol_append("public-source.pdb", "public-candidate.pdb", **checks['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```




## `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch`
Independently compare a saved synthetic indexed IPI forward candidate.

**Signature:** `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch(source_name, candidate_name, *, targets, producer_profile, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L461) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_synthetic_ipi_forward_batch)

**Inputs:** source_name and candidate_name: archive input or candidate output; targets and producer_profile: same exact declarations as writer; expected_source_sha256: original pin.

**Returns:** Differential report including converted_type_indices, changed_logical_streams, IPI source-line targets and candidate_sha256.

**Errors and limitations:** PdbError for invalid profile, incorrect bytes, hash/offset geometry or source pin. Public example deliberately supplies the same source/candidate and invalid declarations; the same-file check rejects first.

**Side effects:** Read-only.

**Example:**

```python
reject(lambda: ctx.pdb.compare_candidate_synthetic_ipi_forward_batch("minimal.pdb", "minimal.pdb", targets=[], producer_profile={}, expected_source_sha256=pin))
```



## `ctx.pdb.compare_candidate_tpi_append`
Compare two immutable input members with the append-only differential.

**Signature:** `ctx.pdb.compare_candidate_tpi_append(source_name, candidate_name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L639) · [Declared signature](../inventory/PDB.md#ctxpdbcompare_candidate_tpi_append)

**Inputs:** source_name and candidate_name: input archive member names, not generated output paths; require_changes=True requires at least one appended record; max_streams=4096, max_type_bytes=64 MiB, max_records=200000. Source and candidate must be distinct paths.

**Returns:** Dict: status=validated_tpi_append_differential, source/candidate hashes, logical_stream_count, changed_logical_streams (stream ID, sizes and hashes), preserved_logical_stream_count, historical_tpi_records_byte_identical (count), appended_tpi_records, source/candidate TPI end indices, tpi_hash_mode and verification/hold flags.

**Errors and limitations:** PdbError on unsupported MSF/TPI geometry, removed or altered original records, changed identity, unexpected stream differences, stale content, bad newly authored hashes, or missing appends when required. Rechecks original hashes without replacing historical producer buckets. Does not verify native type semantics or importer display.

**Side effects:** Read-only; extracts both input members if needed.

**Example:**

```python
r = ctx.pdb.compare_candidate_tpi_append("minimal.pdb", "scalar.pdb")
assert r["appended_tpi_records"] == 2
```




## `ctx.pdb.coordinate_udt_dependency_dag_candidate`
Coordinate a disposable candidate by delegating exactly one admitted historical topology to its original writer and independent differential.

**Signature:** `ctx.pdb.coordinate_udt_dependency_dag_candidate(source_name, output_name, *, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1028) · [Declared signature](../inventory/PDB.md#ctxpdbcoordinate_udt_dependency_dag_candidate)

**Inputs:** source_name: archive PDB member; expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). output_name: new safe .pdb member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. evidence: exact profile-specific evidence mapping required by the corresponding original writer.

**Returns:** Dictionary: status experimental_dag_delegated_disposable_candidate, profile, source/candidate SHA-256, changed_logical_streams, topological_owner_indices, original/candidate_owner_sizes, delegated_original_operation and independent_raw_stream_oracle.

**Errors and limitations:** PdbError for held plan, wrong evidence, stale source or disagreement between original writer, oracle and planned owner sizes; no arbitrary graph writer or forward-alias path. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Stages candidate privately and atomically publishes only after all checks; absent output required.

**Example:**

```python
r = ctx.pdb.coordinate_udt_dependency_dag_candidate("branch_chain-source.pdb", "branch_chain-dag-task.pdb", evidence=evidence["branch_chain"], **dag["branch_chain"])
assert r["independent_raw_stream_oracle"] and not r["native_abi_certified"]
```




## `ctx.pdb.edit`
Open a conservative candidate Editor for a task input PDB. Prefer the narrower integration methods when their contracts fit.

**Signature:** `ctx.pdb.edit(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L843) · [Declared signature](../inventory/PDB.md#ctxpdbedit)

**Inputs:** name: relative input archive member or absolute filesystem path (trusted task only).

**Returns:** workbench.editing.Editor object with staging methods and save(); see the Types reference.

**Errors and limitations:** WorkbenchError in research mode; PdbError on unsupported source geometry; input or filesystem errors may propagate. The returned editor is not a general transaction or ABI verifier.

**Side effects:** Opening does not change the source. Edits are staged in memory; explicit save writes a candidate and can overwrite an unrelated output path, so use a new disposable path.

**Example:**

```python
editor = ctx.pdb.edit("minimal.pdb")
assert editor.next_index == db.tpi()["end_index"]
```




## `ctx.pdb.inspect_candidate_producer`
Report producer read capabilities from the actual original PDB bytes, not a proposed candidate. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_candidate_producer(name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L584) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_candidate_producer)

**Inputs:** source PDB member name (first argument); Same budgets as inspect_producer_compatibility: max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: source_sha256, producer_readback, integrated_families, all_family_admissions=NOT_TESTED_BY_PRODUCER_READBACK, explicit_holds and false writer flags.

**Errors and limitations:** Strict readback failure can raise instead of returning partial component results; use inspect_candidate_producer_partial for component holds. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_candidate_producer("minimal.pdb")
assert r["source_sha256"] == pin and not r["canonical_rebuild_authorized"]
```




## `ctx.pdb.inspect_candidate_producer_partial`
Audit original producer components independently; return holds for unsupported components instead of conflating their status. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_candidate_producer_partial(name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L828) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_candidate_producer_partial)

**Inputs:** source PDB member name (first argument); max_source_bytes=256 MiB; max_type_bytes, max_global_bytes, max_gsi_bytes, max_psi_bytes each 64 MiB; max_modules=100000, max_entries/max_symbols/max_publics=200000. Positive integers, no unknown limit keys.

**Returns:** Dict: status (PARTIAL_READ_ONLY or COMPONENTS_READ_ONLY_VERIFIED), source_sha256, msf_stream_count, components (PASS with reader_status/observations or HELD with reason), verified_components, held_components and explicit_holds.

**Errors and limitations:** Invalid limits, malformed MSF source or changing source identity/content fail; component holds are not authorization to rebuild that component. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_candidate_producer_partial("minimal.pdb")
assert not r["held_components"] and not r["write_authorized"]
```




## `ctx.pdb.inspect_complete_to_forward_plan`
Inspect exact complete-class/structure targets and their observed dependency impact before a possible forward-only representation. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_complete_to_forward_plan(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L538) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_complete_to_forward_plan)

**Inputs:** source PDB member name (first argument); targets: 1–16 by default; each dict contains type_index, kind (integer CodeView leaf), name, raw_record_sha256, evidence (nonempty caller string). expected_source_sha256 required; max_source_bytes=256 MiB, max_hits=1024, max_targets=16, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, targets, observed_match_count/indirect_match_count, physical_hits_returned/truncated, stream_roles, module_count, global_holds and false closure/emission flags.

**Errors and limitations:** Requires exact original raw record digest including framing, not just the decoded payload. Rejects forward records, unsupported leaves and stale hashes. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_complete_to_forward_plan("minimal.pdb", targets=[{"type_index": 0x1009, "kind": 0x1505, "name": "ExampleRecord", "raw_record_sha256": "0" * 64, "evidence": "negative control"}], expected_source_sha256=pin))
```




## `ctx.pdb.inspect_cross_stream_dependency_witness`
Re-read physical raw fields and hashes for bounded original TPI-reference witnesses. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_cross_stream_dependency_witness(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L553) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_cross_stream_dependency_witness)

**Inputs:** source PDB member name (first argument); target_type_indices: 1–32 distinct original TPI indices; expected_source_sha256 required; max_hits=512, max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000.

**Returns:** Dict: targets, inventory_match_count, witnessed_direct_count, inventory_indirect_match_count, witnessed_indirect_count, direct_witnesses, indirect_witnesses, target_census, observed_streams, producer_holds, all_reported_target_occurrences_witnessed and witness_sha256.

**Errors and limitations:** max_hits limits materialized witnesses, not the total inventory count. Even complete witness materialization does not certify whole-PDB closure. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_cross_stream_dependency_witness("minimal.pdb", target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["witnessed_direct_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```




## `ctx.pdb.inspect_cross_stream_type_dependencies`
Inventory physical TPI references in TPI, IPI and supported symbol records across source streams. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_cross_stream_type_dependencies(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L543) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_cross_stream_type_dependencies)

**Inputs:** source PDB member name (first argument); target_type_indices=() selects original TPI indices only (not IPI); max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000, max_hits=128, max_targets=32.

**Returns:** Dict: target_type_indices, type_graph_id, type_graph_validation, type_records, stream_roles, module_census, symbol_kinds, unsupported_symbol_kinds, match_count, hits, returned_hits, truncated_hits, indirect_match_count, indirect_procedure_dependents and explicit_holds.

**Errors and limitations:** Counts cover modeled physical slots only; returned hits may be truncated. Unsupported symbol families and producer data remain held even with zero matches. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_cross_stream_type_dependencies("minimal.pdb", target_type_indices=[0x1000])
assert r["match_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```




## `ctx.pdb.inspect_generic_candidate_preflight`
Recheck a previously produced base generic edit plan against its original source and optional PE pins. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.inspect_generic_candidate_preflight(source_name, *, plan, pe_name=None, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L315) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_generic_candidate_preflight)

**Inputs:** Input member name first; plan: original plan_edit dictionary including plan_sha256; pe_name (input member name)=None must match plan PE presence; max_source_bytes=256 MiB.

**Returns:** Dict: status=HELD_VERIFIED_PREFLIGHT, source_sha256, pe_sha256 or None, plan_sha256, original_target_records_verified, explicit_holds and false candidate_publication_authorized/writer_admission.

**Errors and limitations:** PdbError on invalid plan digest, unsafe plan state, changed file size/hash, stale target record or unmatched PE presence. Supply the base plan, not the dependency report or the outer catalog plan. No candidate is constructed. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.inspect_generic_candidate_preflight("minimal.pdb", plan=plan)
assert r["status"] == "HELD_VERIFIED_PREFLIGHT" and not r["writer_admission"]
```




## `ctx.pdb.inspect_generic_producer_profiles`
Observe physical producer profiles for bounded generic edit duties without admitting a writer. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_generic_producer_profiles(source_name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L310) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_generic_producer_profiles)

**Inputs:** source PDB member name (first argument); expected_source_sha256: exact original lowercase SHA-256; plan=None or compatible generic edit plan; max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PHYSICAL_PROFILES, source_sha256, plan_sha256, stream_roles, type_streams, raw_stream_sha256, module_observations, profiles, operation_gates, explicit_holds and profile_report_sha256.

**Errors and limitations:** Even a physical match remains HELD_PRODUCER_NEEDS_WRITER_ORACLE; absence of a match is HELD_UNPROFILED. No general producer certification. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_generic_producer_profiles("minimal.pdb", expected_source_sha256=pin)
assert r["status"] == "HELD_READ_ONLY_PHYSICAL_PROFILES" and not r["writer_admission"]
```




## `ctx.pdb.inspect_procedure_identity_reconciliation`
Compare original public and module-procedure identities by exact name and address. Task-service form of [`PDB.inspect_procedure_identity_reconciliation`](#workbenchpdbpdbinspect_procedure_identity_reconciliation).

**Signature:** `ctx.pdb.inspect_procedure_identity_reconciliation(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L374) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_procedure_identity_reconciliation)

**Inputs:** name: PDB input member or absolute path. options: expected_source_sha256 (optional); max_source_bytes, max_global_symbol_bytes, max_publics, max_references, max_report_entries, max_public_candidates_per_address.

**Returns:** Report: source hash, public_count, reference_count, exact_source_matches, held_references, counts, entries, entries_returned, entries_omitted_by_report_limit and scope flags.

**Errors and limitations:** Malformed data, stale source pin or exceeded bounds can raise PdbError. Display truncation does not truncate counts. Does not infer decorated-name equivalence. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_procedure_identity_reconciliation("minimal.pdb", expected_source_sha256=pin)["reference_count"] == 2
```




## `ctx.pdb.inspect_producer_compatibility`
Combine strict GSI verification, indexed TPI/IPI readback and DBI module line-substream inventory. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_compatibility(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L838) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_producer_compatibility)

**Inputs:** source PDB member name (first argument); max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: gsi, type_streams, module_count, modules_with_c13_lines, modules_with_c11_lines, c13_total_bytes, explicit_holds and false writer flags.

**Errors and limitations:** Strict reader; unsupported index or module geometry may stop the report. PSI address-map semantics are not inspected by this call. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_compatibility("minimal.pdb")
assert r["gsi"]["source_index_consistent"] and not r["gsi_rebuild_authorized"]
```




## `ctx.pdb.inspect_producer_geometry`
Inspect original MSF stream and TPI/IPI header geometry, with GSI and sparse-index observations. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_geometry(name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L353) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_producer_geometry)

**Inputs:** source PDB member name (first argument); max_source_bytes=256 MiB; max_type_bytes=64 MiB (at least 56 bytes). Both positive integers.

**Returns:** Dict: source_sha256, source_size, msf_stream_count, DBI stream IDs and sizes, types, gsi_status/gsi_hold/gsi_indexed_entries, tpi_sparse_readonly and explicit_holds. status=READ_ONLY_PRODUCER_GEOMETRY.

**Errors and limitations:** Geometry observations may contain held components; does not certify every record or index. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_geometry("minimal.pdb")
assert r["msf_stream_count"] == 15 and not r["writer_admission"]
```




## `ctx.pdb.inspect_producer_global_index`
Validate the compiler global-symbol index against the original physical global symbol records. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_global_index(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L833) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_producer_global_index)

**Inputs:** source PDB member name (first argument); max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000. These bound bytes and record counts.

**Returns:** Dict: global_stream, gsi_stream, indexed_entries, nonempty_hash_buckets, symbol_records, separate_public_records, indexed_symbol_families, source_index_consistent and explicit_holds.

**Errors and limitations:** Supports bounded source GSI families; separate public index and canonical GSI rebuilding are not covered. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_global_index("minimal.pdb")
assert r["source_index_consistent"] and not r["canonical_gsi_writer_compatible"]
```




## `ctx.pdb.inspect_producer_module_reference_compat`
Compare direct imod and one-based imod-minus-one module link interpretations using original procedure reference bytes. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_module_reference_compat(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L363) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_producer_module_reference_compat)

**Inputs:** source PDB member name (first argument); expected_source_sha256=None or exact source hash; target_type_indices=() selects TPI identities for additional counts; max_global_bytes=32 MiB, max_references=100000.

**Returns:** Dict: profiles, unique_observed_convention (or None), status, reference_count, physical_public_records, target_type_counts, exact_resolved_nonzero_links and explicit_holds.

**Errors and limitations:** A unique convention describes this source only. Address joins do not prove decorated-name identity; strict writer module resolution is unchanged. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_module_reference_compat("minimal.pdb", expected_source_sha256=pin)
assert r["status"] == "UNIQUE_READ_ONLY_CONVENTION"
assert not r["original_pdb_write_authorized"]
```




## `ctx.pdb.inspect_producer_public_index`
Validate physical PSI name-hash entries and address-map permutation against original S_PUB32 records. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_public_index(name, **budgets)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L438) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_producer_public_index)

**Inputs:** source PDB member name (first argument); max_psi_bytes=64 MiB, max_symbol_bytes=64 MiB, max_publics=200000, max_symbols=200000, max_source_bytes=256 MiB; positive integer budgets.

**Returns:** Dict: source_sha256, psi_stream, global_symbol_stream, stream hashes, total_symbol_records, public_symbols, hash_entries, address_map_entries/byte_offset/sha256, same_section_address_adjacent_entries, zero_section_publics and explicit_holds.

**Errors and limitations:** Rejects unsupported PSI header extensions; duplicate-address order is not identity evidence and zero-section entries may be held. PSI has no TypeIndex fields. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_public_index("minimal.pdb")
assert r["public_symbols"] == r["address_map_entries"] == 2
assert not r["producer_index_writer_authorized"]
```




## `ctx.pdb.inspect_public_symbol_append_plan`
Check a proposed public-name append against existing records and source index families without writing anything. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_public_symbol_append_plan(name, *, pe_name=None, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L404) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_public_symbol_append_plan)

**Inputs:** source PDB member name (first argument); expected_source_sha256; symbols: list of dicts with name, segment, offset, flags. Optional PE path and expected_pe_sha256 require explicit pe_section_index and caller evidence per row; task wrapper uses pe_name for the archived PE. Budgets: max_source_bytes=256 MiB, max_symbols=64, max_existing_publics/max_existing_symbols=200000, max_pe_bytes=1 GiB.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, rows, requested_count, rejected_count, held_count, original_publics, physical_producer_families, proposed_changed_stream_roles, independent_preflight_required_roles, global_holds.

**Errors and limitations:** Mapping evidence does not establish independent PDB-to-PE section closure; no append authorization. Invalid row facts may return REJECTED. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_public_symbol_append_plan("minimal.pdb", expected_source_sha256=pin, symbols=[{"name": "synthetic_label", "segment": 1, "offset": 0, "flags": 0}])
assert r["requested_count"] == 1 and not r["candidate_emitted"]
```




## `ctx.pdb.inspect_public_symbol_counts`
Count global symbol records without creating Public objects. Task-service form of [`PDB.inspect_public_symbol_counts`](#workbenchpdbpdbinspect_public_symbol_counts).

**Signature:** `ctx.pdb.inspect_public_symbol_counts(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L399) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_public_symbol_counts)

**Inputs:** name: PDB input member or absolute path. expected_source_sha256: optional lowercase SHA-256 pin; max_source_bytes, max_symbol_bytes, max_symbols, max_publics: positive budgets (record limits at most ten million).

**Returns:** Report with source_sha256, symbol_stream, symbol_stream_size, symbol_stream_sha256, public_symbols, total_symbol_records, by_section, unique_sections, zero_section_publics, symbol_framing and scope flags.

**Errors and limitations:** Stale pin, invalid budgets, missing stream, malformed records or input change raises PdbError. Still reads the symbol stream into memory; no GSI/PSI verification. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_public_symbol_counts("minimal.pdb", expected_source_sha256=pin)["public_symbols"] == 2
```




## `ctx.pdb.inspect_resource_envelope`
Check bounded file, MSF superblock and declared stream sizes before type decoding. Prefer the task wrapper for a pre-open inspection. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_resource_envelope(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L573) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_resource_envelope)

**Inputs:** source PDB member name (first argument); include_producer=False; optional positive integer budgets max_file_bytes=512 MiB, max_directory_bytes=16 MiB, max_streams=50000, max_stream_bytes=256 MiB, max_declared_bytes=1 GiB. Unknown keys rejected.

**Returns:** Dict: status=READ_ONLY_SOURCE_ENVELOPE_VERIFIED, source_sha256, source_file_bytes, budgets, inventory (stream_count, present_streams, declared_stream_bytes, largest_stream_bytes, directory_bytes, block_size/count), producer_readback_verified, holds; optional producer_profile.

**Errors and limitations:** Checks regular non-symlink file and source identity/content before/after. The direct PDB method is already on an opened object; the task wrapper checks before opening the PDB. No time/memory guarantee. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_resource_envelope("minimal.pdb")
assert r["inventory"]["stream_count"] == 15 and not r["producer_readback_verified"]
```




## `ctx.pdb.inspect_scoped_cross_stream_dependencies`
Inspect explicitly selected original stream families without scanning omitted module streams. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_scoped_cross_stream_dependencies(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L548) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_scoped_cross_stream_dependencies)

**Inputs:** source PDB member name (first argument); target_type_indices and expected_source_sha256 required. include_tpi=True, include_ipi=True, include_global_symbols=False, module_indices=() (zero-based DBI module indices); max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_records=200000, max_hits=256, max_selected_modules=16.

**Returns:** Dict: targets, scope, streams_scanned, module_descriptors_total, counts, match_count, hits, returned_hits, truncated_hits, indirect_procedure_dependents, unsupported_record_kinds and explicit_holds.

**Errors and limitations:** Does not perform full graph validation; unselected streams remain uninspected. S_PROCREF links are indirect, not encoded TypeIndices. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_scoped_cross_stream_dependencies("minimal.pdb", target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["match_count"] == 1 and not r["all_pdb_streams_inspected"]
```




## `ctx.pdb.inspect_source_udt_closure`
Inspect a bounded x64 by-value source layout closure, with explicit forward mappings and optional layout witnesses. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_source_udt_closure(source_name, index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1162) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_source_udt_closure)

**Inputs:** source PDB member name (first argument); index: exact complete original class/structure TPI index; forward_mappings maps original forward indices to complete indices; layout_witnesses maps complete index to size, alignment, members ([name, encoded type index, offset, width, alignment] rows), evidence list; allow_tail_padding=False, max_depth=8, max_nodes=64.

**Returns:** Dict: index/name/kind/size, field_list_index, record/field_list payload SHA-256, source_member_count, source_type_records, forward_complete_mappings, allowed_padding_intervals, machine_layout_witnesses_checked and false ABI/promotion flags.

**Errors and limitations:** Bounded natural-alignment model; unused mapping/witness keys rejected. ExampleRecord is outside the nested member grammar. Witness geometry checks do not prove its origin. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_source_udt_closure("minimal.pdb", index=0x1009))
```




## `ctx.pdb.inspect_tpi_sparse_offsets`
Inspect existing producer TPI sparse record-offset schemes. Task-service form of [`PDB.inspect_tpi_sparse_offsets`](#workbenchpdbpdbinspect_tpi_sparse_offsets).

**Signature:** `ctx.pdb.inspect_tpi_sparse_offsets(name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L358) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_tpi_sparse_offsets)

**Inputs:** name: PDB input member or absolute path. limits: max_type_bytes (64 MiB), max_records (one million).

**Returns:** Dictionary with status, sparse_scheme, record_stride, record_count, entry_count, hash_stream_index, hash_count, hash_bucket_count, type_record_bytes, offset coverage and scheme flags.

**Errors and limitations:** Missing stream, malformed geometry or invalid budgets can raise PdbError. If multiple schemes match, result is held; this is not a hash rebuild or write gate. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.inspect_tpi_sparse_offsets("minimal.pdb")["writer_admission"]
```




## `ctx.pdb.inspect_type_record_views`
Index a bounded TPI or IPI stream and decode only selected records. Task-service form of [`PDB.inspect_type_record_views`](#workbenchpdbpdbinspect_type_record_views).

**Signature:** `ctx.pdb.inspect_type_record_views(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L394) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_type_record_views)

**Inputs:** name: PDB input member or absolute path. stream: TPI or IPI; indices: selected TypeIndices; expected_source_sha256: required lowercase digest; include_raw: include raw_hex; max_source_bytes, max_stream_bytes, max_records, window_bytes, max_selected, max_output_bytes: resource bounds.

**Returns:** Report with stream, stream_id, source_sha256, first_index, end_index, record_count, record_area_length, record_index_bytes, records and scope flags. Selected rows carry index, offset, raw length, leaf kind, hash, name, size, forward and field_list.

**Errors and limitations:** Invalid index, stale pin or exceeded bound raises PdbError. Does not verify producer hashes or cross-stream closure. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_type_record_views("minimal.pdb", expected_source_sha256=pin, indices=[0x1000])["records_decoded"] == 1
```




## `ctx.pdb.inspect_udt_byvalue_branch_chain`
Inspect original physical TPI inbound observations for the bounded branch_chain shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_branch_chain(source_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1049) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_byvalue_branch_chain)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner identities, physical_inbound edge counts and source graph observations, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_branch_chain("branch_chain-source.pdb", **inspect_args['branch_chain'])
assert not r["write_authorized"]
```




## `ctx.pdb.inspect_udt_byvalue_chain`
Inspect original physical TPI inbound observations for the bounded chain shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_chain(source_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L986) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_byvalue_chain)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner_indices, owner_sizes, physical_inbound (edge states and counts), write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_chain("chain-source.pdb", **inspect_args['chain'])
assert not r["write_authorized"]
```




## `ctx.pdb.inspect_udt_byvalue_fanout`
Inspect original physical TPI inbound observations for the bounded fanout shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_fanout(source_name, *, child_index, child_name, parents)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L963) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_byvalue_fanout)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; 

**Returns:** Dictionary: status, source SHA-256, node_inbound (incoming counts, edge relations and source nodes), requested_parents, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_fanout("fanout-source.pdb", **inspect_args['fanout'])
assert not r["write_authorized"]
```




## `ctx.pdb.inspect_udt_dependency_dag`
Plan original owner-size deltas and exact physical TPI dependency edges without authorizing writing.

**Signature:** `ctx.pdb.inspect_udt_dependency_dag(source_name, *, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1013) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_dependency_dag)

**Inputs:** source_name: archive PDB member; expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. 

**Returns:** Dictionary: profile, source_sha256, status, topological_owner_indices, original_owner_sizes/proposed_owner_sizes (stringified index keys), dependency_edges, observed_physical_inbound, holds and write_authorized=False.

**Errors and limitations:** PdbError for unsupported shape, invalid pin, non-scalar tail or alignment; extra observed physical edges return held_observed_tpi_dependency rather than authorization. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate bytes generated.

**Example:**

```python
r = ctx.pdb.inspect_udt_dependency_dag("branch_chain-source.pdb", **dag["branch_chain"])
assert r["observed_tpi_owner_edges_exact"] and not r["write_authorized"]
```




## `ctx.pdb.inspect_udt_forward_mapping`
Inspect an explicit original forward/complete class or structure identity pair. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_forward_mapping(source_name, *, forward_index, complete_index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L935) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_forward_mapping)

**Inputs:** source PDB member name (first argument); forward_index, complete_index: exact original TPI indices, one forward and one complete of the matching kind/name/properties.

**Returns:** Dict: source_sha256, forward_index, complete_index, name, kind, forward_record_sha256, complete_record_sha256, observed_physical_inbound, source_unique_same_kind_name_properties and false ABI/write flags.

**Errors and limitations:** Name equivalence alone does not establish original declaration provenance; external evidence remains required. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_udt_forward_mapping("minimal.pdb", forward_index=0x1000, complete_index=0x1009)
assert r["name"] == "ExampleRecord" and not r["mapping_equivalence_abi_certified"]
```




## `ctx.pdb.inspect_udt_resize_dependency_paths`
Classify bounded reverse TPI routes as value storage, pointer indirection, metadata or unresolved. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_resize_dependency_paths(source_name, *, type_index, name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L928) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_resize_dependency_paths)

**Inputs:** source PDB member name (first argument); type_index and name; max_nodes=50000, max_edges=200000, max_states=20000, max_depth=20, max_report_paths=128.

**Returns:** Dict: observed_direct_categories, observed_reverse_state_categories, observed_route_state_count, analyzed_state_count, path_samples/truncation, same_name_forward_indices, observed_impact_classification and false closure flags.

**Errors and limitations:** Experimental. A pointer after a value-storage edge cannot erase the earlier size dependency. The scalar-layout prerequisite rejects ExampleRecord. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_udt_resize_dependency_paths("minimal.pdb", type_index=0x1009, name="ExampleRecord"))
```




## `ctx.pdb.inspect_udt_resize_impact`
Observe direct inbound TPI links to an exact complete scalar-layout UDT before considering a resize. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_resize_impact(source_name, *, type_index, name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L921) · [Declared signature](../inventory/PDB.md#ctxpdbinspect_udt_resize_impact)

**Inputs:** source PDB member name (first argument); type_index and name identify the exact complete original UDT; max_nodes=50000, max_edges=200000, max_report_edges=256.

**Returns:** Dict: original_size, field_list_index, original_layout_evidence, observed_inbound_count, observed_inbound_relations, inbound_preview/truncation, same_name_forward_indices, observed_tpi_leaf, global_graph_hold_count and false certification flags.

**Errors and limitations:** The bounded scalar-layout reader rejects the bundled ExampleRecord due to its non-scalar member. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_udt_resize_impact("minimal.pdb", type_index=0x1009, name="ExampleRecord"))
```




## `ctx.pdb.integrate_complete_udt_correction`
Publish a separately validated candidate for same-index scalar corrections to one complete UDT.

**Signature:** `ctx.pdb.integrate_complete_udt_correction(source_name, output_name, *, type_index, name, corrections, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L887) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_complete_udt_correction)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded). evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, corrected_member_count, source/candidate SHA-256, changed_logical_streams and exact differential/graph flags; native_abi_certified, seed_promotion_authorized and full_graph_relocation_authorized false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_complete_udt_correction("staged.pdb", "task-correction.pdb", **correction_args, evidence=correction_evidence)
assert r["corrected_member_count"] == 2 and r["original_type_index"] == udt_index
```




## `ctx.pdb.integrate_dependency_batch`
Append a bounded set of complete dependent native types in one transaction. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_dependency_batch(source_name, output_name, *, structures, enums=(), expected_source_sha256=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1142) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_dependency_batch)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact source digest; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types.

**Returns:** Dict: status=validated_candidate_published, new_type_indices, pointer_type_indices, enum_type_indices, array_type_indices, provenance, appended counts, changed streams, differential and graph flags; native_abi_certified and seed_promotion_authorized false.

**Errors and limitations:** Experimental x64 pointer layout. PdbError on unsupported or conflicting geometry, duplicate names, by-value dependency cycles, stale source pin, unproven existing source layouts or occupied output. Pointer cycles are supported; no existing type replacement or general graph relocation. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_dependency_batch("minimal.pdb", "task-batch.pdb", structures=structures)
assert r["appended_type_records"] == 6 and not r["native_abi_certified"]
```




## `ctx.pdb.integrate_direct_procedure_type_patch`
Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_direct_procedure_type_patch(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L668) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_direct_procedure_type_patch)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, symbol_stream, original_type_slot_offset, parameter_type_indices, signature_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_direct_procedure_type_patch("direct-source.pdb", "direct-task.pdb", **args['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```




## `ctx.pdb.integrate_disposable_forward_format`
Explicitly opt in to a one-record size-preserving format-only candidate.

**Signature:** `ctx.pdb.integrate_disposable_forward_format(source_name, output_name, *, plan, expected_plan_sha256, explicit_format_only_opt_in=False)`

[Implementation](../../../workbench/context.py#L520) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_disposable_forward_format)

**Inputs:** source_name, output_name; plan: exact disposable_same_size_forward.v1 plan with source, target record, expected candidate and IPI SHA-256, source size, stream roles and expected physical diff offsets; expected_plan_sha256: canonical plan digest; explicit_format_only_opt_in must be True.

**Returns:** Format-only publication proof, not producer admission.

**Errors and limitations:** Requires integrate mode and exact independent candidate hash and physical allowlist (1–16 offsets); rejects absent opt-in before plan use. Example is a deliberate no-opt-in control.

**Side effects:** No output on rejection; source unchanged.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_disposable_forward_format("minimal.pdb", "format.pdb", plan={}, expected_plan_sha256="0"*64))
```



## `ctx.pdb.integrate_enum_forward_completion`
Complete one existing LF_ENUM forward without changing its type index or underlying type. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_enum_forward_completion(source_name, output_name, *, name, type_index, enumerators, underlying, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L621) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_enum_forward_completion)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact lowercase hash; name and type_index: unique enum forward identity; enumerators: 1–32 distinct (name, integer) pairs; underlying: matching supported integral primitive (including supported CodeView aliases); evidence: nonempty source and enumerators strings, each at most 2048 UTF-8 bytes.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false. Also underlying_type_index, original_unique_name, enumerator_count and inbound_type_references_preserved.

**Errors and limitations:** PdbError for unsupported forward properties, changed underlying type, malformed or out-of-range values, missing evidence, stale hash or invalid output. Evidence strings do not prove original declaration semantics. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_enum_forward_completion("forwards.pdb", "task-enum.pdb", **enum_args)
assert r["completed_type_index"] == enum_index and r["enumerator_count"] == 2
```




## `ctx.pdb.integrate_fixture_catalog`
Publish the exact GW12 mixed catalog transaction.

**Signature:** `ctx.pdb.integrate_fixture_catalog(source_name, catalog_name, output_name, *, plan, expected_source_sha256)`

[Implementation](../../../workbench/context.py#L296) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_fixture_catalog)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. catalog_name: archive JSON; plan: exact freshly rebuilt catalog plan; expected_source_sha256: pinned source.

**Returns:** Independent saved-catalog differential including candidate_sha256 and exact_fixture_only.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** One disposable candidate; no source mutation.

**Example:**

```python
r = ctx.pdb.integrate_fixture_catalog("minimal.pdb", "catalog.json", "catalog-task.pdb", plan=catalog_plan, expected_source_sha256=pin)
assert r["exact_fixture_only"]
```



## `ctx.pdb.integrate_fixture_enum_method`
Publish GW11 exact enum and near64 member fixture adapter.

**Signature:** `ctx.pdb.integrate_fixture_enum_method(source_name, output_name, *, plan, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L505) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_fixture_enum_method)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_enum_method("minimal.pdb", "enum_method-task.pdb", plan=plan, expected_source_sha256=pin))
```



## `ctx.pdb.integrate_fixture_forward_completion`
Complete the exact GW09 fixture forward in its existing slot and append the fixed by-value owner.

**Signature:** `ctx.pdb.integrate_fixture_forward_completion(source_name, output_name, *, profile, expected_target_record_sha256, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L337) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_fixture_forward_completion)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. profile: GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1; expected_target_record_sha256: exact raw target pin; expected_source_sha256: exact fixture pin.

**Returns:** Proof including original_type_index_preserved, original_pointer_index_preserved, appended_records and candidate_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Writes a disposable candidate only on exact admission.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_forward_completion("minimal.pdb", "forward-task.pdb", profile=forward_profile, expected_target_record_sha256="0"*64, expected_source_sha256=pin))
```



## `ctx.pdb.integrate_fixture_indexed_ipi_forward`
Publish GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `ctx.pdb.integrate_fixture_indexed_ipi_forward(source_name, output_name, *, plan, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L482) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_fixture_indexed_ipi_forward)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_indexed_ipi_forward("minimal.pdb", "indexed_ipi_forward-task.pdb", plan=plan, expected_source_sha256=pin))
```



## `ctx.pdb.integrate_fixture_mixed_candidate`
Publish the fixed GW08 mixed type/public candidate in one clone.

**Signature:** `ctx.pdb.integrate_fixture_mixed_candidate(source_name, output_name, *, profile, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L323) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_fixture_mixed_candidate)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. expected_source_sha256: exact fixture pin; profile: SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80 or COMPILER_NATIVE_7_PUBLICS_INDEXED_V80, matching the source.

**Returns:** Independent proof with new_type_records=6, new_public_symbols=1, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Creates disposable candidate; source unchanged.

**Example:**

```python
r = ctx.pdb.integrate_fixture_mixed_candidate("minimal.pdb", "mixed-task.pdb", expected_source_sha256=pin, profile=mixed_profile)
assert r["new_type_records"] == 6 and r["new_public_symbols"] == 1
```



## `ctx.pdb.integrate_forward_completion`
Complete one pre-existing UDT forward at its original TPI index. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_forward_completion(source_name, output_name, *, name, type_index, size, fields, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L605) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_forward_completion)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact lowercase hash; name: unique existing LF_CLASS/LF_STRUCTURE forward name; type_index >=0x1000; size 1–65536; fields: 1–32 named editing.Field primitive scalar entries, contiguous layout without gaps, matching widths.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false.

**Errors and limitations:** PdbError on stale pin, duplicate or nonforward identity, observed inbound dependent, unsupported properties or invalid layout; no arbitrary dependency remapping or ABI certification. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_forward_completion("forwards.pdb", "task-udt.pdb", **udt_args)
assert r["completed_type_index"] == udt_index and not r["seed_promotion_authorized"]
```




## `ctx.pdb.integrate_heterogeneous_member_batch`
Associate one to four existing publics with independently declared nonstatic near64 member methods and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_heterogeneous_member_batch(source_name, output_name, *, associations, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L715) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_heterogeneous_member_batch)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). Each row additionally requires exact original owner_index and owner_name, this_const boolean, return_type (primitive or void), parameters (up to 8 primitives) and signature_evidence (1–8 nonblank strings).

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, types (name, type_index, owner_index, this_const), independent_stream_and_method_differential.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_heterogeneous_member_batch("member-source.pdb", "member-task.pdb", **args['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```




## `ctx.pdb.integrate_member_type_retarget`
Publish a separately validated candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `ctx.pdb.integrate_member_type_retarget(source_name, output_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=(), expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L862) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_member_type_retarget)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, fieldlist_index, member_type_byte_offset, old/new_type_index, hashes, changed streams, independent_differential_verified, source_candidate_graph_verified, source_unchanged and atomic_no_overwrite_publication; no ABI or stable/promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_member_type_retarget("staged.pdb", "task-member.pdb", **member_args, evidence=member_evidence)
assert r["independent_differential_verified"] and r["new_type_index"] == 0x74
```




## `ctx.pdb.integrate_pointer_referent_retarget`
Publish a separately validated candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `ctx.pdb.integrate_pointer_referent_retarget(source_name, output_name, *, pointer_index, old_target_index, new_target_index, evidence=(), expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L800) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_pointer_referent_retarget)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, pointer_type_index, old/new_target_index, hashes, changed streams, source_graph_verified, candidate_graph_verified, exact_slot_and_hash_differential_passed, no_type_index_relocation and explicit_holds; native_type_semantics_certified false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_pointer_referent_retarget("staged.pdb", "task-pointer.pdb", **pointer_args, evidence=pointer_evidence)
assert r["exact_slot_and_hash_differential_passed"] and r["new_target_index"] == new_modifier
```




## `ctx.pdb.integrate_procedure_batch_association`
Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature and publish a disposable candidate. **P08A candidate:** the modern line-free zero-reference trailer is preserved outside the symbol region; see the [qualification record](../../schemas/QUALIFICATION.md). The historical fixture in this example is still an internal control.

**Signature:** `ctx.pdb.integrate_procedure_batch_association(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L696) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_procedure_batch_association)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, module_streams, wire_imods, new_procedure_type_index, appended_type_records, exact_reference_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_procedure_batch_association("batch-source.pdb", "batch-task.pdb", **args['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```




## `ctx.pdb.integrate_producer_module_slot_batch`
Fill two to four existing zero module procedure slots with one shared primitive signature and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_producer_module_slot_batch(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L747) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_producer_module_slot_batch)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: two to four dictionaries with exact name, section, offset, zero-based module_index, reference_offset (original global-record byte offset), evidence (nonblank string). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, new_procedure_type_index, module_streams, public_anchor_count, original_producer_indexes_unchanged.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_producer_module_slot_batch("slots-source.pdb", "slots-task.pdb", **args['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```




## `ctx.pdb.integrate_producer_module_type_slot`
Fill one existing zero procedure type slot in an original S_PROCREF-backed module and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_producer_module_type_slot(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L772) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_producer_module_type_slot)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, procedure_identity, preserved_mixed_gsi_psi_dbi_c13.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_producer_module_type_slot("slot-source.pdb", "slot-task.pdb", **args['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```




## `ctx.pdb.integrate_public_symbol_append`
Append public names and update the PSI in the admitted small synthetic canonical producer and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_public_symbol_append(source_name, output_name, *, symbols, producer_profile, evidence, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L411) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_public_symbol_append)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. symbols: one to sixteen exact dictionaries with printable ASCII name (1–128 characters), segment (positive one-based), offset (uint32), flags (0–3); producer_profile must equal SYNTHETIC_CANONICAL_PSI_V1; evidence: 12–2048 character nonblank synthetic-profile claim.

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_publics, original_publics, independent_psi_and_global_differential, gsi_dbi_and_all_other_streams_preserved.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_public_symbol_append("public-source.pdb", "public-task.pdb", **args['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```




## `ctx.pdb.integrate_synthetic_ipi_forward_batch`
Convert explicitly selected scratch complete UDTs to forward records in a synthetic indexed nonempty-IPI fixture.

**Signature:** `ctx.pdb.integrate_synthetic_ipi_forward_batch(source_name, output_name, *, producer_profile, targets, evidence, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L443) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_synthetic_ipi_forward_batch)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. producer_profile: exact name SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1, source_sha256, ipi_udt_source_type_indices and compiler_fixture_provenance; targets: type_index, kind, name, raw_record_sha256 rows; evidence: synthetic provenance; expected_source_sha256: exact digest.

**Returns:** Candidate proof including converted_type_indices, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** PdbError for invalid profile, unsupported indexed geometry, inbound dependencies or stale pins. Example deliberately supplies invalid profile/targets; no general producer admission.

**Side effects:** Disposable candidate only; preserves original IPI and unrelated streams.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_synthetic_ipi_forward_batch("minimal.pdb", "ipi-task.pdb", expected_source_sha256=pin, producer_profile={}, targets=[], evidence=explanation))
```



## `ctx.pdb.integrate_tpi_append`
Task wrapper for the bounded primitive TPI append transaction.

**Signature:** `ctx.pdb.integrate_tpi_append(source_name, output_name, *, name, size, fields, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L589) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_tpi_append)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; name: new structure name; size: 1–65536 bytes; fields: 1–32 editing.Field objects with supported scalar primitive names, nonnegative offsets and optional exact widths. expected_source_sha256 is an exact lowercase hash of the source. Layout must be contiguous, without unproven gaps or overlaps. If omitted, the pin comes from the verified input archive.

**Returns:** Dict: status=validated_candidate_published, scope=SINGLE_PRIMITIVE_STRUCT_TPI_APPEND, source/candidate SHA-256, new_type_index/name, appended_type_records=2, changed_logical_streams, source/candidate graph checks, independent_append_differential_passed, atomic_no_overwrite_publication and explicit_holds. No seed promotion.

**Errors and limitations:** PdbError on stale source hash, unsupported source/editor geometry, invalid fields/layout, occupied or aliased output, unexpected candidate changes or failed independent readback. Destination parent must exist. Publication requires same-filesystem hard-link support; filesystem errors can propagate. Research mode rejects writing; output member name must be safe and end in .pdb.

**Side effects:** Extracts input and writes a candidate under the task output directory; original archived input is unchanged.

**Example:**

```python
r = ctx.pdb.integrate_tpi_append("minimal.pdb", "task-append.pdb", name="ExampleScalar", size=4, fields=scalar_fields)
assert r["candidate_sha256"] == file_sha256(scalar_pdb)
```




## `ctx.pdb.integrate_tpi_typed_append`
Task wrapper for the experimental exact-index existing-UDT append.

**Signature:** `ctx.pdb.integrate_tpi_typed_append(source_name, output_name, *, name, size, fields, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1126) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_tpi_typed_append)

**Inputs:** source_name: input member; output_name: new safe .pdb member; name and size as for primitive append; fields: 1–32 editing.Field objects, at least one with integer original complete TPI index >=0x1000 instead of a primitive string; evidence: exactly declaration and layout keys, each nonempty string up to 2048 UTF-8 bytes; expected_source_sha256 exact source digest. Referenced UDTs must be uniquely named complete plain scalar-member structures/classes, gap-free with supported properties and canonical raw member framing. Source pin may default to archive hash.

**Returns:** Dict: status=validated_candidate_published, operation, new_type_index/name, source_type_indices and source_type_provenance (original index/name/size and record/field-list hashes), source/candidate hashes, external_evidence, appended_type_records=2, changed_logical_streams, independent differential and graph verification flags, explicit_holds; ABI and promotion flags false.

**Errors and limitations:** Experimental bounded operation. PdbError for stale pins, no existing UDT reference, forward or unsupported source type, duplicate name, gaps/overlaps, invalid evidence, or invalid output; filesystem errors may propagate. Evidence strings are assertions, not independently verified source declarations. Research mode rejects writing.

**Side effects:** Writes a new task output candidate; original archived member remains unchanged.

**Example:**

```python
r = ctx.pdb.integrate_tpi_typed_append("scalar.pdb", "task-typed.pdb", name="ExampleWrapper", size=4, fields=typed_fields, evidence=evidence)
assert r["candidate_sha256"] == file_sha256(typed_pdb)
```




## `ctx.pdb.integrate_typed_vmt_batch`

Task-scoped entrypoint for the same append-only typed x64 VMT candidate.

**Signature:** `ctx.pdb.integrate_typed_vmt_batch(source_name, output_name, *, tables, expected_source_sha256=None)`

[Implementation](../../../workbench/context.py#L1111) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_typed_vmt_batch)

**Inputs:** source_name: archived PDB; output_name: new .pdb archive member; expected_source_sha256: optional explicit pin (defaults to archived input hash); tables: 1–4 mappings with exact name, owner_index, owner_name, slots, evidence keys; 1–16 slots per table, at most 32 total. Each slot contains name, offset (= 8 × zero-based position), signature_index of an original LF_MFUNCTION for the unique original complete owner. Evidence requires declaration, layout, slot_order, owner_identity (nonempty text).

**Returns:** Same validated publication report as direct writer.

**Errors and limitations:** Research mode or wrong extension rejected before writing. Rejects stale pins, occupied destinations, unsupported/mismatching original receiver, duplicate names, gaps, nonmethod signatures and unsupported source geometry. Synthetic evidence is not original ABI evidence; no original VMT address, vptr or function identity is inferred.

**Side effects:** Stages input via task context and writes separate output candidate only on successful admission.

**Example:**

```python
r = ctx.pdb.integrate_typed_vmt_batch("vmt-source.pdb", "vmt-task.pdb", tables=tables)
assert r["appended_tpi_records"] == 4 and not r["native_abi_certified"]
```


## `ctx.pdb.integrate_udt_byvalue_branch_chain`
Grow one child, exactly two parents and one grandparent and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_branch_chain(source_name, output_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1057) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_byvalue_branch_chain)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes mappings keyed by owner index, owner indices, hashes and independent raw oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly two child->parent links and one selected parent->grandparent link; no additional inbound references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_branch_chain("branch_chain-source.pdb", "branch_chain-task.pdb", evidence=evidence["branch_chain"], **args["branch_chain"])
assert sorted(r["candidate_sizes"].values()) == [12,16,20,20]
```




## `ctx.pdb.integrate_udt_byvalue_chain`
Grow a terminal three-owner by-value chain and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_chain(source_name, output_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L994) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_byvalue_chain)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes in child/parent/grandparent order, indices, hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly child -> parent -> grandparent, no additional inbound edges or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_chain("chain-source.pdb", "chain-task.pdb", evidence=evidence["chain"], **args["chain"])
assert r["candidate_sizes"] == [12,16,20]
```




## `ctx.pdb.integrate_udt_byvalue_fanout`
Grow one child and two to four terminal by-value parents and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_fanout(source_name, output_name, *, child_index, child_name, parents, new_field, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L969) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_byvalue_fanout)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original/new child size, parents (original/new size and reference geometry), hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Each parent must be an observed leaf; exact two-to-four parent set, no forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_fanout("fanout-source.pdb", "fanout-task.pdb", evidence=evidence["fanout"], **args["fanout"])
assert r["new_child_size"] == 12 and len(r["parents"]) == 2
```




## `ctx.pdb.integrate_udt_byvalue_growth`
Grow a child and one terminal by-value parent and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_growth(source_name, output_name, *, child_index, child_name, parent_index, parent_name, new_field, evidence, expected_source_sha256=None, child_forward_index=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L942) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_byvalue_growth)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. Optional child_forward_index is the exact original forward alias referenced by the parent; default None uses the complete index. Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review (plus forward_mapping when child_forward_index is supplied); nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_child_size, new_child_size, original_parent_size, new_parent_size, original parent reference index, source/candidate pins and graph/differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. The explicit forward case needs unique same-name/kind compatible forward/complete geometry and extra mapping evidence; does not rewrite the forward. Other topologies remain held. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_growth("growth-source.pdb", "growth-task.pdb", evidence=evidence["growth"], **args["growth"])
assert r["new_child_size"] == 12 and r["new_parent_size"] == 16
```




## `ctx.pdb.integrate_udt_member_rename`
Publish a separately validated candidate for same-index variable-length member renaming.

**Signature:** `ctx.pdb.integrate_udt_member_rename(source_name, output_name, *, type_index, name, renames, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L904) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_member_rename)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; type_index: existing complete UDT index; name: exact owner; renames: 1–8 dictionaries with old_name, new_name (nonempty, distinct, NUL-free, <=128 UTF-8 bytes) and offset (object byte offset). Final names must be distinct. evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, renamed_member_count, old/new_fieldlist_record_bytes, hashes, changed streams, independent_full_tpi_hash_sparse_differential and original_type_indices_preserved; no ABI or promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires uniquely owned supported field list and a change to the serialized padded field-list record length; same-length changes are explicitly held. No geometry change or general replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_udt_member_rename("staged.pdb", "task-rename.pdb", **rename_args, evidence=rename_evidence)
assert r["renamed_member_count"] == 1 and r["original_type_indices_preserved"]
```




## `ctx.pdb.integrate_udt_member_split`
Split one scalar member into exactly two contiguous scalar members without resizing the owner and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_member_split(source_name, output_name, *, type_index, name, split, evidence, expected_source_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1094) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_member_split)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. type_index and name identify the owner; split is a mapping with old_name, offset (object byte offset), old_type and exactly two parts (name/type mappings). Old width must be 2, 4 or 8 bytes; total part widths must match it; distinct new names cannot reuse the old name. Primitive integers and float32/float64 are supported. Evidence: exact mapping with declaration, layout; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, old_member_count, new_member_count, old/new field-list record byte lengths, owner and field-list indices, hashes and changed streams.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires uniquely owned supported field list and same owner size; field-list record length may change. Not general UDT replacement. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_member_split("split-source.pdb", "split-task.pdb", evidence=evidence["split"], **args["split"])
assert r["new_member_count"] == 3
```




## `ctx.pdb.integrate_udt_tail_growth`
Append one scalar at the end of one complete UDT and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_tail_growth(source_name, output_name, *, type_index, name, new_field, evidence, expected_source_sha256=None, allow_observed_pointer_only=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1076) · [Declared signature](../inventory/PDB.md#ctxpdbintegrate_udt_tail_growth)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependency_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_size and candidate_size; changed logical streams, hashes and independent hash/sparse oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_tail_growth("tail-source.pdb", "tail-task.pdb", evidence=evidence["tail"], **args["tail"])
assert r["candidate_size"] == 12
```




## `ctx.pdb.integrated_candidate_capabilities`
List descriptive evidence for integrated candidate-operation families.

**Signature:** `ctx.pdb.integrated_candidate_capabilities(operation=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L579) · [Declared signature](../inventory/PDB.md#ctxpdbintegrated_candidate_capabilities)

**Inputs:** operation: optional exact registered operation ID; None lists all.

**Returns:** Dictionary: schema, status, operation_count, integrated_candidate_families, common_guards, global_holds, legacy_editor_scope and scope flags.

**Errors and limitations:** Unknown ID raises ValueError. Does not inspect this PDB or establish source-specific eligibility.

**Side effects:** No source read or file write.

**Example:**

```python
assert ctx.pdb.integrated_candidate_capabilities()["status"] == "DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION"
```




## `ctx.pdb.open`
Open a PDB from a task input or absolute filesystem path.

**Signature:** `ctx.pdb.open(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L203) · [Declared signature](../inventory/PDB.md#ctxpdbopen)

**Inputs:** name: input ZIP member for relative path, or absolute path (trusted task).

**Returns:** PDB reader object; use with or close().

**Errors and limitations:** Archive extraction and PDB parse errors propagate. Relative names are resolved through ctx.input.

**Side effects:** May extract input into task workspace; opens read-only handle.

**Example:**

```python
with ctx.pdb.open("minimal.pdb") as opened:
    assert opened.type_count() == 12
```




## `ctx.pdb.plan_catalog_edits`
Normalize a JSON catalog of requested edits and produce a base plan plus a dependency plan. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_catalog_edits(source_name, catalog_name, *, expected_source_sha256, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L279) · [Declared signature](../inventory/PDB.md#ctxpdbplan_catalog_edits)

**Inputs:** Input member name first; catalog: dict with schema pe_pdb_workbench.generic_catalog.v1, source_sha256, source_evidence and lists types/enums/publics/methods; type entries contain id/name/udt_kind/size/fields (optional bases). expected_source_sha256 required. max_intents=50, max_catalog_bytes=512 KiB, max_source_bytes=256 MiB, producer_profile=None. For the task wrapper, supply catalog_name (archive JSON member) instead of the dictionary.

**Returns:** Dict: schema, status=HELD_READ_ONLY_CATALOG_PLAN, source_sha256, catalog_sha256, intent_count, kind_counts, normalized_intents, base_plan, dependency_plan, execution_order and explicit_holds. Catalog and candidate admission flags are false.

**Errors and limitations:** PdbError on invalid shapes, unknown fields, duplicate identifiers, enum values beyond underlying width, excessive budgets, stale source pin or dependency failure. Catalog references use {"catalog_id": id}; normalization converts them to intent references. This is not a fresh-PDB metadata document. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_catalog_edits("minimal.pdb", "catalog.json", expected_source_sha256=pin)
assert r["intent_count"] == 1 and not r["catalog_admission"]
```




## `ctx.pdb.plan_edit`
Construct a digest-pinned read-only plan for requested existing-PDB edits. This is the generic intent grammar, not the graph_contract.ChangeSet grammar. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_edit(source_name, *, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_name=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L259) · [Declared signature](../inventory/PDB.md#ctxpdbplan_edit)

**Inputs:** Input member name first; expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_name (input member name)=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB.

**Returns:** Dict: schema, status=HELD_READ_ONLY_PLAN, source and optional pe identity, source_evidence, intents, original_record_pins, producer_profile, operation_gates, limits, explicit_holds and plan_sha256. Both writer_admission and candidate_publication_authorized are false.

**Errors and limitations:** PdbError on malformed, duplicate or unresolvable intents, source/PE hash mismatch, missing evidence, out-of-budget inputs or mismatched physical target record. Recognized kinds: udt_add, udt_forward_complete, udt_complete_forward, enum_add, public_append, method_associate. The plan does not establish layout correctness or permit editing. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_edit("minimal.pdb", **plan_args)
assert r["status"] == "HELD_READ_ONLY_PLAN" and not r["writer_admission"]
```




## `ctx.pdb.plan_edit_dependencies`
Extend a generic edit plan with bounded TPI/IPI dependency and physical producer observations. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_edit_dependencies(source_name, *, pe_name=None, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L272) · [Declared signature](../inventory/PDB.md#ctxpdbplan_edit_dependencies)

**Inputs:** Input member name first; expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_name (input member name)=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB. Additional limits: max_graph_nodes=200000, max_graph_edges=1000000, max_inbound_hits=256, max_walk_depth=32, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: base_plan_sha256, source_sha256, intent_execution_order, declared_intent_dependency_edges, provisional_new_tpi_indices, referenced_existing_tpi, graph, targets, forward_aliases_name_only, producer_scan, limits, explicit_holds and plan_sha256. All writer and complete-closure flags remain false.

**Errors and limitations:** PdbError on bad base plans, missing original type indices, declared intent cycles, unsupported source geometry or resource limits. Provisional indices are not final allocation; partial producer census and unknown leaves remain held. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_edit_dependencies("minimal.pdb", **plan_args)
assert r["intent_execution_order"] == ["sample"] and not r["complete_dependency_closure_certified"]
```




## `ctx.pdb.plan_reference_change`
Validate a source-backed graph and report the observed dependency impact of graph-contract edit intents. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_reference_change(name, snapshot, changes, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L563) · [Declared signature](../inventory/PDB.md#ctxpdbplan_reference_change)

**Inputs:** Input member name first; snapshot: graph_contract.Snapshot returned from a reference graph reader; changes: graph_contract.ChangeSet pinned to the snapshot ID, using evidence IDs and expected revisions; max_nodes=50000, max_edges=200000.

**Returns:** Dict: status, source_sha256, snapshot_id, changeset_id, graph_integrity, valid_for_graph_planning, reasons/fatal_reasons, seed_nodes, reverse_dependency_nodes, affected_nodes/streams, inbound/outbound edge IDs, unmodeled_namespaces, invalidation_domains and false closure/emission/write flags.

**Errors and limitations:** PdbError for wrong input contract, stale source graph or exceeded limits; properly shaped but unsupported intents can return blocked_graph_planning. Only observed supported edges participate in traversal. A proposed replacement hash is not serialized bytes. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_reference_change("minimal.pdb", snapshot, changes)
assert r["source_sha256"] == pin and not r["write_authorized"]
```




## `ctx.pdb.preflight_fresh_ipi`
Validate function-item identity mapping independently of native item-index allocation. Task wrapper for [`fresh_ipi_metadata.preflight`](#workbenchfresh_ipi_metadatapreflight).

**Signature:** `ctx.pdb.preflight_fresh_ipi(metadata_name, pe_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L218) · [Declared signature](../inventory/PDB.md#ctxpdbpreflight_fresh_ipi)

**Inputs:** metadata_name, pe_name: input ZIP member names. Use the exact envelope required by the direct API.

**Returns:** Report: items keyed by function ID, required TPI leaf, qualified names, addresses, public IDs, coverage_policy, qualified_count, held_count, holds and source hashes; authorizes_pdb_writing=False.

**Errors and limitations:** V1 requires full function coverage; v2 permits explicit holds, v3 adds evidenced forward static owners. Duplicate identities, contradictory owner/name/association facts or incomplete coverage raise PdbError. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert not ctx.pdb.preflight_fresh_ipi("ipi.json", "minimal.exe")["authorizes_pdb_writing"]
```




## `ctx.pdb.preflight_fresh_metadata`
Admit source-pinned x64 base metadata without allocating CodeView indices. Task wrapper for [`fresh_metadata.preflight`](#workbenchfresh_metadatapreflight).

**Signature:** `ctx.pdb.preflight_fresh_metadata(metadata_name, pe_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L208) · [Declared signature](../inventory/PDB.md#ctxpdbpreflight_fresh_metadata)

**Inputs:** metadata_name, pe_name: input ZIP member names. Use the exact envelope required by the direct API.

**Returns:** Report with schema/profile, metadata_sha256, pe_sha256, rsds, counts, type_dependency_order, held_identities, forward_identities, function_addresses, public_addresses and profile-specific fields. status=G1_PREFLIGHT_ONLY; authorizes_pdb_writing=False.

**Errors and limitations:** Exact schema/profile, manifest, PE identity, dependencies, layout and address checks must pass. Detached profiles require explicit identity facts; x86 uses separate APIs. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Input extraction/JSON loading errors can also propagate.

**Side effects:** May extract inputs into task staging; no saved PDB until caller explicitly writes a candidate.

**Example:**

```python
assert not ctx.pdb.preflight_fresh_metadata("legacy.json", "minimal.exe")["authorizes_pdb_writing"]
```




## `ctx.pdb.procedure_reference_inventory`
List historical global procedure references, including held unbacked references. Task-service form of [`PDB.procedure_reference_inventory`](#workbenchpdbpdbprocedure_reference_inventory).

**Signature:** `ctx.pdb.procedure_reference_inventory(name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L369) · [Declared signature](../inventory/PDB.md#ctxpdbprocedure_reference_inventory)

**Inputs:** name: PDB input member or absolute path. limits forwarded to legacy_procedure_inventory.inspect: max_references (100000), max_symbol_bytes (64 MiB).

**Returns:** Dictionary: status, global_symbol_stream, reference_count, counts, entries, explicit_holds and scope flags.

**Errors and limitations:** Malformed global framing, missing stream or exceeded bounds raises PdbError. Unbacked references remain holds, not writable procedures. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.procedure_reference_inventory("minimal.pdb")["reference_count"] == 2
```




## `ctx.pdb.reference_graph_symbols`
Build a source-byte-backed graph for TPI, IPI, DBI modules and existing global procedure references. Task-service form of [`PDB.reference_graph_symbols`](#workbenchpdbpdbreference_graph_symbols).

**Signature:** `ctx.pdb.reference_graph_symbols(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L389) · [Declared signature](../inventory/PDB.md#ctxpdbreference_graph_symbols)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin; require_public: request exact public association.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and module_catalog, procedure_catalog and public_identity_required.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.reference_graph_symbols("minimal.pdb")[1]["write_authorized"]
```




## `ctx.pdb.reference_graph_tpi`
Build a source-byte-backed graph for TPI records and bounded type edges. Task-service form of [`PDB.reference_graph_tpi`](#workbenchpdbpdbreference_graph_tpi).

**Signature:** `ctx.pdb.reference_graph_tpi(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L379) · [Declared signature](../inventory/PDB.md#ctxpdbreference_graph_tpi)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and udt_identity_catalog, fieldlist_catalog, vtshape_catalog and signature_catalog.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.reference_graph_tpi("minimal.pdb")[0].id == snapshot.id
```




## `ctx.pdb.reference_graph_types`
Build a source-byte-backed graph for TPI and IPI records in distinct namespaces. Task-service form of [`PDB.reference_graph_types`](#workbenchpdbpdbreference_graph_types).

**Signature:** `ctx.pdb.reference_graph_types(name, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L384) · [Declared signature](../inventory/PDB.md#ctxpdbreference_graph_types)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and ipi_catalog, ipi_leaf_counts, ipi_producer and namespace/relation slots.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.reference_graph_types("minimal.pdb")[1]["write_authorized"]
```




## `ctx.pdb.replace_type_namespace`
Write a validated same-slot indexed TPI candidate without index relocation.

**Signature:** `ctx.pdb.replace_type_namespace(source_name, graph_name, mapping, output_name, *, evidence)`

[Implementation](../../../workbench/context.py#L854) · [Declared signature](../inventory/PDB.md#ctxpdbreplace_type_namespace)

**Inputs:** source_name and graph_name: archived PDB and TPI stream; mapping and evidence as assessment; output_name: new archive member.

**Returns:** Saved validation report with passed, mapping_count, changed_streams and tpi_mode.

**Errors and limitations:** PdbError on missing mapping, unsupported record, evidence, validation or occupied output. Example deliberately rejects incomplete mapping. No arbitrary compaction or IPI/symbol remap.

**Side effects:** Creates candidate after plan; removes failed output; source unchanged.

**Example:**

```python
reject(lambda: ctx.pdb.replace_type_namespace("minimal.pdb", "graph.tpi", {}, "namespace-task.pdb", evidence=ns_evidence))
```



## `ctx.pdb.validate_reference_graph`
Recheck a previously obtained Snapshot against the original source bytes. Task-service form of [`PDB.validate_reference_graph`](#workbenchpdbpdbvalidate_reference_graph).

**Signature:** `ctx.pdb.validate_reference_graph(name, snapshot, *, require_complete=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L558) · [Declared signature](../inventory/PDB.md#ctxpdbvalidate_reference_graph)

**Inputs:** name: PDB input member or absolute path. snapshot: Snapshot object, not serialized JSON; require_complete: reject any node or edge holds when true.

**Returns:** Report with status, source_sha256, snapshot_id, checked_nodes, checked_evidence, checked_edges, supported_edges, held_nodes, held_edges, checked_streams and write_authorized.

**Errors and limitations:** Wrong object, stale source, invalid graph evidence or held incomplete graph under strict mode fails. Verification is source-byte integrity, not semantic ABI proof. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.validate_reference_graph("minimal.pdb", snapshot)["write_authorized"]
```




## `workbench.fresh_abi_metadata.build`
Build a fresh indexed-IPI PDB using explicitly pinned function-option and UDT-property assertions.

**Signature:** `workbench.fresh_abi_metadata.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_abi_metadata.py#L132) · [Declared signature](../inventory/PDB.md#workbenchfresh_abi_metadatabuild)

**Inputs:** document: matching stamped metadata envelope; pe_path: original PE path; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Option values 0, 1, 2 and property values 0, 2 are bounded by signature/owner/evidence rules. Constructor and aggregate-return cases are not interchangeable. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate = abi.build(abi_doc, pe_path)
assert isinstance(new_candidate, g3.Candidate)
```




## `workbench.fresh_abi_metadata.load_document`
Load the ABI envelope JSON using its own bounded transport reader.

**Signature:** `workbench.fresh_abi_metadata.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_abi_metadata.py#L25) · [Declared signature](../inventory/PDB.md#workbenchfresh_abi_metadataload_document)

**Inputs:** path: filesystem path to JSON.

**Returns:** Decoded JSON value; structural/profile admission is a later operation.

**Errors and limitations:** Rejects duplicate keys, invalid UTF-8/JSON, nonfinite JSON constants and input beyond 64 MiB. Does not validate the nested documents or source identity.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert abi.load_document(paths["abi"]) == abi_doc
```




## `workbench.fresh_abi_metadata.stamp`
Create a content-pinned ABI envelope.

**Signature:** `workbench.fresh_abi_metadata.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_abi_metadata.py#L35) · [Declared signature](../inventory/PDB.md#workbenchfresh_abi_metadatastamp)

**Inputs:** payload: ABI envelope with ipi, functions and types; include schema and profile, omit manifest.

**Returns:** New document with manifest.payload_sha256. Deep copies the payload.

**Errors and limitations:** Wrong top-level keys or unsupported serialization fail. Does not repair or re-stamp nested documents. Correct evidence and stamp from innermost to outermost.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert abi.stamp(payload(abi_doc)) == abi_doc
```




## `workbench.fresh_combined_abi.build`
Compose the bounded ABI and typed-address envelopes into one candidate.

**Signature:** `workbench.fresh_combined_abi.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_combined_abi.py#L37) · [Declared signature](../inventory/PDB.md#workbenchfresh_combined_abibuild)

**Inputs:** document: stamped combined envelope; pe_path: matching PE; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** (Candidate, catalog dict). Outer catalog includes ABI assertions and typed_address_catalog. Catalog manifest pins canonical content; neutral native records have no TypeIndex.

**Errors and limitations:** Requires exact same nested IPI metadata in both envelopes. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate, new_catalog = cb.build(combined, pe_path)
assert new_catalog == combined_catalog
```




## `workbench.fresh_combined_abi.load_document`
Load the combined envelope JSON using its own bounded transport reader.

**Signature:** `workbench.fresh_combined_abi.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_combined_abi.py#L23) · [Declared signature](../inventory/PDB.md#workbenchfresh_combined_abiload_document)

**Inputs:** path: filesystem path to JSON.

**Returns:** Decoded JSON value; structural/profile admission is a later operation.

**Errors and limitations:** Rejects duplicate keys, invalid UTF-8/JSON, nonfinite JSON constants and input beyond 64 MiB. Does not validate the nested documents or source identity.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert cb.load_document(paths["combined"]) == combined
```




## `workbench.fresh_combined_abi.stamp`
Create a content-pinned combined envelope.

**Signature:** `workbench.fresh_combined_abi.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_combined_abi.py#L33) · [Declared signature](../inventory/PDB.md#workbenchfresh_combined_abistamp)

**Inputs:** payload: combined envelope with abi and typed_address; include schema and profile, omit manifest.

**Returns:** New document with manifest.payload_sha256. Deep copies the payload.

**Errors and limitations:** Wrong top-level keys or unsupported serialization fail. Does not repair or re-stamp nested documents. Correct evidence and stamp from innermost to outermost.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert cb.stamp(payload(combined)) == combined
```




## `workbench.fresh_combined_abi.verify_saved`
Re-admit the input envelopes and check the companion catalog and saved native records.

**Signature:** `workbench.fresh_combined_abi.verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_combined_abi.py#L67) · [Declared signature](../inventory/PDB.md#workbenchfresh_combined_abiverify_saved)

**Inputs:** document: original stamped envelope; pe_path: original PE; pdb_path: saved candidate; catalog: exact companion output; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Dict with saved_pdb data audit, counts and catalog_sha256 (digest of the entire expected catalog).

**Errors and limitations:** Rejects catalog drift, wrong stream count, source hash mismatch or saved stream mismatch. Does not certify the underlying research evidence or independently validate an importer.

**Side effects:** Read-only; rebuilds an in-memory candidate for comparison.

**Example:**

```python
assert cb.verify_saved(combined, pe_path, combined_path, combined_catalog)["counts"]["companion_typed_storage"] == 1
```




## `workbench.fresh_data_metadata.preflight`
Admit v1 data definitions and their storage against the pinned PE.

**Signature:** `workbench.fresh_data_metadata.preflight(document, pe_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_data_metadata.py#L92) · [Declared signature](../inventory/PDB.md#workbenchfresh_data_metadatapreflight)

**Inputs:** document: stamped data v1 envelope; pe_path: matching PE.

**Returns:** Dict: rows (admitted addresses/identity/type facts keyed by ID), statics, callables, base, ipi, param, pins and digest. Not a complete PDB or reusable authorization token.

**Errors and limitations:** Holds TLS, addressless constants, function-local statics, overlapping ranges and invalid sections. V1 requires known external/internal linkage and module identity. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert len(dm.preflight(empty_data, pe_path)["rows"]) == 0
```




## `workbench.fresh_data_metadata.preflight_scope_v2`
Admit v2 data definitions and their storage against the pinned PE.

**Signature:** `workbench.fresh_data_metadata.preflight_scope_v2(document, pe_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_data_metadata.py#L95) · [Declared signature](../inventory/PDB.md#workbenchfresh_data_metadatapreflight_scope_v2)

**Inputs:** document: stamped data v2 envelope; pe_path: matching PE.

**Returns:** Dict: rows (admitted addresses/identity/type facts keyed by ID), statics, callables, base, ipi, param, pins and digest. Not a complete PDB or reusable authorization token.

**Errors and limitations:** Holds TLS, addressless constants, function-local statics, overlapping ranges and invalid sections. V2 also permits neutral named-only roots with unknown linkage and no type or module; namespace-internal scope is bounded. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert len(dm.preflight_scope_v2(scope_data, pe_path)["rows"]) == 1
invalid = payload(scope_data)
invalid["data_symbols"][0]["type"] = {"builtin": "uint64"}
expect_error(lambda: dm.preflight_scope_v2(dm.stamp(invalid), pe_path))
```




## `workbench.fresh_data_metadata.stamp`
Stamp a typed-data or scoped-data metadata envelope.

**Signature:** `workbench.fresh_data_metadata.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_data_metadata.py#L21) · [Declared signature](../inventory/PDB.md#workbenchfresh_data_metadatastamp)

**Inputs:** payload: schema, profile, metadata, sections, data_symbols, static_members, callable_types; omit manifest.

**Returns:** Deep-copied document with manifest.payload_sha256.

**Errors and limitations:** Invalid keys or serialization fail; not a storage-admission decision. Nested metadata pins must already be correct.

**Side effects:** No I/O; does not mutate caller mapping.

**Example:**

```python
assert dm.stamp(payload(scope_data)) == scope_data
```




## `workbench.fresh_ipi_metadata.load_document`
Load the IPI envelope JSON using its own bounded transport reader.

**Signature:** `workbench.fresh_ipi_metadata.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_ipi_metadata.py#L45) · [Declared signature](../inventory/PDB.md#workbenchfresh_ipi_metadataload_document)

**Inputs:** path: filesystem path to JSON.

**Returns:** Decoded JSON value; structural/profile admission is a later operation.

**Errors and limitations:** Rejects duplicate keys, invalid UTF-8/JSON, nonfinite JSON constants and input beyond 512 MiB. Does not validate the nested documents or source identity.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert im.load_document(paths["ipi"]) == ipi
```




## `workbench.fresh_ipi_metadata.preflight`
Validate function-item identity mapping independently of native item-index allocation.

**Signature:** `workbench.fresh_ipi_metadata.preflight(document, pe_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_ipi_metadata.py#L62) · [Declared signature](../inventory/PDB.md#workbenchfresh_ipi_metadatapreflight)

**Inputs:** document: stamped IPI v1/v2/v3 envelope around admitted v16/v17 base metadata; pe_path: matching PE.

**Returns:** Report: items keyed by function ID, required TPI leaf, qualified names, addresses, public IDs, coverage_policy, qualified_count, held_count, holds and source hashes; authorizes_pdb_writing=False.

**Errors and limitations:** V1 requires full function coverage; v2 permits explicit holds, v3 adds evidenced forward static owners. Duplicate identities, contradictory owner/name/association facts or incomplete coverage raise PdbError.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert im.preflight(ipi, pe_path)["item_count"] == 2
```




## `workbench.fresh_ipi_metadata.stamp`
Create a content-pinned IPI envelope.

**Signature:** `workbench.fresh_ipi_metadata.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_ipi_metadata.py#L33) · [Declared signature](../inventory/PDB.md#workbenchfresh_ipi_metadatastamp)

**Inputs:** payload: IPI envelope with metadata, items and schema-specific holds/coverage policy fields; v3 additionally requires forward_static_policy; include schema and profile, omit manifest.

**Returns:** New document with manifest.payload_sha256. Shallow top-level copy; nested data are shared.

**Errors and limitations:** Wrong top-level keys or unsupported serialization fail. Does not repair or re-stamp nested documents. Correct evidence and stamp from innermost to outermost.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert im.stamp(payload(ipi)) == ipi
```




## `workbench.fresh_ipi_plan.build`
Allocate independent item indices and a corresponding IPI hash stream.

**Signature:** `workbench.fresh_ipi_plan.build(document, pe_path, *, hash_stream_index, static_members=False, _data_plan=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_ipi_plan.py#L33) · [Declared signature](../inventory/PDB.md#workbenchfresh_ipi_planbuild)

**Inputs:** document: admitted-shape IPI envelope; pe_path: matching PE; hash_stream_index: reserved stream number 5..65534; static_members: opt into static member signature mode; _data_plan: internal, leave None.

**Returns:** IpiPlan with ipi_bytes, hash_bytes, tpi_bytes, report and graph. Report includes item mapping, hash stream index, item/record counts, holds, hashes and authorizes_pdb_writing=False.

**Errors and limitations:** Re-admits the IPI/base input. Caller must avoid stream-role collisions when assembling a PDB; prefer the complete builder for ordinary use.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert ip.build(ipi, pe_path, hash_stream_index=13).report["item_count"] == 2
```




## `workbench.fresh_ipi_plan.IpiPlan`
Container for intermediate indexed item records and their corresponding TPI allocation.

**Signature:** `workbench.fresh_ipi_plan.IpiPlan (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_ipi_plan.py#L17) · [Declared signature](../inventory/PDB.md#workbenchfresh_ipi_planipiplan)

**Inputs:** ipi_bytes, hash_bytes, tpi_bytes: serialized stream bytes; report: dict; graph: optional TypePlan-like internal allocation object.

**Returns:** Frozen dataclass exposing the five fields. Normally obtained from build().

**Errors and limitations:** Direct construction is not validation. IPI and TPI indices are separate namespaces; an item hash stream is not a standalone PDB.

**Side effects:** No I/O.

**Example:**

```python
assert isinstance(item_plan, ip.IpiPlan) and item_plan.report["hash_stream_index"] == 13
```




## `workbench.fresh_metadata.canonical_bytes`
Serialize a metadata value for deterministic content hashing.

**Signature:** `workbench.fresh_metadata.canonical_bytes(value)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L143) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadatacanonical_bytes)

**Inputs:** value: JSON-compatible Python value, using string object keys.

**Returns:** UTF-8 bytes, sorted object keys, compact separators, non-ASCII characters preserved.

**Errors and limitations:** Invalid UTF-8 becomes PdbError; nonfinite numbers and unsupported JSON values raise serialization errors. Sorting incompatible keys can fail. The hash is not an evidence verdict.

**Side effects:** Pure serialization; no files.

**Example:**

```python
assert fm.canonical_bytes({"b": 2, "a": 1}) == b'{"a":1,"b":2}'
```




## `workbench.fresh_metadata.load_document`
Load JSON metadata from disk before admission.

**Signature:** `workbench.fresh_metadata.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L1248) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadataload_document)

**Inputs:** path: filesystem path to base metadata JSON.

**Returns:** Parsed dict; no admission status is assigned.

**Errors and limitations:** Rejects duplicate keys at all levels, nonfinite constants, invalid JSON/UTF-8, non-object roots and byte-budget violations. Limits: 4 MiB legacy, 64 MiB larger schemas, 512 MiB capacity/signature schemas. Does not verify the manifest or PE.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert fm.load_document(paths["legacy"]) == legacy
```




## `workbench.fresh_metadata.pe_identity`
Read the original PE hash, machine, section geometry and embedded RSDS identity.

**Signature:** `workbench.fresh_metadata.pe_identity(path, *, allow_no_rsds=False, allow_x86=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L209) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadatape_identity)

**Inputs:** path: PE filesystem path; allow_no_rsds: explicitly permit a missing identity; allow_x86: opt in to PE32 identity reading.

**Returns:** Dict: sha256, machine, sections (tuple of section dictionaries), rsds (guid_bytes, age, embedded_path, or None).

**Errors and limitations:** Rejects conflicting/malformed RSDS, invalid directory bounds and unsupported architecture. allow_x86 does not enable the x64 metadata writer. Missing RSDS may be admitted only when explicitly selected.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert fm.pe_identity(pe_path)["sha256"] == pin
```




## `workbench.fresh_metadata.preflight`
Admit source-pinned x64 base metadata without allocating CodeView indices.

**Signature:** `workbench.fresh_metadata.preflight(document, pe_path, *, _forward_static_member=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L522) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadatapreflight)

**Inputs:** document: stamped base metadata; pe_path: matching PE; _forward_static_member: internal continuation switch, leave False in normal base usage.

**Returns:** Report with schema/profile, metadata_sha256, pe_sha256, rsds, counts, type_dependency_order, held_identities, forward_identities, function_addresses, public_addresses and profile-specific fields. status=G1_PREFLIGHT_ONLY; authorizes_pdb_writing=False.

**Errors and limitations:** Exact schema/profile, manifest, PE identity, dependencies, layout and address checks must pass. Detached profiles require explicit identity facts; x86 uses separate APIs. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert fm.preflight(legacy, pe_path)["counts"]["types"] == 1
stale = copy.deepcopy(legacy)
stale["types"][0]["size"] += 1
expect_error(lambda: fm.preflight(stale, pe_path))
```




## `workbench.fresh_metadata.schemas_since`
List the explicitly registered cumulative base schema family starting at a selected schema.

**Signature:** `workbench.fresh_metadata.schemas_since(schema)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L96) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadataschemas_since)

**Inputs:** schema: exact registered schema string, e.g. SCHEMA_CAPACITY.

**Returns:** Immutable tuple including the requested schema and subsequent registered schemas.

**Errors and limitations:** Unknown key raises KeyError. Membership is not sufficient for a particular operation: the profile and all input facts still need admission.

**Side effects:** No I/O.

**Example:**

```python
assert fm.schemas_since(fm.SCHEMA_CAPACITY) == (fm.SCHEMA_CAPACITY, fm.SCHEMA_SIGNATURES)
```




## `workbench.fresh_metadata.stamp`
Calculate the base metadata manifest after editing a payload.

**Signature:** `workbench.fresh_metadata.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_metadata.py#L149) · [Declared signature](../inventory/PDB.md#workbenchfresh_metadatastamp)

**Inputs:** payload: base document without manifest; required schema, profile, pe, modules, types, enums, functions, publics; callable_types only in eligible schemas.

**Returns:** New shallow top-level dict with manifest.payload_sha256 (hex SHA-256 of canonical payload). Nested objects are shared.

**Errors and limitations:** Top-level key mismatch raises PdbError; serialization may fail. Re-stamping does not establish evidence or validate layout, PE or signatures.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert fm.stamp(payload(legacy)) == legacy
```




## `workbench.fresh_parameter_names.load_document`
Load the parameter envelope JSON using its own bounded transport reader.

**Signature:** `workbench.fresh_parameter_names.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_parameter_names.py#L35) · [Declared signature](../inventory/PDB.md#workbenchfresh_parameter_namesload_document)

**Inputs:** path: filesystem path to JSON.

**Returns:** Decoded JSON value; structural/profile admission is a later operation.

**Errors and limitations:** Rejects duplicate keys, invalid UTF-8/JSON, nonfinite JSON constants and input beyond 512 MiB. Does not validate the nested documents or source identity.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert pn.load_document(paths["params"]) == params
```




## `workbench.fresh_parameter_names.preflight`
Validate source-backed parameter names without claiming register, stack or lifetime locations.

**Signature:** `workbench.fresh_parameter_names.preflight(document, pe_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_parameter_names.py#L108) · [Declared signature](../inventory/PDB.md#workbenchfresh_parameter_namespreflight)

**Inputs:** document: stamped parameter-name envelope around base v16/v17 or IPI; pe_path: matching PE.

**Returns:** Dict: base_metadata, ipi_metadata (or None), qualified_names keyed by function ID, base_metadata_sha256, pe_sha256, metadata_sha256, parameter_name_count, function_count and name_only_external_import_verified=False.

**Errors and limitations:** Source text must hash correctly and contain the exact declaration; name index and parameter expression must agree. location must be None. The parser is bounded, not a general C++ parser.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert pn.preflight(params, pe_path)["qualified_names"]["Evaluate"][0]["name"] == "record"
```




## `workbench.fresh_parameter_names.stamp`
Create a content-pinned parameter envelope.

**Signature:** `workbench.fresh_parameter_names.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_parameter_names.py#L30) · [Declared signature](../inventory/PDB.md#workbenchfresh_parameter_namesstamp)

**Inputs:** payload: parameter envelope with metadata, sources and functions; include schema and profile, omit manifest.

**Returns:** New document with manifest.payload_sha256. Shallow top-level copy; nested data are shared.

**Errors and limitations:** Wrong top-level keys or unsupported serialization fail. Does not repair or re-stamp nested documents. Correct evidence and stamp from innermost to outermost.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert pn.stamp(payload(params)) == params
```




## `workbench.fresh_pdb_data.build`
Build a fresh PDB with admitted v1 data-symbol and static-declaration records.

**Signature:** `workbench.fresh_pdb_data.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_data.py#L12) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_databuild)

**Inputs:** document: matching stamped metadata envelope; pe_path: original PE path; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Requires v1 known module/linkage facts. This example uses an empty data catalog as a control, not a positive typed-storage witness. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate = dw.build(empty_data, pe_path)
assert isinstance(new_candidate, g3.Candidate)
```




## `workbench.fresh_pdb_data.build_scope_v2`
Build a fresh PDB with scope-v2 data records while preserving unresolved original linkage.

**Signature:** `workbench.fresh_pdb_data.build_scope_v2(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_data.py#L15) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_databuild_scope_v2)

**Inputs:** document: stamped scope-v2 data metadata; pe_path: matching PE; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer. report.data_crosswalk describes native record kind, type index, address and storage identity; data_counts distinguishes typed, named-only and alias records.

**Errors and limitations:** Unknown-linkage roots must have type=None and module_id=None. They emit S_PUB32, not S_GDATA32 or S_LDATA32. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert dw.build_scope_v2(scope_data, pe_path).report["data_counts"]["named_only_storage"] == 1
```




## `workbench.fresh_pdb_data.verify`
Read back the candidate streams and check declared data records, addresses, type widths and indexes.

**Signature:** `workbench.fresh_pdb_data.verify(streams, report)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_data.py#L107) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_dataverify)

**Inputs:** streams: ordered candidate stream sequence; report: matching generation report.

**Returns:** Dict with data_records and static_declarations counts.

**Errors and limitations:** Rejects mismatching native records, extents, aliases, section/index/contribution relationships and static declarations. Malformed input may raise lower-level parser errors. Not independent LLVM verification.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert dw.verify(data_candidate.streams, data_candidate.report)["data_records"] == 1
```




## `workbench.fresh_pdb_data.verify_saved`
Re-open a saved data PDB and re-pin its original PE before checking record and index facts.

**Signature:** `workbench.fresh_pdb_data.verify_saved(path, report, pe_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_data.py#L208) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_dataverify_saved)

**Inputs:** path: saved PDB path; report: matching generation report; pe_path: original PE path.

**Returns:** Data verification dict (data_records, static_declarations) plus psi audit, or absent-PSI status for eligible scope-v2 empty-public cases.

**Errors and limitations:** Rejects PE hash drift or differences in the expected stream hashes and data records. Audits the report-declared stream set; not a general proof of all unrelated streams or external consumer behavior.

**Side effects:** Reads saved PDB and PE only; no modification.

**Example:**

```python
assert dw.verify_saved(data_path, data_candidate.report, pe_path)["data_records"] == 1
```




## `workbench.fresh_pdb_g3.build`
Build a fresh native x64 PDB from base metadata without a donor PDB.

**Signature:** `workbench.fresh_pdb_g3.build(document, pe_path, *, compiler=None)`

**Scope:** `experimental` · [Implementation](../../../workbench/fresh_pdb_g3.py#L271) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_g3build)

**Inputs:** document: matching stamped metadata envelope; pe_path: original PE path; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Produces an empty IPI stream; use the IPI builder for explicit item identities. The legacy v1 control passes structural readback and LLVM type/public/global/section readback but LLVM 19.1.7 rejects its full module dump (stream too short). The same behavior is reproduced on the frozen runtime. Prefer a qualified modern base profile for new tasks; the v16 base-only control passes the full dump. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate = g3.build(base, pe_path)
assert isinstance(new_candidate, g3.Candidate)
```




## `workbench.fresh_pdb_g3.Candidate`
In-memory complete fresh-PDB candidate stream set and generation report.

**Signature:** `workbench.fresh_pdb_g3.Candidate (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_g3.py#L246) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_g3candidate)

**Inputs:** report: dict; streams: tuple of serialized MSF streams. Prefer obtaining from a validated builder.

**Returns:** Frozen dataclass with report, streams and write(output). Report dictionary remains mutable.

**Errors and limitations:** Direct construction is not an admission or certification API; do not use arbitrary streams as a qualified PDB.

**Side effects:** No I/O until write().

**Example:**

```python
assert isinstance(candidate, g3.Candidate)
assert len(candidate.streams) == len(candidate.report["stream_sha256"])
```




## `workbench.fresh_pdb_g3.Candidate.write`
Publish a candidate to a new path without overwriting an existing file.

**Signature:** `workbench.fresh_pdb_g3.Candidate.write(output)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_g3.py#L250) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_g3candidatewrite)

**Inputs:** output: filesystem path; parent directory must already exist.

**Returns:** Path to the newly published file.

**Errors and limitations:** Rejects existing output, symlink or missing parent. Uses same-filesystem temporary staging and hard-link publication; unsupported atomic publication fails rather than falling back to overwrite. Does not independently validate the saved file.

**Side effects:** Writes only the new candidate; no PE/source PDB edits. Temporary staging is removed.

**Example:**

```python
target = candidate.write(root / "example_new.pdb")
with PDB(target) as saved:
    assert saved.type_count() == candidate.report["type_count"]
expect_error(lambda: candidate.write(target))
```




## `workbench.fresh_pdb_ipi.build`
Build a fresh x64 PDB with linked direct-TPI procedures and indexed IPI identities.

**Signature:** `workbench.fresh_pdb_ipi.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_ipi.py#L11) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_ipibuild)

**Inputs:** document: matching stamped metadata envelope; pe_path: original PE path; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** Uses an explicit IPI v1/v2/v3 envelope; does not infer item identities from public names. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate = iw.build(ipi, pe_path)
assert isinstance(new_candidate, g3.Candidate)
```




## `workbench.fresh_pdb_parameters.build`
Build a fresh PDB with source-backed name-only S_LOCAL parameter records.

**Signature:** `workbench.fresh_pdb_parameters.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_pdb_parameters.py#L12) · [Declared signature](../inventory/PDB.md#workbenchfresh_pdb_parametersbuild)

**Inputs:** document: matching stamped metadata envelope; pe_path: original PE path; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Candidate with report (JSON-compatible audit data) and streams (ordered MSF stream bytes). Call write() separately to save it. No original PDB is used by the writer.

**Errors and limitations:** No parameter storage or live-range records are synthesized. Preserves optional IPI linkage. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts. Independent consumer verification is separate.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate = pw.build(params, pe_path)
assert isinstance(new_candidate, g3.Candidate)
```




## `workbench.fresh_type_plan.build`
Allocate a deterministic standalone TPI stream and metadata identity crosswalk.

**Signature:** `workbench.fresh_type_plan.build(document, pe_path, *, _static_member=False, _forward_static_member=False, _data_plan=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_type_plan.py#L27) · [Declared signature](../inventory/PDB.md#workbenchfresh_type_planbuild)

**Inputs:** document: stamped base metadata; pe_path: matching PE. Underscore-prefixed mode/plan arguments are internal continuations; leave at defaults.

**Returns:** TypePlan(report, tpi_bytes). Report includes identity_crosswalk, signatures, field/base edges, public_bindings, held identities, hashes/counts, status=G2_STANDALONE_TPI_ONLY and authorizes_pdb_writing=False.

**Errors and limitations:** Re-admits metadata; rejects unsupported or unavailable types and inconsistent facts. Raw TPI has no indexed PDB container or module/identity streams.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert tp.build(legacy, pe_path).report["identity_crosswalk"]["Record"]["type_index"] >= 0x1000
```




## `workbench.fresh_type_plan.resolve_lookup`
Look up a previously allocated type expression without allocating another record.

**Signature:** `workbench.fresh_type_plan.resolve_lookup(ref, pointer_cache, crosswalk, array_cache=None, expression_cache=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_type_plan.py#L540) · [Declared signature](../inventory/PDB.md#workbenchfresh_type_planresolve_lookup)

**Inputs:** ref: existing metadata type expression; pointer_cache, crosswalk: allocation mappings; array_cache, expression_cache: optional allocated array/recursive-expression mappings.

**Returns:** Integer CodeView TypeIndex for the supplied expression.

**Errors and limitations:** Missing cache/identity keys can raise KeyError; unavailable array or recursive-expression mappings raise PdbError. This is a lower-level lookup helper, not a validator or a way to create a TypeIndex.

**Side effects:** No I/O or allocation of new native type records.

**Example:**

```python
assert tp.resolve_lookup({"identity": "Record"}, {}, plan.report["identity_crosswalk"]) == plan.report["identity_crosswalk"]["Record"]["type_index"]
```




## `workbench.fresh_type_plan.TypePlan`
Return container for the standalone type allocation result.

**Signature:** `workbench.fresh_type_plan.TypePlan (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_type_plan.py#L22) · [Declared signature](../inventory/PDB.md#workbenchfresh_type_plantypeplan)

**Inputs:** report: dict; tpi_bytes: serialized raw type stream. Normally obtain from build().

**Returns:** Frozen dataclass with report and tpi_bytes. Frozen fields do not make nested report dictionaries immutable.

**Errors and limitations:** Direct construction does not validate the report or stream; no PDB emission authority is conferred.

**Side effects:** No I/O.

**Example:**

```python
assert isinstance(plan, tp.TypePlan) and plan.report["tpi_size"] == len(plan.tpi_bytes)
```




## `workbench.fresh_typed_address.build`
Generate a scope-v2 native PDB plus a separate catalog for typed storage with unknown original linkage.

**Signature:** `workbench.fresh_typed_address.build(document, pe_path, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_typed_address.py#L117) · [Declared signature](../inventory/PDB.md#workbenchfresh_typed_addressbuild)

**Inputs:** document: stamped typed-address envelope; pe_path: matching PE; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** (Candidate, catalog dict). Catalog includes records, type/enum declarations, counts, original-linkage holds, source pins and PDB stream hashes. Catalog manifest pins canonical content; neutral native records have no TypeIndex.

**Errors and limitations:** Requires a neutral root, exact pinned input row, known matching extent, supported type expression and consistent evidence. No companion-only callable expression or guessed module identity. Invalid metadata keys, profile, source pins, type references or geometry raise PdbError. Filesystem failures may propagate. Evidence references are caller assertions, not independently authenticated facts.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
new_candidate, new_catalog = ta.build(typed, pe_path)
assert new_catalog == catalog
```




## `workbench.fresh_typed_address.load_document`
Load the typed-address envelope JSON using its own bounded transport reader.

**Signature:** `workbench.fresh_typed_address.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_typed_address.py#L27) · [Declared signature](../inventory/PDB.md#workbenchfresh_typed_addressload_document)

**Inputs:** path: filesystem path to JSON.

**Returns:** Decoded JSON value; structural/profile admission is a later operation.

**Errors and limitations:** Rejects duplicate keys, invalid UTF-8/JSON, nonfinite JSON constants and input beyond 64 MiB. Does not validate the nested documents or source identity.

**Side effects:** No file writes; reads source inputs or allocates in-memory data.

**Example:**

```python
assert ta.load_document(paths["typed"]) == typed
```




## `workbench.fresh_typed_address.stamp`
Create a content-pinned typed-address envelope.

**Signature:** `workbench.fresh_typed_address.stamp(payload)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_typed_address.py#L37) · [Declared signature](../inventory/PDB.md#workbenchfresh_typed_addressstamp)

**Inputs:** payload: typed-address envelope with data and assertions; include schema and profile, omit manifest.

**Returns:** New document with manifest.payload_sha256. Deep copies the payload.

**Errors and limitations:** Wrong top-level keys or unsupported serialization fail. Does not repair or re-stamp nested documents. Correct evidence and stamp from innermost to outermost.

**Side effects:** No I/O; does not mutate the input mapping.

**Example:**

```python
assert ta.stamp(payload(typed)) == typed
```




## `workbench.fresh_typed_address.verify_saved`
Re-admit the input envelopes and check the companion catalog and saved native records.

**Signature:** `workbench.fresh_typed_address.verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_typed_address.py#L124) · [Declared signature](../inventory/PDB.md#workbenchfresh_typed_addressverify_saved)

**Inputs:** document: original stamped envelope; pe_path: original PE; pdb_path: saved candidate; catalog: exact companion output; compiler: optional declared CodeView compiler identity; None omits it. A shared spec has name, language (c or cpp), frontend_version and backend_version (four uint16 values each), optional flags; or use default/modules overrides by metadata module ID. Not proof of the original compiler.

**Returns:** Dict with saved_pdb data audit, counts and catalog_sha256 (digest of the entire expected catalog).

**Errors and limitations:** Rejects catalog drift, wrong stream count, source hash mismatch or saved stream mismatch. Does not certify the underlying research evidence or independently validate an importer.

**Side effects:** Read-only; rebuilds an in-memory candidate for comparison.

**Example:**

```python
assert ta.verify_saved(typed, pe_path, typed_path, catalog)["counts"]["companion_typed_storage"] == 1
```




## `workbench.fresh_x86_pdb.build`

Assemble an in-memory PE32/i386 fresh PDB candidate from separately prepared native type and symbol plans.

**Signature:** `workbench.fresh_x86_pdb.build(pe_path, graph, symbol_plan, *, ipi_plan=None)`

[Implementation](../../../workbench/fresh_x86_pdb.py#L22) · [Declared signature](../inventory/PDB.md#workbenchfresh_x86_pdbbuild)

**Inputs:** pe_path: original PE32 file with RSDS; graph: exact X86FreshTypeGraph instance; symbol_plan: exact X86Symbols instance from fresh_x86_symbols.build; optional ipi_plan: X86IpiPlan with independently qualified items and holds.

**Returns:** fresh_pdb_g3.Candidate with report and immutable stream tuple; 13 streams without explicit IPI, 14 with indexed IPI. Use Candidate.write to publish separately. Report includes machine 0x014c, original PE/RSDS pins, counts, hashes, IPI policy and semantic_acceptance=pending_LLVM_IDA.

**Errors and limitations:** PdbError on graph/plan type mismatch, source hash, machine, RSDS, TPI or symbol/optional IPI drift; original code-byte hashes and ranges are rechecked. This direct assembler does not infer function boundaries or names, support detached PE identity, or guarantee LLVM/IDA acceptance.

**Side effects:** Reads PE and rebuilds plans in memory. No file write until Candidate.write (absent destination). No original executable or PDB changes.

**Example:**

```python
reject(lambda: x86_build(pe64, None, None))
if x86_inputs is not None:
    pe32, graph, symbols = x86_inputs
    candidate = x86_build(pe32, graph, symbols)
    assert candidate.report["machine"] == 0x14c
    assert candidate.report["function_count"] == 1
    candidate.write(root / "fresh-x86.pdb")
    with PDB(root / "fresh-x86.pdb") as r:
        assert len(r.publics()) == 1
```


## `workbench.generic_edit_plan.EditIntent`
Immutable typed intent, holding canonical JSON bytes.

**Signature:** `workbench.generic_edit_plan.EditIntent (record class)`

[Implementation](../../../workbench/generic_edit_plan.py#L190) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditintent)

**Inputs:** intent_id, kind and private canonical byte payload. Use from_mapping to validate rather than constructing raw bytes.

**Returns:** Frozen dataclass; to_dict returns a fresh decoded mapping.

**Errors and limitations:** Raw constructor does not validate intent semantics; from_mapping validates shape, identifiers, supported kind and payload.

**Side effects:** No IO or writer admission.

**Example:**

```python
assert isinstance(intent, EditIntent) and intent.kind == "udt_add"
```



## `workbench.generic_edit_plan.EditIntent.from_mapping`
Validate and freeze one intent.

**Signature:** `workbench.generic_edit_plan.EditIntent.from_mapping(row)`

[Implementation](../../../workbench/generic_edit_plan.py#L197) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditintentfrom_mapping)

**Inputs:** row: exact intent_id, kind, data mapping; kind must be one of udt_add, udt_forward_complete, udt_complete_forward, public_append, enum_add, method_associate.

**Returns:** EditIntent with canonical JSON payload.

**Errors and limitations:** PdbError on extra/missing keys, invalid IDs, unknown kinds or invalid kind-specific fields.

**Side effects:** No IO; independent copy.

**Example:**

```python
r = EditIntent.from_mapping(intent_row)
assert r.to_dict() == intent_row
```



## `workbench.generic_edit_plan.EditIntent.to_dict`
Decode the frozen intent into a fresh mapping.

**Signature:** `workbench.generic_edit_plan.EditIntent.to_dict()`

[Implementation](../../../workbench/generic_edit_plan.py#L206) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditintentto_dict)

**Inputs:** No arguments.

**Returns:** Dictionary with intent_id, kind and data.

**Errors and limitations:** Malformed raw constructor bytes may fail JSON decoding.

**Side effects:** Mutating returned data does not alter the intent.

**Example:**

```python
r = intent.to_dict()
r["data"]["name"] = "Changed"
assert intent.to_dict() == intent_row
```



## `workbench.generic_edit_plan.EditPlan`
Immutable canonical snapshot of a read-only generic plan.

**Signature:** `workbench.generic_edit_plan.EditPlan (record class)`

[Implementation](../../../workbench/generic_edit_plan.py#L212) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditplan)

**Inputs:** Private canonical body bytes and plan_sha256. Prefer from_dict for digest and held-state checks.

**Returns:** Frozen dataclass, not writer authority.

**Errors and limitations:** Raw construction bypasses validation; digest validation alone does not establish source truth.

**Side effects:** No IO or writing permission.

**Example:**

```python
assert isinstance(snapshot, EditPlan) and snapshot.plan_sha256 == plan["plan_sha256"]
```



## `workbench.generic_edit_plan.EditPlan.from_dict`
Rehydrate a canonical held plan and check its digest.

**Signature:** `workbench.generic_edit_plan.EditPlan.from_dict(document)`

[Implementation](../../../workbench/generic_edit_plan.py#L223) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditplanfrom_dict)

**Inputs:** document: plan mapping including plan_sha256; canonical JSON body excludes that field.

**Returns:** EditPlan with canonical bytes and digest.

**Errors and limitations:** PdbError for wrong digest, schema, status, writer_admission or candidate_publication_authorized. Does not reread source; use host preflight.

**Side effects:** No IO or publication.

**Example:**

```python
assert EditPlan.from_dict(plan).to_dict() == plan
reject(lambda: EditPlan.from_dict(dict(plan, plan_sha256="0"*64)))
```



## `workbench.generic_edit_plan.EditPlan.to_dict`
Return a fresh decoded plan with its digest.

**Signature:** `workbench.generic_edit_plan.EditPlan.to_dict()`

[Implementation](../../../workbench/generic_edit_plan.py#L217) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planeditplanto_dict)

**Inputs:** No arguments.

**Returns:** Mapping including plan_sha256 and held-state declarations.

**Errors and limitations:** Not source revalidation or admission.

**Side effects:** Returned mapping may be edited without altering snapshot.

**Example:**

```python
r = snapshot.to_dict()
r["status"] = "changed"
assert snapshot.to_dict() == plan
```



## `workbench.generic_edit_plan.ProducerRegistry`
Frozen declaration registry for per-operation producer profiles.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry (record class)`

[Implementation](../../../workbench/generic_edit_plan.py#L236) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planproducerregistry)

**Inputs:** Private canonical profile JSON bytes; prefer from_mapping.

**Returns:** Immutable registry, not a certificate.

**Errors and limitations:** Profile labels do not establish compatibility.

**Side effects:** No IO or authorization.

**Example:**

```python
assert isinstance(registry, ProducerRegistry)
```



## `workbench.generic_edit_plan.ProducerRegistry.assess`
Classify an intent against the declared operation set.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.assess(intent)`

[Implementation](../../../workbench/generic_edit_plan.py#L258) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planproducerregistryassess)

**Inputs:** intent: EditIntent.

**Returns:** Mapping with intent_id, kind, status HELD_PRODUCER or HELD_UNPROFILED, write_admitted=False and reason.

**Errors and limitations:** A matching operation is still held; not independent producer admission.

**Side effects:** No IO or mutation.

**Example:**

```python
assert registry.assess(intent)["status"] == "HELD_PRODUCER"
assert not registry.assess(intent)["write_admitted"]
```



## `workbench.generic_edit_plan.ProducerRegistry.from_mapping`
Validate a producer declaration against the caller-supplied source pin.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.from_mapping(profile, source_sha256)`

[Implementation](../../../workbench/generic_edit_plan.py#L245) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planproducerregistryfrom_mapping)

**Inputs:** profile: None or exact family, source_sha256 (nullable), operations (unique supported intent kinds, at most six); source_sha256: expected source digest.

**Returns:** Frozen ProducerRegistry. None yields UNPROFILED with empty operations.

**Errors and limitations:** PdbError on invalid profile shape or mismatched non-null pin; does not hash a file.

**Side effects:** No IO or publication.

**Example:**

```python
assert ProducerRegistry.from_mapping(profile, pin).to_dict() == profile
assert ProducerRegistry.from_mapping(None, pin).to_dict()["family"] == "UNPROFILED"
```



## `workbench.generic_edit_plan.ProducerRegistry.to_dict`
Decode the immutable profile declaration.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.to_dict()`

[Implementation](../../../workbench/generic_edit_plan.py#L267) · [Declared signature](../inventory/PDB.md#workbenchgeneric_edit_planproducerregistryto_dict)

**Inputs:** No arguments.

**Returns:** Fresh mapping with family, source_sha256 and operations.

**Errors and limitations:** Not a live producer audit.

**Side effects:** No IO; returned mapping is independent.

**Example:**

```python
r = registry.to_dict()
r["operations"].clear()
assert registry.to_dict() == profile
```



## `workbench.msf.clone_with_replacements`

Clone an MSF container, replacing selected logical streams and streaming the rest.

**Signature:** `workbench.msf.clone_with_replacements(source, output, replacements=None)`

[Implementation](../../../workbench/msf.py#L282) · [Declared signature](../inventory/PDB.md#workbenchmsfclone_with_replacements)

**Inputs:** source and output: distinct paths; replacements: mapping of existing integer stream indices to bytes-like payloads, StreamSource or None. Omit for a logical clone.

**Returns:** Path to rebuilt container using source block size.

**Errors and limitations:** Rejects same resolved path and invalid indices; delegates geometry and chunk checks to rebuild. Physical block layout may differ. Logical replacement can invalidate cross-stream references and must be independently checked.

**Side effects:** Reads source and atomically replaces destination (which may already exist); choose a disposable output. Does not mutate source on normal distinct-path use.

**Example:**

```python
path = clone_with_replacements(raw_path, root / "clone.msf", {1: b"xyz"})
with MSF(path) as r:
    assert [r.read_stream(i) for i in range(3)] == [None, b"xyz", b"abcdef"]
```


## `workbench.msf.MSF`
Open an MSF 7.00 container and parse its stream directory.

**Signature:** `workbench.msf.MSF(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L10) · [Declared signature](../inventory/PDB.md#workbenchmsfmsf)

**Inputs:** path: filesystem path.

**Returns:** MSF object with path, block_size, block_count, streams (None or (byte size, page tuple)) and read methods.

**Errors and limitations:** I/O errors and invalid superblock, map or directory propagate. Only MSF 7.00 supported.

**Side effects:** Opens a read-only file handle; use with or close().

**Example:**

```python
with MSF(source) as container:
    assert container.overview()["stream_count"] == 15
```




## `workbench.msf.MSF.close`
Close the MSF input file.

**Signature:** `workbench.msf.MSF.close()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L145) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfclose)

**Inputs:** No additional arguments.

**Returns:** None.

**Errors and limitations:** Do not perform subsequent stream reads on the closed handle.

**Side effects:** Closes a read-only file handle.

**Example:**

```python
container = MSF(source)
container.close()
```




## `workbench.msf.MSF.iter_stream_chunks`
Yield logical stream bytes incrementally in order.

**Signature:** `workbench.msf.MSF.iter_stream_chunks(index, chunk_size=1 << 20)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L151) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfiter_stream_chunks)

**Inputs:** index: zero-based stream; chunk_size: target chunk size in bytes, raised to block_size if smaller.

**Returns:** Iterator of bytes chunks; absent/empty stream yields nothing. Chunk boundaries can be page-aligned rather than exact requested sizes.

**Errors and limitations:** Invalid index or truncated stream raises PdbError during iteration; keep handle open. Joining all chunks defeats memory savings.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert b"".join(db.msf.iter_stream_chunks(2, chunk_size=512)) == db.msf.read_stream(2)
```




## `workbench.msf.MSF.overview`
Summarize parsed container geometry.

**Signature:** `workbench.msf.MSF.overview()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L141) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfoverview)

**Inputs:** No additional arguments.

**Returns:** Dictionary: block_size, block_count, stream_count, stream_sizes (None for missing streams).

**Errors and limitations:** Geometry only; not verification of the semantics of each stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.overview()["block_size"] == 4096
```




## `workbench.msf.MSF.read_stream`
Read the complete logical stream using its physical block map.

**Signature:** `workbench.msf.MSF.read_stream(index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L88) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfread_stream)

**Inputs:** index: zero-based stream number.

**Returns:** bytes, b"" for empty stream, None for missing stream.

**Errors and limitations:** Out-of-range index, invalid pages or truncated input raise PdbError. Allocates the full stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.read_stream(0) == b""
```




## `workbench.msf.MSF.read_stream_range`
Read a logical byte range without materializing the entire stream.

**Signature:** `workbench.msf.MSF.read_stream_range(index, offset, length)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L94) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfread_stream_range)

**Inputs:** index: zero-based stream; offset and length: nonnegative integer logical byte coordinates.

**Returns:** bytes of requested length; b"" for a valid zero-length range.

**Errors and limitations:** Invalid arguments, missing stream or out-of-bounds interval raise PdbError. Offset at end is valid only for zero length.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.read_stream_range(2, 0, 16) == db.msf.read_stream(2)[:16]
expect_error(lambda: db.msf.read_stream_range(2, 0, 10**9))
```




## `workbench.msf.MSF.stream_size`
Get the logical size of one stream.

**Signature:** `workbench.msf.MSF.stream_size(index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/msf.py#L137) · [Declared signature](../inventory/PDB.md#workbenchmsfmsfstream_size)

**Inputs:** index: zero-based stream number.

**Returns:** Integer byte count, including zero for an empty stream; None for a missing stream.

**Errors and limitations:** Out-of-range index raises PdbError.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.stream_size(2) == len(db.msf.read_stream(2))
```




## `workbench.msf.rebuild`

Serialize raw logical streams into an MSF7 container; does not establish a valid native PDB.

**Signature:** `workbench.msf.rebuild(streams, output, block_size=4096)`

[Implementation](../../../workbench/msf.py#L190) · [Declared signature](../inventory/PDB.md#workbenchmsfrebuild)

**Inputs:** streams: ordered sized sequence of bytes, bytearray, memoryview, StreamSource or None (absent); b"" is a distinct present empty stream. output: path. block_size: power of two from 512 to 65536 (default 4096).

**Returns:** Path to the resulting MSF container.

**Errors and limitations:** PdbError for invalid sizes or geometry, chunk mismatch, invalid chunk type, over one million streams or unsupported directory-map size. No semantic CodeView repair, stream-reference verification or native-PDB certification.

**Side effects:** Creates parent directories, stages temporary file and atomically replaces output, including an existing destination; choose a disposable path. Failed construction does not replace existing output.

**Example:**

```python
path = rebuild([None, b"", StreamSource(6, lambda: iter([b"abc", b"def"]))], root / "raw.msf", block_size=512)
with MSF(path) as r:
    assert [r.read_stream(i) for i in range(3)] == [None, b"", b"abcdef"]
```


## `workbench.msf.StreamSource`

Declare a reusable streamed MSF logical payload without materializing it in memory.

**Signature:** `workbench.msf.StreamSource(size, chunks)`

[Implementation](../../../workbench/msf.py#L181) · [Declared signature](../inventory/PDB.md#workbenchmsfstreamsource)

**Inputs:** size: nonnegative integer byte count (bool is not accepted); chunks: callable returning a fresh iterable of bytes-like chunks each invocation.

**Returns:** StreamSource holding size and chunks; does not consume chunks on construction.

**Errors and limitations:** Invalid size or non-callable rejected with PdbError. Exact size, chunk types and MSF stream limit are checked when rebuilding. Reusing an exhausted iterator is not a valid repeatable source.

**Side effects:** No IO until consumed by rebuild.

**Example:**

```python
r = StreamSource(6, lambda: iter([b"abc", b"def"]))
assert b"".join(r.chunks()) == b"abcdef"
assert b"".join(r.chunks()) == b"abcdef"
```


## `workbench.pdb.assess_namespace_replacement`
Assess fixed-slot indexed TPI namespace replacement.

**Signature:** `workbench.pdb.assess_namespace_replacement(source, graph_tpi, mapping, *, evidence)`

[Implementation](../../../workbench/pdb.py#L836) · [Declared signature](../inventory/PDB.md#workbenchpdbassess_namespace_replacement)

**Inputs:** source: PDB path; graph_tpi: bytes, TPI path or object with tpi_bytes; mapping: bijection fresh integer TypeIndex to original integer TypeIndex; evidence: source, abi, mapping strings and indices mapping for changed records.

**Returns:** status ready with mapping, changed_indices and stream roles, or held with holds reasons.

**Errors and limitations:** Requires every slot, matching kind/name/size/forward identity, supported leaf references and per-changed-index evidence. Example uses empty map as negative control.

**Side effects:** Read-only, no publication.

**Example:**

```python
r = pdb.assess_namespace_replacement(source, graph, {}, evidence=ns_evidence)
assert r["status"] == "held"
```



## `workbench.pdb.edit`
Create a conservative candidate Editor for an existing PDB.

**Signature:** `workbench.pdb.edit(source)`

[Implementation](../../../workbench/pdb.py#L818) · [Declared signature](../inventory/PDB.md#workbenchpdbedit)

**Inputs:** source: path to PDB.

**Returns:** Editor staging object.

**Errors and limitations:** PdbError on unsupported geometry; not permission for arbitrary edits.

**Side effects:** Reads source; changes are staged until explicit save.

**Example:**

```python
e = pdb.edit(source)
assert e is not None and file_sha256(source) == pin
```



## `workbench.pdb.edit_capabilities`
Report the conservative Editor capability set.

**Signature:** `workbench.pdb.edit_capabilities(source)`

[Implementation](../../../workbench/pdb.py#L822) · [Declared signature](../inventory/PDB.md#workbenchpdbedit_capabilities)

**Inputs:** source: PDB path.

**Returns:** Dictionary status, candidate_only, supported features and holds; indexed sources include hash_stream.

**Errors and limitations:** Unsupported PdbError converted to status unsupported; other IO failures may propagate. Flags are not per-operation admission.

**Side effects:** Read-only.

**Example:**

```python
r = pdb.edit_capabilities(source)
assert r["status"] == "supported" and r["candidate_only"] and not r["ipi_remapping"]
```



## `workbench.pdb.open`
Convenience constructor for the PDB reader.

**Signature:** `workbench.pdb.open(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L816) · [Declared signature](../inventory/PDB.md#workbenchpdbopen)

**Inputs:** path: filesystem path.

**Returns:** PDB instance; same reader as PDB(path).

**Errors and limitations:** Same errors and resource lifetime as PDB.

**Side effects:** Opens a read-only handle; caller closes it.

**Example:**

```python
with pdb_module.open(source) as opened:
    assert opened.info()["age"] == db.info()["age"]
```




## `workbench.pdb.PDB`
Open an existing MSF 7.00 PDB for inspection.

**Signature:** `workbench.pdb.PDB(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L8) · [Declared signature](../inventory/PDB.md#workbenchpdbpdb)

**Inputs:** path: filesystem path to the PDB, not an EXE or ZIP member.

**Returns:** PDB instance with path and msf attributes; type/public caches start empty.

**Errors and limitations:** File opening errors propagate; invalid MSF geometry raises PdbError. Use a context manager or close().

**Side effects:** Opens a read-only file handle; parsing can allocate memory.

**Example:**

```python
with PDB(source) as opened:
    assert opened.type_count() == 12
```




## `workbench.pdb.PDB.assess_fixture_catalog`
Check exact GW12 fixed 20-intent fixture catalog and regenerated held plan.

**Signature:** `workbench.pdb.PDB.assess_fixture_catalog(*, plan, catalog, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L95) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbassess_fixture_catalog)

**Inputs:** catalog: fixed catalog mapping; plan: exact recomputed catalog plan, expected_source_sha256: pinned fixture digest.

**Returns:** Status EXACT_SYNTHETIC_20_INTENT_ELIGIBLE, intent_count, catalog_sha256 and profile; writer_admission_via_plan=False.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Read-only.

**Example:**

```python
r = db.assess_fixture_catalog(plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["intent_count"] == 20 and not r["writer_admission_via_plan"]
```



## `workbench.pdb.PDB.assess_fixture_enum_method`
Assess GW11 exact enum and near64 member fixture adapter.

**Signature:** `workbench.pdb.PDB.assess_fixture_enum_method(*, plan, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L79) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbassess_fixture_enum_method)

**Inputs:** plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Fixture eligibility report including plan_sha256 and fixture-only admission fields.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: db.assess_fixture_enum_method(plan=plan, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward`
Assess GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward(*, plan, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L67) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbassess_fixture_indexed_ipi_forward)

**Inputs:** plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Fixture eligibility report including selected_type_indices and explicit_holds.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: db.assess_fixture_indexed_ipi_forward(plan=plan, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.check_reference_transaction`
Audit proposed index mappings, stream rebuild declarations and draft assignments against observed graph impact.

**Signature:** `workbench.pdb.PDB.check_reference_transaction(snapshot, changes, *, index_maps=None, stream_rebuilds=None, draft_assignments=None, max_nodes=50000, max_edges=200000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L348) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcheck_reference_transaction)

**Inputs:** snapshot and changes as for plan_reference_change; index_maps=None or mapping of tpi/ipi to canonical decimal-string original indices and integer destination indices; stream_rebuilds=None or decimal-string stream IDs mapped to rebuild/preserve; draft_assignments=None or draft IDs mapped to planned slots; max_nodes=50000, max_edges=200000.

**Returns:** Dict: declarations_cover_observed_impact, required/declared/missing index slots and stream rebuilds, index_collisions, draft_assignments/missing_draft_assignments, local_declaration_blockers, independent_proof_barriers, required_followup_validation and false serializer_eligible/write_authorized/atomic_commit_verified.

**Errors and limitations:** Malformed declarations raise PdbError. Missing declarations and collisions with unchanged original indices produce blockers. Even complete declared coverage is not proof of actual serialized bytes or rollback.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.check_reference_transaction(snapshot, changes)
assert not r["serializer_eligible"] and not r["write_authorized"]
```




## `workbench.pdb.PDB.close`
Release the underlying MSF file handle.

**Signature:** `workbench.pdb.PDB.close()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L533) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbclose)

**Inputs:** No additional arguments.

**Returns:** None.

**Errors and limitations:** After closing, do not use methods that read the file; some cached objects may still be accessible.

**Side effects:** Closes the file handle; does not write.

**Example:**

```python
opened = PDB(source)
opened.close()
```




## `workbench.pdb.PDB.compare_candidate_complete_udt_correction`
Independently compare the original PDB with a candidate for same-index scalar corrections to one complete UDT.

**Signature:** `workbench.pdb.PDB.compare_candidate_complete_udt_correction(candidate, *, type_index, name, corrections)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L565) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_complete_udt_correction)

**Inputs:** candidate: separate PDB path; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded).

**Returns:** Dict: source/candidate SHA-256, type_index, fieldlist_index, corrected_members, changed_logical_streams, exact_record_byte_differential, source_type_indices_preserved, source_geometry_preserved and unrelated_logical_streams_byte_identical; native_abi_certified false.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_complete_udt_correction(correction_candidate, **correction_args)
assert r["corrected_members"] == 2 and r["exact_record_byte_differential"]
```




## `workbench.pdb.PDB.compare_candidate_dependency_batch`
Read back an append-only dependency batch using independent exact native record checks.

**Signature:** `workbench.pdb.PDB.compare_candidate_dependency_batch(candidate, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L803) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_dependency_batch)

**Inputs:** candidate: filesystem path; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types. expected_indices and expected_pointers: exact name-to-index maps for all structures and referenced pointer targets; expected_enums: exact enum map when present; expected_source_udts: optional exact index-to-provenance mapping.

**Returns:** Dict: status=verified_append_only_dependent_type_batch, hashes, appended_records, array/bitfield/enum counts, source type indices, changed streams and exact record/reference verification flags.

**Errors and limitations:** PdbError for incorrect declarations or index inventories, changed historical records, unexpected new records, invalid native layouts or mismatching provenance. No native ABI or general write authorization.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = db.compare_candidate_dependency_batch(batch_candidate, structures=structures, expected_indices=batch_report["new_type_indices"], expected_pointers=batch_report["pointer_type_indices"])
assert r["appended_records"] == 6 and r["exact_member_and_pointer_references"]
```




## `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch`
Independently verify the declared saved-record differential for: Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record.

**Signature:** `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch(candidate, *, name, section, offset, type_index, **options)`

[Implementation](../../../workbench/pdb.py#L413) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_direct_procedure_type_patch)

**Inputs:** candidate: separate PDB path. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, type_index, source_type_slot_byte_offset and exact changed-stream proof.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['direct'].compare_candidate_direct_procedure_type_patch(candidates['direct'], **checks['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```




## `workbench.pdb.PDB.compare_candidate_enum_forward_completion`
Independently verify one same-index enum completion and its exact ordered enumerators.

**Signature:** `workbench.pdb.PDB.compare_candidate_enum_forward_completion(candidate, *, type_index, enumerators, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L397) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_enum_forward_completion)

**Inputs:** candidate: filesystem path; type_index: original enum index; enumerators: caller supplied nonempty list/tuple of up to 65535 distinct (name, integer) pairs; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_operation_differential, scope=ONE_SAME_INDEX_ENUM_FORWARD, hashes, completed_type_index, enum_name, underlying and field-list indices, enumerator count, preserved historical records and holds.

**Errors and limitations:** PdbError for wrong values/order, changed underlying type or identity, invalid appended field list, unexpected logical stream changes or budget. Does not certify original source semantics.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = forward_db.compare_candidate_enum_forward_completion(enum_candidate, type_index=enum_index, enumerators=enum_args["enumerators"])
assert r["enumerator_count"] == 2 and r["completed_type_index"] == enum_index
```




## `workbench.pdb.PDB.compare_candidate_forward_completion`
Compare a same-index UDT forward completion with the original independently of the writer.

**Signature:** `workbench.pdb.PDB.compare_candidate_forward_completion(candidate, *, type_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L385) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_forward_completion)

**Inputs:** candidate: filesystem path; type_index: original forward index; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_forward_completion_differential, completed identity, native_size_declared, TPI counts, appended and preserved record counts, hash mode, changed streams and explicit holds.

**Errors and limitations:** PdbError for changed original identity/properties/unique name, invalid completion, unexpected stream changes or resource limits. Structural check does not independently certify field layout or full cross-stream reference closure.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = forward_db.compare_candidate_forward_completion(udt_candidate, type_index=udt_index)
assert r["same_index_identity_preserved"] and not r["native_layout_verified"]
```




## `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch`
Independently verify the declared saved-record differential for: Associate one to four existing publics with independently declared nonstatic near64 member methods.

**Signature:** `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch(candidate, *, associations)`

[Implementation](../../../workbench/pdb.py#L437) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_heterogeneous_member_batch)

**Inputs:** candidate: separate PDB path. associations: original rows augmented by each exact appended type_index, preserving owner, receiver and signature expectations.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and method_count, association_count, candidate/source type counts, every_method_owner_and_receiver_independently_decoded.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['member'].compare_candidate_heterogeneous_member_batch(candidates['member'], **checks['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```




## `workbench.pdb.PDB.compare_candidate_member_type_retarget`
Independently compare the original PDB with a candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `workbench.pdb.PDB.compare_candidate_member_type_retarget(candidate, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L549) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_member_type_retarget)

**Inputs:** candidate: separate PDB path; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: exact_member_type_slot_retarget_verified, hashes, changed streams, exact_member_slot_verified, all_other_streams_preserved, tpi_indices_and_record_lengths_preserved and indexed_hash_slot_verified; no ABI or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_member_type_retarget(member_candidate, **member_args)
assert r["exact_member_slot_verified"] and r["tpi_indices_and_record_lengths_preserved"]
```




## `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget`
Independently compare the original PDB with a candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget(candidate, *, pointer_index, old_target_index, new_target_index, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L492) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_pointer_referent_retarget)

**Inputs:** candidate: separate PDB path; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: validated_exact_pointer_referent_differential, pointer_type_index, original/candidate_referent_index, original_type_record_count, hashes, changed streams, hash_stream_index, exact_single_four_byte_type_slot_rewrite, tpi_hash_slot_rebuilt and no_type_index_relocation; no native semantic or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_pointer_referent_retarget(pointer_candidate, **pointer_args)
assert r["exact_single_four_byte_type_slot_rewrite"] and r["no_type_index_relocation"]
```




## `workbench.pdb.PDB.compare_candidate_procedure_association`
Independently compare one canonical public-to-module procedure/S_PROCREF association staged using Editor.

**Signature:** `workbench.pdb.PDB.compare_candidate_procedure_association(candidate, *, name, section, offset, module_index, type_index, length, **options)`

[Implementation](../../../workbench/pdb.py#L390) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_procedure_association)

**Inputs:** candidate: separate path; name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. module_index: zero-based owning module; type_index: appended procedure index; length: positive exact extent. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed logical streams and exact appended procedure/reference observations.

**Errors and limitations:** PdbError on noncanonical module/index geometry, wrong type, identity or stream differential. The integrated shared-signature batch writer requires at least two rows; use the documented Editor association for a single row. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication.

**Example:**

```python
r = dbs["single"].compare_candidate_procedure_association(candidates["single"], **checks["single"])
assert r["candidate_sha256"] == file_sha256(candidates["single"])
```




## `workbench.pdb.PDB.compare_candidate_procedure_batch_association`
Independently verify the declared saved-record differential for: Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature.

**Signature:** `workbench.pdb.PDB.compare_candidate_procedure_batch_association(candidate, *, associations, **options)`

[Implementation](../../../workbench/pdb.py#L442) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_procedure_batch_association)

**Inputs:** candidate: separate PDB path. associations: rows with name, section, offset, module_index, length, appended type_index; comparison allows 1–256 rows. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and source/candidate type counts, module streams, wire module numbers, new reference observations and exact stream differential.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['batch'].compare_candidate_procedure_batch_association(candidates['batch'], **checks['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```




## `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch`
Independently verify the declared saved-record differential for: Fill two to four existing zero module procedure slots with one shared primitive signature.

**Signature:** `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch(candidate, *, associations, type_index, **limits)`

[Implementation](../../../workbench/pdb.py#L457) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_producer_module_slot_batch)

**Inputs:** candidate: separate PDB path. associations: two to four exact dictionaries with name, section, offset, module_index, reference_offset (no evidence field); type_index: shared appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and public_anchor_count, module_streams, exact_module_byte_oracle_passed, original_GSI_PSI_DBI_IPI_C13_preserved.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['slots'].compare_candidate_producer_module_slot_batch(candidates['slots'], **checks['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```




## `workbench.pdb.PDB.compare_candidate_producer_module_type_slot`
Independently verify the declared saved-record differential for: Fill one existing zero procedure type slot in an original S_PROCREF-backed module.

**Signature:** `workbench.pdb.PDB.compare_candidate_producer_module_type_slot(candidate, *, name, section, offset, type_index, **options)`

[Implementation](../../../workbench/pdb.py#L474) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_producer_module_type_slot)

**Inputs:** candidate: separate PDB path. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, module_stream, module_type_slot_offset and producer preservation flags.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['slot'].compare_candidate_producer_module_type_slot(candidates['slot'], **checks['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```




## `workbench.pdb.PDB.compare_candidate_public_symbol_append`
Independently verify the declared saved-record differential for: Append public names and update the PSI in the admitted small synthetic canonical producer.

**Signature:** `workbench.pdb.PDB.compare_candidate_public_symbol_append(candidate, *, symbols, expected_source_sha256=None)`

[Implementation](../../../workbench/pdb.py#L290) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_public_symbol_append)

**Inputs:** candidate: separate PDB path. symbols: same exact expected rows; expected_source_sha256: optional original digest.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and candidate_publics, source/candidate SHA-256, changed logical streams, PSI validation.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['public'].compare_candidate_public_symbol_append(candidates['public'], **checks['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```




## `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch`
Independently compare a saved synthetic indexed IPI forward candidate.

**Signature:** `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch(candidate, *, expected_source_sha256, targets, producer_profile)`

[Implementation](../../../workbench/pdb.py#L310) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_synthetic_ipi_forward_batch)

**Inputs:** candidate: separate PDB path; targets and producer_profile: same exact declarations as writer; expected_source_sha256: original pin.

**Returns:** Differential report including converted_type_indices, changed_logical_streams, IPI source-line targets and candidate_sha256.

**Errors and limitations:** PdbError for invalid profile, incorrect bytes, hash/offset geometry or source pin. Public example deliberately supplies the same source/candidate and invalid declarations; the same-file check rejects first.

**Side effects:** Read-only.

**Example:**

```python
reject(lambda: db.compare_candidate_synthetic_ipi_forward_batch(source, targets=[], producer_profile={}, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.compare_candidate_tpi_append`
Independently compare the original PDB against an append-only TPI candidate.

**Signature:** `workbench.pdb.PDB.compare_candidate_tpi_append(candidate, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L380) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_tpi_append)

**Inputs:** candidate: filesystem path; require_changes=True requires at least one appended record; max_streams=4096, max_type_bytes=64 MiB, max_records=200000. Source and candidate must be distinct paths.

**Returns:** Dict: status=validated_tpi_append_differential, source/candidate hashes, logical_stream_count, changed_logical_streams (stream ID, sizes and hashes), preserved_logical_stream_count, historical_tpi_records_byte_identical (count), appended_tpi_records, source/candidate TPI end indices, tpi_hash_mode and verification/hold flags.

**Errors and limitations:** PdbError on unsupported MSF/TPI geometry, removed or altered original records, changed identity, unexpected stream differences, stale content, bad newly authored hashes, or missing appends when required. Rechecks original hashes without replacing historical producer buckets. Does not verify native type semantics or importer display.

**Side effects:** Read-only; no file changes.

**Example:**

```python
r = db.compare_candidate_tpi_append(scalar_pdb)
assert r["appended_tpi_records"] == 2 and r["historical_tpi_records_byte_identical"] == 12
```




## `workbench.pdb.PDB.compare_candidate_tpi_typed_append`
Verify exact appended member names, offsets, type indices and original UDT provenance using a separate reader.

**Signature:** `workbench.pdb.PDB.compare_candidate_tpi_typed_append(candidate, *, name, size, fields, expected_new_index, expected_source_udts)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L776) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_tpi_typed_append)

**Inputs:** candidate path; name, size and fields as in integrate_tpi_typed_append; expected_new_index: source TPI end index + 1; expected_source_udts: mapping from exact original indices to source layout witness dicts (index/name/kind/size/field_list_index/record_payload_sha256/field_list_payload_sha256/source_member_count).

**Returns:** Dict: status=verified_typed_existing_udt_append, source/candidate SHA-256, appended_type_records, changed_logical_streams, source_type_indices and exact member/source provenance/preservation flags; ABI/import/promotion flags false.

**Errors and limitations:** PdbError on any unexpected append, member identity or offset, source witness mismatch or changed original type. The original source UDT is independently read from both files; this is a bounded structural comparison.

**Side effects:** Read-only.

**Example:**

```python
with PDB(scalar_pdb) as prior:
    r = prior.compare_candidate_tpi_typed_append(typed_pdb, name="ExampleWrapper", size=4, fields=typed_fields, expected_new_index=typed_index, expected_source_udts=source_udts)
assert r["exact_member_type_indices_and_offsets"]
```




## `workbench.pdb.PDB.compare_candidate_typed_vmt_batch`

Independently verify the exact appended VMT pointer, member field-list and UDT record bytes.

**Signature:** `workbench.pdb.PDB.compare_candidate_typed_vmt_batch(candidate, *, tables, expected_indices)`

[Implementation](../../../workbench/pdb.py#L763) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_typed_vmt_batch)

**Inputs:** candidate: path; tables: expected declarations in append order (same shape as writer); expected_indices: ordered list of final table TypeIndices from publication report.

**Returns:** PASS proof with source/candidate hashes, append count, table layout, original_type_records_preserved and unrelated_streams_preserved; no ABI, external-importer or promotion certification.

**Errors and limitations:** PdbError on changed original records, wrong count, order, pointer, offset, declaration or expected index. Comparator checks exact expected bytes; it is not a substitute for writer admission or independent external format readback.

**Side effects:** Read-only.

**Example:**

```python
r = db.compare_candidate_typed_vmt_batch(vmt_candidate, tables=tables, expected_indices=indices)
assert r["status"] == "PASS" and r["original_type_records_preserved"]
```


## `workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chain`
Independently verify the exact declared record differential for: Grow one child, exactly two parents and one grandparent.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chain(candidate, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L717) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_byvalue_branch_chain)

**Inputs:** candidate: separate PDB path; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. 

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; owner-index size mappings, preserved parent field lists and historical indices, hash/sparse and unrelated stream proof.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly two child->parent links and one selected parent->grandparent link; no additional inbound references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['branch_chain'].compare_candidate_udt_byvalue_branch_chain(candidates['branch_chain'], **args['branch_chain'])
assert r["candidate_sha256"] == file_sha256(candidates['branch_chain'])
```




## `workbench.pdb.PDB.compare_candidate_udt_byvalue_chain`
Independently verify the exact declared record differential for: Grow a terminal three-owner by-value chain.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_chain(candidate, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L665) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_byvalue_chain)

**Inputs:** candidate: separate PDB path; child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. 

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; original_sizes and candidate_sizes, owner indices, preserved parent field lists, hash/sparse and unrelated stream proof.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly child -> parent -> grandparent, no additional inbound edges or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['chain'].compare_candidate_udt_byvalue_chain(candidates['chain'], **args['chain'])
assert r["candidate_sha256"] == file_sha256(candidates['chain'])
```




## `workbench.pdb.PDB.compare_candidate_udt_byvalue_fanout`
Independently verify the exact declared record differential for: Grow one child and two to four terminal by-value parents.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_fanout(candidate, *, child_index, child_name, parents, new_field)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L638) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_byvalue_fanout)

**Inputs:** candidate: separate PDB path; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. 

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; original/new child size and per-parent sizes, offsets and reference indices, unchanged parent field lists and unrelated stream proof.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Each parent must be an observed leaf; exact two-to-four parent set, no forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['fanout'].compare_candidate_udt_byvalue_fanout(candidates['fanout'], **args['fanout'])
assert r["candidate_sha256"] == file_sha256(candidates['fanout'])
```




## `workbench.pdb.PDB.compare_candidate_udt_byvalue_growth`
Independently verify the exact declared record differential for: Grow a child and one terminal by-value parent.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_growth(candidate, *, child_index, child_name, parent_index, parent_name, new_field, child_forward_index=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L613) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_byvalue_growth)

**Inputs:** candidate: separate PDB path; child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. Optional child_forward_index is the exact original forward alias referenced by the parent; default None uses the complete index.

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; old/new child and parent sizes, unchanged parent field list, original reference index and exact indices/stream proof.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. The explicit forward case needs unique same-name/kind compatible forward/complete geometry and extra mapping evidence; does not rewrite the forward. Other topologies remain held. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['growth'].compare_candidate_udt_byvalue_growth(candidates['growth'], **args['growth'])
assert r["candidate_sha256"] == file_sha256(candidates['growth'])
```




## `workbench.pdb.PDB.compare_candidate_udt_member_rename`
Independently compare the original PDB with a candidate for same-index variable-length member renaming.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_member_rename(candidate, *, type_index, name, renames)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L579) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_member_rename)

**Inputs:** candidate: separate PDB path; type_index: existing complete UDT index; name: exact owner; renames: 1–8 dictionaries with old_name, new_name (nonempty, distinct, NUL-free, <=128 UTF-8 bytes) and offset (object byte offset). Final names must be distinct.

**Returns:** Dict: source/candidate hashes, original_type_index, fieldlist_index, renamed_members, old/new_fieldlist_record_bytes, old/new_tpi_bytes, changed streams, exact_original_record_indices_retained, unaffected_type_records_and_streams_identical, independent_record_hash_and_sparse_offset_oracle; native_abi_certified false.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires uniquely owned supported field list and a change to the serialized padded field-list record length; same-length changes are explicitly held. No geometry change or general replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_udt_member_rename(rename_candidate, **rename_args)
assert r["fieldlist_byte_length_changed"] and r["exact_original_record_indices_retained"]
```




## `workbench.pdb.PDB.compare_candidate_udt_member_split`
Independently verify the exact declared record differential for: Split one scalar member into exactly two contiguous scalar members without resizing the owner.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_member_split(candidate, *, type_index, name, split)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L751) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_member_split)

**Inputs:** candidate: separate PDB path; type_index and name identify the owner; split is a mapping with old_name, offset (object byte offset), old_type and exactly two parts (name/type mappings). Old width must be 2, 4 or 8 bytes; total part widths must match it; distinct new names cannot reuse the old name. Primitive integers and float32/float64 are supported.

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; old/new member counts, serialized field-list lengths and exact original member geometry flag, hashes and changed streams.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Requires uniquely owned supported field list and same owner size; field-list record length may change. Not general UDT replacement. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['split'].compare_candidate_udt_member_split(candidates['split'], **args['split'])
assert r["candidate_sha256"] == file_sha256(candidates['split'])
```




## `workbench.pdb.PDB.compare_candidate_udt_tail_growth`
Independently verify the exact declared record differential for: Append one scalar at the end of one complete UDT.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_tail_growth(candidate, *, type_index, name, new_field)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L736) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcompare_candidate_udt_tail_growth)

**Inputs:** candidate: separate PDB path; type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. 

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; original_size and candidate_size; old/new member count, historical indices and unrelated stream flags.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['tail'].compare_candidate_udt_tail_growth(candidates['tail'], **args['tail'])
assert r["candidate_sha256"] == file_sha256(candidates['tail'])
```




## `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate`
Coordinate a disposable candidate by delegating exactly one admitted historical topology to its original writer and independent differential.

**Signature:** `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate(output, *, expected_source_sha256, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L685) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbcoordinate_udt_dependency_dag_candidate)

**Inputs:** expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). output: absent distinct path; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. evidence: exact profile-specific evidence mapping required by the corresponding original writer.

**Returns:** Dictionary: status experimental_dag_delegated_disposable_candidate, profile, source/candidate SHA-256, changed_logical_streams, topological_owner_indices, original/candidate_owner_sizes, delegated_original_operation and independent_raw_stream_oracle.

**Errors and limitations:** PdbError for held plan, wrong evidence, stale source or disagreement between original writer, oracle and planned owner sizes; no arbitrary graph writer or forward-alias path. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Stages candidate privately and atomically publishes only after all checks; absent output required.

**Example:**

```python
r = dbs['branch_chain'].coordinate_udt_dependency_dag_candidate(root / "branch_chain-dag-direct.pdb", expected_source_sha256=pins["branch_chain"], evidence=evidence["branch_chain"], **dag["branch_chain"])
assert r["independent_raw_stream_oracle"] and not r["native_abi_certified"]
```




## `workbench.pdb.PDB.dbi`
Read the fixed DBI header and its global, public and symbol stream numbers.

**Signature:** `workbench.pdb.PDB.dbi()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L140) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbdbi)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, age, global_stream, public_stream, symbol_stream.

**Errors and limitations:** Missing/short DBI or unsupported signature raises PdbError; 0xffff can mean no stream. Does not parse module descriptors or verify the indexes.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.dbi()["symbol_stream"] < db.info()["stream_count"]
```




## `workbench.pdb.PDB.enum_field_audit`
Inspect enum headers and field dependencies.

**Signature:** `workbench.pdb.PDB.enum_field_audit()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L250) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbenum_field_audit)

**Inputs:** No additional arguments.

**Returns:** Dictionary: enums, forward_enum_dependencies, vfunctabs, holds, complete.

**Errors and limitations:** Malformed and unsupported dependencies can become holds; complete only means no holds found by this audit. No layout or ABI certification.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert "ExampleState" in {x["name"] for x in db.enum_field_audit()["enums"]}
```




## `workbench.pdb.PDB.info`
Read PDB identity and MSF geometry.

**Signature:** `workbench.pdb.PDB.info()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L14) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinfo)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, signature, age, guid_bytes (raw on-disk bytes as hex), block_size, block_count, stream_count, stream_sizes.

**Errors and limitations:** Missing/short Info stream raises PdbError. Raw GUID hex is not the conventional formatted UUID; this does not prove a matching PE.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.info()["stream_count"] == len(db.msf.streams)
```




## `workbench.pdb.PDB.inspect_candidate_producer`
Report producer read capabilities from the actual original PDB bytes, not a proposed candidate.

**Signature:** `workbench.pdb.PDB.inspect_candidate_producer(**limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L511) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_candidate_producer)

**Inputs:** Same budgets as inspect_producer_compatibility: max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: source_sha256, producer_readback, integrated_families, all_family_admissions=NOT_TESTED_BY_PRODUCER_READBACK, explicit_holds and false writer flags.

**Errors and limitations:** Strict readback failure can raise instead of returning partial component results; use inspect_candidate_producer_partial for component holds. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_candidate_producer()
assert r["source_sha256"] == pin and not r["canonical_rebuild_authorized"]
```




## `workbench.pdb.PDB.inspect_candidate_producer_partial`
Audit original producer components independently; return holds for unsupported components instead of conflating their status.

**Signature:** `workbench.pdb.PDB.inspect_candidate_producer_partial(**limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L516) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_candidate_producer_partial)

**Inputs:** max_source_bytes=256 MiB; max_type_bytes, max_global_bytes, max_gsi_bytes, max_psi_bytes each 64 MiB; max_modules=100000, max_entries/max_symbols/max_publics=200000. Positive integers, no unknown limit keys.

**Returns:** Dict: status (PARTIAL_READ_ONLY or COMPONENTS_READ_ONLY_VERIFIED), source_sha256, msf_stream_count, components (PASS with reader_status/observations or HELD with reason), verified_components, held_components and explicit_holds.

**Errors and limitations:** Invalid limits, malformed MSF source or changing source identity/content fail; component holds are not authorization to rebuild that component. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_candidate_producer_partial()
assert not r["held_components"] and not r["write_authorized"]
```




## `workbench.pdb.PDB.inspect_complete_to_forward_plan`
Inspect exact complete-class/structure targets and their observed dependency impact before a possible forward-only representation.

**Signature:** `workbench.pdb.PDB.inspect_complete_to_forward_plan(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L318) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_complete_to_forward_plan)

**Inputs:** targets: 1–16 by default; each dict contains type_index, kind (integer CodeView leaf), name, raw_record_sha256, evidence (nonempty caller string). expected_source_sha256 required; max_source_bytes=256 MiB, max_hits=1024, max_targets=16, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, targets, observed_match_count/indirect_match_count, physical_hits_returned/truncated, stream_roles, module_count, global_holds and false closure/emission flags.

**Errors and limitations:** Requires exact original raw record digest including framing, not just the decoded payload. Rejects forward records, unsupported leaves and stale hashes. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_complete_to_forward_plan(targets=[{"type_index": 0x1009, "kind": 0x1505, "name": "ExampleRecord", "raw_record_sha256": "0" * 64, "evidence": "negative control"}], expected_source_sha256=pin))
```




## `workbench.pdb.PDB.inspect_cross_stream_dependency_witness`
Re-read physical raw fields and hashes for bounded original TPI-reference witnesses.

**Signature:** `workbench.pdb.PDB.inspect_cross_stream_dependency_witness(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L333) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_cross_stream_dependency_witness)

**Inputs:** target_type_indices: 1–32 distinct original TPI indices; expected_source_sha256 required; max_hits=512, max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000.

**Returns:** Dict: targets, inventory_match_count, witnessed_direct_count, inventory_indirect_match_count, witnessed_indirect_count, direct_witnesses, indirect_witnesses, target_census, observed_streams, producer_holds, all_reported_target_occurrences_witnessed and witness_sha256.

**Errors and limitations:** max_hits limits materialized witnesses, not the total inventory count. Even complete witness materialization does not certify whole-PDB closure. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_cross_stream_dependency_witness(target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["witnessed_direct_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```




## `workbench.pdb.PDB.inspect_cross_stream_type_dependencies`
Inventory physical TPI references in TPI, IPI and supported symbol records across source streams.

**Signature:** `workbench.pdb.PDB.inspect_cross_stream_type_dependencies(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L323) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_cross_stream_type_dependencies)

**Inputs:** target_type_indices=() selects original TPI indices only (not IPI); max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000, max_hits=128, max_targets=32.

**Returns:** Dict: target_type_indices, type_graph_id, type_graph_validation, type_records, stream_roles, module_census, symbol_kinds, unsupported_symbol_kinds, match_count, hits, returned_hits, truncated_hits, indirect_match_count, indirect_procedure_dependents and explicit_holds.

**Errors and limitations:** Counts cover modeled physical slots only; returned hits may be truncated. Unsupported symbol families and producer data remain held even with zero matches. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_cross_stream_type_dependencies(target_type_indices=[0x1000])
assert r["match_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```




## `workbench.pdb.PDB.inspect_generic_candidate_preflight`
Recheck a previously produced base generic edit plan against its original source and optional PE pins.

**Signature:** `workbench.pdb.PDB.inspect_generic_candidate_preflight(*, plan, pe_path=None, max_source_bytes=256 * 1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L43) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_generic_candidate_preflight)

**Inputs:** plan: original plan_edit dictionary including plan_sha256; pe_path=None must match plan PE presence; max_source_bytes=256 MiB.

**Returns:** Dict: status=HELD_VERIFIED_PREFLIGHT, source_sha256, pe_sha256 or None, plan_sha256, original_target_records_verified, explicit_holds and false candidate_publication_authorized/writer_admission.

**Errors and limitations:** PdbError on invalid plan digest, unsafe plan state, changed file size/hash, stale target record or unmatched PE presence. Supply the base plan, not the dependency report or the outer catalog plan. No candidate is constructed.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.inspect_generic_candidate_preflight(plan=plan)
assert r["status"] == "HELD_VERIFIED_PREFLIGHT" and not r["writer_admission"]
```




## `workbench.pdb.PDB.inspect_generic_producer_profiles`
Observe physical producer profiles for bounded generic edit duties without admitting a writer.

**Signature:** `workbench.pdb.PDB.inspect_generic_producer_profiles(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L220) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_generic_producer_profiles)

**Inputs:** expected_source_sha256: exact original lowercase SHA-256; plan=None or compatible generic edit plan; max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PHYSICAL_PROFILES, source_sha256, plan_sha256, stream_roles, type_streams, raw_stream_sha256, module_observations, profiles, operation_gates, explicit_holds and profile_report_sha256.

**Errors and limitations:** Even a physical match remains HELD_PRODUCER_NEEDS_WRITER_ORACLE; absence of a match is HELD_UNPROFILED. No general producer certification. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_generic_producer_profiles(expected_source_sha256=pin)
assert r["status"] == "HELD_READ_ONLY_PHYSICAL_PROFILES" and not r["writer_admission"]
```




## `workbench.pdb.PDB.inspect_procedure_identity_reconciliation`
Compare original public and module-procedure identities by exact name and address.

**Signature:** `workbench.pdb.PDB.inspect_procedure_identity_reconciliation(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L245) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_procedure_identity_reconciliation)

**Inputs:** options: expected_source_sha256 (optional); max_source_bytes, max_global_symbol_bytes, max_publics, max_references, max_report_entries, max_public_candidates_per_address.

**Returns:** Report: source hash, public_count, reference_count, exact_source_matches, held_references, counts, entries, entries_returned, entries_omitted_by_report_limit and scope flags.

**Errors and limitations:** Malformed data, stale source pin or exceeded bounds can raise PdbError. Display truncation does not truncate counts. Does not infer decorated-name equivalence.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.inspect_procedure_identity_reconciliation(expected_source_sha256=pin)
assert report["reference_count"] == 2 and not report["write_authorized"]
```




## `workbench.pdb.PDB.inspect_producer_compatibility`
Combine strict GSI verification, indexed TPI/IPI readback and DBI module line-substream inventory.

**Signature:** `workbench.pdb.PDB.inspect_producer_compatibility(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L526) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_producer_compatibility)

**Inputs:** max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: gsi, type_streams, module_count, modules_with_c13_lines, modules_with_c11_lines, c13_total_bytes, explicit_holds and false writer flags.

**Errors and limitations:** Strict reader; unsupported index or module geometry may stop the report. PSI address-map semantics are not inspected by this call. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_compatibility()
assert r["gsi"]["source_index_consistent"] and not r["gsi_rebuild_authorized"]
```




## `workbench.pdb.PDB.inspect_producer_geometry`
Inspect original MSF stream and TPI/IPI header geometry, with GSI and sparse-index observations.

**Signature:** `workbench.pdb.PDB.inspect_producer_geometry(**limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L225) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_producer_geometry)

**Inputs:** max_source_bytes=256 MiB; max_type_bytes=64 MiB (at least 56 bytes). Both positive integers.

**Returns:** Dict: source_sha256, source_size, msf_stream_count, DBI stream IDs and sizes, types, gsi_status/gsi_hold/gsi_indexed_entries, tpi_sparse_readonly and explicit_holds. status=READ_ONLY_PRODUCER_GEOMETRY.

**Errors and limitations:** Geometry observations may contain held components; does not certify every record or index. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_geometry()
assert r["msf_stream_count"] == 15 and not r["writer_admission"]
```




## `workbench.pdb.PDB.inspect_producer_global_index`
Validate the compiler global-symbol index against the original physical global symbol records.

**Signature:** `workbench.pdb.PDB.inspect_producer_global_index(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L521) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_producer_global_index)

**Inputs:** max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000. These bound bytes and record counts.

**Returns:** Dict: global_stream, gsi_stream, indexed_entries, nonempty_hash_buckets, symbol_records, separate_public_records, indexed_symbol_families, source_index_consistent and explicit_holds.

**Errors and limitations:** Supports bounded source GSI families; separate public index and canonical GSI rebuilding are not covered. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_global_index()
assert r["source_index_consistent"] and not r["canonical_gsi_writer_compatible"]
```




## `workbench.pdb.PDB.inspect_producer_public_index`
Validate physical PSI name-hash entries and address-map permutation against original S_PUB32 records.

**Signature:** `workbench.pdb.PDB.inspect_producer_public_index(**budgets)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L297) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_producer_public_index)

**Inputs:** max_psi_bytes=64 MiB, max_symbol_bytes=64 MiB, max_publics=200000, max_symbols=200000, max_source_bytes=256 MiB; positive integer budgets.

**Returns:** Dict: source_sha256, psi_stream, global_symbol_stream, stream hashes, total_symbol_records, public_symbols, hash_entries, address_map_entries/byte_offset/sha256, same_section_address_adjacent_entries, zero_section_publics and explicit_holds.

**Errors and limitations:** Rejects unsupported PSI header extensions; duplicate-address order is not identity evidence and zero-section entries may be held. PSI has no TypeIndex fields. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_public_index()
assert r["public_symbols"] == r["address_map_entries"] == 2
assert not r["producer_index_writer_authorized"]
```




## `workbench.pdb.PDB.inspect_public_symbol_append_plan`
Check a proposed public-name append against existing records and source index families without writing anything.

**Signature:** `workbench.pdb.PDB.inspect_public_symbol_append_plan(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L277) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_public_symbol_append_plan)

**Inputs:** expected_source_sha256; symbols: list of dicts with name, segment, offset, flags. Optional PE path and expected_pe_sha256 require explicit pe_section_index and caller evidence per row; task wrapper uses pe_name for the archived PE. Budgets: max_source_bytes=256 MiB, max_symbols=64, max_existing_publics/max_existing_symbols=200000, max_pe_bytes=1 GiB.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, rows, requested_count, rejected_count, held_count, original_publics, physical_producer_families, proposed_changed_stream_roles, independent_preflight_required_roles, global_holds.

**Errors and limitations:** Mapping evidence does not establish independent PDB-to-PE section closure; no append authorization. Invalid row facts may return REJECTED. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_public_symbol_append_plan(expected_source_sha256=pin, symbols=[{"name": "synthetic_label", "segment": 1, "offset": 0, "flags": 0}])
assert r["requested_count"] == 1 and not r["candidate_emitted"]
```




## `workbench.pdb.PDB.inspect_public_symbol_counts`
Count global symbol records without creating Public objects.

**Signature:** `workbench.pdb.PDB.inspect_public_symbol_counts(*, expected_source_sha256=None, max_source_bytes=256 * 1024 * 1024, max_symbol_bytes=128 * 1024 * 1024, max_symbols=1000000, max_publics=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L155) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_public_symbol_counts)

**Inputs:** expected_source_sha256: optional lowercase SHA-256 pin; max_source_bytes, max_symbol_bytes, max_symbols, max_publics: positive budgets (record limits at most ten million).

**Returns:** Report with source_sha256, symbol_stream, symbol_stream_size, symbol_stream_sha256, public_symbols, total_symbol_records, by_section, unique_sections, zero_section_publics, symbol_framing and scope flags.

**Errors and limitations:** Stale pin, invalid budgets, missing stream, malformed records or input change raises PdbError. Still reads the symbol stream into memory; no GSI/PSI verification.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
counts = db.inspect_public_symbol_counts(expected_source_sha256=pin)
assert (counts["public_symbols"], counts["total_symbol_records"]) == (2, 5)
```




## `workbench.pdb.PDB.inspect_resource_envelope`
Check bounded file, MSF superblock and declared stream sizes before type decoding. Prefer the task wrapper for a pre-open inspection.

**Signature:** `workbench.pdb.PDB.inspect_resource_envelope(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L501) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_resource_envelope)

**Inputs:** include_producer=False; optional positive integer budgets max_file_bytes=512 MiB, max_directory_bytes=16 MiB, max_streams=50000, max_stream_bytes=256 MiB, max_declared_bytes=1 GiB. Unknown keys rejected.

**Returns:** Dict: status=READ_ONLY_SOURCE_ENVELOPE_VERIFIED, source_sha256, source_file_bytes, budgets, inventory (stream_count, present_streams, declared_stream_bytes, largest_stream_bytes, directory_bytes, block_size/count), producer_readback_verified, holds; optional producer_profile.

**Errors and limitations:** Checks regular non-symlink file and source identity/content before/after. The direct PDB method is already on an opened object; the task wrapper checks before opening the PDB. No time/memory guarantee. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_resource_envelope()
assert r["inventory"]["stream_count"] == 15 and not r["producer_readback_verified"]
```




## `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies`
Inspect explicitly selected original stream families without scanning omitted module streams.

**Signature:** `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L328) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_scoped_cross_stream_dependencies)

**Inputs:** target_type_indices and expected_source_sha256 required. include_tpi=True, include_ipi=True, include_global_symbols=False, module_indices=() (zero-based DBI module indices); max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_records=200000, max_hits=256, max_selected_modules=16.

**Returns:** Dict: targets, scope, streams_scanned, module_descriptors_total, counts, match_count, hits, returned_hits, truncated_hits, indirect_procedure_dependents, unsupported_record_kinds and explicit_holds.

**Errors and limitations:** Does not perform full graph validation; unselected streams remain uninspected. S_PROCREF links are indirect, not encoded TypeIndices. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_scoped_cross_stream_dependencies(target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["match_count"] == 1 and not r["all_pdb_streams_inspected"]
```




## `workbench.pdb.PDB.inspect_source_udt_closure`
Inspect a bounded x64 by-value source layout closure, with explicit forward mappings and optional layout witnesses.

**Signature:** `workbench.pdb.PDB.inspect_source_udt_closure(index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L796) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_source_udt_closure)

**Inputs:** index: exact complete original class/structure TPI index; forward_mappings maps original forward indices to complete indices; layout_witnesses maps complete index to size, alignment, members ([name, encoded type index, offset, width, alignment] rows), evidence list; allow_tail_padding=False, max_depth=8, max_nodes=64.

**Returns:** Dict: index/name/kind/size, field_list_index, record/field_list payload SHA-256, source_member_count, source_type_records, forward_complete_mappings, allowed_padding_intervals, machine_layout_witnesses_checked and false ABI/promotion flags.

**Errors and limitations:** Bounded natural-alignment model; unused mapping/witness keys rejected. ExampleRecord is outside the nested member grammar. Witness geometry checks do not prove its origin. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_source_udt_closure(index=0x1009))
```




## `workbench.pdb.PDB.inspect_tpi_sparse_offsets`
Inspect existing producer TPI sparse record-offset schemes.

**Signature:** `workbench.pdb.PDB.inspect_tpi_sparse_offsets(**limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L230) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_tpi_sparse_offsets)

**Inputs:** limits: max_type_bytes (64 MiB), max_records (one million).

**Returns:** Dictionary with status, sparse_scheme, record_stride, record_count, entry_count, hash_stream_index, hash_count, hash_bucket_count, type_record_bytes, offset coverage and scheme flags.

**Errors and limitations:** Missing stream, malformed geometry or invalid budgets can raise PdbError. If multiple schemes match, result is held; this is not a hash rebuild or write gate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.inspect_tpi_sparse_offsets()
assert report["record_count"] == 12 and not report["writer_admission"]
```




## `workbench.pdb.PDB.inspect_type_record_views`
Index a bounded TPI or IPI stream and decode only selected records.

**Signature:** `workbench.pdb.PDB.inspect_type_record_views(*, stream='TPI', indices=(), expected_source_sha256, include_raw=False, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024, max_selected=32, max_output_bytes=1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L107) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_type_record_views)

**Inputs:** stream: TPI or IPI; indices: selected TypeIndices; expected_source_sha256: required lowercase digest; include_raw: include raw_hex; max_source_bytes, max_stream_bytes, max_records, window_bytes, max_selected, max_output_bytes: resource bounds.

**Returns:** Report with stream, stream_id, source_sha256, first_index, end_index, record_count, record_area_length, record_index_bytes, records and scope flags. Selected rows carry index, offset, raw length, leaf kind, hash, name, size, forward and field_list.

**Errors and limitations:** Invalid index, stale pin or exceeded bound raises PdbError. Does not verify producer hashes or cross-stream closure.

**Side effects:** Read-only; caches index geometry by stream, source pin and resource budgets, not full raw record payloads.

**Example:**

```python
view = db.inspect_type_record_views(indices=[0x1000], expected_source_sha256=pin, include_raw=True)
assert view["records"][0]["type_index"] == 0x1000
```




## `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain`
Inspect original physical TPI inbound observations for the bounded branch_chain shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain(*, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L697) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_byvalue_branch_chain)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner identities, physical_inbound edge counts and source graph observations, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['branch_chain'].inspect_udt_byvalue_branch_chain(**inspect_args['branch_chain'])
assert not r["write_authorized"]
```




## `workbench.pdb.PDB.inspect_udt_byvalue_chain`
Inspect original physical TPI inbound observations for the bounded chain shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_chain(*, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L645) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_byvalue_chain)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner_indices, owner_sizes, physical_inbound (edge states and counts), write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['chain'].inspect_udt_byvalue_chain(**inspect_args['chain'])
assert not r["write_authorized"]
```




## `workbench.pdb.PDB.inspect_udt_byvalue_fanout`
Inspect original physical TPI inbound observations for the bounded fanout shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_fanout(*, child_index, child_name, parents)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L623) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_byvalue_fanout)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; 

**Returns:** Dictionary: status, source SHA-256, node_inbound (incoming counts, edge relations and source nodes), requested_parents, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['fanout'].inspect_udt_byvalue_fanout(**inspect_args['fanout'])
assert not r["write_authorized"]
```




## `workbench.pdb.PDB.inspect_udt_dependency_dag`
Plan original owner-size deltas and exact physical TPI dependency edges without authorizing writing.

**Signature:** `workbench.pdb.PDB.inspect_udt_dependency_dag(*, expected_source_sha256, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L673) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_dependency_dag)

**Inputs:** expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. 

**Returns:** Dictionary: profile, source_sha256, status, topological_owner_indices, original_owner_sizes/proposed_owner_sizes (stringified index keys), dependency_edges, observed_physical_inbound, holds and write_authorized=False.

**Errors and limitations:** PdbError for unsupported shape, invalid pin, non-scalar tail or alignment; extra observed physical edges return held_observed_tpi_dependency rather than authorization. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate bytes generated.

**Example:**

```python
r = dbs['branch_chain'].inspect_udt_dependency_dag(expected_source_sha256=pins["branch_chain"], **dag["branch_chain"])
assert r["observed_tpi_owner_edges_exact"] and not r["write_authorized"]
```




## `workbench.pdb.PDB.inspect_udt_forward_mapping`
Inspect an explicit original forward/complete class or structure identity pair.

**Signature:** `workbench.pdb.PDB.inspect_udt_forward_mapping(*, forward_index, complete_index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L595) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_forward_mapping)

**Inputs:** forward_index, complete_index: exact original TPI indices, one forward and one complete of the matching kind/name/properties.

**Returns:** Dict: source_sha256, forward_index, complete_index, name, kind, forward_record_sha256, complete_record_sha256, observed_physical_inbound, source_unique_same_kind_name_properties and false ABI/write flags.

**Errors and limitations:** Name equivalence alone does not establish original declaration provenance; external evidence remains required. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_udt_forward_mapping(forward_index=0x1000, complete_index=0x1009)
assert r["name"] == "ExampleRecord" and not r["mapping_equivalence_abi_certified"]
```




## `workbench.pdb.PDB.inspect_udt_resize_dependency_paths`
Classify bounded reverse TPI routes as value storage, pointer indirection, metadata or unresolved.

**Signature:** `workbench.pdb.PDB.inspect_udt_resize_dependency_paths(*, type_index, name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L589) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_resize_dependency_paths)

**Inputs:** type_index and name; max_nodes=50000, max_edges=200000, max_states=20000, max_depth=20, max_report_paths=128.

**Returns:** Dict: observed_direct_categories, observed_reverse_state_categories, observed_route_state_count, analyzed_state_count, path_samples/truncation, same_name_forward_indices, observed_impact_classification and false closure flags.

**Errors and limitations:** Experimental. A pointer after a value-storage edge cannot erase the earlier size dependency. The scalar-layout prerequisite rejects ExampleRecord. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_udt_resize_dependency_paths(type_index=0x1009, name="ExampleRecord"))
```




## `workbench.pdb.PDB.inspect_udt_resize_impact`
Observe direct inbound TPI links to an exact complete scalar-layout UDT before considering a resize.

**Signature:** `workbench.pdb.PDB.inspect_udt_resize_impact(*, type_index, name, **limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L584) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbinspect_udt_resize_impact)

**Inputs:** type_index and name identify the exact complete original UDT; max_nodes=50000, max_edges=200000, max_report_edges=256.

**Returns:** Dict: original_size, field_list_index, original_layout_evidence, observed_inbound_count, observed_inbound_relations, inbound_preview/truncation, same_name_forward_indices, observed_tpi_leaf, global_graph_hold_count and false certification flags.

**Errors and limitations:** The bounded scalar-layout reader rejects the bundled ExampleRecord due to its non-scalar member. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_udt_resize_impact(type_index=0x1009, name="ExampleRecord"))
```




## `workbench.pdb.PDB.integrate_complete_udt_correction`
Publish a separately validated candidate for same-index scalar corrections to one complete UDT.

**Signature:** `workbench.pdb.PDB.integrate_complete_udt_correction(output, *, expected_source_sha256, type_index, name, corrections, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L557) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_complete_udt_correction)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded). evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, corrected_member_count, source/candidate SHA-256, changed_logical_streams and exact differential/graph flags; native_abi_certified, seed_promotion_authorized and full_graph_relocation_authorized false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_complete_udt_correction(root / "direct-correction.pdb", expected_source_sha256=pin, **correction_args, evidence=correction_evidence)
assert r["corrected_member_count"] == 2 and r["original_type_index"] == udt_index
```




## `workbench.pdb.PDB.integrate_dependency_batch`
Append a bounded set of complete dependent native types in one transaction.

**Signature:** `workbench.pdb.PDB.integrate_dependency_batch(output, *, expected_source_sha256, structures, enums=(), allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L784) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_dependency_batch)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact source digest; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types.

**Returns:** Dict: status=validated_candidate_published, new_type_indices, pointer_type_indices, enum_type_indices, array_type_indices, provenance, appended counts, changed streams, differential and graph flags; native_abi_certified and seed_promotion_authorized false.

**Errors and limitations:** Experimental x64 pointer layout. PdbError on unsupported or conflicting geometry, duplicate names, by-value dependency cycles, stale source pin, unproven existing source layouts or occupied output. Pointer cycles are supported; no existing type replacement or general graph relocation.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = db.integrate_dependency_batch(root / "direct-batch.pdb", expected_source_sha256=pin, structures=structures)
assert r["appended_type_records"] == 6 and not r["native_abi_certified"]
```




## `workbench.pdb.PDB.integrate_direct_procedure_type_patch`
Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_direct_procedure_type_patch(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())`

[Implementation](../../../workbench/pdb.py#L403) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_direct_procedure_type_patch)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, symbol_stream, original_type_slot_offset, parameter_type_indices, signature_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['direct'].integrate_direct_procedure_type_patch(root / "direct-direct.pdb", expected_source_sha256=pins['direct'], **args['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```




## `workbench.pdb.PDB.integrate_enum_forward_completion`
Complete one existing LF_ENUM forward without changing its type index or underlying type.

**Signature:** `workbench.pdb.PDB.integrate_enum_forward_completion(output, *, expected_source_sha256, name, type_index, enumerators, underlying, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L371) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_enum_forward_completion)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact lowercase hash; name and type_index: unique enum forward identity; enumerators: 1–32 distinct (name, integer) pairs; underlying: matching supported integral primitive (including supported CodeView aliases); evidence: nonempty source and enumerators strings, each at most 2048 UTF-8 bytes.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false. Also underlying_type_index, original_unique_name, enumerator_count and inbound_type_references_preserved.

**Errors and limitations:** PdbError for unsupported forward properties, changed underlying type, malformed or out-of-range values, missing evidence, stale hash or invalid output. Evidence strings do not prove original declaration semantics.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = forward_db.integrate_enum_forward_completion(root / "direct-enum.pdb", expected_source_sha256=forward_pin, **enum_args)
assert r["completed_type_index"] == enum_index and r["enumerator_count"] == 2
```




## `workbench.pdb.PDB.integrate_fixture_catalog`
Publish the exact GW12 mixed catalog transaction.

**Signature:** `workbench.pdb.PDB.integrate_fixture_catalog(output, *, plan, catalog, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L101) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_fixture_catalog)

**Inputs:** output: absent separate PDB path. catalog: fixed mapping; plan: exact freshly rebuilt catalog plan; expected_source_sha256: pinned source.

**Returns:** Independent saved-catalog differential including candidate_sha256 and exact_fixture_only.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** One disposable candidate; no source mutation.

**Example:**

```python
r = db.integrate_fixture_catalog(root / "catalog-direct.pdb", plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["exact_fixture_only"]
```



## `workbench.pdb.PDB.integrate_fixture_enum_method`
Publish GW11 exact enum and near64 member fixture adapter.

**Signature:** `workbench.pdb.PDB.integrate_fixture_enum_method(output, *, plan, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L84) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_fixture_enum_method)

**Inputs:** output: absent separate PDB path. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: db.integrate_fixture_enum_method(root / "enum_method-direct.pdb", plan=plan, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.integrate_fixture_forward_completion`
Complete the exact GW09 fixture forward in its existing slot and append the fixed by-value owner.

**Signature:** `workbench.pdb.PDB.integrate_fixture_forward_completion(output, *, expected_source_sha256, profile, expected_target_record_sha256)`

[Implementation](../../../workbench/pdb.py#L59) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_fixture_forward_completion)

**Inputs:** output: absent separate PDB path. profile: GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1; expected_target_record_sha256: exact raw target pin; expected_source_sha256: exact fixture pin.

**Returns:** Proof including original_type_index_preserved, original_pointer_index_preserved, appended_records and candidate_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Writes a disposable candidate only on exact admission.

**Example:**

```python
reject(lambda: db.integrate_fixture_forward_completion(root / "forward-direct.pdb", profile=forward_profile, expected_target_record_sha256="0"*64, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward`
Publish GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward(output, *, plan, expected_source_sha256)`

[Implementation](../../../workbench/pdb.py#L72) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_fixture_indexed_ipi_forward)

**Inputs:** output: absent separate PDB path. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: db.integrate_fixture_indexed_ipi_forward(root / "indexed_ipi_forward-direct.pdb", plan=plan, expected_source_sha256=pin))
```



## `workbench.pdb.PDB.integrate_fixture_mixed_candidate`
Publish the fixed GW08 mixed type/public candidate in one clone.

**Signature:** `workbench.pdb.PDB.integrate_fixture_mixed_candidate(output, *, expected_source_sha256, profile)`

[Implementation](../../../workbench/pdb.py#L50) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_fixture_mixed_candidate)

**Inputs:** output: absent separate PDB path. expected_source_sha256: exact fixture pin; profile: SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80 or COMPILER_NATIVE_7_PUBLICS_INDEXED_V80, matching the source.

**Returns:** Independent proof with new_type_records=6, new_public_symbols=1, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Creates disposable candidate; source unchanged.

**Example:**

```python
r = db.integrate_fixture_mixed_candidate(root / "mixed-direct.pdb", expected_source_sha256=pin, profile=mixed_profile)
assert r["new_type_records"] == 6 and r["new_public_symbols"] == 1
```



## `workbench.pdb.PDB.integrate_forward_completion`
Complete one pre-existing UDT forward at its original TPI index.

**Signature:** `workbench.pdb.PDB.integrate_forward_completion(output, *, expected_source_sha256, name, type_index, size, fields)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L363) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_forward_completion)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact lowercase hash; name: unique existing LF_CLASS/LF_STRUCTURE forward name; type_index >=0x1000; size 1–65536; fields: 1–32 named editing.Field primitive scalar entries, contiguous layout without gaps, matching widths.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false.

**Errors and limitations:** PdbError on stale pin, duplicate or nonforward identity, observed inbound dependent, unsupported properties or invalid layout; no arbitrary dependency remapping or ABI certification.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = forward_db.integrate_forward_completion(root / "direct-udt.pdb", expected_source_sha256=forward_pin, **udt_args)
assert r["completed_type_index"] == udt_index and not r["seed_promotion_authorized"]
```




## `workbench.pdb.PDB.integrate_heterogeneous_member_batch`
Associate one to four existing publics with independently declared nonstatic near64 member methods and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_heterogeneous_member_batch(output, *, expected_source_sha256, associations)`

[Implementation](../../../workbench/pdb.py#L430) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_heterogeneous_member_batch)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). Each row additionally requires exact original owner_index and owner_name, this_const boolean, return_type (primitive or void), parameters (up to 8 primitives) and signature_evidence (1–8 nonblank strings).

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, types (name, type_index, owner_index, this_const), independent_stream_and_method_differential.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['member'].integrate_heterogeneous_member_batch(root / "member-direct.pdb", expected_source_sha256=pins['member'], **args['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```




## `workbench.pdb.PDB.integrate_member_type_retarget`
Publish a separately validated candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `workbench.pdb.PDB.integrate_member_type_retarget(output, *, expected_source_sha256, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L539) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_member_type_retarget)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, fieldlist_index, member_type_byte_offset, old/new_type_index, hashes, changed streams, independent_differential_verified, source_candidate_graph_verified, source_unchanged and atomic_no_overwrite_publication; no ABI or stable/promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_member_type_retarget(root / "direct-member.pdb", expected_source_sha256=pin, **member_args, evidence=member_evidence)
assert r["independent_differential_verified"] and r["new_type_index"] == 0x74
```




## `workbench.pdb.PDB.integrate_pointer_referent_retarget`
Publish a separately validated candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `workbench.pdb.PDB.integrate_pointer_referent_retarget(output, *, expected_source_sha256, pointer_index, old_target_index, new_target_index, evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L482) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_pointer_referent_retarget)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, pointer_type_index, old/new_target_index, hashes, changed streams, source_graph_verified, candidate_graph_verified, exact_slot_and_hash_differential_passed, no_type_index_relocation and explicit_holds; native_type_semantics_certified false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_pointer_referent_retarget(root / "direct-pointer.pdb", expected_source_sha256=pin, **pointer_args, evidence=pointer_evidence)
assert r["exact_slot_and_hash_differential_passed"] and r["new_target_index"] == new_modifier
```




## `workbench.pdb.PDB.integrate_procedure_batch_association`
Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_procedure_batch_association(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())`

[Implementation](../../../workbench/pdb.py#L420) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_procedure_batch_association)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, module_streams, wire_imods, new_procedure_type_index, appended_type_records, exact_reference_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['batch'].integrate_procedure_batch_association(root / "batch-direct.pdb", expected_source_sha256=pins['batch'], **args['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```




## `workbench.pdb.PDB.integrate_producer_module_slot_batch`
Fill two to four existing zero module procedure slots with one shared primitive signature and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_producer_module_slot_batch(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())`

[Implementation](../../../workbench/pdb.py#L448) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_producer_module_slot_batch)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: two to four dictionaries with exact name, section, offset, zero-based module_index, reference_offset (original global-record byte offset), evidence (nonblank string). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, new_procedure_type_index, module_streams, public_anchor_count, original_producer_indexes_unchanged.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['slots'].integrate_producer_module_slot_batch(root / "slots-direct.pdb", expected_source_sha256=pins['slots'], **args['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```




## `workbench.pdb.PDB.integrate_producer_module_type_slot`
Fill one existing zero procedure type slot in an original S_PROCREF-backed module and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_producer_module_type_slot(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())`

[Implementation](../../../workbench/pdb.py#L464) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_producer_module_type_slot)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, procedure_identity, preserved_mixed_gsi_psi_dbi_c13.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['slot'].integrate_producer_module_type_slot(root / "slot-direct.pdb", expected_source_sha256=pins['slot'], **args['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```




## `workbench.pdb.PDB.integrate_public_symbol_append`
Append public names and update the PSI in the admitted small synthetic canonical producer and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_public_symbol_append(output, *, expected_source_sha256, symbols, producer_profile, evidence)`

[Implementation](../../../workbench/pdb.py#L282) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_public_symbol_append)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. symbols: one to sixteen exact dictionaries with printable ASCII name (1–128 characters), segment (positive one-based), offset (uint32), flags (0–3); producer_profile must equal SYNTHETIC_CANONICAL_PSI_V1; evidence: 12–2048 character nonblank synthetic-profile claim.

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_publics, original_publics, independent_psi_and_global_differential, gsi_dbi_and_all_other_streams_preserved.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['public'].integrate_public_symbol_append(root / "public-direct.pdb", expected_source_sha256=pins['public'], **args['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```




## `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch`
Convert explicitly selected scratch complete UDTs to forward records in a synthetic indexed nonempty-IPI fixture.

**Signature:** `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch(output, *, expected_source_sha256, producer_profile, targets, evidence)`

[Implementation](../../../workbench/pdb.py#L302) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_synthetic_ipi_forward_batch)

**Inputs:** output: absent separate PDB path. producer_profile: exact name SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1, source_sha256, ipi_udt_source_type_indices and compiler_fixture_provenance; targets: type_index, kind, name, raw_record_sha256 rows; evidence: synthetic provenance; expected_source_sha256: exact digest.

**Returns:** Candidate proof including converted_type_indices, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** PdbError for invalid profile, unsupported indexed geometry, inbound dependencies or stale pins. Example deliberately supplies invalid profile/targets; no general producer admission.

**Side effects:** Disposable candidate only; preserves original IPI and unrelated streams.

**Example:**

```python
reject(lambda: db.integrate_synthetic_ipi_forward_batch(root / "ipi-direct.pdb", expected_source_sha256=pin, producer_profile={}, targets=[], evidence=explanation))
```



## `workbench.pdb.PDB.integrate_tpi_append`
Append a single synthetic or independently evidenced primitive structure and its field list to a separate candidate.

**Signature:** `workbench.pdb.PDB.integrate_tpi_append(output, *, expected_source_sha256, name, size, fields)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L357) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_tpi_append)

**Inputs:** output: absent filesystem path; name: new structure name; size: 1–65536 bytes; fields: 1–32 editing.Field objects with supported scalar primitive names, nonnegative offsets and optional exact widths. expected_source_sha256 is an exact lowercase hash of the source. Layout must be contiguous, without unproven gaps or overlaps.

**Returns:** Dict: status=validated_candidate_published, scope=SINGLE_PRIMITIVE_STRUCT_TPI_APPEND, source/candidate SHA-256, new_type_index/name, appended_type_records=2, changed_logical_streams, source/candidate graph checks, independent_append_differential_passed, atomic_no_overwrite_publication and explicit_holds. No seed promotion.

**Errors and limitations:** PdbError on stale source hash, unsupported source/editor geometry, invalid fields/layout, occupied or aliased output, unexpected candidate changes or failed independent readback. Destination parent must exist. Publication requires same-filesystem hard-link support; filesystem errors can propagate.

**Side effects:** Writes one new candidate file atomically without overwriting an existing destination; temporary sibling is removed. Source is hash-checked and unchanged.

**Example:**

```python
r = db.integrate_tpi_append(root / "direct-append.pdb", expected_source_sha256=pin, name="ExampleScalar", size=4, fields=scalar_fields)
assert r["appended_type_records"] == 2
```




## `workbench.pdb.PDB.integrate_tpi_typed_append`
Append one structure embedding an exact original complete UDT by value.

**Signature:** `workbench.pdb.PDB.integrate_tpi_typed_append(output, *, expected_source_sha256, name, size, fields, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L769) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_tpi_typed_append)

**Inputs:** output: new absent filesystem path; name and size as for primitive append; fields: 1–32 editing.Field objects, at least one with integer original complete TPI index >=0x1000 instead of a primitive string; evidence: exactly declaration and layout keys, each nonempty string up to 2048 UTF-8 bytes; expected_source_sha256 exact source digest. Referenced UDTs must be uniquely named complete plain scalar-member structures/classes, gap-free with supported properties and canonical raw member framing.

**Returns:** Dict: status=validated_candidate_published, operation, new_type_index/name, source_type_indices and source_type_provenance (original index/name/size and record/field-list hashes), source/candidate hashes, external_evidence, appended_type_records=2, changed_logical_streams, independent differential and graph verification flags, explicit_holds; ABI and promotion flags false.

**Errors and limitations:** Experimental bounded operation. PdbError for stale pins, no existing UDT reference, forward or unsupported source type, duplicate name, gaps/overlaps, invalid evidence, or invalid output; filesystem errors may propagate. Evidence strings are assertions, not independently verified source declarations.

**Side effects:** Writes an independently checked candidate with no overwrite; original pinned PDB is preserved.

**Example:**

```python
with PDB(scalar_pdb) as prior:
    r = prior.integrate_tpi_typed_append(root / "direct-typed.pdb", expected_source_sha256=scalar_pin, name="ExampleWrapper", size=4, fields=typed_fields, evidence=evidence)
assert r["source_type_indices"] == [scalar_index]
```




## `workbench.pdb.PDB.integrate_typed_vmt_batch`

Publish an append-only batch of complete x64 method-pointer table UDTs.

**Signature:** `workbench.pdb.PDB.integrate_typed_vmt_batch(output, *, expected_source_sha256, tables)`

[Implementation](../../../workbench/pdb.py#L757) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_typed_vmt_batch)

**Inputs:** output: absent separate path with existing parent; expected_source_sha256: exact lowercase SHA-256; tables: 1–4 mappings with exact name, owner_index, owner_name, slots, evidence keys; 1–16 slots per table, at most 32 total. Each slot contains name, offset (= 8 × zero-based position), signature_index of an original LF_MFUNCTION for the unique original complete owner. Evidence requires declaration, layout, slot_order, owner_identity (nonempty text).

**Returns:** Validated publication report with table indices, sizes, pointer indices, append count and changed logical streams. Each slot adds one pointer record; each table adds a field list and complete UDT. Native ABI, external importer and seed promotion remain false.

**Errors and limitations:** Rejects stale pins, occupied destinations, unsupported/mismatching original receiver, duplicate names, gaps, nonmethod signatures and unsupported source geometry. Synthetic evidence is not original ABI evidence; no original VMT address, vptr or function identity is inferred.

**Side effects:** Atomically publishes separate candidate without overwriting; original source and existing TPI records preserved.

**Example:**

```python
r = db.integrate_typed_vmt_batch(root / "vmt-direct.pdb", expected_source_sha256=pin, tables=tables)
assert r["appended_tpi_records"] == 4 and r["tables"][0]["size"] == 16
```


## `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain`
Grow one child, exactly two parents and one grandparent and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain(output, *, expected_source_sha256, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L705) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_byvalue_branch_chain)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes mappings keyed by owner index, owner indices, hashes and independent raw oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly two child->parent links and one selected parent->grandparent link; no additional inbound references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['branch_chain'].integrate_udt_byvalue_branch_chain(root / "branch_chain-direct.pdb", expected_source_sha256=pins["branch_chain"], evidence=evidence["branch_chain"], **args["branch_chain"])
assert sorted(r["candidate_sizes"].values()) == [12,16,20,20]
```




## `workbench.pdb.PDB.integrate_udt_byvalue_chain`
Grow a terminal three-owner by-value chain and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_chain(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L653) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_byvalue_chain)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes in child/parent/grandparent order, indices, hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly child -> parent -> grandparent, no additional inbound edges or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['chain'].integrate_udt_byvalue_chain(root / "chain-direct.pdb", expected_source_sha256=pins["chain"], evidence=evidence["chain"], **args["chain"])
assert r["candidate_sizes"] == [12,16,20]
```




## `workbench.pdb.PDB.integrate_udt_byvalue_fanout`
Grow one child and two to four terminal by-value parents and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_fanout(output, *, expected_source_sha256, child_index, child_name, parents, new_field, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L629) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_byvalue_fanout)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original/new child size, parents (original/new size and reference geometry), hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Each parent must be an observed leaf; exact two-to-four parent set, no forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['fanout'].integrate_udt_byvalue_fanout(root / "fanout-direct.pdb", expected_source_sha256=pins["fanout"], evidence=evidence["fanout"], **args["fanout"])
assert r["new_child_size"] == 12 and len(r["parents"]) == 2
```




## `workbench.pdb.PDB.integrate_udt_byvalue_growth`
Grow a child and one terminal by-value parent and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_growth(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, new_field, evidence, child_forward_index=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L601) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_byvalue_growth)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. Optional child_forward_index is the exact original forward alias referenced by the parent; default None uses the complete index. Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review (plus forward_mapping when child_forward_index is supplied); nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_child_size, new_child_size, original_parent_size, new_parent_size, original parent reference index, source/candidate pins and graph/differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. The explicit forward case needs unique same-name/kind compatible forward/complete geometry and extra mapping evidence; does not rewrite the forward. Other topologies remain held. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['growth'].integrate_udt_byvalue_growth(root / "growth-direct.pdb", expected_source_sha256=pins["growth"], evidence=evidence["growth"], **args["growth"])
assert r["new_child_size"] == 12 and r["new_parent_size"] == 16
```




## `workbench.pdb.PDB.integrate_udt_member_rename`
Publish a separately validated candidate for same-index variable-length member renaming.

**Signature:** `workbench.pdb.PDB.integrate_udt_member_rename(output, *, expected_source_sha256, type_index, name, renames, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L571) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_member_rename)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; type_index: existing complete UDT index; name: exact owner; renames: 1–8 dictionaries with old_name, new_name (nonempty, distinct, NUL-free, <=128 UTF-8 bytes) and offset (object byte offset). Final names must be distinct. evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, renamed_member_count, old/new_fieldlist_record_bytes, hashes, changed streams, independent_full_tpi_hash_sparse_differential and original_type_indices_preserved; no ABI or promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires uniquely owned supported field list and a change to the serialized padded field-list record length; same-length changes are explicitly held. No geometry change or general replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_udt_member_rename(root / "direct-rename.pdb", expected_source_sha256=pin, **rename_args, evidence=rename_evidence)
assert r["renamed_member_count"] == 1 and r["original_type_indices_preserved"]
```




## `workbench.pdb.PDB.integrate_udt_member_split`
Split one scalar member into exactly two contiguous scalar members without resizing the owner and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_member_split(output, *, expected_source_sha256, type_index, name, split, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L743) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_member_split)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. type_index and name identify the owner; split is a mapping with old_name, offset (object byte offset), old_type and exactly two parts (name/type mappings). Old width must be 2, 4 or 8 bytes; total part widths must match it; distinct new names cannot reuse the old name. Primitive integers and float32/float64 are supported. Evidence: exact mapping with declaration, layout; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, old_member_count, new_member_count, old/new field-list record byte lengths, owner and field-list indices, hashes and changed streams.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires uniquely owned supported field list and same owner size; field-list record length may change. Not general UDT replacement. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['split'].integrate_udt_member_split(root / "split-direct.pdb", expected_source_sha256=pins["split"], evidence=evidence["split"], **args["split"])
assert r["new_member_count"] == 3
```




## `workbench.pdb.PDB.integrate_udt_tail_growth`
Append one scalar at the end of one complete UDT and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_tail_growth(output, *, expected_source_sha256, type_index, name, new_field, evidence, allow_observed_pointer_only=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L726) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrate_udt_tail_growth)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependency_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_size and candidate_size; changed logical streams, hashes and independent hash/sparse oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['tail'].integrate_udt_tail_growth(root / "tail-direct.pdb", expected_source_sha256=pins["tail"], evidence=evidence["tail"], **args["tail"])
assert r["candidate_size"] == 12
```




## `workbench.pdb.PDB.integrated_candidate_capabilities`
List descriptive evidence for integrated candidate-operation families.

**Signature:** `workbench.pdb.PDB.integrated_candidate_capabilities(operation=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L506) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbintegrated_candidate_capabilities)

**Inputs:** operation: optional exact registered operation ID; None lists all.

**Returns:** Dictionary: schema, status, operation_count, integrated_candidate_families, common_guards, global_holds, legacy_editor_scope and scope flags.

**Errors and limitations:** Unknown ID raises ValueError. Does not inspect this PDB or establish source-specific eligibility.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.integrated_candidate_capabilities()["status"] == "DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION"
```




## `workbench.pdb.PDB.ipi`
Decode the item identity stream (4).

**Signature:** `workbench.pdb.PDB.ipi()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L25) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbipi)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, first_index, end_index (exclusive), records (TypeRecord list).

**Errors and limitations:** Missing/short header or malformed record boundaries raise PdbError. A decoded record may have unsupported semantics. TPI and IPI are distinct index namespaces.

**Side effects:** Read-only; decodes the stream on each call.

**Example:**

```python
data = db.ipi()
assert len(data["records"]) == data["end_index"] - data["first_index"]
```




## `workbench.pdb.PDB.modules`
Read the DBI module descriptors.

**Signature:** `workbench.pdb.PDB.modules()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L212) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbmodules)

**Inputs:** No additional arguments.

**Returns:** List of ModuleInfo(index, stream, symbol_bytes, name, object_name); index is zero-based.

**Errors and limitations:** Malformed names, padding, stream references or declared payload extents raise PdbError. 0xffff denotes no module stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert [x.index for x in db.modules()] == [0, 1]
```




## `workbench.pdb.PDB.native_layout_audit`
Inspect encoded members, bases, enum dependencies and layout holds per UDT.

**Signature:** `workbench.pdb.PDB.native_layout_audit()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L255) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbnative_layout_audit)

**Inputs:** No additional arguments.

**Returns:** Dictionary with schema, candidate_only, type_count, types, holds, cannot_certify_from_codeview_alone.

**Errors and limitations:** Forward types, missing references, unsupported field lists and virtual geometry may produce holds. Does not prove original runtime layout.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.native_layout_audit()["cannot_certify_from_codeview_alone"]
```




## `workbench.pdb.PDB.plan_catalog_edits`
Normalize a JSON catalog of requested edits and produce a base plan plus a dependency plan.

**Signature:** `workbench.pdb.PDB.plan_catalog_edits(*, catalog, expected_source_sha256, **options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L89) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbplan_catalog_edits)

**Inputs:** catalog: dict with schema pe_pdb_workbench.generic_catalog.v1, source_sha256, source_evidence and lists types/enums/publics/methods; type entries contain id/name/udt_kind/size/fields (optional bases). expected_source_sha256 required. max_intents=50, max_catalog_bytes=512 KiB, max_source_bytes=256 MiB, producer_profile=None. For the task wrapper, supply catalog_name (archive JSON member) instead of the dictionary.

**Returns:** Dict: schema, status=HELD_READ_ONLY_CATALOG_PLAN, source_sha256, catalog_sha256, intent_count, kind_counts, normalized_intents, base_plan, dependency_plan, execution_order and explicit_holds. Catalog and candidate admission flags are false.

**Errors and limitations:** PdbError on invalid shapes, unknown fields, duplicate identifiers, enum values beyond underlying width, excessive budgets, stale source pin or dependency failure. Catalog references use {"catalog_id": id}; normalization converts them to intent references. This is not a fresh-PDB metadata document.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_catalog_edits(catalog=catalog, expected_source_sha256=pin)
assert r["intent_count"] == 1 and not r["catalog_admission"]
```




## `workbench.pdb.PDB.plan_edit`
Construct a digest-pinned read-only plan for requested existing-PDB edits. This is the generic intent grammar, not the graph_contract.ChangeSet grammar.

**Signature:** `workbench.pdb.PDB.plan_edit(*, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_path=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L27) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbplan_edit)

**Inputs:** expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_path=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB.

**Returns:** Dict: schema, status=HELD_READ_ONLY_PLAN, source and optional pe identity, source_evidence, intents, original_record_pins, producer_profile, operation_gates, limits, explicit_holds and plan_sha256. Both writer_admission and candidate_publication_authorized are false.

**Errors and limitations:** PdbError on malformed, duplicate or unresolvable intents, source/PE hash mismatch, missing evidence, out-of-budget inputs or mismatched physical target record. Recognized kinds: udt_add, udt_forward_complete, udt_complete_forward, enum_add, public_append, method_associate. The plan does not establish layout correctness or permit editing.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_edit(**plan_args)
assert r["status"] == "HELD_READ_ONLY_PLAN" and not r["writer_admission"]
```




## `workbench.pdb.PDB.plan_edit_dependencies`
Extend a generic edit plan with bounded TPI/IPI dependency and physical producer observations.

**Signature:** `workbench.pdb.PDB.plan_edit_dependencies(**options)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L38) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbplan_edit_dependencies)

**Inputs:** expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_path=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB. Additional limits: max_graph_nodes=200000, max_graph_edges=1000000, max_inbound_hits=256, max_walk_depth=32, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: base_plan_sha256, source_sha256, intent_execution_order, declared_intent_dependency_edges, provisional_new_tpi_indices, referenced_existing_tpi, graph, targets, forward_aliases_name_only, producer_scan, limits, explicit_holds and plan_sha256. All writer and complete-closure flags remain false.

**Errors and limitations:** PdbError on bad base plans, missing original type indices, declared intent cycles, unsupported source geometry or resource limits. Provisional indices are not final allocation; partial producer census and unknown leaves remain held.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_edit_dependencies(**plan_args)
assert r["intent_execution_order"] == ["sample"] and not r["complete_dependency_closure_certified"]
```




## `workbench.pdb.PDB.plan_reference_change`
Validate a source-backed graph and report the observed dependency impact of graph-contract edit intents.

**Signature:** `workbench.pdb.PDB.plan_reference_change(snapshot, changes, *, max_nodes=50000, max_edges=200000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L343) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbplan_reference_change)

**Inputs:** snapshot: graph_contract.Snapshot returned from a reference graph reader; changes: graph_contract.ChangeSet pinned to the snapshot ID, using evidence IDs and expected revisions; max_nodes=50000, max_edges=200000.

**Returns:** Dict: status, source_sha256, snapshot_id, changeset_id, graph_integrity, valid_for_graph_planning, reasons/fatal_reasons, seed_nodes, reverse_dependency_nodes, affected_nodes/streams, inbound/outbound edge IDs, unmodeled_namespaces, invalidation_domains and false closure/emission/write flags.

**Errors and limitations:** PdbError for wrong input contract, stale source graph or exceeded limits; properly shaped but unsupported intents can return blocked_graph_planning. Only observed supported edges participate in traversal. A proposed replacement hash is not serialized bytes.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_reference_change(snapshot, changes)
assert r["source_sha256"] == pin and not r["write_authorized"]
```




## `workbench.pdb.PDB.procedure_reference_inventory`
List historical global procedure references, including held unbacked references.

**Signature:** `workbench.pdb.PDB.procedure_reference_inventory(**limits)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L240) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbprocedure_reference_inventory)

**Inputs:** limits forwarded to legacy_procedure_inventory.inspect: max_references (100000), max_symbol_bytes (64 MiB).

**Returns:** Dictionary: status, global_symbol_stream, reference_count, counts, entries, explicit_holds and scope flags.

**Errors and limitations:** Malformed global framing, missing stream or exceeded bounds raises PdbError. Unbacked references remain holds, not writable procedures.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.procedure_reference_inventory()["reference_count"] == 2
```




## `workbench.pdb.PDB.procedure_references`
Resolve existing global S_PROCREF records to existing module procedures.

**Signature:** `workbench.pdb.PDB.procedure_references(*, require_public=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L216) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbprocedure_references)

**Inputs:** require_public: additionally require exact public name and section/offset match.

**Returns:** List of ProcedureReference records, including name, module_index, module_stream, module_offset, reference_offset, section, offset, length, type_index, type_field_offset, record_kind and record_end.

**Errors and limitations:** Malformed or unsupported backing record/scope raises PdbError. Does not interpret S_LPROCREF; strict name matching rejects decorated-name differences even at the same address.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert {x.name for x in db.procedure_references()} == {"main", "evaluate"}
expect_error(lambda: db.procedure_references(require_public=True))
```




## `workbench.pdb.PDB.publics`
Read S_PUB32 public records from the DBI symbol stream.

**Signature:** `workbench.pdb.PDB.publics()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L148) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbpublics)

**Inputs:** No additional arguments.

**Returns:** List of Public records (name, segment, offset, flags, kind, record_offset).

**Errors and limitations:** Missing DBI symbol stream sentinel or malformed framing raises PdbError. Addresses are section-relative, not VAs. This does not read all local symbols or verify PSI.

**Side effects:** Read-only; caches the decoded publics and total symbol count.

**Example:**

```python
assert len(db.publics()) == 2
```




## `workbench.pdb.PDB.reference_graph_symbols`
Build a source-byte-backed graph for TPI, IPI, DBI modules and existing global procedure references.

**Signature:** `workbench.pdb.PDB.reference_graph_symbols(*, producer='unknown', provenance='workbench PDB input', require_public=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L270) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbreference_graph_symbols)

**Inputs:** producer: descriptive label; provenance: description of input origin; require_public: request exact public association.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and module_catalog, procedure_catalog and public_identity_required.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_symbols()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```




## `workbench.pdb.PDB.reference_graph_tpi`
Build a source-byte-backed graph for TPI records and bounded type edges.

**Signature:** `workbench.pdb.PDB.reference_graph_tpi(*, producer='unknown', provenance='workbench PDB input')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L260) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbreference_graph_tpi)

**Inputs:** producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and udt_identity_catalog, fieldlist_catalog, vtshape_catalog and signature_catalog.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_tpi()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```




## `workbench.pdb.PDB.reference_graph_types`
Build a source-byte-backed graph for TPI and IPI records in distinct namespaces.

**Signature:** `workbench.pdb.PDB.reference_graph_types(*, producer='unknown', provenance='workbench PDB input')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L265) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbreference_graph_types)

**Inputs:** producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and ipi_catalog, ipi_leaf_counts, ipi_producer and namespace/relation slots.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_types()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```




## `workbench.pdb.PDB.symbol_record_count`
Count records in the global symbol stream used by publics().

**Signature:** `workbench.pdb.PDB.symbol_record_count()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L201) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbsymbol_record_count)

**Inputs:** No additional arguments.

**Returns:** Integer total including non-public records.

**Errors and limitations:** Not a count of all module-local records, functions, or unique addresses. Public decoding errors propagate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.symbol_record_count() == 5
```




## `workbench.pdb.PDB.tpi`
Decode the type stream (2).

**Signature:** `workbench.pdb.PDB.tpi()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L21) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbtpi)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, first_index, end_index (exclusive), records (TypeRecord list).

**Errors and limitations:** Missing/short header or malformed record boundaries raise PdbError. A decoded record may have unsupported semantics. TPI and IPI are distinct index namespaces.

**Side effects:** Read-only; caches the decoded TPI dictionary on the instance.

**Example:**

```python
data = db.tpi()
assert len(data["records"]) == data["end_index"] - data["first_index"]
```




## `workbench.pdb.PDB.type_count`
Count all records in the decoded TPI stream.

**Signature:** `workbench.pdb.PDB.type_count()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L531) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbtype_count)

**Inputs:** No additional arguments.

**Returns:** Integer length of tpi()["records"].

**Errors and limitations:** Includes unnamed and supporting records; not the number of named or complete structures. TPI parse errors propagate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.type_count() == 12
```




## `workbench.pdb.PDB.type_find`
Find records by exact type name using a lazily cached TypeIndex.

**Signature:** `workbench.pdb.PDB.type_find(name, include_forward=True)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L205) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbtype_find)

**Inputs:** name: type name; include_forward: include forward records by default.

**Returns:** List of matching TypeRecord objects; empty if no match.

**Errors and limitations:** Same TPI decode errors; duplicate names are not automatically equivalent.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.type_find("ExampleRecord", include_forward=False)[0].size == 8
```




## `workbench.pdb.PDB.validate_reference_graph`
Recheck a previously obtained Snapshot against the original source bytes.

**Signature:** `workbench.pdb.PDB.validate_reference_graph(snapshot, *, require_complete=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/pdb.py#L338) · [Declared signature](../inventory/PDB.md#workbenchpdbpdbvalidate_reference_graph)

**Inputs:** snapshot: Snapshot object, not serialized JSON; require_complete: reject any node or edge holds when true.

**Returns:** Report with status, source_sha256, snapshot_id, checked_nodes, checked_evidence, checked_edges, supported_edges, held_nodes, held_edges, checked_streams and write_authorized.

**Errors and limitations:** Wrong object, stale source, invalid graph evidence or held incomplete graph under strict mode fails. Verification is source-byte integrity, not semantic ABI proof.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.validate_reference_graph(snapshot)
assert report["snapshot_id"] == snapshot.id and not report["write_authorized"]
```




## `workbench.pdb.replace_type_namespace`
Write a validated same-slot indexed TPI candidate without index relocation.

**Signature:** `workbench.pdb.replace_type_namespace(source, graph_tpi, mapping, candidate, *, evidence)`

[Implementation](../../../workbench/pdb.py#L841) · [Declared signature](../inventory/PDB.md#workbenchpdbreplace_type_namespace)

**Inputs:** source: PDB path; graph_tpi: bytes, TPI path or object with tpi_bytes; mapping and evidence as assessment; candidate: absent distinct destination path.

**Returns:** Saved validation report with passed, mapping_count, changed_streams and tpi_mode.

**Errors and limitations:** PdbError on missing mapping, unsupported record, evidence, validation or occupied output. Example deliberately rejects incomplete mapping. No arbitrary compaction or IPI/symbol remap.

**Side effects:** Creates candidate after plan; removes failed output; source unchanged.

**Example:**

```python
reject(lambda: pdb.replace_type_namespace(source, graph, {}, root / "namespace-direct.pdb", evidence=ns_evidence))
```



## `workbench.symbols.SymbolIndex`
Build name and location indexes from decoded publics without discarding aliases.

**Signature:** `workbench.symbols.SymbolIndex(publics)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/symbols.py#L3) · [Declared signature](../inventory/PDB.md#workbenchsymbolssymbolindex)

**Inputs:** publics: iterable of Public-like records with name, segment and offset.

**Returns:** SymbolIndex with publics list and by_name/by_location mappings.

**Errors and limitations:** No uniqueness requirement; no address translation or symbol certification.

**Side effects:** Copies input iterable into an in-memory list and builds maps.

**Example:**

```python
assert SymbolIndex(db.publics()).stats()["public_records"] == 2
```




## `workbench.symbols.SymbolIndex.aliases`
Look up all records at the supplied public record’s location.

**Signature:** `workbench.symbols.SymbolIndex.aliases(p)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/symbols.py#L15) · [Declared signature](../inventory/PDB.md#workbenchsymbolssymbolindexaliases)

**Inputs:** p: Public-like object providing segment and offset.

**Returns:** List including the supplied location’s records, potentially including p itself.

**Errors and limitations:** This is address equality, not semantic equivalence.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.aliases(index.find("main")[0]) == index.at(1, 32)
```




## `workbench.symbols.SymbolIndex.at`
Find all public records at one section-relative location.

**Signature:** `workbench.symbols.SymbolIndex.at(segment, offset)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/symbols.py#L13) · [Declared signature](../inventory/PDB.md#workbenchsymbolssymbolindexat)

**Inputs:** segment: section number; offset: offset in that section.

**Returns:** List of records, empty if none.

**Errors and limitations:** No section bounds or RVA validation.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.at(1, 32)[0].name == "main"
```




## `workbench.symbols.SymbolIndex.find`
Find public records with an exact name.

**Signature:** `workbench.symbols.SymbolIndex.find(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/symbols.py#L11) · [Declared signature](../inventory/PDB.md#workbenchsymbolssymbolindexfind)

**Inputs:** name: exact string (not a demangled or wildcard query).

**Returns:** List of matching records, empty for an unknown name.

**Errors and limitations:** Duplicates preserved; result list is a copy, records are not cloned.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.find("main")[0].name == "main"
```




## `workbench.symbols.SymbolIndex.stats`
Summarize public record, unique name and unique location counts.

**Signature:** `workbench.symbols.SymbolIndex.stats()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/symbols.py#L17) · [Declared signature](../inventory/PDB.md#workbenchsymbolssymbolindexstats)

**Inputs:** No additional arguments.

**Returns:** Dictionary: public_records, unique_locations, unique_names.

**Errors and limitations:** Does not count procedures or distinguish semantically equivalent names.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.stats() == {"public_records": 2, "unique_locations": 2, "unique_names": 2}
```
