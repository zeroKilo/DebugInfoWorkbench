# PDB — API reference

[API categories](INDEX.md) · [Runnable inspection examples](../../examples/api_reference_pdb_inspection.py) · [Runnable generation examples](../../examples/api_reference_pdb_builder.py)

Start with [PDB concepts](../concepts/PDB.md) and [CodeView](../concepts/CODEVIEW.md). This page covers read-only inspection, unified x86/x64 generation, existing-PDB transactions and specialized planning operations within the documented profile limits.

Use `with PDB(path) as db:` for filesystem paths and `with ctx.pdb.open(name) as db:` in tasks. The bundled fixture contains two publics, five global symbol records and twelve TPI records: these are different counts. A section-relative address is not a virtual address. A decoded graph or report is not a write permit.

For new PDBs, prefer the [unified in-memory builder](../guides/pdb/UNIFIED_CREATION.md). Historical generation APIs are no longer part of the active reference. The sequence is **source evidence → stamped metadata → preflight → in-memory candidate → save to a new path → independent verification**. A stamp hashes an assertion; it does not prove its truth. Type and item allocation are separate, and intermediate streams are not PDBs. Use the unified builder rather than manually assembling intermediate streams. The generation examples create exact pinned metadata from the bundled source and readback facts. The neutral reconstructed label for eight initialization bytes is not a source-level global or proof of original linkage. The examples share the setup in their linked scripts; they do not execute the fixture executable.

The [producer diagnostics examples](../../examples/api_reference_pdb_diagnostics.py) examine original physical producer components, cross-stream witnesses and bounded edit-impact planning. They distinguish strict and partial producer checks, and include intentional rejection controls for unsupported layouts and stale record pins.

The [planning and append examples](../../examples/api_reference_pdb_planning.py) use the bundled compiler fixture, a synthetic scalar structure appended to a separate candidate, and a second candidate embedding that exact complete type. Generic edit plans are always held; the narrow append transactions have separate explicit validation and never imply general writer admission.

The [completion and dependency examples](../../examples/api_reference_pdb_completion.py) create synthetic forward records on a disposable copy of the bundled native PDB, then demonstrate same-index completion and append-only mutually linked types.

The [specialized transaction examples](../../examples/api_reference_pdb_specialized.py) stage an explicitly synthetic complete UDT and modifier/pointer records, then demonstrate four independent same-index corrections on separate candidates. Complete UDT correction and member renaming expose direct comparators but no dedicated task-context comparator; use `ctx.pdb.open` for those direct read-only comparisons.

The [bounded resize examples](../../examples/api_reference_pdb_resize.py) use six distinct synthetic staged PDBs for leaf growth, member split, direct containment, fanout, chain and branch-chain. They also delegate all four DAG profiles. No original ABI claims are made.

The [procedure and symbol association examples](../../examples/api_reference_pdb_associations.py) distinguish direct untyped slots, existing module slots, canonical public appends, shared-signature batches and heterogeneous member associations. Four source/candidate pairs use a compiler-derived fixture and pass LLVM 19.1.7 full readback; the historical hand-built canonical fixture used by the other three candidates fails external readback on both original and edited files. Those latter examples demonstrate bounded internal transaction contracts only, not qualified native PDB output.

The [fixture and plan examples](../../examples/api_reference_pdb_fixtures.py) distinguish immutable declarations, exact-fixture writers and negative public controls for historical fixtures not distributed with this public edition. The mixed and catalog examples use the bundled exact source; rejection controls do not establish positive writer acceptance.

The [MSF and typed VMT examples](../../examples/api_reference_pdb_final.py) finish this reference. Raw MSF controls are not native PDBs. Unified x86 generation is covered by the frozen PE32 regression fixtures.

## `workbench.pdb_builder.PDBBuilder.add_metadata`

workbench.pdb_builder.PDBBuilder.add_metadata**Signature:** `workbench.pdb_builder.PDBBuilder.add_metadata(metadata)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:35](../../workbench/pdb_builder.py#L35)

**Inputs:** Sealed dictionary, archive member name or absolute JSON file path.

**Returns:** Number of new rows staged; exact replay adds zero.

**Errors and limitations:** Bad manifest, source pin, conflicts or invalid staging shapes reject atomically. Semantic checks are deferred.

**Side effects:** Mutates in-memory declarations only; named inputs are extracted.

**Example:**

```python
assert pdb.add_metadata(pdb.fragment(types=[complete])) == 1
assert pdb.add_metadata(pdb.fragment(types=[complete])) == 0
```


## `workbench.symbols.SymbolIndex.aliases`

workbench.symbols.SymbolIndex.aliasesLook up all records at the supplied public record’s location.

**Signature:** `workbench.symbols.SymbolIndex.aliases(p)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/symbols.py:15](../../workbench/symbols.py#L15)

**Inputs:** p: Public-like object providing segment and offset.

**Returns:** List including the supplied location’s records, potentially including p itself.

**Errors and limitations:** This is address equality, not semantic equivalence.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.aliases(index.find("main")[0]) == index.at(1, 32)
```


## `workbench.generic_edit_plan.ProducerRegistry.assess`

workbench.generic_edit_plan.ProducerRegistry.assessClassify an intent against the declared operation set.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.assess(intent)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:258](../../workbench/generic_edit_plan.py#L258)

**Inputs:** intent: EditIntent.

**Returns:** Mapping with intent_id, kind, status HELD_PRODUCER or HELD_UNPROFILED, write_admitted=False and reason.

**Errors and limitations:** A matching operation is still held; not independent producer admission.

**Side effects:** No IO or mutation.

**Example:**

```python
assert registry.assess(intent)["status"] == "HELD_PRODUCER"
assert not registry.assess(intent)["write_admitted"]
```


## `ctx.pdb.assess_fixture_catalog`

ctx.pdb.assess_fixture_catalogCheck exact GW12 fixed 20-intent fixture catalog and regenerated held plan.

**Signature:** `ctx.pdb.assess_fixture_catalog(source_name, catalog_name, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:218](../../workbench/context.py#L218)

**Inputs:** source_name and catalog_name: archive members; plan: exact recomputed catalog plan, expected_source_sha256: pinned fixture digest.

**Returns:** Status EXACT_SYNTHETIC_20_INTENT_ELIGIBLE, intent_count, catalog_sha256 and profile; writer_admission_via_plan=False.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Read-only.

**Example:**

```python
r = ctx.pdb.assess_fixture_catalog("minimal.pdb", "catalog.json", plan=catalog_plan, expected_source_sha256=pin)
assert r["intent_count"] == 20 and not r["writer_admission_via_plan"]
```


## `workbench.pdb.PDB.assess_fixture_catalog`

workbench.pdb.PDB.assess_fixture_catalogCheck exact GW12 fixed 20-intent fixture catalog and regenerated held plan.

**Signature:** `workbench.pdb.PDB.assess_fixture_catalog(*, plan, catalog, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:95](../../workbench/pdb.py#L95)

**Inputs:** catalog: fixed catalog mapping; plan: exact recomputed catalog plan, expected_source_sha256: pinned fixture digest.

**Returns:** Status EXACT_SYNTHETIC_20_INTENT_ELIGIBLE, intent_count, catalog_sha256 and profile; writer_admission_via_plan=False.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Read-only.

**Example:**

```python
r = db.assess_fixture_catalog(plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["intent_count"] == 20 and not r["writer_admission_via_plan"]
```


## `ctx.pdb.assess_fixture_enum_method`

ctx.pdb.assess_fixture_enum_methodAssess GW11 exact enum and near64 member fixture adapter.

**Signature:** `ctx.pdb.assess_fixture_enum_method(source_name, *, plan, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:427](../../workbench/context.py#L427)

**Inputs:** source_name: archived PDB; plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Fixture eligibility report including plan_sha256 and fixture-only admission fields.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: ctx.pdb.assess_fixture_enum_method("minimal.pdb", plan=plan, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.assess_fixture_enum_method`

workbench.pdb.PDB.assess_fixture_enum_methodAssess GW11 exact enum and near64 member fixture adapter.

**Signature:** `workbench.pdb.PDB.assess_fixture_enum_method(*, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:79](../../workbench/pdb.py#L79)

**Inputs:** plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Fixture eligibility report including plan_sha256 and fixture-only admission fields.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: db.assess_fixture_enum_method(plan=plan, expected_source_sha256=pin))
```


## `ctx.pdb.assess_fixture_indexed_ipi_forward`

ctx.pdb.assess_fixture_indexed_ipi_forwardAssess GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `ctx.pdb.assess_fixture_indexed_ipi_forward(name, *, plan, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:403](../../workbench/context.py#L403)

**Inputs:** source_name: archived PDB; plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Fixture eligibility report including selected_type_indices and explicit_holds.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: ctx.pdb.assess_fixture_indexed_ipi_forward("minimal.pdb", plan=plan, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward`

workbench.pdb.PDB.assess_fixture_indexed_ipi_forwardAssess GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward(*, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:67](../../workbench/pdb.py#L67)

**Inputs:** plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Fixture eligibility report including selected_type_indices and explicit_holds.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: db.assess_fixture_indexed_ipi_forward(plan=plan, expected_source_sha256=pin))
```


## `ctx.pdb.assess_namespace_replacement`

ctx.pdb.assess_namespace_replacementAssess fixed-slot indexed TPI namespace replacement.

**Signature:** `ctx.pdb.assess_namespace_replacement(source_name, graph_name, mapping, *, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:779](../../workbench/context.py#L779)

**Inputs:** source_name and graph_name: archived PDB and TPI stream; mapping: bijection fresh integer TypeIndex to original integer TypeIndex; evidence: source, abi, mapping strings and indices mapping for changed records.

**Returns:** status ready with mapping, changed_indices and stream roles, or held with holds reasons.

**Errors and limitations:** Requires every slot, matching kind/name/size/forward identity, supported leaf references and per-changed-index evidence. Example uses empty map as negative control.

**Side effects:** Read-only, no publication.

**Example:**

```python
r = ctx.pdb.assess_namespace_replacement("minimal.pdb", "graph.tpi", {}, evidence=ns_evidence)
assert r["status"] == "held"
```


## `workbench.pdb.assess_namespace_replacement`

workbench.pdb.assess_namespace_replacementAssess fixed-slot indexed TPI namespace replacement.

**Signature:** `workbench.pdb.assess_namespace_replacement(source, graph_tpi, mapping, *, evidence)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:836](../../workbench/pdb.py#L836)

**Inputs:** source: PDB path; graph_tpi: bytes, TPI path or object with tpi_bytes; mapping: bijection fresh integer TypeIndex to original integer TypeIndex; evidence: source, abi, mapping strings and indices mapping for changed records.

**Returns:** status ready with mapping, changed_indices and stream roles, or held with holds reasons.

**Errors and limitations:** Requires every slot, matching kind/name/size/forward identity, supported leaf references and per-changed-index evidence. Example uses empty map as negative control.

**Side effects:** Read-only, no publication.

**Example:**

```python
r = pdb.assess_namespace_replacement(source, graph, {}, evidence=ns_evidence)
assert r["status"] == "held"
```


## `workbench.symbols.SymbolIndex.at`

workbench.symbols.SymbolIndex.atFind all public records at one section-relative location.

**Signature:** `workbench.symbols.SymbolIndex.at(segment, offset)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/symbols.py:13](../../workbench/symbols.py#L13)

**Inputs:** segment: section number; offset: offset in that section.

**Returns:** List of records, empty if none.

**Errors and limitations:** No section bounds or RVA validation.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.at(1, 32)[0].name == "main"
```


## `ctx.pdb.check_reference_transaction`

ctx.pdb.check_reference_transactionAudit proposed index mappings, stream rebuild declarations and draft assignments against observed graph impact. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.check_reference_transaction(name, snapshot, changes, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:498](../../workbench/context.py#L498)

**Inputs:** Input member name first; snapshot and changes as for plan_reference_change; index_maps=None or mapping of tpi/ipi to canonical decimal-string original indices and integer destination indices; stream_rebuilds=None or decimal-string stream IDs mapped to rebuild/preserve; draft_assignments=None or draft IDs mapped to planned slots; max_nodes=50000, max_edges=200000.

**Returns:** Dict: declarations_cover_observed_impact, required/declared/missing index slots and stream rebuilds, index_collisions, draft_assignments/missing_draft_assignments, local_declaration_blockers, independent_proof_barriers, required_followup_validation and false serializer_eligible/write_authorized/atomic_commit_verified.

**Errors and limitations:** Malformed declarations raise PdbError. Missing declarations and collisions with unchanged original indices produce blockers. Even complete declared coverage is not proof of actual serialized bytes or rollback. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.check_reference_transaction("minimal.pdb", snapshot, changes)
assert not r["serializer_eligible"] and not r["write_authorized"]
```


## `workbench.pdb.PDB.check_reference_transaction`

workbench.pdb.PDB.check_reference_transactionAudit proposed index mappings, stream rebuild declarations and draft assignments against observed graph impact.

**Signature:** `workbench.pdb.PDB.check_reference_transaction(snapshot, changes, *, index_maps=None, stream_rebuilds=None, draft_assignments=None, max_nodes=50000, max_edges=200000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:348](../../workbench/pdb.py#L348)

**Inputs:** snapshot and changes as for plan_reference_change; index_maps=None or mapping of tpi/ipi to canonical decimal-string original indices and integer destination indices; stream_rebuilds=None or decimal-string stream IDs mapped to rebuild/preserve; draft_assignments=None or draft IDs mapped to planned slots; max_nodes=50000, max_edges=200000.

**Returns:** Dict: declarations_cover_observed_impact, required/declared/missing index slots and stream rebuilds, index_collisions, draft_assignments/missing_draft_assignments, local_declaration_blockers, independent_proof_barriers, required_followup_validation and false serializer_eligible/write_authorized/atomic_commit_verified.

**Errors and limitations:** Malformed declarations raise PdbError. Missing declarations and collisions with unchanged original indices produce blockers. Even complete declared coverage is not proof of actual serialized bytes or rollback.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.check_reference_transaction(snapshot, changes)
assert not r["serializer_eligible"] and not r["write_authorized"]
```


## `workbench.msf.clone_with_replacements`

workbench.msf.clone_with_replacementsClone an MSF container, replacing selected logical streams and streaming the rest.

**Signature:** `workbench.msf.clone_with_replacements(source, output, replacements=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:282](../../workbench/msf.py#L282)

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


## `workbench.msf.MSF.close`

workbench.msf.MSF.closeClose the MSF input file.

**Signature:** `workbench.msf.MSF.close()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:145](../../workbench/msf.py#L145)

**Inputs:** No additional arguments.

**Returns:** None.

**Errors and limitations:** Do not perform subsequent stream reads on the closed handle.

**Side effects:** Closes a read-only file handle.

**Example:**

```python
container = MSF(source)
container.close()
```


## `workbench.pdb.PDB.close`

workbench.pdb.PDB.closeRelease the underlying MSF file handle.

**Signature:** `workbench.pdb.PDB.close()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:533](../../workbench/pdb.py#L533)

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

workbench.pdb.PDB.compare_candidate_complete_udt_correctionIndependently compare the original PDB with a candidate for same-index scalar corrections to one complete UDT.

**Signature:** `workbench.pdb.PDB.compare_candidate_complete_udt_correction(candidate, *, type_index, name, corrections)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:565](../../workbench/pdb.py#L565)

**Inputs:** candidate: separate PDB path; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded).

**Returns:** Dict: source/candidate SHA-256, type_index, fieldlist_index, corrected_members, changed_logical_streams, exact_record_byte_differential, source_type_indices_preserved, source_geometry_preserved and unrelated_logical_streams_byte_identical; native_abi_certified false.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_complete_udt_correction(correction_candidate, **correction_args)
assert r["corrected_members"] == 2 and r["exact_record_byte_differential"]
```


## `ctx.pdb.compare_candidate_dependency_batch`

ctx.pdb.compare_candidate_dependency_batchRead back an append-only dependency batch using independent exact native record checks. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_dependency_batch(source_name, candidate_name, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1100](../../workbench/context.py#L1100)

**Inputs:** source_name and candidate_name: immutable input archive members; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types. expected_indices and expected_pointers: exact name-to-index maps for all structures and referenced pointer targets; expected_enums: exact enum map when present; expected_source_udts: optional exact index-to-provenance mapping.

**Returns:** Dict: status=verified_append_only_dependent_type_batch, hashes, appended_records, array/bitfield/enum counts, source type indices, changed streams and exact record/reference verification flags.

**Errors and limitations:** PdbError for incorrect declarations or index inventories, changed historical records, unexpected new records, invalid native layouts or mismatching provenance. No native ABI or general write authorization.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_dependency_batch("minimal.pdb", "batch.pdb", structures=structures, expected_indices=batch_report["new_type_indices"], expected_pointers=batch_report["pointer_type_indices"])
assert r["appended_records"] == 6 and r["exact_member_and_pointer_references"]
```


## `workbench.pdb.PDB.compare_candidate_dependency_batch`

workbench.pdb.PDB.compare_candidate_dependency_batchRead back an append-only dependency batch using independent exact native record checks.

**Signature:** `workbench.pdb.PDB.compare_candidate_dependency_batch(candidate, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:803](../../workbench/pdb.py#L803)

**Inputs:** candidate: filesystem path; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types. expected_indices and expected_pointers: exact name-to-index maps for all structures and referenced pointer targets; expected_enums: exact enum map when present; expected_source_udts: optional exact index-to-provenance mapping.

**Returns:** Dict: status=verified_append_only_dependent_type_batch, hashes, appended_records, array/bitfield/enum counts, source type indices, changed streams and exact record/reference verification flags.

**Errors and limitations:** PdbError for incorrect declarations or index inventories, changed historical records, unexpected new records, invalid native layouts or mismatching provenance. No native ABI or general write authorization.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = db.compare_candidate_dependency_batch(batch_candidate, structures=structures, expected_indices=batch_report["new_type_indices"], expected_pointers=batch_report["pointer_type_indices"])
assert r["appended_records"] == 6 and r["exact_member_and_pointer_references"]
```


## `ctx.pdb.compare_candidate_direct_procedure_type_patch`

ctx.pdb.compare_candidate_direct_procedure_type_patchIndependently verify the declared saved-record differential for: Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record.

**Signature:** `ctx.pdb.compare_candidate_direct_procedure_type_patch(source_name, candidate_name, *, name, section, offset, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:618](../../workbench/context.py#L618)

**Inputs:** source_name and candidate_name: input archive PDB members. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, type_index, source_type_slot_byte_offset and exact changed-stream proof.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_direct_procedure_type_patch("direct-source.pdb", "direct-candidate.pdb", **checks['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```


## `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch`

workbench.pdb.PDB.compare_candidate_direct_procedure_type_patchIndependently verify the declared saved-record differential for: Fill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record.

**Signature:** `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch(candidate, *, name, section, offset, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:413](../../workbench/pdb.py#L413)

**Inputs:** candidate: separate PDB path. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, type_index, source_type_slot_byte_offset and exact changed-stream proof.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['direct'].compare_candidate_direct_procedure_type_patch(candidates['direct'], **checks['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```


## `ctx.pdb.compare_candidate_enum_forward_completion`

ctx.pdb.compare_candidate_enum_forward_completionIndependently verify one same-index enum completion and its exact ordered enumerators. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_enum_forward_completion(source_name, candidate_name, *, type_index, enumerators, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:590](../../workbench/context.py#L590)

**Inputs:** source_name and candidate_name: immutable input archive members; type_index: original enum index; enumerators: caller supplied nonempty list/tuple of up to 65535 distinct (name, integer) pairs; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_operation_differential, scope=ONE_SAME_INDEX_ENUM_FORWARD, hashes, completed_type_index, enum_name, underlying and field-list indices, enumerator count, preserved historical records and holds.

**Errors and limitations:** PdbError for wrong values/order, changed underlying type or identity, invalid appended field list, unexpected logical stream changes or budget. Does not certify original source semantics.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_enum_forward_completion("forwards.pdb", "enum.pdb", type_index=enum_index, enumerators=enum_args["enumerators"])
assert r["enumerator_count"] == 2 and r["completed_type_index"] == enum_index
```


## `workbench.pdb.PDB.compare_candidate_enum_forward_completion`

workbench.pdb.PDB.compare_candidate_enum_forward_completionIndependently verify one same-index enum completion and its exact ordered enumerators.

**Signature:** `workbench.pdb.PDB.compare_candidate_enum_forward_completion(candidate, *, type_index, enumerators, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:397](../../workbench/pdb.py#L397)

**Inputs:** candidate: filesystem path; type_index: original enum index; enumerators: caller supplied nonempty list/tuple of up to 65535 distinct (name, integer) pairs; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_operation_differential, scope=ONE_SAME_INDEX_ENUM_FORWARD, hashes, completed_type_index, enum_name, underlying and field-list indices, enumerator count, preserved historical records and holds.

**Errors and limitations:** PdbError for wrong values/order, changed underlying type or identity, invalid appended field list, unexpected logical stream changes or budget. Does not certify original source semantics.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = forward_db.compare_candidate_enum_forward_completion(enum_candidate, type_index=enum_index, enumerators=enum_args["enumerators"])
assert r["enumerator_count"] == 2 and r["completed_type_index"] == enum_index
```


## `ctx.pdb.compare_candidate_forward_completion`

ctx.pdb.compare_candidate_forward_completionCompare a same-index UDT forward completion with the original independently of the writer. Task archive wrapper.

**Signature:** `ctx.pdb.compare_candidate_forward_completion(source_name, candidate_name, *, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:575](../../workbench/context.py#L575)

**Inputs:** source_name and candidate_name: immutable input archive members; type_index: original forward index; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_forward_completion_differential, completed identity, native_size_declared, TPI counts, appended and preserved record counts, hash mode, changed streams and explicit holds.

**Errors and limitations:** PdbError for changed original identity/properties/unique name, invalid completion, unexpected stream changes or resource limits. Structural check does not independently certify field layout or full cross-stream reference closure.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_forward_completion("forwards.pdb", "udt.pdb", type_index=udt_index)
assert r["same_index_identity_preserved"] and not r["native_layout_verified"]
```


## `workbench.pdb.PDB.compare_candidate_forward_completion`

workbench.pdb.PDB.compare_candidate_forward_completionCompare a same-index UDT forward completion with the original independently of the writer.

**Signature:** `workbench.pdb.PDB.compare_candidate_forward_completion(candidate, *, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:385](../../workbench/pdb.py#L385)

**Inputs:** candidate: filesystem path; type_index: original forward index; Optional limits: max_streams=4096, max_type_bytes=64 MiB, max_records=200000, max_total_bytes=512 MiB.

**Returns:** Dict: status=validated_forward_completion_differential, completed identity, native_size_declared, TPI counts, appended and preserved record counts, hash mode, changed streams and explicit holds.

**Errors and limitations:** PdbError for changed original identity/properties/unique name, invalid completion, unexpected stream changes or resource limits. Structural check does not independently certify field layout or full cross-stream reference closure.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = forward_db.compare_candidate_forward_completion(udt_candidate, type_index=udt_index)
assert r["same_index_identity_preserved"] and not r["native_layout_verified"]
```


## `ctx.pdb.compare_candidate_heterogeneous_member_batch`

ctx.pdb.compare_candidate_heterogeneous_member_batchIndependently verify the declared saved-record differential for: Associate one to four existing publics with independently declared nonstatic near64 member methods.

**Signature:** `ctx.pdb.compare_candidate_heterogeneous_member_batch(source_name, candidate_name, *, associations)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:661](../../workbench/context.py#L661)

**Inputs:** source_name: original archive member; candidate_name: input archive member if present, otherwise task output. associations: original rows augmented by each exact appended type_index, preserving owner, receiver and signature expectations.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and method_count, association_count, candidate/source type counts, every_method_owner_and_receiver_independently_decoded.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_heterogeneous_member_batch("member-source.pdb", "member-candidate.pdb", **checks['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```


## `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch`

workbench.pdb.PDB.compare_candidate_heterogeneous_member_batchIndependently verify the declared saved-record differential for: Associate one to four existing publics with independently declared nonstatic near64 member methods.

**Signature:** `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch(candidate, *, associations)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:437](../../workbench/pdb.py#L437)

**Inputs:** candidate: separate PDB path. associations: original rows augmented by each exact appended type_index, preserving owner, receiver and signature expectations.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and method_count, association_count, candidate/source type counts, every_method_owner_and_receiver_independently_decoded.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['member'].compare_candidate_heterogeneous_member_batch(candidates['member'], **checks['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```


## `ctx.pdb.compare_candidate_member_type_retarget`

ctx.pdb.compare_candidate_member_type_retargetIndependently compare the original PDB with a candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `ctx.pdb.compare_candidate_member_type_retarget(source_name, candidate_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:810](../../workbench/context.py#L810)

**Inputs:** source_name and candidate_name: immutable archive members; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: exact_member_type_slot_retarget_verified, hashes, changed streams, exact_member_slot_verified, all_other_streams_preserved, tpi_indices_and_record_lengths_preserved and indexed_hash_slot_verified; no ABI or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = ctx.pdb.compare_candidate_member_type_retarget("staged.pdb", "member.pdb", **member_args)
assert r["exact_member_slot_verified"] and r["tpi_indices_and_record_lengths_preserved"]
```


## `workbench.pdb.PDB.compare_candidate_member_type_retarget`

workbench.pdb.PDB.compare_candidate_member_type_retargetIndependently compare the original PDB with a candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `workbench.pdb.PDB.compare_candidate_member_type_retarget(candidate, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:549](../../workbench/pdb.py#L549)

**Inputs:** candidate: separate PDB path; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: exact_member_type_slot_retarget_verified, hashes, changed streams, exact_member_slot_verified, all_other_streams_preserved, tpi_indices_and_record_lengths_preserved and indexed_hash_slot_verified; no ABI or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_member_type_retarget(member_candidate, **member_args)
assert r["exact_member_slot_verified"] and r["tpi_indices_and_record_lengths_preserved"]
```


## `ctx.pdb.compare_candidate_pointer_referent_retarget`

ctx.pdb.compare_candidate_pointer_referent_retargetIndependently compare the original PDB with a candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `ctx.pdb.compare_candidate_pointer_referent_retarget(source_name, candidate_name, *, pointer_index, old_target_index, new_target_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:749](../../workbench/context.py#L749)

**Inputs:** source_name and candidate_name: immutable archive members; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: validated_exact_pointer_referent_differential, pointer_type_index, original/candidate_referent_index, original_type_record_count, hashes, changed streams, hash_stream_index, exact_single_four_byte_type_slot_rewrite, tpi_hash_slot_rebuilt and no_type_index_relocation; no native semantic or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = ctx.pdb.compare_candidate_pointer_referent_retarget("staged.pdb", "pointer.pdb", **pointer_args)
assert r["exact_single_four_byte_type_slot_rewrite"] and r["no_type_index_relocation"]
```


## `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget`

workbench.pdb.PDB.compare_candidate_pointer_referent_retargetIndependently compare the original PDB with a candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget(candidate, *, pointer_index, old_target_index, new_target_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:492](../../workbench/pdb.py#L492)

**Inputs:** candidate: separate PDB path; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. Optional max_streams=4096, max_total_bytes=512 MiB.

**Returns:** Dict: validated_exact_pointer_referent_differential, pointer_type_index, original/candidate_referent_index, original_type_record_count, hashes, changed streams, hash_stream_index, exact_single_four_byte_type_slot_rewrite, tpi_hash_slot_rebuilt and no_type_index_relocation; no native semantic or promotion approval.

**Errors and limitations:** PdbError on inconsistent declarations, unexpected changes, unsupported record shapes or exceeded read budgets; filesystem errors may propagate. Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Read-only; compares logical streams and declared changes. Does not publish or edit either PDB.

**Example:**

```python
r = db.compare_candidate_pointer_referent_retarget(pointer_candidate, **pointer_args)
assert r["exact_single_four_byte_type_slot_rewrite"] and r["no_type_index_relocation"]
```


## `ctx.pdb.compare_candidate_procedure_association`

ctx.pdb.compare_candidate_procedure_associationIndependently compare one canonical public-to-module procedure/S_PROCREF association staged using Editor.

**Signature:** `ctx.pdb.compare_candidate_procedure_association(source_name, candidate_name, *, name, section, offset, module_index, type_index, length, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:581](../../workbench/context.py#L581)

**Inputs:** source_name and candidate_name: archived PDB members; name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. module_index: zero-based owning module; type_index: appended procedure index; length: positive exact extent. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed logical streams and exact appended procedure/reference observations.

**Errors and limitations:** PdbError on noncanonical module/index geometry, wrong type, identity or stream differential. The integrated shared-signature batch writer requires at least two rows; use the documented Editor association for a single row. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication.

**Example:**

```python
r = ctx.pdb.compare_candidate_procedure_association("batch-source.pdb", "single-candidate.pdb", **checks["single"])
assert r["candidate_sha256"] == file_sha256(candidates["single"])
```


## `workbench.pdb.PDB.compare_candidate_procedure_association`

workbench.pdb.PDB.compare_candidate_procedure_associationIndependently compare one canonical public-to-module procedure/S_PROCREF association staged using Editor.

**Signature:** `workbench.pdb.PDB.compare_candidate_procedure_association(candidate, *, name, section, offset, module_index, type_index, length, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:390](../../workbench/pdb.py#L390)

**Inputs:** candidate: separate path; name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. module_index: zero-based owning module; type_index: appended procedure index; length: positive exact extent. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed logical streams and exact appended procedure/reference observations.

**Errors and limitations:** PdbError on noncanonical module/index geometry, wrong type, identity or stream differential. The integrated shared-signature batch writer requires at least two rows; use the documented Editor association for a single row. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication.

**Example:**

```python
r = dbs["single"].compare_candidate_procedure_association(candidates["single"], **checks["single"])
assert r["candidate_sha256"] == file_sha256(candidates["single"])
```


## `ctx.pdb.compare_candidate_procedure_batch_association`

ctx.pdb.compare_candidate_procedure_batch_associationIndependently verify the declared saved-record differential for: Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature.

**Signature:** `ctx.pdb.compare_candidate_procedure_batch_association(source_name, candidate_name, *, associations, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:670](../../workbench/context.py#L670)

**Inputs:** source_name and candidate_name: input archive PDB members. associations: rows with name, section, offset, module_index, length, appended type_index; comparison allows 1–256 rows. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and source/candidate type counts, module streams, wire module numbers, new reference observations and exact stream differential.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_procedure_batch_association("batch-source.pdb", "batch-candidate.pdb", **checks['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```


## `workbench.pdb.PDB.compare_candidate_procedure_batch_association`

workbench.pdb.PDB.compare_candidate_procedure_batch_associationIndependently verify the declared saved-record differential for: Associate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature.

**Signature:** `workbench.pdb.PDB.compare_candidate_procedure_batch_association(candidate, *, associations, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:442](../../workbench/pdb.py#L442)

**Inputs:** candidate: separate PDB path. associations: rows with name, section, offset, module_index, length, appended type_index; comparison allows 1–256 rows. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and source/candidate type counts, module streams, wire module numbers, new reference observations and exact stream differential.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['batch'].compare_candidate_procedure_batch_association(candidates['batch'], **checks['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```


## `ctx.pdb.compare_candidate_producer_module_slot_batch`

ctx.pdb.compare_candidate_producer_module_slot_batchIndependently verify the declared saved-record differential for: Fill two to four existing zero module procedure slots with one shared primitive signature.

**Signature:** `ctx.pdb.compare_candidate_producer_module_slot_batch(source_name, candidate_name, *, associations, type_index, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:695](../../workbench/context.py#L695)

**Inputs:** source_name and candidate_name: input archive PDB members. associations: two to four exact dictionaries with name, section, offset, module_index, reference_offset (no evidence field); type_index: shared appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and public_anchor_count, module_streams, exact_module_byte_oracle_passed, original_GSI_PSI_DBI_IPI_C13_preserved.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_producer_module_slot_batch("slots-source.pdb", "slots-candidate.pdb", **checks['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```


## `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch`

workbench.pdb.PDB.compare_candidate_producer_module_slot_batchIndependently verify the declared saved-record differential for: Fill two to four existing zero module procedure slots with one shared primitive signature.

**Signature:** `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch(candidate, *, associations, type_index, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:457](../../workbench/pdb.py#L457)

**Inputs:** candidate: separate PDB path. associations: two to four exact dictionaries with name, section, offset, module_index, reference_offset (no evidence field); type_index: shared appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and public_anchor_count, module_streams, exact_module_byte_oracle_passed, original_GSI_PSI_DBI_IPI_C13_preserved.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['slots'].compare_candidate_producer_module_slot_batch(candidates['slots'], **checks['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```


## `ctx.pdb.compare_candidate_producer_module_type_slot`

ctx.pdb.compare_candidate_producer_module_type_slotIndependently verify the declared saved-record differential for: Fill one existing zero procedure type slot in an original S_PROCREF-backed module.

**Signature:** `ctx.pdb.compare_candidate_producer_module_type_slot(source_name, candidate_name, *, name, section, offset, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:721](../../workbench/context.py#L721)

**Inputs:** source_name and candidate_name: input archive PDB members. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, module_stream, module_type_slot_offset and producer preservation flags.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_producer_module_type_slot("slot-source.pdb", "slot-candidate.pdb", **checks['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```


## `workbench.pdb.PDB.compare_candidate_producer_module_type_slot`

workbench.pdb.PDB.compare_candidate_producer_module_type_slotIndependently verify the declared saved-record differential for: Fill one existing zero procedure type slot in an original S_PROCREF-backed module.

**Signature:** `workbench.pdb.PDB.compare_candidate_producer_module_type_slot(candidate, *, name, section, offset, type_index, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:474](../../workbench/pdb.py#L474)

**Inputs:** candidate: separate PDB path. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. type_index: appended procedure index. Optional comparison budgets max_streams=4096, max_type_bytes=64 MiB, max_records=200000 and max_total_bytes=512 MiB. 

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and procedure_identity, module_stream, module_type_slot_offset and producer preservation flags.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['slot'].compare_candidate_producer_module_type_slot(candidates['slot'], **checks['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```


## `ctx.pdb.compare_candidate_public_symbol_append`

ctx.pdb.compare_candidate_public_symbol_appendIndependently verify the declared saved-record differential for: Append public names and update the PSI in the admitted small synthetic canonical producer.

**Signature:** `ctx.pdb.compare_candidate_public_symbol_append(source_name, candidate_name, *, symbols, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:359](../../workbench/context.py#L359)

**Inputs:** source_name: original archive member; candidate_name: input archive member if present, otherwise task output. symbols: same exact expected rows; expected_source_sha256: optional original digest.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and candidate_publics, source/candidate SHA-256, changed logical streams, PSI validation.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = ctx.pdb.compare_candidate_public_symbol_append("public-source.pdb", "public-candidate.pdb", **checks['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```


## `workbench.pdb.PDB.compare_candidate_public_symbol_append`

workbench.pdb.PDB.compare_candidate_public_symbol_appendIndependently verify the declared saved-record differential for: Append public names and update the PSI in the admitted small synthetic canonical producer.

**Signature:** `workbench.pdb.PDB.compare_candidate_public_symbol_append(candidate, *, symbols, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:290](../../workbench/pdb.py#L290)

**Inputs:** candidate: separate PDB path. symbols: same exact expected rows; expected_source_sha256: optional original digest.

**Returns:** Dictionary with source/candidate SHA-256, changed_logical_streams and candidate_publics, source/candidate SHA-256, changed logical streams, PSI validation.

**Errors and limitations:** PdbError on unexpected type/symbol records, source/candidate identity, stream contents or declared expectations. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['public'].compare_candidate_public_symbol_append(candidates['public'], **checks['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```


## `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch`

ctx.pdb.compare_candidate_synthetic_ipi_forward_batchIndependently compare a saved synthetic indexed IPI forward candidate.

**Signature:** `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch(source_name, candidate_name, *, targets, producer_profile, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:391](../../workbench/context.py#L391)

**Inputs:** source_name and candidate_name: archive input or candidate output; targets and producer_profile: same exact declarations as writer; expected_source_sha256: original pin.

**Returns:** Differential report including converted_type_indices, changed_logical_streams, IPI source-line targets and candidate_sha256.

**Errors and limitations:** PdbError for invalid profile, incorrect bytes, hash/offset geometry or source pin. Public example deliberately supplies the same source/candidate and invalid declarations; the same-file check rejects first.

**Side effects:** Read-only.

**Example:**

```python
reject(lambda: ctx.pdb.compare_candidate_synthetic_ipi_forward_batch("minimal.pdb", "minimal.pdb", targets=[], producer_profile={}, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch`

workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batchIndependently compare a saved synthetic indexed IPI forward candidate.

**Signature:** `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch(candidate, *, expected_source_sha256, targets, producer_profile)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:310](../../workbench/pdb.py#L310)

**Inputs:** candidate: separate PDB path; targets and producer_profile: same exact declarations as writer; expected_source_sha256: original pin.

**Returns:** Differential report including converted_type_indices, changed_logical_streams, IPI source-line targets and candidate_sha256.

**Errors and limitations:** PdbError for invalid profile, incorrect bytes, hash/offset geometry or source pin. Public example deliberately supplies the same source/candidate and invalid declarations; the same-file check rejects first.

**Side effects:** Read-only.

**Example:**

```python
reject(lambda: db.compare_candidate_synthetic_ipi_forward_batch(source, targets=[], producer_profile={}, expected_source_sha256=pin))
```


## `ctx.pdb.compare_candidate_tpi_append`

ctx.pdb.compare_candidate_tpi_appendCompare two immutable input members with the append-only differential.

**Signature:** `ctx.pdb.compare_candidate_tpi_append(source_name, candidate_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:569](../../workbench/context.py#L569)

**Inputs:** source_name and candidate_name: input archive member names, not generated output paths; require_changes=True requires at least one appended record; max_streams=4096, max_type_bytes=64 MiB, max_records=200000. Source and candidate must be distinct paths.

**Returns:** Dict: status=validated_tpi_append_differential, source/candidate hashes, logical_stream_count, changed_logical_streams (stream ID, sizes and hashes), preserved_logical_stream_count, historical_tpi_records_byte_identical (count), appended_tpi_records, source/candidate TPI end indices, tpi_hash_mode and verification/hold flags.

**Errors and limitations:** PdbError on unsupported MSF/TPI geometry, removed or altered original records, changed identity, unexpected stream differences, stale content, bad newly authored hashes, or missing appends when required. Rechecks original hashes without replacing historical producer buckets. Does not verify native type semantics or importer display.

**Side effects:** Read-only; extracts both input members if needed.

**Example:**

```python
r = ctx.pdb.compare_candidate_tpi_append("minimal.pdb", "scalar.pdb")
assert r["appended_tpi_records"] == 2
```


## `workbench.pdb.PDB.compare_candidate_tpi_append`

workbench.pdb.PDB.compare_candidate_tpi_appendIndependently compare the original PDB against an append-only TPI candidate.

**Signature:** `workbench.pdb.PDB.compare_candidate_tpi_append(candidate, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:380](../../workbench/pdb.py#L380)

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

workbench.pdb.PDB.compare_candidate_tpi_typed_appendVerify exact appended member names, offsets, type indices and original UDT provenance using a separate reader.

**Signature:** `workbench.pdb.PDB.compare_candidate_tpi_typed_append(candidate, *, name, size, fields, expected_new_index, expected_source_udts)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:776](../../workbench/pdb.py#L776)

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

workbench.pdb.PDB.compare_candidate_typed_vmt_batchIndependently verify the exact appended VMT pointer, member field-list and UDT record bytes.

**Signature:** `workbench.pdb.PDB.compare_candidate_typed_vmt_batch(candidate, *, tables, expected_indices)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:763](../../workbench/pdb.py#L763)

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

workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chainIndependently verify the exact declared record differential for: Grow one child, exactly two parents and one grandparent.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chain(candidate, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:717](../../workbench/pdb.py#L717)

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

workbench.pdb.PDB.compare_candidate_udt_byvalue_chainIndependently verify the exact declared record differential for: Grow a terminal three-owner by-value chain.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_chain(candidate, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:665](../../workbench/pdb.py#L665)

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

workbench.pdb.PDB.compare_candidate_udt_byvalue_fanoutIndependently verify the exact declared record differential for: Grow one child and two to four terminal by-value parents.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_fanout(candidate, *, child_index, child_name, parents, new_field)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:638](../../workbench/pdb.py#L638)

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

workbench.pdb.PDB.compare_candidate_udt_byvalue_growthIndependently verify the exact declared record differential for: Grow a child and one terminal by-value parent.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_byvalue_growth(candidate, *, child_index, child_name, parent_index, parent_name, new_field, child_forward_index=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:613](../../workbench/pdb.py#L613)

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

workbench.pdb.PDB.compare_candidate_udt_member_renameIndependently compare the original PDB with a candidate for same-index variable-length member renaming.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_member_rename(candidate, *, type_index, name, renames)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:579](../../workbench/pdb.py#L579)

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

workbench.pdb.PDB.compare_candidate_udt_member_splitIndependently verify the exact declared record differential for: Split one scalar member into exactly two contiguous scalar members without resizing the owner.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_member_split(candidate, *, type_index, name, split)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:751](../../workbench/pdb.py#L751)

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

workbench.pdb.PDB.compare_candidate_udt_tail_growthIndependently verify the exact declared record differential for: Append one scalar at the end of one complete UDT.

**Signature:** `workbench.pdb.PDB.compare_candidate_udt_tail_growth(candidate, *, type_index, name, new_field)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:736](../../workbench/pdb.py#L736)

**Inputs:** candidate: separate PDB path; type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. 

**Returns:** Dictionary: source/candidate SHA-256 and changed logical streams; original_size and candidate_size; old/new member count, historical indices and unrelated stream flags.

**Errors and limitations:** PdbError on unexpected record bytes, hash/sparse data, unsupported shapes, identities or unrelated streams. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate publication or source edits.

**Example:**

```python
r = dbs['tail'].compare_candidate_udt_tail_growth(candidates['tail'], **args['tail'])
assert r["candidate_sha256"] == file_sha256(candidates['tail'])
```


## `ctx.pdb.coordinate_udt_dependency_dag_candidate`

ctx.pdb.coordinate_udt_dependency_dag_candidateCoordinate a disposable candidate by delegating exactly one admitted historical topology to its original writer and independent differential.

**Signature:** `ctx.pdb.coordinate_udt_dependency_dag_candidate(source_name, output_name, *, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:958](../../workbench/context.py#L958)

**Inputs:** source_name: archive PDB member; expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). output_name: new safe .pdb member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. evidence: exact profile-specific evidence mapping required by the corresponding original writer.

**Returns:** Dictionary: status experimental_dag_delegated_disposable_candidate, profile, source/candidate SHA-256, changed_logical_streams, topological_owner_indices, original/candidate_owner_sizes, delegated_original_operation and independent_raw_stream_oracle.

**Errors and limitations:** PdbError for held plan, wrong evidence, stale source or disagreement between original writer, oracle and planned owner sizes; no arbitrary graph writer or forward-alias path. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Stages candidate privately and atomically publishes only after all checks; absent output required.

**Example:**

```python
r = ctx.pdb.coordinate_udt_dependency_dag_candidate("branch_chain-source.pdb", "branch_chain-dag-task.pdb", evidence=evidence["branch_chain"], **dag["branch_chain"])
assert r["independent_raw_stream_oracle"] and not r["native_abi_certified"]
```


## `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate`

workbench.pdb.PDB.coordinate_udt_dependency_dag_candidateCoordinate a disposable candidate by delegating exactly one admitted historical topology to its original writer and independent differential.

**Signature:** `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate(output, *, expected_source_sha256, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:685](../../workbench/pdb.py#L685)

**Inputs:** expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). output: absent distinct path; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. evidence: exact profile-specific evidence mapping required by the corresponding original writer.

**Returns:** Dictionary: status experimental_dag_delegated_disposable_candidate, profile, source/candidate SHA-256, changed_logical_streams, topological_owner_indices, original/candidate_owner_sizes, delegated_original_operation and independent_raw_stream_oracle.

**Errors and limitations:** PdbError for held plan, wrong evidence, stale source or disagreement between original writer, oracle and planned owner sizes; no arbitrary graph writer or forward-alias path. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Stages candidate privately and atomically publishes only after all checks; absent output required.

**Example:**

```python
r = dbs['branch_chain'].coordinate_udt_dependency_dag_candidate(root / "branch_chain-dag-direct.pdb", expected_source_sha256=pins["branch_chain"], evidence=evidence["branch_chain"], **dag["branch_chain"])
assert r["independent_raw_stream_oracle"] and not r["native_abi_certified"]
```


## `ctx.pdb.create`

ctx.pdb.create**Signature:** `ctx.pdb.create(source, *, detached_identity=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:184](../../workbench/context.py#L184)

**Inputs:** Source archive member or absolute PE path; explicit detached identity only for qualified no-RSDS x64.

**Returns:** Empty `PDBBuilder` bound to this task.

**Errors and limitations:** Invalid source identity or unsupported architecture rejects. No native records yet.

**Side effects:** Reads/extracts source; no PDB output.

**Example:**

```python
pdb = ctx.pdb.create('minimal.exe')
assert pdb.snapshot()['schema'] == 'workbench.pdb.metadata.v1'
```


## `workbench.pdb.PDB.dbi`

workbench.pdb.PDB.dbiRead the fixed DBI header and its global, public and symbol stream numbers.

**Signature:** `workbench.pdb.PDB.dbi()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:140](../../workbench/pdb.py#L140)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, age, global_stream, public_stream, symbol_stream.

**Errors and limitations:** Missing/short DBI or unsupported signature raises PdbError; 0xffff can mean no stream. Does not parse module descriptors or verify the indexes.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.dbi()["symbol_stream"] < db.info()["stream_count"]
```


## `ctx.pdb.edit`

ctx.pdb.editOpen a conservative candidate Editor for a task input PDB. Prefer the narrower integration methods when their contracts fit.

**Signature:** `ctx.pdb.edit(name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:773](../../workbench/context.py#L773)

**Inputs:** name: relative input archive member or absolute filesystem path (trusted task only).

**Returns:** workbench.editing.Editor object with staging methods and save(); see the Types reference.

**Errors and limitations:** WorkbenchError in research mode; PdbError on unsupported source geometry; input or filesystem errors may propagate. The returned editor is not a general transaction or ABI verifier.

**Side effects:** Opening does not change the source. Edits are staged in memory; explicit save writes a candidate and can overwrite an unrelated output path, so use a new disposable path.

**Example:**

```python
editor = ctx.pdb.edit("minimal.pdb")
assert editor.next_index == db.tpi()["end_index"]
```


## `workbench.pdb.edit`

workbench.pdb.editCreate a conservative candidate Editor for an existing PDB.

**Signature:** `workbench.pdb.edit(source)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:818](../../workbench/pdb.py#L818)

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

workbench.pdb.edit_capabilitiesReport the conservative Editor capability set.

**Signature:** `workbench.pdb.edit_capabilities(source)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:822](../../workbench/pdb.py#L822)

**Inputs:** source: PDB path.

**Returns:** Dictionary status, candidate_only, supported features and holds; indexed sources include hash_stream.

**Errors and limitations:** Unsupported PdbError converted to status unsupported; other IO failures may propagate. Flags are not per-operation admission.

**Side effects:** Read-only.

**Example:**

```python
r = pdb.edit_capabilities(source)
assert r["status"] == "supported" and r["candidate_only"] and not r["ipi_remapping"]
```


## `workbench.generic_edit_plan.EditIntent`

workbench.generic_edit_plan.EditIntentImmutable typed intent, holding canonical JSON bytes.

**Signature:** `workbench.generic_edit_plan.EditIntent (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:190](../../workbench/generic_edit_plan.py#L190)

**Constructor:** dataclass fields.

**Declared fields:** `intent_id: str`, `kind: str`.

**Inputs:** intent_id, kind and private canonical byte payload. Use from_mapping to validate rather than constructing raw bytes.

**Returns:** Frozen dataclass; to_dict returns a fresh decoded mapping.

**Errors and limitations:** Raw constructor does not validate intent semantics; from_mapping validates shape, identifiers, supported kind and payload.

**Side effects:** No IO or writer admission.

**Example:**

```python
assert isinstance(intent, EditIntent) and intent.kind == "udt_add"
```


## `workbench.generic_edit_plan.EditPlan`

workbench.generic_edit_plan.EditPlanImmutable canonical snapshot of a read-only generic plan.

**Signature:** `workbench.generic_edit_plan.EditPlan (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:212](../../workbench/generic_edit_plan.py#L212)

**Constructor:** dataclass fields.

**Declared fields:** `plan_sha256: str`.

**Inputs:** Private canonical body bytes and plan_sha256. Prefer from_dict for digest and held-state checks.

**Returns:** Frozen dataclass, not writer authority.

**Errors and limitations:** Raw construction bypasses validation; digest validation alone does not establish source truth.

**Side effects:** No IO or writing permission.

**Example:**

```python
assert isinstance(snapshot, EditPlan) and snapshot.plan_sha256 == plan["plan_sha256"]
```


## `workbench.pdb.PDB.enum_field_audit`

workbench.pdb.PDB.enum_field_auditInspect enum headers and field dependencies.

**Signature:** `workbench.pdb.PDB.enum_field_audit()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:250](../../workbench/pdb.py#L250)

**Inputs:** No additional arguments.

**Returns:** Dictionary: enums, forward_enum_dependencies, vfunctabs, holds, complete.

**Errors and limitations:** Malformed and unsupported dependencies can become holds; complete only means no holds found by this audit. No layout or ABI certification.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert "ExampleState" in {x["name"] for x in db.enum_field_audit()["enums"]}
```


## `workbench.pdb_builder.PDBBuilder.export_refinement_audit`

workbench.pdb_builder.PDBBuilder.export_refinement_audit**Signature:** `workbench.pdb_builder.PDBBuilder.export_refinement_audit()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:54](../../workbench/pdb_builder.py#L54)

**Inputs:** No arguments.

**Returns:** Sealed, detached refinement history, not a complete transaction journal.

**Errors and limitations:** Does not certify historical evidence or authorize output.

**Side effects:** No mutation or output file.

**Example:**

```python
assert pdb.export_refinement_audit()['events'] == []
```


## `workbench.symbols.SymbolIndex.find`

workbench.symbols.SymbolIndex.findFind public records with an exact name.

**Signature:** `workbench.symbols.SymbolIndex.find(name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/symbols.py:11](../../workbench/symbols.py#L11)

**Inputs:** name: exact string (not a demangled or wildcard query).

**Returns:** List of matching records, empty for an unknown name.

**Errors and limitations:** Duplicates preserved; result list is a copy, records are not cloned.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.find("main")[0].name == "main"
```


## `workbench.pdb_builder.PDBBuilder.fragment`

workbench.pdb_builder.PDBBuilder.fragment**Signature:** `workbench.pdb_builder.PDBBuilder.fragment(**collections)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:27](../../workbench/pdb_builder.py#L27)

**Inputs:** Named semantic row collections. The source and identity pins are supplied by the model.

**Returns:** Sealed dictionary; no admission claim.

**Errors and limitations:** Unknown collection or non-JSON values reject; this is not a legacy metadata translator.

**Side effects:** No staging or filesystem writes.

**Example:**

```python
fragment = pdb.fragment(types=[complete])
assert 'manifest' in fragment
```


## `workbench.generic_edit_plan.EditPlan.from_dict`

workbench.generic_edit_plan.EditPlan.from_dictRehydrate a canonical held plan and check its digest.

**Signature:** `workbench.generic_edit_plan.EditPlan.from_dict(document)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:223](../../workbench/generic_edit_plan.py#L223)

**Inputs:** document: plan mapping including plan_sha256; canonical JSON body excludes that field.

**Returns:** EditPlan with canonical bytes and digest.

**Errors and limitations:** PdbError for wrong digest, schema, status, writer_admission or candidate_publication_authorized. Does not reread source; use host preflight.

**Side effects:** No IO or publication.

**Example:**

```python
assert EditPlan.from_dict(plan).to_dict() == plan
reject(lambda: EditPlan.from_dict(dict(plan, plan_sha256="0"*64)))
```


## `workbench.generic_edit_plan.EditIntent.from_mapping`

workbench.generic_edit_plan.EditIntent.from_mappingValidate and freeze one intent.

**Signature:** `workbench.generic_edit_plan.EditIntent.from_mapping(row)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:197](../../workbench/generic_edit_plan.py#L197)

**Inputs:** row: exact intent_id, kind, data mapping; kind must be one of udt_add, udt_forward_complete, udt_complete_forward, public_append, enum_add, method_associate.

**Returns:** EditIntent with canonical JSON payload.

**Errors and limitations:** PdbError on extra/missing keys, invalid IDs, unknown kinds or invalid kind-specific fields.

**Side effects:** No IO; independent copy.

**Example:**

```python
r = EditIntent.from_mapping(intent_row)
assert r.to_dict() == intent_row
```


## `workbench.generic_edit_plan.ProducerRegistry.from_mapping`

workbench.generic_edit_plan.ProducerRegistry.from_mappingValidate a producer declaration against the caller-supplied source pin.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.from_mapping(profile, source_sha256)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:245](../../workbench/generic_edit_plan.py#L245)

**Inputs:** profile: None or exact family, source_sha256 (nullable), operations (unique supported intent kinds, at most six); source_sha256: expected source digest.

**Returns:** Frozen ProducerRegistry. None yields UNPROFILED with empty operations.

**Errors and limitations:** PdbError on invalid profile shape or mismatched non-null pin; does not hash a file.

**Side effects:** No IO or publication.

**Example:**

```python
assert ProducerRegistry.from_mapping(profile, pin).to_dict() == profile
assert ProducerRegistry.from_mapping(None, pin).to_dict()["family"] == "UNPROFILED"
```


## `workbench.pdb.PDB.info`

workbench.pdb.PDB.infoRead PDB identity and MSF geometry.

**Signature:** `workbench.pdb.PDB.info()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:14](../../workbench/pdb.py#L14)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, signature, age, guid_bytes (raw on-disk bytes as hex), block_size, block_count, stream_count, stream_sizes.

**Errors and limitations:** Missing/short Info stream raises PdbError. Raw GUID hex is not the conventional formatted UUID; this does not prove a matching PE.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.info()["stream_count"] == len(db.msf.streams)
```


## `ctx.pdb.inspect_candidate_producer`

ctx.pdb.inspect_candidate_producerReport producer read capabilities from the actual original PDB bytes, not a proposed candidate. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_candidate_producer(name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:514](../../workbench/context.py#L514)

**Inputs:** source PDB member name (first argument); Same budgets as inspect_producer_compatibility: max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: source_sha256, producer_readback, integrated_families, all_family_admissions=NOT_TESTED_BY_PRODUCER_READBACK, explicit_holds and false writer flags.

**Errors and limitations:** Strict readback failure can raise instead of returning partial component results; use inspect_candidate_producer_partial for component holds. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_candidate_producer("minimal.pdb")
assert r["source_sha256"] == pin and not r["canonical_rebuild_authorized"]
```


## `workbench.pdb.PDB.inspect_candidate_producer`

workbench.pdb.PDB.inspect_candidate_producerReport producer read capabilities from the actual original PDB bytes, not a proposed candidate.

**Signature:** `workbench.pdb.PDB.inspect_candidate_producer(**limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:511](../../workbench/pdb.py#L511)

**Inputs:** Same budgets as inspect_producer_compatibility: max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: source_sha256, producer_readback, integrated_families, all_family_admissions=NOT_TESTED_BY_PRODUCER_READBACK, explicit_holds and false writer flags.

**Errors and limitations:** Strict readback failure can raise instead of returning partial component results; use inspect_candidate_producer_partial for component holds. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_candidate_producer()
assert r["source_sha256"] == pin and not r["canonical_rebuild_authorized"]
```


## `ctx.pdb.inspect_candidate_producer_partial`

ctx.pdb.inspect_candidate_producer_partialAudit original producer components independently; return holds for unsupported components instead of conflating their status. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_candidate_producer_partial(name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:758](../../workbench/context.py#L758)

**Inputs:** source PDB member name (first argument); max_source_bytes=256 MiB; max_type_bytes, max_global_bytes, max_gsi_bytes, max_psi_bytes each 64 MiB; max_modules=100000, max_entries/max_symbols/max_publics=200000. Positive integers, no unknown limit keys.

**Returns:** Dict: status (PARTIAL_READ_ONLY or COMPONENTS_READ_ONLY_VERIFIED), source_sha256, msf_stream_count, components (PASS with reader_status/observations or HELD with reason), verified_components, held_components and explicit_holds.

**Errors and limitations:** Invalid limits, malformed MSF source or changing source identity/content fail; component holds are not authorization to rebuild that component. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_candidate_producer_partial("minimal.pdb")
assert not r["held_components"] and not r["write_authorized"]
```


## `workbench.pdb.PDB.inspect_candidate_producer_partial`

workbench.pdb.PDB.inspect_candidate_producer_partialAudit original producer components independently; return holds for unsupported components instead of conflating their status.

**Signature:** `workbench.pdb.PDB.inspect_candidate_producer_partial(**limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:516](../../workbench/pdb.py#L516)

**Inputs:** max_source_bytes=256 MiB; max_type_bytes, max_global_bytes, max_gsi_bytes, max_psi_bytes each 64 MiB; max_modules=100000, max_entries/max_symbols/max_publics=200000. Positive integers, no unknown limit keys.

**Returns:** Dict: status (PARTIAL_READ_ONLY or COMPONENTS_READ_ONLY_VERIFIED), source_sha256, msf_stream_count, components (PASS with reader_status/observations or HELD with reason), verified_components, held_components and explicit_holds.

**Errors and limitations:** Invalid limits, malformed MSF source or changing source identity/content fail; component holds are not authorization to rebuild that component. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_candidate_producer_partial()
assert not r["held_components"] and not r["write_authorized"]
```


## `ctx.pdb.inspect_complete_to_forward_plan`

ctx.pdb.inspect_complete_to_forward_planInspect exact complete-class/structure targets and their observed dependency impact before a possible forward-only representation. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_complete_to_forward_plan(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:468](../../workbench/context.py#L468)

**Inputs:** source PDB member name (first argument); targets: 1–16 by default; each dict contains type_index, kind (integer CodeView leaf), name, raw_record_sha256, evidence (nonempty caller string). expected_source_sha256 required; max_source_bytes=256 MiB, max_hits=1024, max_targets=16, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, targets, observed_match_count/indirect_match_count, physical_hits_returned/truncated, stream_roles, module_count, global_holds and false closure/emission flags.

**Errors and limitations:** Requires exact original raw record digest including framing, not just the decoded payload. Rejects forward records, unsupported leaves and stale hashes. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_complete_to_forward_plan("minimal.pdb", targets=[{"type_index": 0x1009, "kind": 0x1505, "name": "ExampleRecord", "raw_record_sha256": "0" * 64, "evidence": "negative control"}], expected_source_sha256=pin))
```


## `workbench.pdb.PDB.inspect_complete_to_forward_plan`

workbench.pdb.PDB.inspect_complete_to_forward_planInspect exact complete-class/structure targets and their observed dependency impact before a possible forward-only representation.

**Signature:** `workbench.pdb.PDB.inspect_complete_to_forward_plan(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:318](../../workbench/pdb.py#L318)

**Inputs:** targets: 1–16 by default; each dict contains type_index, kind (integer CodeView leaf), name, raw_record_sha256, evidence (nonempty caller string). expected_source_sha256 required; max_source_bytes=256 MiB, max_hits=1024, max_targets=16, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, targets, observed_match_count/indirect_match_count, physical_hits_returned/truncated, stream_roles, module_count, global_holds and false closure/emission flags.

**Errors and limitations:** Requires exact original raw record digest including framing, not just the decoded payload. Rejects forward records, unsupported leaves and stale hashes. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_complete_to_forward_plan(targets=[{"type_index": 0x1009, "kind": 0x1505, "name": "ExampleRecord", "raw_record_sha256": "0" * 64, "evidence": "negative control"}], expected_source_sha256=pin))
```


## `ctx.pdb.inspect_cross_stream_dependency_witness`

ctx.pdb.inspect_cross_stream_dependency_witnessRe-read physical raw fields and hashes for bounded original TPI-reference witnesses. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_cross_stream_dependency_witness(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:483](../../workbench/context.py#L483)

**Inputs:** source PDB member name (first argument); target_type_indices: 1–32 distinct original TPI indices; expected_source_sha256 required; max_hits=512, max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000.

**Returns:** Dict: targets, inventory_match_count, witnessed_direct_count, inventory_indirect_match_count, witnessed_indirect_count, direct_witnesses, indirect_witnesses, target_census, observed_streams, producer_holds, all_reported_target_occurrences_witnessed and witness_sha256.

**Errors and limitations:** max_hits limits materialized witnesses, not the total inventory count. Even complete witness materialization does not certify whole-PDB closure. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_cross_stream_dependency_witness("minimal.pdb", target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["witnessed_direct_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```


## `workbench.pdb.PDB.inspect_cross_stream_dependency_witness`

workbench.pdb.PDB.inspect_cross_stream_dependency_witnessRe-read physical raw fields and hashes for bounded original TPI-reference witnesses.

**Signature:** `workbench.pdb.PDB.inspect_cross_stream_dependency_witness(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:333](../../workbench/pdb.py#L333)

**Inputs:** target_type_indices: 1–32 distinct original TPI indices; expected_source_sha256 required; max_hits=512, max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000.

**Returns:** Dict: targets, inventory_match_count, witnessed_direct_count, inventory_indirect_match_count, witnessed_indirect_count, direct_witnesses, indirect_witnesses, target_census, observed_streams, producer_holds, all_reported_target_occurrences_witnessed and witness_sha256.

**Errors and limitations:** max_hits limits materialized witnesses, not the total inventory count. Even complete witness materialization does not certify whole-PDB closure. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_cross_stream_dependency_witness(target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["witnessed_direct_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```


## `ctx.pdb.inspect_cross_stream_type_dependencies`

ctx.pdb.inspect_cross_stream_type_dependenciesInventory physical TPI references in TPI, IPI and supported symbol records across source streams. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_cross_stream_type_dependencies(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:473](../../workbench/context.py#L473)

**Inputs:** source PDB member name (first argument); target_type_indices=() selects original TPI indices only (not IPI); max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000, max_hits=128, max_targets=32.

**Returns:** Dict: target_type_indices, type_graph_id, type_graph_validation, type_records, stream_roles, module_census, symbol_kinds, unsupported_symbol_kinds, match_count, hits, returned_hits, truncated_hits, indirect_match_count, indirect_procedure_dependents and explicit_holds.

**Errors and limitations:** Counts cover modeled physical slots only; returned hits may be truncated. Unsupported symbol families and producer data remain held even with zero matches. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_cross_stream_type_dependencies("minimal.pdb", target_type_indices=[0x1000])
assert r["match_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```


## `workbench.pdb.PDB.inspect_cross_stream_type_dependencies`

workbench.pdb.PDB.inspect_cross_stream_type_dependenciesInventory physical TPI references in TPI, IPI and supported symbol records across source streams.

**Signature:** `workbench.pdb.PDB.inspect_cross_stream_type_dependencies(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:323](../../workbench/pdb.py#L323)

**Inputs:** target_type_indices=() selects original TPI indices only (not IPI); max_source_bytes=256 MiB, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000, max_modules=10000, max_hits=128, max_targets=32.

**Returns:** Dict: target_type_indices, type_graph_id, type_graph_validation, type_records, stream_roles, module_census, symbol_kinds, unsupported_symbol_kinds, match_count, hits, returned_hits, truncated_hits, indirect_match_count, indirect_procedure_dependents and explicit_holds.

**Errors and limitations:** Counts cover modeled physical slots only; returned hits may be truncated. Unsupported symbol families and producer data remain held even with zero matches. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_cross_stream_type_dependencies(target_type_indices=[0x1000])
assert r["match_count"] == 1 and not r["whole_pdb_dependency_closure_certified"]
```


## `ctx.pdb.inspect_generic_candidate_preflight`

ctx.pdb.inspect_generic_candidate_preflightRecheck a previously produced base generic edit plan against its original source and optional PE pins. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.inspect_generic_candidate_preflight(source_name, *, plan, pe_name=None, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:245](../../workbench/context.py#L245)

**Inputs:** Input member name first; plan: original plan_edit dictionary including plan_sha256; pe_name (input member name)=None must match plan PE presence; max_source_bytes=256 MiB.

**Returns:** Dict: status=HELD_VERIFIED_PREFLIGHT, source_sha256, pe_sha256 or None, plan_sha256, original_target_records_verified, explicit_holds and false candidate_publication_authorized/writer_admission.

**Errors and limitations:** PdbError on invalid plan digest, unsafe plan state, changed file size/hash, stale target record or unmatched PE presence. Supply the base plan, not the dependency report or the outer catalog plan. No candidate is constructed. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.inspect_generic_candidate_preflight("minimal.pdb", plan=plan)
assert r["status"] == "HELD_VERIFIED_PREFLIGHT" and not r["writer_admission"]
```


## `workbench.pdb.PDB.inspect_generic_candidate_preflight`

workbench.pdb.PDB.inspect_generic_candidate_preflightRecheck a previously produced base generic edit plan against its original source and optional PE pins.

**Signature:** `workbench.pdb.PDB.inspect_generic_candidate_preflight(*, plan, pe_path=None, max_source_bytes=256 * 1024 * 1024)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:43](../../workbench/pdb.py#L43)

**Inputs:** plan: original plan_edit dictionary including plan_sha256; pe_path=None must match plan PE presence; max_source_bytes=256 MiB.

**Returns:** Dict: status=HELD_VERIFIED_PREFLIGHT, source_sha256, pe_sha256 or None, plan_sha256, original_target_records_verified, explicit_holds and false candidate_publication_authorized/writer_admission.

**Errors and limitations:** PdbError on invalid plan digest, unsafe plan state, changed file size/hash, stale target record or unmatched PE presence. Supply the base plan, not the dependency report or the outer catalog plan. No candidate is constructed.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.inspect_generic_candidate_preflight(plan=plan)
assert r["status"] == "HELD_VERIFIED_PREFLIGHT" and not r["writer_admission"]
```


## `ctx.pdb.inspect_generic_producer_profiles`

ctx.pdb.inspect_generic_producer_profilesObserve physical producer profiles for bounded generic edit duties without admitting a writer. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_generic_producer_profiles(source_name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:240](../../workbench/context.py#L240)

**Inputs:** source PDB member name (first argument); expected_source_sha256: exact original lowercase SHA-256; plan=None or compatible generic edit plan; max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PHYSICAL_PROFILES, source_sha256, plan_sha256, stream_roles, type_streams, raw_stream_sha256, module_observations, profiles, operation_gates, explicit_holds and profile_report_sha256.

**Errors and limitations:** Even a physical match remains HELD_PRODUCER_NEEDS_WRITER_ORACLE; absence of a match is HELD_UNPROFILED. No general producer certification. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_generic_producer_profiles("minimal.pdb", expected_source_sha256=pin)
assert r["status"] == "HELD_READ_ONLY_PHYSICAL_PROFILES" and not r["writer_admission"]
```


## `workbench.pdb.PDB.inspect_generic_producer_profiles`

workbench.pdb.PDB.inspect_generic_producer_profilesObserve physical producer profiles for bounded generic edit duties without admitting a writer.

**Signature:** `workbench.pdb.PDB.inspect_generic_producer_profiles(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:220](../../workbench/pdb.py#L220)

**Inputs:** expected_source_sha256: exact original lowercase SHA-256; plan=None or compatible generic edit plan; max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: status=HELD_READ_ONLY_PHYSICAL_PROFILES, source_sha256, plan_sha256, stream_roles, type_streams, raw_stream_sha256, module_observations, profiles, operation_gates, explicit_holds and profile_report_sha256.

**Errors and limitations:** Even a physical match remains HELD_PRODUCER_NEEDS_WRITER_ORACLE; absence of a match is HELD_UNPROFILED. No general producer certification. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_generic_producer_profiles(expected_source_sha256=pin)
assert r["status"] == "HELD_READ_ONLY_PHYSICAL_PROFILES" and not r["writer_admission"]
```


## `ctx.pdb.inspect_procedure_identity_reconciliation`

ctx.pdb.inspect_procedure_identity_reconciliationCompare original public and module-procedure identities by exact name and address. Task-service form of [`PDB.inspect_procedure_identity_reconciliation`](#workbenchpdbpdbinspect_procedure_identity_reconciliation).

**Signature:** `ctx.pdb.inspect_procedure_identity_reconciliation(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:304](../../workbench/context.py#L304)

**Inputs:** name: PDB input member or absolute path. options: expected_source_sha256 (optional); max_source_bytes, max_global_symbol_bytes, max_publics, max_references, max_report_entries, max_public_candidates_per_address.

**Returns:** Report: source hash, public_count, reference_count, exact_source_matches, held_references, counts, entries, entries_returned, entries_omitted_by_report_limit and scope flags.

**Errors and limitations:** Malformed data, stale source pin or exceeded bounds can raise PdbError. Display truncation does not truncate counts. Does not infer decorated-name equivalence. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_procedure_identity_reconciliation("minimal.pdb", expected_source_sha256=pin)["reference_count"] == 2
```


## `workbench.pdb.PDB.inspect_procedure_identity_reconciliation`

workbench.pdb.PDB.inspect_procedure_identity_reconciliationCompare original public and module-procedure identities by exact name and address.

**Signature:** `workbench.pdb.PDB.inspect_procedure_identity_reconciliation(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:245](../../workbench/pdb.py#L245)

**Inputs:** options: expected_source_sha256 (optional); max_source_bytes, max_global_symbol_bytes, max_publics, max_references, max_report_entries, max_public_candidates_per_address.

**Returns:** Report: source hash, public_count, reference_count, exact_source_matches, held_references, counts, entries, entries_returned, entries_omitted_by_report_limit and scope flags.

**Errors and limitations:** Malformed data, stale source pin or exceeded bounds can raise PdbError. Display truncation does not truncate counts. Does not infer decorated-name equivalence.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.inspect_procedure_identity_reconciliation(expected_source_sha256=pin)
assert report["reference_count"] == 2 and not report["write_authorized"]
```


## `ctx.pdb.inspect_producer_compatibility`

ctx.pdb.inspect_producer_compatibilityCombine strict GSI verification, indexed TPI/IPI readback and DBI module line-substream inventory. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_compatibility(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:768](../../workbench/context.py#L768)

**Inputs:** source PDB member name (first argument); max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: gsi, type_streams, module_count, modules_with_c13_lines, modules_with_c11_lines, c13_total_bytes, explicit_holds and false writer flags.

**Errors and limitations:** Strict reader; unsupported index or module geometry may stop the report. PSI address-map semantics are not inspected by this call. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_compatibility("minimal.pdb")
assert r["gsi"]["source_index_consistent"] and not r["gsi_rebuild_authorized"]
```


## `workbench.pdb.PDB.inspect_producer_compatibility`

workbench.pdb.PDB.inspect_producer_compatibilityCombine strict GSI verification, indexed TPI/IPI readback and DBI module line-substream inventory.

**Signature:** `workbench.pdb.PDB.inspect_producer_compatibility(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:526](../../workbench/pdb.py#L526)

**Inputs:** max_type_bytes=64 MiB, max_modules=100000, plus GSI reader budgets max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000.

**Returns:** Dict: gsi, type_streams, module_count, modules_with_c13_lines, modules_with_c11_lines, c13_total_bytes, explicit_holds and false writer flags.

**Errors and limitations:** Strict reader; unsupported index or module geometry may stop the report. PSI address-map semantics are not inspected by this call. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_compatibility()
assert r["gsi"]["source_index_consistent"] and not r["gsi_rebuild_authorized"]
```


## `ctx.pdb.inspect_producer_geometry`

ctx.pdb.inspect_producer_geometryInspect original MSF stream and TPI/IPI header geometry, with GSI and sparse-index observations. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_geometry(name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:283](../../workbench/context.py#L283)

**Inputs:** source PDB member name (first argument); max_source_bytes=256 MiB; max_type_bytes=64 MiB (at least 56 bytes). Both positive integers.

**Returns:** Dict: source_sha256, source_size, msf_stream_count, DBI stream IDs and sizes, types, gsi_status/gsi_hold/gsi_indexed_entries, tpi_sparse_readonly and explicit_holds. status=READ_ONLY_PRODUCER_GEOMETRY.

**Errors and limitations:** Geometry observations may contain held components; does not certify every record or index. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_geometry("minimal.pdb")
assert r["msf_stream_count"] == 15 and not r["writer_admission"]
```


## `workbench.pdb.PDB.inspect_producer_geometry`

workbench.pdb.PDB.inspect_producer_geometryInspect original MSF stream and TPI/IPI header geometry, with GSI and sparse-index observations.

**Signature:** `workbench.pdb.PDB.inspect_producer_geometry(**limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:225](../../workbench/pdb.py#L225)

**Inputs:** max_source_bytes=256 MiB; max_type_bytes=64 MiB (at least 56 bytes). Both positive integers.

**Returns:** Dict: source_sha256, source_size, msf_stream_count, DBI stream IDs and sizes, types, gsi_status/gsi_hold/gsi_indexed_entries, tpi_sparse_readonly and explicit_holds. status=READ_ONLY_PRODUCER_GEOMETRY.

**Errors and limitations:** Geometry observations may contain held components; does not certify every record or index. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_geometry()
assert r["msf_stream_count"] == 15 and not r["writer_admission"]
```


## `ctx.pdb.inspect_producer_global_index`

ctx.pdb.inspect_producer_global_indexValidate the compiler global-symbol index against the original physical global symbol records. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_global_index(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:763](../../workbench/context.py#L763)

**Inputs:** source PDB member name (first argument); max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000. These bound bytes and record counts.

**Returns:** Dict: global_stream, gsi_stream, indexed_entries, nonempty_hash_buckets, symbol_records, separate_public_records, indexed_symbol_families, source_index_consistent and explicit_holds.

**Errors and limitations:** Supports bounded source GSI families; separate public index and canonical GSI rebuilding are not covered. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_producer_global_index("minimal.pdb")
assert r["source_index_consistent"] and not r["canonical_gsi_writer_compatible"]
```


## `workbench.pdb.PDB.inspect_producer_global_index`

workbench.pdb.PDB.inspect_producer_global_indexValidate the compiler global-symbol index against the original physical global symbol records.

**Signature:** `workbench.pdb.PDB.inspect_producer_global_index(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:521](../../workbench/pdb.py#L521)

**Inputs:** max_global_bytes=64 MiB, max_gsi_bytes=64 MiB, max_entries=50000, max_symbols=100000. These bound bytes and record counts.

**Returns:** Dict: global_stream, gsi_stream, indexed_entries, nonempty_hash_buckets, symbol_records, separate_public_records, indexed_symbol_families, source_index_consistent and explicit_holds.

**Errors and limitations:** Supports bounded source GSI families; separate public index and canonical GSI rebuilding are not covered. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_producer_global_index()
assert r["source_index_consistent"] and not r["canonical_gsi_writer_compatible"]
```


## `ctx.pdb.inspect_producer_module_reference_compat`

ctx.pdb.inspect_producer_module_reference_compatCompare direct imod and one-based imod-minus-one module link interpretations using original procedure reference bytes. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_module_reference_compat(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:293](../../workbench/context.py#L293)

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

ctx.pdb.inspect_producer_public_indexValidate physical PSI name-hash entries and address-map permutation against original S_PUB32 records. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_producer_public_index(name, **budgets)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:368](../../workbench/context.py#L368)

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


## `workbench.pdb.PDB.inspect_producer_public_index`

workbench.pdb.PDB.inspect_producer_public_indexValidate physical PSI name-hash entries and address-map permutation against original S_PUB32 records.

**Signature:** `workbench.pdb.PDB.inspect_producer_public_index(**budgets)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:297](../../workbench/pdb.py#L297)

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


## `ctx.pdb.inspect_public_symbol_append_plan`

ctx.pdb.inspect_public_symbol_append_planCheck a proposed public-name append against existing records and source index families without writing anything. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_public_symbol_append_plan(name, *, pe_name=None, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:334](../../workbench/context.py#L334)

**Inputs:** source PDB member name (first argument); expected_source_sha256; symbols: list of dicts with name, segment, offset, flags. Optional PE path and expected_pe_sha256 require explicit pe_section_index and caller evidence per row; task wrapper uses pe_name for the archived PE. Budgets: max_source_bytes=256 MiB, max_symbols=64, max_existing_publics/max_existing_symbols=200000, max_pe_bytes=1 GiB.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, rows, requested_count, rejected_count, held_count, original_publics, physical_producer_families, proposed_changed_stream_roles, independent_preflight_required_roles, global_holds.

**Errors and limitations:** Mapping evidence does not establish independent PDB-to-PE section closure; no append authorization. Invalid row facts may return REJECTED. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_public_symbol_append_plan("minimal.pdb", expected_source_sha256=pin, symbols=[{"name": "synthetic_label", "segment": 1, "offset": 0, "flags": 0}])
assert r["requested_count"] == 1 and not r["candidate_emitted"]
```


## `workbench.pdb.PDB.inspect_public_symbol_append_plan`

workbench.pdb.PDB.inspect_public_symbol_append_planCheck a proposed public-name append against existing records and source index families without writing anything.

**Signature:** `workbench.pdb.PDB.inspect_public_symbol_append_plan(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:277](../../workbench/pdb.py#L277)

**Inputs:** expected_source_sha256; symbols: list of dicts with name, segment, offset, flags. Optional PE path and expected_pe_sha256 require explicit pe_section_index and caller evidence per row; task wrapper uses pe_name for the archived PE. Budgets: max_source_bytes=256 MiB, max_symbols=64, max_existing_publics/max_existing_symbols=200000, max_pe_bytes=1 GiB.

**Returns:** Dict: status=HELD_READ_ONLY_PLAN, rows, requested_count, rejected_count, held_count, original_publics, physical_producer_families, proposed_changed_stream_roles, independent_preflight_required_roles, global_holds.

**Errors and limitations:** Mapping evidence does not establish independent PDB-to-PE section closure; no append authorization. Invalid row facts may return REJECTED. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_public_symbol_append_plan(expected_source_sha256=pin, symbols=[{"name": "synthetic_label", "segment": 1, "offset": 0, "flags": 0}])
assert r["requested_count"] == 1 and not r["candidate_emitted"]
```


## `ctx.pdb.inspect_public_symbol_counts`

ctx.pdb.inspect_public_symbol_countsCount global symbol records without creating Public objects. Task-service form of [`PDB.inspect_public_symbol_counts`](#workbenchpdbpdbinspect_public_symbol_counts).

**Signature:** `ctx.pdb.inspect_public_symbol_counts(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:329](../../workbench/context.py#L329)

**Inputs:** name: PDB input member or absolute path. expected_source_sha256: optional lowercase SHA-256 pin; max_source_bytes, max_symbol_bytes, max_symbols, max_publics: positive budgets (record limits at most ten million).

**Returns:** Report with source_sha256, symbol_stream, symbol_stream_size, symbol_stream_sha256, public_symbols, total_symbol_records, by_section, unique_sections, zero_section_publics, symbol_framing and scope flags.

**Errors and limitations:** Stale pin, invalid budgets, missing stream, malformed records or input change raises PdbError. Still reads the symbol stream into memory; no GSI/PSI verification. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_public_symbol_counts("minimal.pdb", expected_source_sha256=pin)["public_symbols"] == 2
```


## `workbench.pdb.PDB.inspect_public_symbol_counts`

workbench.pdb.PDB.inspect_public_symbol_countsCount global symbol records without creating Public objects.

**Signature:** `workbench.pdb.PDB.inspect_public_symbol_counts(*, expected_source_sha256=None, max_source_bytes=256 * 1024 * 1024, max_symbol_bytes=128 * 1024 * 1024, max_symbols=1000000, max_publics=1000000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:155](../../workbench/pdb.py#L155)

**Inputs:** expected_source_sha256: optional lowercase SHA-256 pin; max_source_bytes, max_symbol_bytes, max_symbols, max_publics: positive budgets (record limits at most ten million).

**Returns:** Report with source_sha256, symbol_stream, symbol_stream_size, symbol_stream_sha256, public_symbols, total_symbol_records, by_section, unique_sections, zero_section_publics, symbol_framing and scope flags.

**Errors and limitations:** Stale pin, invalid budgets, missing stream, malformed records or input change raises PdbError. Still reads the symbol stream into memory; no GSI/PSI verification.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
counts = db.inspect_public_symbol_counts(expected_source_sha256=pin)
assert (counts["public_symbols"], counts["total_symbol_records"]) == (2, 5)
```


## `ctx.pdb.inspect_resource_envelope`

ctx.pdb.inspect_resource_envelopeCheck bounded file, MSF superblock and declared stream sizes before type decoding. Prefer the task wrapper for a pre-open inspection. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_resource_envelope(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:503](../../workbench/context.py#L503)

**Inputs:** source PDB member name (first argument); include_producer=False; optional positive integer budgets max_file_bytes=512 MiB, max_directory_bytes=16 MiB, max_streams=50000, max_stream_bytes=256 MiB, max_declared_bytes=1 GiB. Unknown keys rejected.

**Returns:** Dict: status=READ_ONLY_SOURCE_ENVELOPE_VERIFIED, source_sha256, source_file_bytes, budgets, inventory (stream_count, present_streams, declared_stream_bytes, largest_stream_bytes, directory_bytes, block_size/count), producer_readback_verified, holds; optional producer_profile.

**Errors and limitations:** Checks regular non-symlink file and source identity/content before/after. The direct PDB method is already on an opened object; the task wrapper checks before opening the PDB. No time/memory guarantee. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_resource_envelope("minimal.pdb")
assert r["inventory"]["stream_count"] == 15 and not r["producer_readback_verified"]
```


## `workbench.pdb.PDB.inspect_resource_envelope`

workbench.pdb.PDB.inspect_resource_envelopeCheck bounded file, MSF superblock and declared stream sizes before type decoding. Prefer the task wrapper for a pre-open inspection.

**Signature:** `workbench.pdb.PDB.inspect_resource_envelope(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:501](../../workbench/pdb.py#L501)

**Inputs:** include_producer=False; optional positive integer budgets max_file_bytes=512 MiB, max_directory_bytes=16 MiB, max_streams=50000, max_stream_bytes=256 MiB, max_declared_bytes=1 GiB. Unknown keys rejected.

**Returns:** Dict: status=READ_ONLY_SOURCE_ENVELOPE_VERIFIED, source_sha256, source_file_bytes, budgets, inventory (stream_count, present_streams, declared_stream_bytes, largest_stream_bytes, directory_bytes, block_size/count), producer_readback_verified, holds; optional producer_profile.

**Errors and limitations:** Checks regular non-symlink file and source identity/content before/after. The direct PDB method is already on an opened object; the task wrapper checks before opening the PDB. No time/memory guarantee. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_resource_envelope()
assert r["inventory"]["stream_count"] == 15 and not r["producer_readback_verified"]
```


## `ctx.pdb.inspect_scoped_cross_stream_dependencies`

ctx.pdb.inspect_scoped_cross_stream_dependenciesInspect explicitly selected original stream families without scanning omitted module streams. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_scoped_cross_stream_dependencies(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:478](../../workbench/context.py#L478)

**Inputs:** source PDB member name (first argument); target_type_indices and expected_source_sha256 required. include_tpi=True, include_ipi=True, include_global_symbols=False, module_indices=() (zero-based DBI module indices); max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_records=200000, max_hits=256, max_selected_modules=16.

**Returns:** Dict: targets, scope, streams_scanned, module_descriptors_total, counts, match_count, hits, returned_hits, truncated_hits, indirect_procedure_dependents, unsupported_record_kinds and explicit_holds.

**Errors and limitations:** Does not perform full graph validation; unselected streams remain uninspected. S_PROCREF links are indirect, not encoded TypeIndices. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_scoped_cross_stream_dependencies("minimal.pdb", target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["match_count"] == 1 and not r["all_pdb_streams_inspected"]
```


## `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies`

workbench.pdb.PDB.inspect_scoped_cross_stream_dependenciesInspect explicitly selected original stream families without scanning omitted module streams.

**Signature:** `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:328](../../workbench/pdb.py#L328)

**Inputs:** target_type_indices and expected_source_sha256 required. include_tpi=True, include_ipi=True, include_global_symbols=False, module_indices=() (zero-based DBI module indices); max_source_bytes=256 MiB, max_type_bytes/max_symbol_bytes=64 MiB, max_records=200000, max_hits=256, max_selected_modules=16.

**Returns:** Dict: targets, scope, streams_scanned, module_descriptors_total, counts, match_count, hits, returned_hits, truncated_hits, indirect_procedure_dependents, unsupported_record_kinds and explicit_holds.

**Errors and limitations:** Does not perform full graph validation; unselected streams remain uninspected. S_PROCREF links are indirect, not encoded TypeIndices. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_scoped_cross_stream_dependencies(target_type_indices=[0x1000], expected_source_sha256=pin)
assert r["match_count"] == 1 and not r["all_pdb_streams_inspected"]
```


## `ctx.pdb.inspect_source_udt_closure`

ctx.pdb.inspect_source_udt_closureInspect a bounded x64 by-value source layout closure, with explicit forward mappings and optional layout witnesses. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_source_udt_closure(source_name, index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1092](../../workbench/context.py#L1092)

**Inputs:** source PDB member name (first argument); index: exact complete original class/structure TPI index; forward_mappings maps original forward indices to complete indices; layout_witnesses maps complete index to size, alignment, members ([name, encoded type index, offset, width, alignment] rows), evidence list; allow_tail_padding=False, max_depth=8, max_nodes=64.

**Returns:** Dict: index/name/kind/size, field_list_index, record/field_list payload SHA-256, source_member_count, source_type_records, forward_complete_mappings, allowed_padding_intervals, machine_layout_witnesses_checked and false ABI/promotion flags.

**Errors and limitations:** Bounded natural-alignment model; unused mapping/witness keys rejected. ExampleRecord is outside the nested member grammar. Witness geometry checks do not prove its origin. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_source_udt_closure("minimal.pdb", index=0x1009))
```


## `workbench.pdb.PDB.inspect_source_udt_closure`

workbench.pdb.PDB.inspect_source_udt_closureInspect a bounded x64 by-value source layout closure, with explicit forward mappings and optional layout witnesses.

**Signature:** `workbench.pdb.PDB.inspect_source_udt_closure(index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:796](../../workbench/pdb.py#L796)

**Inputs:** index: exact complete original class/structure TPI index; forward_mappings maps original forward indices to complete indices; layout_witnesses maps complete index to size, alignment, members ([name, encoded type index, offset, width, alignment] rows), evidence list; allow_tail_padding=False, max_depth=8, max_nodes=64.

**Returns:** Dict: index/name/kind/size, field_list_index, record/field_list payload SHA-256, source_member_count, source_type_records, forward_complete_mappings, allowed_padding_intervals, machine_layout_witnesses_checked and false ABI/promotion flags.

**Errors and limitations:** Bounded natural-alignment model; unused mapping/witness keys rejected. ExampleRecord is outside the nested member grammar. Witness geometry checks do not prove its origin. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_source_udt_closure(index=0x1009))
```


## `ctx.pdb.inspect_tpi_sparse_offsets`

ctx.pdb.inspect_tpi_sparse_offsetsInspect existing producer TPI sparse record-offset schemes. Task-service form of [`PDB.inspect_tpi_sparse_offsets`](#workbenchpdbpdbinspect_tpi_sparse_offsets).

**Signature:** `ctx.pdb.inspect_tpi_sparse_offsets(name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:288](../../workbench/context.py#L288)

**Inputs:** name: PDB input member or absolute path. limits: max_type_bytes (64 MiB), max_records (one million).

**Returns:** Dictionary with status, sparse_scheme, record_stride, record_count, entry_count, hash_stream_index, hash_count, hash_bucket_count, type_record_bytes, offset coverage and scheme flags.

**Errors and limitations:** Missing stream, malformed geometry or invalid budgets can raise PdbError. If multiple schemes match, result is held; this is not a hash rebuild or write gate. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.inspect_tpi_sparse_offsets("minimal.pdb")["writer_admission"]
```


## `workbench.pdb.PDB.inspect_tpi_sparse_offsets`

workbench.pdb.PDB.inspect_tpi_sparse_offsetsInspect existing producer TPI sparse record-offset schemes.

**Signature:** `workbench.pdb.PDB.inspect_tpi_sparse_offsets(**limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:230](../../workbench/pdb.py#L230)

**Inputs:** limits: max_type_bytes (64 MiB), max_records (one million).

**Returns:** Dictionary with status, sparse_scheme, record_stride, record_count, entry_count, hash_stream_index, hash_count, hash_bucket_count, type_record_bytes, offset coverage and scheme flags.

**Errors and limitations:** Missing stream, malformed geometry or invalid budgets can raise PdbError. If multiple schemes match, result is held; this is not a hash rebuild or write gate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.inspect_tpi_sparse_offsets()
assert report["record_count"] == 12 and not report["writer_admission"]
```


## `ctx.pdb.inspect_type_record_views`

ctx.pdb.inspect_type_record_viewsIndex a bounded TPI or IPI stream and decode only selected records. Task-service form of [`PDB.inspect_type_record_views`](#workbenchpdbpdbinspect_type_record_views).

**Signature:** `ctx.pdb.inspect_type_record_views(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:324](../../workbench/context.py#L324)

**Inputs:** name: PDB input member or absolute path. stream: TPI or IPI; indices: selected TypeIndices; expected_source_sha256: required lowercase digest; include_raw: include raw_hex; max_source_bytes, max_stream_bytes, max_records, window_bytes, max_selected, max_output_bytes: resource bounds.

**Returns:** Report with stream, stream_id, source_sha256, first_index, end_index, record_count, record_area_length, record_index_bytes, records and scope flags. Selected rows carry index, offset, raw length, leaf kind, hash, name, size, forward and field_list.

**Errors and limitations:** Invalid index, stale pin or exceeded bound raises PdbError. Does not verify producer hashes or cross-stream closure. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.inspect_type_record_views("minimal.pdb", expected_source_sha256=pin, indices=[0x1000])["records_decoded"] == 1
```


## `workbench.pdb.PDB.inspect_type_record_views`

workbench.pdb.PDB.inspect_type_record_viewsIndex a bounded TPI or IPI stream and decode only selected records.

**Signature:** `workbench.pdb.PDB.inspect_type_record_views(*, stream='TPI', indices=(), expected_source_sha256, include_raw=False, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024, max_selected=32, max_output_bytes=1024 * 1024)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:107](../../workbench/pdb.py#L107)

**Inputs:** stream: TPI or IPI; indices: selected TypeIndices; expected_source_sha256: required lowercase digest; include_raw: include raw_hex; max_source_bytes, max_stream_bytes, max_records, window_bytes, max_selected, max_output_bytes: resource bounds.

**Returns:** Report with stream, stream_id, source_sha256, first_index, end_index, record_count, record_area_length, record_index_bytes, records and scope flags. Selected rows carry index, offset, raw length, leaf kind, hash, name, size, forward and field_list.

**Errors and limitations:** Invalid index, stale pin or exceeded bound raises PdbError. Does not verify producer hashes or cross-stream closure.

**Side effects:** Read-only; caches index geometry by stream, source pin and resource budgets, not full raw record payloads.

**Example:**

```python
view = db.inspect_type_record_views(indices=[0x1000], expected_source_sha256=pin, include_raw=True)
assert view["records"][0]["type_index"] == 0x1000
```


## `ctx.pdb.inspect_udt_byvalue_branch_chain`

ctx.pdb.inspect_udt_byvalue_branch_chainInspect original physical TPI inbound observations for the bounded branch_chain shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_branch_chain(source_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:979](../../workbench/context.py#L979)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner identities, physical_inbound edge counts and source graph observations, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_branch_chain("branch_chain-source.pdb", **inspect_args['branch_chain'])
assert not r["write_authorized"]
```


## `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain`

workbench.pdb.PDB.inspect_udt_byvalue_branch_chainInspect original physical TPI inbound observations for the bounded branch_chain shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain(*, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:697](../../workbench/pdb.py#L697)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner identities, physical_inbound edge counts and source graph observations, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['branch_chain'].inspect_udt_byvalue_branch_chain(**inspect_args['branch_chain'])
assert not r["write_authorized"]
```


## `ctx.pdb.inspect_udt_byvalue_chain`

ctx.pdb.inspect_udt_byvalue_chainInspect original physical TPI inbound observations for the bounded chain shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_chain(source_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:916](../../workbench/context.py#L916)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner_indices, owner_sizes, physical_inbound (edge states and counts), write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_chain("chain-source.pdb", **inspect_args['chain'])
assert not r["write_authorized"]
```


## `workbench.pdb.PDB.inspect_udt_byvalue_chain`

workbench.pdb.PDB.inspect_udt_byvalue_chainInspect original physical TPI inbound observations for the bounded chain shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_chain(*, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:645](../../workbench/pdb.py#L645)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; 

**Returns:** Dictionary: status, source SHA-256, owner_indices, owner_sizes, physical_inbound (edge states and counts), write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['chain'].inspect_udt_byvalue_chain(**inspect_args['chain'])
assert not r["write_authorized"]
```


## `ctx.pdb.inspect_udt_byvalue_fanout`

ctx.pdb.inspect_udt_byvalue_fanoutInspect original physical TPI inbound observations for the bounded fanout shape.

**Signature:** `ctx.pdb.inspect_udt_byvalue_fanout(source_name, *, child_index, child_name, parents)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:893](../../workbench/context.py#L893)

**Inputs:** source_name: archive PDB member; child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; 

**Returns:** Dictionary: status, source SHA-256, node_inbound (incoming counts, edge relations and source nodes), requested_parents, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = ctx.pdb.inspect_udt_byvalue_fanout("fanout-source.pdb", **inspect_args['fanout'])
assert not r["write_authorized"]
```


## `workbench.pdb.PDB.inspect_udt_byvalue_fanout`

workbench.pdb.PDB.inspect_udt_byvalue_fanoutInspect original physical TPI inbound observations for the bounded fanout shape.

**Signature:** `workbench.pdb.PDB.inspect_udt_byvalue_fanout(*, child_index, child_name, parents)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:623](../../workbench/pdb.py#L623)

**Inputs:** child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; 

**Returns:** Dictionary: status, source SHA-256, node_inbound (incoming counts, edge relations and source nodes), requested_parents, write_authorized=False, producer_stream_dependency_closure_certified=False and native_abi_certified=False.

**Errors and limitations:** PdbError for missing/ambiguous type identities or unsupported shape/graph. This is observation, not sufficient admission for the writer. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; does not modify streams.

**Example:**

```python
r = dbs['fanout'].inspect_udt_byvalue_fanout(**inspect_args['fanout'])
assert not r["write_authorized"]
```


## `ctx.pdb.inspect_udt_dependency_dag`

ctx.pdb.inspect_udt_dependency_dagPlan original owner-size deltas and exact physical TPI dependency edges without authorizing writing.

**Signature:** `ctx.pdb.inspect_udt_dependency_dag(source_name, *, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:943](../../workbench/context.py#L943)

**Inputs:** source_name: archive PDB member; expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. 

**Returns:** Dictionary: profile, source_sha256, status, topological_owner_indices, original_owner_sizes/proposed_owner_sizes (stringified index keys), dependency_edges, observed_physical_inbound, holds and write_authorized=False.

**Errors and limitations:** PdbError for unsupported shape, invalid pin, non-scalar tail or alignment; extra observed physical edges return held_observed_tpi_dependency rather than authorization. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate bytes generated.

**Example:**

```python
r = ctx.pdb.inspect_udt_dependency_dag("branch_chain-source.pdb", **dag["branch_chain"])
assert r["observed_tpi_owner_edges_exact"] and not r["write_authorized"]
```


## `workbench.pdb.PDB.inspect_udt_dependency_dag`

workbench.pdb.PDB.inspect_udt_dependency_dagPlan original owner-size deltas and exact physical TPI dependency edges without authorizing writing.

**Signature:** `workbench.pdb.PDB.inspect_udt_dependency_dag(*, expected_source_sha256, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:673](../../workbench/pdb.py#L673)

**Inputs:** expected_source_sha256: exact lowercase digest (defaults to archive digest in task wrapper). child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. profile: growth (one parent), fanout (two–four), chain (one plus grandparent), branch_chain (two plus grandparent). chain_parent_index, grandparent_index and grandparent_name are required only for chain and branch_chain; otherwise leave None. 

**Returns:** Dictionary: profile, source_sha256, status, topological_owner_indices, original_owner_sizes/proposed_owner_sizes (stringified index keys), dependency_edges, observed_physical_inbound, holds and write_authorized=False.

**Errors and limitations:** PdbError for unsupported shape, invalid pin, non-scalar tail or alignment; extra observed physical edges return held_observed_tpi_dependency rather than authorization. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Read-only; no candidate bytes generated.

**Example:**

```python
r = dbs['branch_chain'].inspect_udt_dependency_dag(expected_source_sha256=pins["branch_chain"], **dag["branch_chain"])
assert r["observed_tpi_owner_edges_exact"] and not r["write_authorized"]
```


## `ctx.pdb.inspect_udt_forward_mapping`

ctx.pdb.inspect_udt_forward_mappingInspect an explicit original forward/complete class or structure identity pair. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_forward_mapping(source_name, *, forward_index, complete_index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:865](../../workbench/context.py#L865)

**Inputs:** source PDB member name (first argument); forward_index, complete_index: exact original TPI indices, one forward and one complete of the matching kind/name/properties.

**Returns:** Dict: source_sha256, forward_index, complete_index, name, kind, forward_record_sha256, complete_record_sha256, observed_physical_inbound, source_unique_same_kind_name_properties and false ABI/write flags.

**Errors and limitations:** Name equivalence alone does not establish original declaration provenance; external evidence remains required. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
r = ctx.pdb.inspect_udt_forward_mapping("minimal.pdb", forward_index=0x1000, complete_index=0x1009)
assert r["name"] == "ExampleRecord" and not r["mapping_equivalence_abi_certified"]
```


## `workbench.pdb.PDB.inspect_udt_forward_mapping`

workbench.pdb.PDB.inspect_udt_forward_mappingInspect an explicit original forward/complete class or structure identity pair.

**Signature:** `workbench.pdb.PDB.inspect_udt_forward_mapping(*, forward_index, complete_index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:595](../../workbench/pdb.py#L595)

**Inputs:** forward_index, complete_index: exact original TPI indices, one forward and one complete of the matching kind/name/properties.

**Returns:** Dict: source_sha256, forward_index, complete_index, name, kind, forward_record_sha256, complete_record_sha256, observed_physical_inbound, source_unique_same_kind_name_properties and false ABI/write flags.

**Errors and limitations:** Name equivalence alone does not establish original declaration provenance; external evidence remains required. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
r = db.inspect_udt_forward_mapping(forward_index=0x1000, complete_index=0x1009)
assert r["name"] == "ExampleRecord" and not r["mapping_equivalence_abi_certified"]
```


## `ctx.pdb.inspect_udt_resize_dependency_paths`

ctx.pdb.inspect_udt_resize_dependency_pathsClassify bounded reverse TPI routes as value storage, pointer indirection, metadata or unresolved. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_resize_dependency_paths(source_name, *, type_index, name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:858](../../workbench/context.py#L858)

**Inputs:** source PDB member name (first argument); type_index and name; max_nodes=50000, max_edges=200000, max_states=20000, max_depth=20, max_report_paths=128.

**Returns:** Dict: observed_direct_categories, observed_reverse_state_categories, observed_route_state_count, analyzed_state_count, path_samples/truncation, same_name_forward_indices, observed_impact_classification and false closure flags.

**Errors and limitations:** Experimental. A pointer after a value-storage edge cannot erase the earlier size dependency. The scalar-layout prerequisite rejects ExampleRecord. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_udt_resize_dependency_paths("minimal.pdb", type_index=0x1009, name="ExampleRecord"))
```


## `workbench.pdb.PDB.inspect_udt_resize_dependency_paths`

workbench.pdb.PDB.inspect_udt_resize_dependency_pathsClassify bounded reverse TPI routes as value storage, pointer indirection, metadata or unresolved.

**Signature:** `workbench.pdb.PDB.inspect_udt_resize_dependency_paths(*, type_index, name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:589](../../workbench/pdb.py#L589)

**Inputs:** type_index and name; max_nodes=50000, max_edges=200000, max_states=20000, max_depth=20, max_report_paths=128.

**Returns:** Dict: observed_direct_categories, observed_reverse_state_categories, observed_route_state_count, analyzed_state_count, path_samples/truncation, same_name_forward_indices, observed_impact_classification and false closure flags.

**Errors and limitations:** Experimental. A pointer after a value-storage edge cannot erase the earlier size dependency. The scalar-layout prerequisite rejects ExampleRecord. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_udt_resize_dependency_paths(type_index=0x1009, name="ExampleRecord"))
```


## `ctx.pdb.inspect_udt_resize_impact`

ctx.pdb.inspect_udt_resize_impactObserve direct inbound TPI links to an exact complete scalar-layout UDT before considering a resize. Task-side entry point operating on an input ZIP member.

**Signature:** `ctx.pdb.inspect_udt_resize_impact(source_name, *, type_index, name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:851](../../workbench/context.py#L851)

**Inputs:** source PDB member name (first argument); type_index and name identify the exact complete original UDT; max_nodes=50000, max_edges=200000, max_report_edges=256.

**Returns:** Dict: original_size, field_list_index, original_layout_evidence, observed_inbound_count, observed_inbound_relations, inbound_preview/truncation, same_name_forward_indices, observed_tpi_leaf, global_graph_hold_count and false certification flags.

**Errors and limitations:** The bounded scalar-layout reader rejects the bundled ExampleRecord due to its non-scalar member. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion. Input extraction errors may propagate.

**Side effects:** May extract the original into task staging; no candidate file is written.

**Example:**

```python
expect_error(lambda: ctx.pdb.inspect_udt_resize_impact("minimal.pdb", type_index=0x1009, name="ExampleRecord"))
```


## `workbench.pdb.PDB.inspect_udt_resize_impact`

workbench.pdb.PDB.inspect_udt_resize_impactObserve direct inbound TPI links to an exact complete scalar-layout UDT before considering a resize.

**Signature:** `workbench.pdb.PDB.inspect_udt_resize_impact(*, type_index, name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:584](../../workbench/pdb.py#L584)

**Inputs:** type_index and name identify the exact complete original UDT; max_nodes=50000, max_edges=200000, max_report_edges=256.

**Returns:** Dict: original_size, field_list_index, original_layout_evidence, observed_inbound_count, observed_inbound_relations, inbound_preview/truncation, same_name_forward_indices, observed_tpi_leaf, global_graph_hold_count and false certification flags.

**Errors and limitations:** The bounded scalar-layout reader rejects the bundled ExampleRecord due to its non-scalar member. Invalid or unsupported record geometry, budget violations or stale pins where applicable raise PdbError. A successful report is not writer admission, complete dependency closure, native ABI certification or seed promotion.

**Side effects:** Read-only; may read or cache source data in the open PDB.

**Example:**

```python
expect_error(lambda: db.inspect_udt_resize_impact(type_index=0x1009, name="ExampleRecord"))
```


## `ctx.pdb.integrate_complete_udt_correction`

ctx.pdb.integrate_complete_udt_correctionPublish a separately validated candidate for same-index scalar corrections to one complete UDT.

**Signature:** `ctx.pdb.integrate_complete_udt_correction(source_name, output_name, *, type_index, name, corrections, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:817](../../workbench/context.py#L817)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded). evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, corrected_member_count, source/candidate SHA-256, changed_logical_streams and exact differential/graph flags; native_abi_certified, seed_promotion_authorized and full_graph_relocation_authorized false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_complete_udt_correction("staged.pdb", "task-correction.pdb", **correction_args, evidence=correction_evidence)
assert r["corrected_member_count"] == 2 and r["original_type_index"] == udt_index
```


## `workbench.pdb.PDB.integrate_complete_udt_correction`

workbench.pdb.PDB.integrate_complete_udt_correctionPublish a separately validated candidate for same-index scalar corrections to one complete UDT.

**Signature:** `workbench.pdb.PDB.integrate_complete_udt_correction(output, *, expected_source_sha256, type_index, name, corrections, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:557](../../workbench/pdb.py#L557)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; type_index: existing complete class/structure TPI index; name: exact owner name; corrections: 1–8 distinct dictionaries with name, offset (object byte offset), old_type and new_type (supported primitive names of identical width, different native type index; bool8 excluded). evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, corrected_member_count, source/candidate SHA-256, changed_logical_streams and exact differential/graph flags; native_abi_certified, seed_promotion_authorized and full_graph_relocation_authorized false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires a uniquely owned supported scalar field list and unchanged geometry; no arbitrary type replacement, width changes, or relocation. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_complete_udt_correction(root / "direct-correction.pdb", expected_source_sha256=pin, **correction_args, evidence=correction_evidence)
assert r["corrected_member_count"] == 2 and r["original_type_index"] == udt_index
```


## `ctx.pdb.integrate_dependency_batch`

ctx.pdb.integrate_dependency_batchAppend a bounded set of complete dependent native types in one transaction. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_dependency_batch(source_name, output_name, *, structures, enums=(), expected_source_sha256=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1072](../../workbench/context.py#L1072)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact source digest; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types.

**Returns:** Dict: status=validated_candidate_published, new_type_indices, pointer_type_indices, enum_type_indices, array_type_indices, provenance, appended counts, changed streams, differential and graph flags; native_abi_certified and seed_promotion_authorized false.

**Errors and limitations:** Experimental x64 pointer layout. PdbError on unsupported or conflicting geometry, duplicate names, by-value dependency cycles, stale source pin, unproven existing source layouts or occupied output. Pointer cycles are supported; no existing type replacement or general graph relocation. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_dependency_batch("minimal.pdb", "task-batch.pdb", structures=structures)
assert r["appended_type_records"] == 6 and not r["native_abi_certified"]
```


## `workbench.pdb.PDB.integrate_dependency_batch`

workbench.pdb.PDB.integrate_dependency_batchAppend a bounded set of complete dependent native types in one transaction.

**Signature:** `workbench.pdb.PDB.integrate_dependency_batch(output, *, expected_source_sha256, structures, enums=(), allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:784](../../workbench/pdb.py#L784)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact source digest; structures: 2–16 declarations with name, kind (struct/class/union), size 1–65536, 1–32 fields and evidence (1–8 nonempty strings); optional nonvirtual bases. Fields declare name, type, offset, optional access. Supported type grammar includes primitives, pointer_to, by_value, source_by_value, enum, bounded array_of and integral bitfield. enums: 0–16 integral declarations with name/underlying/values/evidence (up to 64 values). Optional transitive-source admission, forward mappings, layout witnesses and tail-padding opt-in must match actual existing source types.

**Returns:** Dict: status=validated_candidate_published, new_type_indices, pointer_type_indices, enum_type_indices, array_type_indices, provenance, appended counts, changed streams, differential and graph flags; native_abi_certified and seed_promotion_authorized false.

**Errors and limitations:** Experimental x64 pointer layout. PdbError on unsupported or conflicting geometry, duplicate names, by-value dependency cycles, stale source pin, unproven existing source layouts or occupied output. Pointer cycles are supported; no existing type replacement or general graph relocation.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = db.integrate_dependency_batch(root / "direct-batch.pdb", expected_source_sha256=pin, structures=structures)
assert r["appended_type_records"] == 6 and not r["native_abi_certified"]
```


## `ctx.pdb.integrate_direct_procedure_type_patch`

ctx.pdb.integrate_direct_procedure_type_patchFill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_direct_procedure_type_patch(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:598](../../workbench/context.py#L598)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, symbol_stream, original_type_slot_offset, parameter_type_indices, signature_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_direct_procedure_type_patch("direct-source.pdb", "direct-task.pdb", **args['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```


## `workbench.pdb.PDB.integrate_direct_procedure_type_patch`

workbench.pdb.PDB.integrate_direct_procedure_type_patchFill an existing zero type slot in one direct global-stream S_GPROC32/S_LPROC32 record and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_direct_procedure_type_patch(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:403](../../workbench/pdb.py#L403)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, symbol_stream, original_type_slot_offset, parameter_type_indices, signature_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Unique direct untyped symbol required; appends one primitive near-C argument list/procedure pair. No S_PROCREF/module association. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['direct'].integrate_direct_procedure_type_patch(root / "direct-direct.pdb", expected_source_sha256=pins['direct'], **args['direct'])
assert r["candidate_sha256"] == file_sha256(candidates['direct'])
```


## `ctx.pdb.integrate_disposable_forward_format`

ctx.pdb.integrate_disposable_forward_formatExplicitly opt in to a one-record size-preserving format-only candidate.

**Signature:** `ctx.pdb.integrate_disposable_forward_format(source_name, output_name, *, plan, expected_plan_sha256, explicit_format_only_opt_in=False)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:450](../../workbench/context.py#L450)

**Inputs:** source_name, output_name; plan: exact disposable_same_size_forward.v1 plan with source, target record, expected candidate and IPI SHA-256, source size, stream roles and expected physical diff offsets; expected_plan_sha256: canonical plan digest; explicit_format_only_opt_in must be True.

**Returns:** Format-only publication proof, not producer admission.

**Errors and limitations:** Requires integrate mode and exact independent candidate hash and physical allowlist (1–16 offsets); rejects absent opt-in before plan use. Example is a deliberate no-opt-in control.

**Side effects:** No output on rejection; source unchanged.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_disposable_forward_format("minimal.pdb", "format.pdb", plan={}, expected_plan_sha256="0"*64))
```


## `ctx.pdb.integrate_enum_forward_completion`

ctx.pdb.integrate_enum_forward_completionComplete one existing LF_ENUM forward without changing its type index or underlying type. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_enum_forward_completion(source_name, output_name, *, name, type_index, enumerators, underlying, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:551](../../workbench/context.py#L551)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact lowercase hash; name and type_index: unique enum forward identity; enumerators: 1–32 distinct (name, integer) pairs; underlying: matching supported integral primitive (including supported CodeView aliases); evidence: nonempty source and enumerators strings, each at most 2048 UTF-8 bytes.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false. Also underlying_type_index, original_unique_name, enumerator_count and inbound_type_references_preserved.

**Errors and limitations:** PdbError for unsupported forward properties, changed underlying type, malformed or out-of-range values, missing evidence, stale hash or invalid output. Evidence strings do not prove original declaration semantics. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_enum_forward_completion("forwards.pdb", "task-enum.pdb", **enum_args)
assert r["completed_type_index"] == enum_index and r["enumerator_count"] == 2
```


## `workbench.pdb.PDB.integrate_enum_forward_completion`

workbench.pdb.PDB.integrate_enum_forward_completionComplete one existing LF_ENUM forward without changing its type index or underlying type.

**Signature:** `workbench.pdb.PDB.integrate_enum_forward_completion(output, *, expected_source_sha256, name, type_index, enumerators, underlying, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:371](../../workbench/pdb.py#L371)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact lowercase hash; name and type_index: unique enum forward identity; enumerators: 1–32 distinct (name, integer) pairs; underlying: matching supported integral primitive (including supported CodeView aliases); evidence: nonempty source and enumerators strings, each at most 2048 UTF-8 bytes.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false. Also underlying_type_index, original_unique_name, enumerator_count and inbound_type_references_preserved.

**Errors and limitations:** PdbError for unsupported forward properties, changed underlying type, malformed or out-of-range values, missing evidence, stale hash or invalid output. Evidence strings do not prove original declaration semantics.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = forward_db.integrate_enum_forward_completion(root / "direct-enum.pdb", expected_source_sha256=forward_pin, **enum_args)
assert r["completed_type_index"] == enum_index and r["enumerator_count"] == 2
```


## `ctx.pdb.integrate_fixture_catalog`

ctx.pdb.integrate_fixture_catalogPublish the exact GW12 mixed catalog transaction.

**Signature:** `ctx.pdb.integrate_fixture_catalog(source_name, catalog_name, output_name, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:226](../../workbench/context.py#L226)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. catalog_name: archive JSON; plan: exact freshly rebuilt catalog plan; expected_source_sha256: pinned source.

**Returns:** Independent saved-catalog differential including candidate_sha256 and exact_fixture_only.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** One disposable candidate; no source mutation.

**Example:**

```python
r = ctx.pdb.integrate_fixture_catalog("minimal.pdb", "catalog.json", "catalog-task.pdb", plan=catalog_plan, expected_source_sha256=pin)
assert r["exact_fixture_only"]
```


## `workbench.pdb.PDB.integrate_fixture_catalog`

workbench.pdb.PDB.integrate_fixture_catalogPublish the exact GW12 mixed catalog transaction.

**Signature:** `workbench.pdb.PDB.integrate_fixture_catalog(output, *, plan, catalog, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:101](../../workbench/pdb.py#L101)

**Inputs:** output: absent separate PDB path. catalog: fixed mapping; plan: exact freshly rebuilt catalog plan; expected_source_sha256: pinned source.

**Returns:** Independent saved-catalog differential including candidate_sha256 and exact_fixture_only.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** One disposable candidate; no source mutation.

**Example:**

```python
r = db.integrate_fixture_catalog(root / "catalog-direct.pdb", plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["exact_fixture_only"]
```


## `ctx.pdb.integrate_fixture_enum_method`

ctx.pdb.integrate_fixture_enum_methodPublish GW11 exact enum and near64 member fixture adapter.

**Signature:** `ctx.pdb.integrate_fixture_enum_method(source_name, output_name, *, plan, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:435](../../workbench/context.py#L435)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_enum_method("minimal.pdb", "enum_method-task.pdb", plan=plan, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.integrate_fixture_enum_method`

workbench.pdb.PDB.integrate_fixture_enum_methodPublish GW11 exact enum and near64 member fixture adapter.

**Signature:** `workbench.pdb.PDB.integrate_fixture_enum_method(output, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:84](../../workbench/pdb.py#L84)

**Inputs:** output: absent separate PDB path. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW11_EXACT_ENUM_METHOD_FIXTURE_V1 and fixed two intents, enum_add and method_associate.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: db.integrate_fixture_enum_method(root / "enum_method-direct.pdb", plan=plan, expected_source_sha256=pin))
```


## `ctx.pdb.integrate_fixture_forward_completion`

ctx.pdb.integrate_fixture_forward_completionComplete the exact GW09 fixture forward in its existing slot and append the fixed by-value owner.

**Signature:** `ctx.pdb.integrate_fixture_forward_completion(source_name, output_name, *, profile, expected_target_record_sha256, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:267](../../workbench/context.py#L267)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. profile: GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1; expected_target_record_sha256: exact raw target pin; expected_source_sha256: exact fixture pin.

**Returns:** Proof including original_type_index_preserved, original_pointer_index_preserved, appended_records and candidate_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Writes a disposable candidate only on exact admission.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_forward_completion("minimal.pdb", "forward-task.pdb", profile=forward_profile, expected_target_record_sha256="0"*64, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.integrate_fixture_forward_completion`

workbench.pdb.PDB.integrate_fixture_forward_completionComplete the exact GW09 fixture forward in its existing slot and append the fixed by-value owner.

**Signature:** `workbench.pdb.PDB.integrate_fixture_forward_completion(output, *, expected_source_sha256, profile, expected_target_record_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:59](../../workbench/pdb.py#L59)

**Inputs:** output: absent separate PDB path. profile: GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1; expected_target_record_sha256: exact raw target pin; expected_source_sha256: exact fixture pin.

**Returns:** Proof including original_type_index_preserved, original_pointer_index_preserved, appended_records and candidate_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Writes a disposable candidate only on exact admission.

**Example:**

```python
reject(lambda: db.integrate_fixture_forward_completion(root / "forward-direct.pdb", profile=forward_profile, expected_target_record_sha256="0"*64, expected_source_sha256=pin))
```


## `ctx.pdb.integrate_fixture_indexed_ipi_forward`

ctx.pdb.integrate_fixture_indexed_ipi_forwardPublish GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `ctx.pdb.integrate_fixture_indexed_ipi_forward(source_name, output_name, *, plan, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:412](../../workbench/context.py#L412)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_fixture_indexed_ipi_forward("minimal.pdb", "indexed_ipi_forward-task.pdb", plan=plan, expected_source_sha256=pin))
```


## `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward`

workbench.pdb.PDB.integrate_fixture_indexed_ipi_forwardPublish GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward(output, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:72](../../workbench/pdb.py#L72)

**Inputs:** output: absent separate PDB path. plan: exact held plan; expected_source_sha256: source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Verified synthetic candidate report including candidate_sha256 and plan_sha256.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Candidate only, no mutation of original.

**Example:**

```python
reject(lambda: db.integrate_fixture_indexed_ipi_forward(root / "indexed_ipi_forward-direct.pdb", plan=plan, expected_source_sha256=pin))
```


## `ctx.pdb.integrate_fixture_mixed_candidate`

ctx.pdb.integrate_fixture_mixed_candidatePublish the fixed GW08 mixed type/public candidate in one clone.

**Signature:** `ctx.pdb.integrate_fixture_mixed_candidate(source_name, output_name, *, profile, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:253](../../workbench/context.py#L253)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. expected_source_sha256: exact fixture pin; profile: SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80 or COMPILER_NATIVE_7_PUBLICS_INDEXED_V80, matching the source.

**Returns:** Independent proof with new_type_records=6, new_public_symbols=1, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Creates disposable candidate; source unchanged.

**Example:**

```python
r = ctx.pdb.integrate_fixture_mixed_candidate("minimal.pdb", "mixed-task.pdb", expected_source_sha256=pin, profile=mixed_profile)
assert r["new_type_records"] == 6 and r["new_public_symbols"] == 1
```


## `workbench.pdb.PDB.integrate_fixture_mixed_candidate`

workbench.pdb.PDB.integrate_fixture_mixed_candidatePublish the fixed GW08 mixed type/public candidate in one clone.

**Signature:** `workbench.pdb.PDB.integrate_fixture_mixed_candidate(output, *, expected_source_sha256, profile)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:50](../../workbench/pdb.py#L50)

**Inputs:** output: absent separate PDB path. expected_source_sha256: exact fixture pin; profile: SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80 or COMPILER_NATIVE_7_PUBLICS_INDEXED_V80, matching the source.

**Returns:** Independent proof with new_type_records=6, new_public_symbols=1, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Creates disposable candidate; source unchanged.

**Example:**

```python
r = db.integrate_fixture_mixed_candidate(root / "mixed-direct.pdb", expected_source_sha256=pin, profile=mixed_profile)
assert r["new_type_records"] == 6 and r["new_public_symbols"] == 1
```


## `ctx.pdb.integrate_forward_completion`

ctx.pdb.integrate_forward_completionComplete one pre-existing UDT forward at its original TPI index. Task archive wrapper.

**Signature:** `ctx.pdb.integrate_forward_completion(source_name, output_name, *, name, type_index, size, fields, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:535](../../workbench/context.py#L535)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; source pin defaults to archive hash; expected_source_sha256: exact lowercase hash; name: unique existing LF_CLASS/LF_STRUCTURE forward name; type_index >=0x1000; size 1–65536; fields: 1–32 named editing.Field primitive scalar entries, contiguous layout without gaps, matching widths.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false.

**Errors and limitations:** PdbError on stale pin, duplicate or nonforward identity, observed inbound dependent, unsupported properties or invalid layout; no arbitrary dependency remapping or ABI certification. Task writing is rejected in research mode.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = ctx.pdb.integrate_forward_completion("forwards.pdb", "task-udt.pdb", **udt_args)
assert r["completed_type_index"] == udt_index and not r["seed_promotion_authorized"]
```


## `workbench.pdb.PDB.integrate_forward_completion`

workbench.pdb.PDB.integrate_forward_completionComplete one pre-existing UDT forward at its original TPI index.

**Signature:** `workbench.pdb.PDB.integrate_forward_completion(output, *, expected_source_sha256, name, type_index, size, fields)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:363](../../workbench/pdb.py#L363)

**Inputs:** output: new absent filesystem path; expected_source_sha256: exact lowercase hash; name: unique existing LF_CLASS/LF_STRUCTURE forward name; type_index >=0x1000; size 1–65536; fields: 1–32 named editing.Field primitive scalar entries, contiguous layout without gaps, matching widths.

**Returns:** Dict: status=validated_candidate_published, source/candidate SHA-256, completed_type_index/name, original and candidate record counts, appended_type_records, changed streams, graph and independent differential flags, explicit holds; general graph write and promotion flags false.

**Errors and limitations:** PdbError on stale pin, duplicate or nonforward identity, observed inbound dependent, unsupported properties or invalid layout; no arbitrary dependency remapping or ABI certification.

**Side effects:** Publishes a separately validated candidate without overwriting the original or existing output.

**Example:**

```python
r = forward_db.integrate_forward_completion(root / "direct-udt.pdb", expected_source_sha256=forward_pin, **udt_args)
assert r["completed_type_index"] == udt_index and not r["seed_promotion_authorized"]
```


## `ctx.pdb.integrate_heterogeneous_member_batch`

ctx.pdb.integrate_heterogeneous_member_batchAssociate one to four existing publics with independently declared nonstatic near64 member methods and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_heterogeneous_member_batch(source_name, output_name, *, associations, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:645](../../workbench/context.py#L645)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). Each row additionally requires exact original owner_index and owner_name, this_const boolean, return_type (primitive or void), parameters (up to 8 primitives) and signature_evidence (1–8 nonblank strings).

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, types (name, type_index, owner_index, this_const), independent_stream_and_method_differential.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_heterogeneous_member_batch("member-source.pdb", "member-task.pdb", **args['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```


## `workbench.pdb.PDB.integrate_heterogeneous_member_batch`

workbench.pdb.PDB.integrate_heterogeneous_member_batchAssociate one to four existing publics with independently declared nonstatic near64 member methods and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_heterogeneous_member_batch(output, *, expected_source_sha256, associations)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:430](../../workbench/pdb.py#L430)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). Each row additionally requires exact original owner_index and owner_name, this_const boolean, return_type (primitive or void), parameters (up to 8 primitives) and signature_evidence (1–8 nonblank strings).

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, types (name, type_index, owner_index, this_const), independent_stream_and_method_differential.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and indexes only; original complete or supported forward owner, nonstatic near64 methods; no speculative owner or ABI. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['member'].integrate_heterogeneous_member_batch(root / "member-direct.pdb", expected_source_sha256=pins['member'], **args['member'])
assert r["candidate_sha256"] == file_sha256(candidates['member'])
```


## `ctx.pdb.integrate_member_type_retarget`

ctx.pdb.integrate_member_type_retargetPublish a separately validated candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `ctx.pdb.integrate_member_type_retarget(source_name, output_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:792](../../workbench/context.py#L792)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, fieldlist_index, member_type_byte_offset, old/new_type_index, hashes, changed streams, independent_differential_verified, source_candidate_graph_verified, source_unchanged and atomic_no_overwrite_publication; no ABI or stable/promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_member_type_retarget("staged.pdb", "task-member.pdb", **member_args, evidence=member_evidence)
assert r["independent_differential_verified"] and r["new_type_index"] == 0x74
```


## `workbench.pdb.PDB.integrate_member_type_retarget`

workbench.pdb.PDB.integrate_member_type_retargetPublish a separately validated candidate for one existing LF_MEMBER signedness slot rewrite.

**Signature:** `workbench.pdb.PDB.integrate_member_type_retarget(output, *, expected_source_sha256, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:539](../../workbench/pdb.py#L539)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; fieldlist_index: existing TPI field-list index; member_type_byte_offset: byte offset of the four-byte type slot in the full serialized CodeView record (including length and leaf, minimum 8; not the member object offset); old_type_index and new_type_index must be 0x74 and 0x75 in either order (T_INT4/T_UINT4). evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, fieldlist_index, member_type_byte_offset, old/new_type_index, hashes, changed streams, independent_differential_verified, source_candidate_graph_verified, source_unchanged and atomic_no_overwrite_publication; no ABI or stable/promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI, a uniquely source-backed member slot, one class/structure owner and a unique resulting record. Not a generic member type or width replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_member_type_retarget(root / "direct-member.pdb", expected_source_sha256=pin, **member_args, evidence=member_evidence)
assert r["independent_differential_verified"] and r["new_type_index"] == 0x74
```


## `ctx.pdb.integrate_pointer_referent_retarget`

ctx.pdb.integrate_pointer_referent_retargetPublish a separately validated candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `ctx.pdb.integrate_pointer_referent_retarget(source_name, output_name, *, pointer_index, old_target_index, new_target_index, evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:730](../../workbench/context.py#L730)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, pointer_type_index, old/new_target_index, hashes, changed streams, source_graph_verified, candidate_graph_verified, exact_slot_and_hash_differential_passed, no_type_index_relocation and explicit_holds; native_type_semantics_certified false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_pointer_referent_retarget("staged.pdb", "task-pointer.pdb", **pointer_args, evidence=pointer_evidence)
assert r["exact_slot_and_hash_differential_passed"] and r["new_target_index"] == new_modifier
```


## `workbench.pdb.PDB.integrate_pointer_referent_retarget`

workbench.pdb.PDB.integrate_pointer_referent_retargetPublish a separately validated candidate for one existing LF_POINTER referent slot rewrite.

**Signature:** `workbench.pdb.PDB.integrate_pointer_referent_retarget(output, *, expected_source_sha256, pointer_index, old_target_index, new_target_index, evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:482](../../workbench/pdb.py#L482)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; pointer_index, old_target_index, new_target_index: existing TPI indices >=0x1000, distinct old/new indices. Old and new targets must be existing LF_MODIFIER records with matching raw modifier attributes; the pointer must have the admitted 12-byte record shape. evidence: 1–8 nonempty strings, each <=2048 UTF-8 bytes (the default empty tuple is rejected).

**Returns:** Dict: validated_candidate_published, pointer_type_index, old/new_target_index, hashes, changed streams, source_graph_verified, candidate_graph_verified, exact_slot_and_hash_differential_passed, no_type_index_relocation and explicit_holds; native_type_semantics_certified false.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires indexed V80 TPI with no auxiliary hash stream, exact source-backed reference and unique candidate record identity. Does not allocate a new type or permit general pointer/graph rewriting. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_pointer_referent_retarget(root / "direct-pointer.pdb", expected_source_sha256=pin, **pointer_args, evidence=pointer_evidence)
assert r["exact_slot_and_hash_differential_passed"] and r["new_target_index"] == new_modifier
```


## `ctx.pdb.integrate_procedure_batch_association`

ctx.pdb.integrate_procedure_batch_associationAssociate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature and publish a disposable candidate. **P08A candidate:** the modern line-free zero-reference trailer is preserved outside the symbol region; see the [qualification record](../schemas/QUALIFICATION.md). The historical fixture in this example is still an internal control.

**Signature:** `ctx.pdb.integrate_procedure_batch_association(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:626](../../workbench/context.py#L626)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, module_streams, wire_imods, new_procedure_type_index, appended_type_records, exact_reference_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_procedure_batch_association("batch-source.pdb", "batch-task.pdb", **args['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```


## `workbench.pdb.PDB.integrate_procedure_batch_association`

workbench.pdb.PDB.integrate_procedure_batch_associationAssociate two to 100 distinct existing publics with canonical module procedures using one shared primitive signature and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_procedure_batch_association(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:420](../../workbench/pdb.py#L420)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: sequence of exact dictionaries containing name, section, offset, zero-based module_index, positive length, and evidence (exact prototype/range/abi string mapping). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, module_streams, wire_imods, new_procedure_type_index, appended_type_records, exact_reference_readback_checked.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Canonical line-free modules and GSI/PSI only; disjoint ranges and unique exact public identities required. Module indices zero-based, wire module IDs one-based. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. The runnable example uses a historical synthetic canonical fixture that passes internal raw differential checks but fails LLVM 19.1.7 full readback before and after editing. It is not a standards-qualified PDB generation example. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['batch'].integrate_procedure_batch_association(root / "batch-direct.pdb", expected_source_sha256=pins['batch'], **args['batch'])
assert r["candidate_sha256"] == file_sha256(candidates['batch'])
```


## `ctx.pdb.integrate_producer_module_slot_batch`

ctx.pdb.integrate_producer_module_slot_batchFill two to four existing zero module procedure slots with one shared primitive signature and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_producer_module_slot_batch(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:677](../../workbench/context.py#L677)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. associations: two to four dictionaries with exact name, section, offset, zero-based module_index, reference_offset (original global-record byte offset), evidence (nonblank string). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, new_procedure_type_index, module_streams, public_anchor_count, original_producer_indexes_unchanged.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_producer_module_slot_batch("slots-source.pdb", "slots-task.pdb", **args['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```


## `workbench.pdb.PDB.integrate_producer_module_slot_batch`

workbench.pdb.PDB.integrate_producer_module_slot_batchFill two to four existing zero module procedure slots with one shared primitive signature and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_producer_module_slot_batch(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:448](../../workbench/pdb.py#L448)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. associations: two to four dictionaries with exact name, section, offset, zero-based module_index, reference_offset (original global-record byte offset), evidence (nonblank string). return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. signature_evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and association_count, new_procedure_type_index, module_streams, public_anchor_count, original_producer_indexes_unchanged.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. At least one exact public anchor and unique original untyped module references; no module/global index rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['slots'].integrate_producer_module_slot_batch(root / "slots-direct.pdb", expected_source_sha256=pins['slots'], **args['slots'])
assert r["candidate_sha256"] == file_sha256(candidates['slots'])
```


## `ctx.pdb.integrate_producer_module_type_slot`

ctx.pdb.integrate_producer_module_type_slotFill one existing zero procedure type slot in an original S_PROCREF-backed module and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_producer_module_type_slot(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:702](../../workbench/context.py#L702)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, procedure_identity, preserved_mixed_gsi_psi_dbi_c13.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_producer_module_type_slot("slot-source.pdb", "slot-task.pdb", **args['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```


## `workbench.pdb.PDB.integrate_producer_module_type_slot`

workbench.pdb.PDB.integrate_producer_module_type_slotFill one existing zero procedure type slot in an original S_PROCREF-backed module and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_producer_module_type_slot(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:464](../../workbench/pdb.py#L464)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. name: exact nonempty symbol name; section: positive one-based segment; offset: unsigned 32-bit section-relative location. return_type: supported primitive name or void; parameters: list/tuple of up to 16 supported primitive names. evidence: list/tuple of 1–8 nonblank source claims, up to 2048 UTF-8 bytes each. 

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_procedure_type_index, new_argument_list_index, procedure_identity, preserved_mixed_gsi_psi_dbi_c13.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Exactly one existing untyped reference with matching public name and location; no new module or global symbols. Preserves original GSI/PSI/DBI/C13. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['slot'].integrate_producer_module_type_slot(root / "slot-direct.pdb", expected_source_sha256=pins['slot'], **args['slot'])
assert r["candidate_sha256"] == file_sha256(candidates['slot'])
```


## `ctx.pdb.integrate_public_symbol_append`

ctx.pdb.integrate_public_symbol_appendAppend public names and update the PSI in the admitted small synthetic canonical producer and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_public_symbol_append(source_name, output_name, *, symbols, producer_profile, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:341](../../workbench/context.py#L341)

**Inputs:** source_name: original archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. symbols: one to sixteen exact dictionaries with printable ASCII name (1–128 characters), segment (positive one-based), offset (uint32), flags (0–3); producer_profile must equal SYNTHETIC_CANONICAL_PSI_V1; evidence: 12–2048 character nonblank synthetic-profile claim.

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_publics, original_publics, independent_psi_and_global_differential, gsi_dbi_and_all_other_streams_preserved.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied.  Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_public_symbol_append("public-source.pdb", "public-task.pdb", **args['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```


## `workbench.pdb.PDB.integrate_public_symbol_append`

workbench.pdb.PDB.integrate_public_symbol_appendAppend public names and update the PSI in the admitted small synthetic canonical producer and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_public_symbol_append(output, *, expected_source_sha256, symbols, producer_profile, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:282](../../workbench/pdb.py#L282)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. symbols: one to sixteen exact dictionaries with printable ASCII name (1–128 characters), segment (positive one-based), offset (uint32), flags (0–3); producer_profile must equal SYNTHETIC_CANONICAL_PSI_V1; evidence: 12–2048 character nonblank synthetic-profile claim.

**Returns:** Dictionary with status, source/candidate SHA-256, changed_logical_streams and new_publics, original_publics, independent_psi_and_global_differential, gsi_dbi_and_all_other_streams_preserved.

**Errors and limitations:** PdbError on unsupported profile, identity or signature, stale source pin, missing evidence, unexpected differential or occupied output. Filesystem errors can propagate. Source at most 1 MiB, exact canonical GSI/PSI/DBI profile; rejects name/address collisions and invalid sections. Original GSI and DBI preserved. Native PE mapping not certified; no mixed-producer rebuild. No native ABI/range certification, generic producer serialization, debugger import or seed promotion is implied. 

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['public'].integrate_public_symbol_append(root / "public-direct.pdb", expected_source_sha256=pins['public'], **args['public'])
assert r["candidate_sha256"] == file_sha256(candidates['public'])
```


## `ctx.pdb.integrate_synthetic_ipi_forward_batch`

ctx.pdb.integrate_synthetic_ipi_forward_batchConvert explicitly selected scratch complete UDTs to forward records in a synthetic indexed nonempty-IPI fixture.

**Signature:** `ctx.pdb.integrate_synthetic_ipi_forward_batch(source_name, output_name, *, producer_profile, targets, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/context.py:373](../../workbench/context.py#L373)

**Inputs:** source_name: archived PDB; output_name: new .pdb output member. producer_profile: exact name SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1, source_sha256, ipi_udt_source_type_indices and compiler_fixture_provenance; targets: type_index, kind, name, raw_record_sha256 rows; evidence: synthetic provenance; expected_source_sha256: exact digest.

**Returns:** Candidate proof including converted_type_indices, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** PdbError for invalid profile, unsupported indexed geometry, inbound dependencies or stale pins. Example deliberately supplies invalid profile/targets; no general producer admission.

**Side effects:** Disposable candidate only; preserves original IPI and unrelated streams.

**Example:**

```python
reject(lambda: ctx.pdb.integrate_synthetic_ipi_forward_batch("minimal.pdb", "ipi-task.pdb", expected_source_sha256=pin, producer_profile={}, targets=[], evidence=explanation))
```


## `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch`

workbench.pdb.PDB.integrate_synthetic_ipi_forward_batchConvert explicitly selected scratch complete UDTs to forward records in a synthetic indexed nonempty-IPI fixture.

**Signature:** `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch(output, *, expected_source_sha256, producer_profile, targets, evidence)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** [workbench/pdb.py:302](../../workbench/pdb.py#L302)

**Inputs:** output: absent separate PDB path. producer_profile: exact name SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1, source_sha256, ipi_udt_source_type_indices and compiler_fixture_provenance; targets: type_index, kind, name, raw_record_sha256 rows; evidence: synthetic provenance; expected_source_sha256: exact digest.

**Returns:** Candidate proof including converted_type_indices, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** PdbError for invalid profile, unsupported indexed geometry, inbound dependencies or stale pins. Example deliberately supplies invalid profile/targets; no general producer admission.

**Side effects:** Disposable candidate only; preserves original IPI and unrelated streams.

**Example:**

```python
reject(lambda: db.integrate_synthetic_ipi_forward_batch(root / "ipi-direct.pdb", expected_source_sha256=pin, producer_profile={}, targets=[], evidence=explanation))
```


## `ctx.pdb.integrate_tpi_append`

ctx.pdb.integrate_tpi_appendTask wrapper for the bounded primitive TPI append transaction.

**Signature:** `ctx.pdb.integrate_tpi_append(source_name, output_name, *, name, size, fields, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:519](../../workbench/context.py#L519)

**Inputs:** source_name: input member; output_name: new safe .pdb output member; name: new structure name; size: 1–65536 bytes; fields: 1–32 editing.Field objects with supported scalar primitive names, nonnegative offsets and optional exact widths. expected_source_sha256 is an exact lowercase hash of the source. Layout must be contiguous, without unproven gaps or overlaps. If omitted, the pin comes from the verified input archive.

**Returns:** Dict: status=validated_candidate_published, scope=SINGLE_PRIMITIVE_STRUCT_TPI_APPEND, source/candidate SHA-256, new_type_index/name, appended_type_records=2, changed_logical_streams, source/candidate graph checks, independent_append_differential_passed, atomic_no_overwrite_publication and explicit_holds. No seed promotion.

**Errors and limitations:** PdbError on stale source hash, unsupported source/editor geometry, invalid fields/layout, occupied or aliased output, unexpected candidate changes or failed independent readback. Destination parent must exist. Publication requires same-filesystem hard-link support; filesystem errors can propagate. Research mode rejects writing; output member name must be safe and end in .pdb.

**Side effects:** Extracts input and writes a candidate under the task output directory; original archived input is unchanged.

**Example:**

```python
r = ctx.pdb.integrate_tpi_append("minimal.pdb", "task-append.pdb", name="ExampleScalar", size=4, fields=scalar_fields)
assert r["candidate_sha256"] == file_sha256(scalar_pdb)
```


## `workbench.pdb.PDB.integrate_tpi_append`

workbench.pdb.PDB.integrate_tpi_appendAppend a single synthetic or independently evidenced primitive structure and its field list to a separate candidate.

**Signature:** `workbench.pdb.PDB.integrate_tpi_append(output, *, expected_source_sha256, name, size, fields)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:357](../../workbench/pdb.py#L357)

**Inputs:** output: absent filesystem path; name: new structure name; size: 1–65536 bytes; fields: 1–32 editing.Field objects with supported scalar primitive names, nonnegative offsets and optional exact widths. expected_source_sha256 is an exact lowercase hash of the source. Layout must be contiguous, without unproven gaps or overlaps.

**Returns:** Dict: status=validated_candidate_published, scope=SINGLE_PRIMITIVE_STRUCT_TPI_APPEND, source/candidate SHA-256, new_type_index/name, appended_type_records=2, changed_logical_streams, source/candidate graph checks, independent_append_differential_passed, atomic_no_overwrite_publication and explicit_holds. No seed promotion.

**Errors and limitations:** PdbError on stale source hash, unsupported source/editor geometry, invalid fields/layout, occupied or aliased output, unexpected candidate changes or failed independent readback. Destination parent must exist. Publication requires same-filesystem hard-link support; filesystem errors can propagate.

**Side effects:** Writes one new candidate file atomically without overwriting an existing destination; temporary sibling is removed. Source is hash-checked and unchanged.

**Example:**

```python
r = db.integrate_tpi_append(root / "direct-append.pdb", expected_source_sha256=pin, name="ExampleScalar", size=4, fields=scalar_fields)
assert r["appended_type_records"] == 2
```


## `ctx.pdb.integrate_tpi_typed_append`

ctx.pdb.integrate_tpi_typed_appendTask wrapper for the experimental exact-index existing-UDT append.

**Signature:** `ctx.pdb.integrate_tpi_typed_append(source_name, output_name, *, name, size, fields, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1056](../../workbench/context.py#L1056)

**Inputs:** source_name: input member; output_name: new safe .pdb member; name and size as for primitive append; fields: 1–32 editing.Field objects, at least one with integer original complete TPI index >=0x1000 instead of a primitive string; evidence: exactly declaration and layout keys, each nonempty string up to 2048 UTF-8 bytes; expected_source_sha256 exact source digest. Referenced UDTs must be uniquely named complete plain scalar-member structures/classes, gap-free with supported properties and canonical raw member framing. Source pin may default to archive hash.

**Returns:** Dict: status=validated_candidate_published, operation, new_type_index/name, source_type_indices and source_type_provenance (original index/name/size and record/field-list hashes), source/candidate hashes, external_evidence, appended_type_records=2, changed_logical_streams, independent differential and graph verification flags, explicit_holds; ABI and promotion flags false.

**Errors and limitations:** Experimental bounded operation. PdbError for stale pins, no existing UDT reference, forward or unsupported source type, duplicate name, gaps/overlaps, invalid evidence, or invalid output; filesystem errors may propagate. Evidence strings are assertions, not independently verified source declarations. Research mode rejects writing.

**Side effects:** Writes a new task output candidate; original archived member remains unchanged.

**Example:**

```python
r = ctx.pdb.integrate_tpi_typed_append("scalar.pdb", "task-typed.pdb", name="ExampleWrapper", size=4, fields=typed_fields, evidence=evidence)
assert r["candidate_sha256"] == file_sha256(typed_pdb)
```


## `workbench.pdb.PDB.integrate_tpi_typed_append`

workbench.pdb.PDB.integrate_tpi_typed_appendAppend one structure embedding an exact original complete UDT by value.

**Signature:** `workbench.pdb.PDB.integrate_tpi_typed_append(output, *, expected_source_sha256, name, size, fields, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:769](../../workbench/pdb.py#L769)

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


## `ctx.pdb.integrate_typed_vmt_batch`

ctx.pdb.integrate_typed_vmt_batchTask-scoped entrypoint for the same append-only typed x64 VMT candidate.

**Signature:** `ctx.pdb.integrate_typed_vmt_batch(source_name, output_name, *, tables, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1041](../../workbench/context.py#L1041)

**Inputs:** source_name: archived PDB; output_name: new .pdb archive member; expected_source_sha256: optional explicit pin (defaults to archived input hash); tables: 1–4 mappings with exact name, owner_index, owner_name, slots, evidence keys; 1–16 slots per table, at most 32 total. Each slot contains name, offset (= 8 × zero-based position), signature_index of an original LF_MFUNCTION for the unique original complete owner. Evidence requires declaration, layout, slot_order, owner_identity (nonempty text).

**Returns:** Same validated publication report as direct writer.

**Errors and limitations:** Research mode or wrong extension rejected before writing. Rejects stale pins, occupied destinations, unsupported/mismatching original receiver, duplicate names, gaps, nonmethod signatures and unsupported source geometry. Synthetic evidence is not original ABI evidence; no original VMT address, vptr or function identity is inferred.

**Side effects:** Stages input via task context and writes separate output candidate only on successful admission.

**Example:**

```python
r = ctx.pdb.integrate_typed_vmt_batch("vmt-source.pdb", "vmt-task.pdb", tables=tables)
assert r["appended_tpi_records"] == 4 and not r["native_abi_certified"]
```


## `workbench.pdb.PDB.integrate_typed_vmt_batch`

workbench.pdb.PDB.integrate_typed_vmt_batchPublish an append-only batch of complete x64 method-pointer table UDTs.

**Signature:** `workbench.pdb.PDB.integrate_typed_vmt_batch(output, *, expected_source_sha256, tables)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:757](../../workbench/pdb.py#L757)

**Inputs:** output: absent separate path with existing parent; expected_source_sha256: exact lowercase SHA-256; tables: 1–4 mappings with exact name, owner_index, owner_name, slots, evidence keys; 1–16 slots per table, at most 32 total. Each slot contains name, offset (= 8 × zero-based position), signature_index of an original LF_MFUNCTION for the unique original complete owner. Evidence requires declaration, layout, slot_order, owner_identity (nonempty text).

**Returns:** Validated publication report with table indices, sizes, pointer indices, append count and changed logical streams. Each slot adds one pointer record; each table adds a field list and complete UDT. Native ABI, external importer and seed promotion remain false.

**Errors and limitations:** Rejects stale pins, occupied destinations, unsupported/mismatching original receiver, duplicate names, gaps, nonmethod signatures and unsupported source geometry. Synthetic evidence is not original ABI evidence; no original VMT address, vptr or function identity is inferred.

**Side effects:** Atomically publishes separate candidate without overwriting; original source and existing TPI records preserved.

**Example:**

```python
r = db.integrate_typed_vmt_batch(root / "vmt-direct.pdb", expected_source_sha256=pin, tables=tables)
assert r["appended_tpi_records"] == 4 and r["tables"][0]["size"] == 16
```


## `ctx.pdb.integrate_udt_byvalue_branch_chain`

ctx.pdb.integrate_udt_byvalue_branch_chainGrow one child, exactly two parents and one grandparent and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_branch_chain(source_name, output_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:987](../../workbench/context.py#L987)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes mappings keyed by owner index, owner indices, hashes and independent raw oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly two child->parent links and one selected parent->grandparent link; no additional inbound references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_branch_chain("branch_chain-source.pdb", "branch_chain-task.pdb", evidence=evidence["branch_chain"], **args["branch_chain"])
assert sorted(r["candidate_sizes"].values()) == [12,16,20,20]
```


## `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain`

workbench.pdb.PDB.integrate_udt_byvalue_branch_chainGrow one child, exactly two parents and one grandparent and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain(output, *, expected_source_sha256, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:705](../../workbench/pdb.py#L705)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; chain_parent_index selects the parent embedded in the grandparent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes mappings keyed by owner index, owner indices, hashes and independent raw oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly two child->parent links and one selected parent->grandparent link; no additional inbound references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['branch_chain'].integrate_udt_byvalue_branch_chain(root / "branch_chain-direct.pdb", expected_source_sha256=pins["branch_chain"], evidence=evidence["branch_chain"], **args["branch_chain"])
assert sorted(r["candidate_sizes"].values()) == [12,16,20,20]
```


## `ctx.pdb.integrate_udt_byvalue_chain`

ctx.pdb.integrate_udt_byvalue_chainGrow a terminal three-owner by-value chain and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_chain(source_name, output_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:924](../../workbench/context.py#L924)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes in child/parent/grandparent order, indices, hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly child -> parent -> grandparent, no additional inbound edges or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_chain("chain-source.pdb", "chain-task.pdb", evidence=evidence["chain"], **args["chain"])
assert r["candidate_sizes"] == [12,16,20]
```


## `workbench.pdb.PDB.integrate_udt_byvalue_chain`

workbench.pdb.PDB.integrate_udt_byvalue_chainGrow a terminal three-owner by-value chain and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_chain(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:653](../../workbench/pdb.py#L653)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; grandparent_index and grandparent_name identify the complete grandparent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, chain_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_sizes and candidate_sizes in child/parent/grandparent order, indices, hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Exactly child -> parent -> grandparent, no additional inbound edges or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['chain'].integrate_udt_byvalue_chain(root / "chain-direct.pdb", expected_source_sha256=pins["chain"], evidence=evidence["chain"], **args["chain"])
assert r["candidate_sizes"] == [12,16,20]
```


## `ctx.pdb.integrate_udt_byvalue_fanout`

ctx.pdb.integrate_udt_byvalue_fanoutGrow one child and two to four terminal by-value parents and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_fanout(source_name, output_name, *, child_index, child_name, parents, new_field, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:899](../../workbench/context.py#L899)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original/new child size, parents (original/new size and reference geometry), hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Each parent must be an observed leaf; exact two-to-four parent set, no forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_fanout("fanout-source.pdb", "fanout-task.pdb", evidence=evidence["fanout"], **args["fanout"])
assert r["new_child_size"] == 12 and len(r["parents"]) == 2
```


## `workbench.pdb.PDB.integrate_udt_byvalue_fanout`

workbench.pdb.PDB.integrate_udt_byvalue_fanoutGrow one child and two to four terminal by-value parents and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_fanout(output, *, expected_source_sha256, child_index, child_name, parents, new_field, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:629](../../workbench/pdb.py#L629)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parents: list/tuple of exact index/name dictionaries for distinct complete parents; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review, fanout_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original/new child size, parents (original/new size and reference geometry), hashes and exact differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. Each parent must be an observed leaf; exact two-to-four parent set, no forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['fanout'].integrate_udt_byvalue_fanout(root / "fanout-direct.pdb", expected_source_sha256=pins["fanout"], evidence=evidence["fanout"], **args["fanout"])
assert r["new_child_size"] == 12 and len(r["parents"]) == 2
```


## `ctx.pdb.integrate_udt_byvalue_growth`

ctx.pdb.integrate_udt_byvalue_growthGrow a child and one terminal by-value parent and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_byvalue_growth(source_name, output_name, *, child_index, child_name, parent_index, parent_name, new_field, evidence, expected_source_sha256=None, child_forward_index=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:872](../../workbench/context.py#L872)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. Optional child_forward_index is the exact original forward alias referenced by the parent; default None uses the complete index. Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review (plus forward_mapping when child_forward_index is supplied); nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_child_size, new_child_size, original_parent_size, new_parent_size, original parent reference index, source/candidate pins and graph/differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. The explicit forward case needs unique same-name/kind compatible forward/complete geometry and extra mapping evidence; does not rewrite the forward. Other topologies remain held. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_byvalue_growth("growth-source.pdb", "growth-task.pdb", evidence=evidence["growth"], **args["growth"])
assert r["new_child_size"] == 12 and r["new_parent_size"] == 16
```


## `workbench.pdb.PDB.integrate_udt_byvalue_growth`

workbench.pdb.PDB.integrate_udt_byvalue_growthGrow a child and one terminal by-value parent and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_byvalue_growth(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, new_field, evidence, child_forward_index=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:601](../../workbench/pdb.py#L601)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. child_index and child_name identify the original complete child by TPI index and exact name; parent_index and parent_name identify one complete parent; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64. Optional child_forward_index is the exact original forward alias referenced by the parent; default None uses the complete index. Evidence: exact mapping with declaration, layout, dependent_layout, dependency_review (plus forward_mapping when child_forward_index is supplied); nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_child_size, new_child_size, original_parent_size, new_parent_size, original parent reference index, source/candidate pins and graph/differential flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Admits contiguous scalar child members and terminal by-value containment only; no interior relocation, complex layout, padding adjustment or arbitrary transitive closure. Alignment and original physical inbound references are checked; original TypeIndices are retained. The explicit forward case needs unique same-name/kind compatible forward/complete geometry and extra mapping evidence; does not rewrite the forward. Other topologies remain held. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['growth'].integrate_udt_byvalue_growth(root / "growth-direct.pdb", expected_source_sha256=pins["growth"], evidence=evidence["growth"], **args["growth"])
assert r["new_child_size"] == 12 and r["new_parent_size"] == 16
```


## `ctx.pdb.integrate_udt_member_rename`

ctx.pdb.integrate_udt_member_renamePublish a separately validated candidate for same-index variable-length member renaming.

**Signature:** `ctx.pdb.integrate_udt_member_rename(source_name, output_name, *, type_index, name, renames, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:834](../../workbench/context.py#L834)

**Inputs:** source_name: input archive member; output_name: new safe .pdb output member; expected_source_sha256 defaults to the archive digest; type_index: existing complete UDT index; name: exact owner; renames: 1–8 dictionaries with old_name, new_name (nonempty, distinct, NUL-free, <=128 UTF-8 bytes) and offset (object byte offset). Final names must be distinct. evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, renamed_member_count, old/new_fieldlist_record_bytes, hashes, changed streams, independent_full_tpi_hash_sparse_differential and original_type_indices_preserved; no ABI or promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires uniquely owned supported field list and a change to the serialized padded field-list record length; same-length changes are explicitly held. No geometry change or general replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification. Writing is disabled in research mode.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = ctx.pdb.integrate_udt_member_rename("staged.pdb", "task-rename.pdb", **rename_args, evidence=rename_evidence)
assert r["renamed_member_count"] == 1 and r["original_type_indices_preserved"]
```


## `workbench.pdb.PDB.integrate_udt_member_rename`

workbench.pdb.PDB.integrate_udt_member_renamePublish a separately validated candidate for same-index variable-length member renaming.

**Signature:** `workbench.pdb.PDB.integrate_udt_member_rename(output, *, expected_source_sha256, type_index, name, renames, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:571](../../workbench/pdb.py#L571)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256; type_index: existing complete UDT index; name: exact owner; renames: 1–8 dictionaries with old_name, new_name (nonempty, distinct, NUL-free, <=128 UTF-8 bytes) and offset (object byte offset). Final names must be distinct. evidence: exactly declaration and layout strings, nonempty, at most 2048 UTF-8 bytes each.

**Returns:** Dict: validated_candidate_published, original_type_index, original_fieldlist_index, renamed_member_count, old/new_fieldlist_record_bytes, hashes, changed streams, independent_full_tpi_hash_sparse_differential and original_type_indices_preserved; no ABI or promotion approval.

**Errors and limitations:** PdbError on stale pins, unsupported inputs, missing evidence, invalid graph or unexpected differential; output collision is refused (filesystem exceptions may propagate). Requires uniquely owned supported field list and a change to the serialized padded field-list record length; same-length changes are explicitly held. No geometry change or general replacement. A successful comparison establishes a bounded record differential, not original C++ semantics or native ABI certification.

**Side effects:** Candidate-only transaction with atomic no-overwrite publication; original source bytes are preserved.

**Example:**

```python
r = db.integrate_udt_member_rename(root / "direct-rename.pdb", expected_source_sha256=pin, **rename_args, evidence=rename_evidence)
assert r["renamed_member_count"] == 1 and r["original_type_indices_preserved"]
```


## `ctx.pdb.integrate_udt_member_split`

ctx.pdb.integrate_udt_member_splitSplit one scalar member into exactly two contiguous scalar members without resizing the owner and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_member_split(source_name, output_name, *, type_index, name, split, evidence, expected_source_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1024](../../workbench/context.py#L1024)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. type_index and name identify the owner; split is a mapping with old_name, offset (object byte offset), old_type and exactly two parts (name/type mappings). Old width must be 2, 4 or 8 bytes; total part widths must match it; distinct new names cannot reuse the old name. Primitive integers and float32/float64 are supported. Evidence: exact mapping with declaration, layout; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, old_member_count, new_member_count, old/new field-list record byte lengths, owner and field-list indices, hashes and changed streams.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires uniquely owned supported field list and same owner size; field-list record length may change. Not general UDT replacement. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_member_split("split-source.pdb", "split-task.pdb", evidence=evidence["split"], **args["split"])
assert r["new_member_count"] == 3
```


## `workbench.pdb.PDB.integrate_udt_member_split`

workbench.pdb.PDB.integrate_udt_member_splitSplit one scalar member into exactly two contiguous scalar members without resizing the owner and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_member_split(output, *, expected_source_sha256, type_index, name, split, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:743](../../workbench/pdb.py#L743)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. type_index and name identify the owner; split is a mapping with old_name, offset (object byte offset), old_type and exactly two parts (name/type mappings). Old width must be 2, 4 or 8 bytes; total part widths must match it; distinct new names cannot reuse the old name. Primitive integers and float32/float64 are supported. Evidence: exact mapping with declaration, layout; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, old_member_count, new_member_count, old/new field-list record byte lengths, owner and field-list indices, hashes and changed streams.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires uniquely owned supported field list and same owner size; field-list record length may change. Not general UDT replacement. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['split'].integrate_udt_member_split(root / "split-direct.pdb", expected_source_sha256=pins["split"], evidence=evidence["split"], **args["split"])
assert r["new_member_count"] == 3
```


## `ctx.pdb.integrate_udt_tail_growth`

ctx.pdb.integrate_udt_tail_growthAppend one scalar at the end of one complete UDT and publish a disposable candidate.

**Signature:** `ctx.pdb.integrate_udt_tail_growth(source_name, output_name, *, type_index, name, new_field, evidence, expected_source_sha256=None, allow_observed_pointer_only=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1006](../../workbench/context.py#L1006)

**Inputs:** source_name: immutable archive member; output_name: new safe .pdb archive member; expected_source_sha256 defaults to archive digest. type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependency_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_size and candidate_size; changed logical streams, hashes and independent hash/sparse oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied. Research mode disables writing.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = ctx.pdb.integrate_udt_tail_growth("tail-source.pdb", "tail-task.pdb", evidence=evidence["tail"], **args["tail"])
assert r["candidate_size"] == 12
```


## `workbench.pdb.PDB.integrate_udt_tail_growth`

workbench.pdb.PDB.integrate_udt_tail_growthAppend one scalar at the end of one complete UDT and publish a disposable candidate.

**Signature:** `workbench.pdb.PDB.integrate_udt_tail_growth(output, *, expected_source_sha256, type_index, name, new_field, evidence, allow_observed_pointer_only=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:726](../../workbench/pdb.py#L726)

**Inputs:** output: absent distinct path in existing directory; expected_source_sha256: exact lowercase SHA-256. type_index and name identify the complete original owner; new_field: exact name/type mapping, with a unique NUL-free name of at most 128 UTF-8 bytes and one of int8, uint8, int16, uint16, int32, uint32, float32, int64 or uint64.  Evidence: exact mapping with declaration, layout, dependency_review; nonempty strings, at most 2048 UTF-8 bytes each.

**Returns:** Dictionary: status, operation, original_size and candidate_size; changed logical streams, hashes and independent hash/sparse oracle flags.

**Errors and limitations:** PdbError on unsupported geometry, stale source pin, missing evidence, unexpected differential or occupied output; filesystem errors can propagate. Requires unique field list and complete scalar geometry; default requires no observed inbound TPI references. Writer-only allow_observed_pointer_only=True admits exact observed pointer-only indirection after dependency-path review, not by-value references or forward aliases. No native ABI certification, original-program semantics, whole-PDB dependency closure or seed promotion is implied.

**Side effects:** Atomic no-overwrite publication; source bytes unchanged.

**Example:**

```python
r = dbs['tail'].integrate_udt_tail_growth(root / "tail-direct.pdb", expected_source_sha256=pins["tail"], evidence=evidence["tail"], **args["tail"])
assert r["candidate_size"] == 12
```


## `ctx.pdb.integrated_candidate_capabilities`

ctx.pdb.integrated_candidate_capabilitiesList descriptive evidence for integrated candidate-operation families.

**Signature:** `ctx.pdb.integrated_candidate_capabilities(operation=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:509](../../workbench/context.py#L509)

**Inputs:** operation: optional exact registered operation ID; None lists all.

**Returns:** Dictionary: schema, status, operation_count, integrated_candidate_families, common_guards, global_holds, legacy_editor_scope and scope flags.

**Errors and limitations:** Unknown ID raises ValueError. Does not inspect this PDB or establish source-specific eligibility.

**Side effects:** No source read or file write.

**Example:**

```python
assert ctx.pdb.integrated_candidate_capabilities()["status"] == "DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION"
```


## `workbench.pdb.PDB.integrated_candidate_capabilities`

workbench.pdb.PDB.integrated_candidate_capabilitiesList descriptive evidence for integrated candidate-operation families.

**Signature:** `workbench.pdb.PDB.integrated_candidate_capabilities(operation=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:506](../../workbench/pdb.py#L506)

**Inputs:** operation: optional exact registered operation ID; None lists all.

**Returns:** Dictionary: schema, status, operation_count, integrated_candidate_families, common_guards, global_holds, legacy_editor_scope and scope flags.

**Errors and limitations:** Unknown ID raises ValueError. Does not inspect this PDB or establish source-specific eligibility.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.integrated_candidate_capabilities()["status"] == "DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION"
```


## `workbench.pdb.PDB.ipi`

workbench.pdb.PDB.ipiDecode the item identity stream (4).

**Signature:** `workbench.pdb.PDB.ipi()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:25](../../workbench/pdb.py#L25)

**Inputs:** No additional arguments.

**Returns:** Dictionary: version, first_index, end_index (exclusive), records (TypeRecord list).

**Errors and limitations:** Missing/short header or malformed record boundaries raise PdbError. A decoded record may have unsupported semantics. TPI and IPI are distinct index namespaces.

**Side effects:** Read-only; decodes the stream on each call.

**Example:**

```python
data = db.ipi()
assert len(data["records"]) == data["end_index"] - data["first_index"]
```


## `workbench.msf.MSF.iter_stream_chunks`

workbench.msf.MSF.iter_stream_chunksYield logical stream bytes incrementally in order.

**Signature:** `workbench.msf.MSF.iter_stream_chunks(index, chunk_size=1 << 20)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:151](../../workbench/msf.py#L151)

**Inputs:** index: zero-based stream; chunk_size: target chunk size in bytes, raised to block_size if smaller.

**Returns:** Iterator of bytes chunks; absent/empty stream yields nothing. Chunk boundaries can be page-aligned rather than exact requested sizes.

**Errors and limitations:** Invalid index or truncated stream raises PdbError during iteration; keep handle open. Joining all chunks defeats memory savings.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert b"".join(db.msf.iter_stream_chunks(2, chunk_size=512)) == db.msf.read_stream(2)
```


## `workbench.pdb.PDB.modules`

workbench.pdb.PDB.modulesRead the DBI module descriptors.

**Signature:** `workbench.pdb.PDB.modules()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:212](../../workbench/pdb.py#L212)

**Inputs:** No additional arguments.

**Returns:** List of ModuleInfo(index, stream, symbol_bytes, name, object_name); index is zero-based.

**Errors and limitations:** Malformed names, padding, stream references or declared payload extents raise PdbError. 0xffff denotes no module stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert [x.index for x in db.modules()] == [0, 1]
```


## `workbench.msf.MSF`

workbench.msf.MSFOpen an MSF 7.00 container and parse its stream directory.

**Signature:** `workbench.msf.MSF(path)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:10](../../workbench/msf.py#L10)

**Constructor:** explicit.

**Inputs:** path: filesystem path.

**Returns:** MSF object with path, block_size, block_count, streams (None or (byte size, page tuple)) and read methods.

**Errors and limitations:** I/O errors and invalid superblock, map or directory propagate. Only MSF 7.00 supported.

**Side effects:** Opens a read-only file handle; use with or close().

**Example:**

```python
with MSF(source) as container:
    assert container.overview()["stream_count"] == 15
```


## `workbench.pdb.PDB.native_layout_audit`

workbench.pdb.PDB.native_layout_auditInspect encoded members, bases, enum dependencies and layout holds per UDT.

**Signature:** `workbench.pdb.PDB.native_layout_audit()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:255](../../workbench/pdb.py#L255)

**Inputs:** No additional arguments.

**Returns:** Dictionary with schema, candidate_only, type_count, types, holds, cannot_certify_from_codeview_alone.

**Errors and limitations:** Forward types, missing references, unsupported field lists and virtual geometry may produce holds. Does not prove original runtime layout.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.native_layout_audit()["cannot_certify_from_codeview_alone"]
```


## `ctx.pdb.open`

ctx.pdb.openOpen a PDB from a task input or absolute filesystem path.

**Signature:** `ctx.pdb.open(name)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:179](../../workbench/context.py#L179)

**Inputs:** name: input ZIP member for relative path, or absolute path (trusted task).

**Returns:** PDB reader object; use with or close().

**Errors and limitations:** Archive extraction and PDB parse errors propagate. Relative names are resolved through ctx.input.

**Side effects:** May extract input into task workspace; opens read-only handle.

**Example:**

```python
with ctx.pdb.open("minimal.pdb") as opened:
    assert opened.type_count() == 12
```


## `workbench.pdb.open`

workbench.pdb.openConvenience constructor for the PDB reader.

**Signature:** `workbench.pdb.open(path)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:816](../../workbench/pdb.py#L816)

**Inputs:** path: filesystem path.

**Returns:** PDB instance; same reader as PDB(path).

**Errors and limitations:** Same errors and resource lifetime as PDB.

**Side effects:** Opens a read-only handle; caller closes it.

**Example:**

```python
with pdb_module.open(source) as opened:
    assert opened.info()["age"] == db.info()["age"]
```


## `workbench.msf.MSF.overview`

workbench.msf.MSF.overviewSummarize parsed container geometry.

**Signature:** `workbench.msf.MSF.overview()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:141](../../workbench/msf.py#L141)

**Inputs:** No additional arguments.

**Returns:** Dictionary: block_size, block_count, stream_count, stream_sizes (None for missing streams).

**Errors and limitations:** Geometry only; not verification of the semantics of each stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.overview()["block_size"] == 4096
```


## `workbench.pdb.PDB`

workbench.pdb.PDBOpen an existing MSF 7.00 PDB for inspection.

**Signature:** `workbench.pdb.PDB(path)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:8](../../workbench/pdb.py#L8)

**Constructor:** explicit.

**Inputs:** path: filesystem path to the PDB, not an EXE or ZIP member.

**Returns:** PDB instance with path and msf attributes; type/public caches start empty.

**Errors and limitations:** File opening errors propagate; invalid MSF geometry raises PdbError. Use a context manager or close().

**Side effects:** Opens a read-only file handle; parsing can allocate memory.

**Example:**

```python
with PDB(source) as opened:
    assert opened.type_count() == 12
```


## `workbench.pdb_builder.PDBBuilder`

workbench.pdb_builder.PDBBuilder**Signature:** `workbench.pdb_builder.PDBBuilder(ctx, source, *, detached_identity=None)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:17](../../workbench/pdb_builder.py#L17)

**Constructor:** explicit.

**Inputs:** Task Context, source name/path and optional detached identity; normally use `ctx.pdb.create`.

**Returns:** Task-bound in-memory builder.

**Errors and limitations:** Same source checks as the creation service.

**Side effects:** Reads source only.

**Example:**

```python
pdb = PDBBuilder(ctx, 'minimal.exe')
assert not pdb.snapshot().get('types')
```


## `ctx.pdb.plan_catalog_edits`

ctx.pdb.plan_catalog_editsNormalize a JSON catalog of requested edits and produce a base plan plus a dependency plan. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_catalog_edits(source_name, catalog_name, *, expected_source_sha256, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:209](../../workbench/context.py#L209)

**Inputs:** Input member name first; catalog: dict with schema pe_pdb_workbench.generic_catalog.v1, source_sha256, source_evidence and lists types/enums/publics/methods; type entries contain id/name/udt_kind/size/fields (optional bases). expected_source_sha256 required. max_intents=50, max_catalog_bytes=512 KiB, max_source_bytes=256 MiB, producer_profile=None. For the task wrapper, supply catalog_name (archive JSON member) instead of the dictionary.

**Returns:** Dict: schema, status=HELD_READ_ONLY_CATALOG_PLAN, source_sha256, catalog_sha256, intent_count, kind_counts, normalized_intents, base_plan, dependency_plan, execution_order and explicit_holds. Catalog and candidate admission flags are false.

**Errors and limitations:** PdbError on invalid shapes, unknown fields, duplicate identifiers, enum values beyond underlying width, excessive budgets, stale source pin or dependency failure. Catalog references use {"catalog_id": id}; normalization converts them to intent references. This is not a fresh-PDB metadata document. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_catalog_edits("minimal.pdb", "catalog.json", expected_source_sha256=pin)
assert r["intent_count"] == 1 and not r["catalog_admission"]
```


## `workbench.pdb.PDB.plan_catalog_edits`

workbench.pdb.PDB.plan_catalog_editsNormalize a JSON catalog of requested edits and produce a base plan plus a dependency plan.

**Signature:** `workbench.pdb.PDB.plan_catalog_edits(*, catalog, expected_source_sha256, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:89](../../workbench/pdb.py#L89)

**Inputs:** catalog: dict with schema pe_pdb_workbench.generic_catalog.v1, source_sha256, source_evidence and lists types/enums/publics/methods; type entries contain id/name/udt_kind/size/fields (optional bases). expected_source_sha256 required. max_intents=50, max_catalog_bytes=512 KiB, max_source_bytes=256 MiB, producer_profile=None. For the task wrapper, supply catalog_name (archive JSON member) instead of the dictionary.

**Returns:** Dict: schema, status=HELD_READ_ONLY_CATALOG_PLAN, source_sha256, catalog_sha256, intent_count, kind_counts, normalized_intents, base_plan, dependency_plan, execution_order and explicit_holds. Catalog and candidate admission flags are false.

**Errors and limitations:** PdbError on invalid shapes, unknown fields, duplicate identifiers, enum values beyond underlying width, excessive budgets, stale source pin or dependency failure. Catalog references use {"catalog_id": id}; normalization converts them to intent references. This is not a fresh-PDB metadata document.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_catalog_edits(catalog=catalog, expected_source_sha256=pin)
assert r["intent_count"] == 1 and not r["catalog_admission"]
```


## `ctx.pdb.plan_edit`

ctx.pdb.plan_editConstruct a digest-pinned read-only plan for requested existing-PDB edits. This is the generic intent grammar, not the graph_contract.ChangeSet grammar. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_edit(source_name, *, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_name=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:189](../../workbench/context.py#L189)

**Inputs:** Input member name first; expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_name (input member name)=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB.

**Returns:** Dict: schema, status=HELD_READ_ONLY_PLAN, source and optional pe identity, source_evidence, intents, original_record_pins, producer_profile, operation_gates, limits, explicit_holds and plan_sha256. Both writer_admission and candidate_publication_authorized are false.

**Errors and limitations:** PdbError on malformed, duplicate or unresolvable intents, source/PE hash mismatch, missing evidence, out-of-budget inputs or mismatched physical target record. Recognized kinds: udt_add, udt_forward_complete, udt_complete_forward, enum_add, public_append, method_associate. The plan does not establish layout correctness or permit editing. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_edit("minimal.pdb", **plan_args)
assert r["status"] == "HELD_READ_ONLY_PLAN" and not r["writer_admission"]
```


## `workbench.pdb.PDB.plan_edit`

workbench.pdb.PDB.plan_editConstruct a digest-pinned read-only plan for requested existing-PDB edits. This is the generic intent grammar, not the graph_contract.ChangeSet grammar.

**Signature:** `workbench.pdb.PDB.plan_edit(*, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_path=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:27](../../workbench/pdb.py#L27)

**Inputs:** expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_path=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB.

**Returns:** Dict: schema, status=HELD_READ_ONLY_PLAN, source and optional pe identity, source_evidence, intents, original_record_pins, producer_profile, operation_gates, limits, explicit_holds and plan_sha256. Both writer_admission and candidate_publication_authorized are false.

**Errors and limitations:** PdbError on malformed, duplicate or unresolvable intents, source/PE hash mismatch, missing evidence, out-of-budget inputs or mismatched physical target record. Recognized kinds: udt_add, udt_forward_complete, udt_complete_forward, enum_add, public_append, method_associate. The plan does not establish layout correctness or permit editing.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_edit(**plan_args)
assert r["status"] == "HELD_READ_ONLY_PLAN" and not r["writer_admission"]
```


## `ctx.pdb.plan_edit_dependencies`

ctx.pdb.plan_edit_dependenciesExtend a generic edit plan with bounded TPI/IPI dependency and physical producer observations. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_edit_dependencies(source_name, *, pe_name=None, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:202](../../workbench/context.py#L202)

**Inputs:** Input member name first; expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_name (input member name)=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB. Additional limits: max_graph_nodes=200000, max_graph_edges=1000000, max_inbound_hits=256, max_walk_depth=32, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: base_plan_sha256, source_sha256, intent_execution_order, declared_intent_dependency_edges, provisional_new_tpi_indices, referenced_existing_tpi, graph, targets, forward_aliases_name_only, producer_scan, limits, explicit_holds and plan_sha256. All writer and complete-closure flags remain false.

**Errors and limitations:** PdbError on bad base plans, missing original type indices, declared intent cycles, unsupported source geometry or resource limits. Provisional indices are not final allocation; partial producer census and unknown leaves remain held. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_edit_dependencies("minimal.pdb", **plan_args)
assert r["intent_execution_order"] == ["sample"] and not r["complete_dependency_closure_certified"]
```


## `workbench.pdb.PDB.plan_edit_dependencies`

workbench.pdb.PDB.plan_edit_dependenciesExtend a generic edit plan with bounded TPI/IPI dependency and physical producer observations.

**Signature:** `workbench.pdb.PDB.plan_edit_dependencies(**options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:38](../../workbench/pdb.py#L38)

**Inputs:** expected_source_sha256: exact lowercase source digest; intents: 1–64 by default, list/tuple of intent mappings (intent_id, kind, data) or immutable generic EditIntent objects; source_evidence: nonempty explanatory string, 24–2048 trimmed characters; producer_profile=None (optional source-pinned declaration, not writer certification); pe_path=None and expected_pe_sha256=None (both required together for PE-location assertions); max_intents=64, max_source_bytes=256 MiB. Additional limits: max_graph_nodes=200000, max_graph_edges=1000000, max_inbound_hits=256, max_walk_depth=32, max_symbol_bytes/max_type_bytes=64 MiB, max_symbol_records=200000.

**Returns:** Dict: base_plan_sha256, source_sha256, intent_execution_order, declared_intent_dependency_edges, provisional_new_tpi_indices, referenced_existing_tpi, graph, targets, forward_aliases_name_only, producer_scan, limits, explicit_holds and plan_sha256. All writer and complete-closure flags remain false.

**Errors and limitations:** PdbError on bad base plans, missing original type indices, declared intent cycles, unsupported source geometry or resource limits. Provisional indices are not final allocation; partial producer census and unknown leaves remain held.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_edit_dependencies(**plan_args)
assert r["intent_execution_order"] == ["sample"] and not r["complete_dependency_closure_certified"]
```


## `ctx.pdb.plan_reference_change`

ctx.pdb.plan_reference_changeValidate a source-backed graph and report the observed dependency impact of graph-contract edit intents. Task wrapper for an archived input PDB.

**Signature:** `ctx.pdb.plan_reference_change(name, snapshot, changes, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:493](../../workbench/context.py#L493)

**Inputs:** Input member name first; snapshot: graph_contract.Snapshot returned from a reference graph reader; changes: graph_contract.ChangeSet pinned to the snapshot ID, using evidence IDs and expected revisions; max_nodes=50000, max_edges=200000.

**Returns:** Dict: status, source_sha256, snapshot_id, changeset_id, graph_integrity, valid_for_graph_planning, reasons/fatal_reasons, seed_nodes, reverse_dependency_nodes, affected_nodes/streams, inbound/outbound edge IDs, unmodeled_namespaces, invalidation_domains and false closure/emission/write flags.

**Errors and limitations:** PdbError for wrong input contract, stale source graph or exceeded limits; properly shaped but unsupported intents can return blocked_graph_planning. Only observed supported edges participate in traversal. A proposed replacement hash is not serialized bytes. Input extraction errors may propagate.

**Side effects:** Read-only with temporary input extraction; no output candidate.

**Example:**

```python
r = ctx.pdb.plan_reference_change("minimal.pdb", snapshot, changes)
assert r["source_sha256"] == pin and not r["write_authorized"]
```


## `workbench.pdb.PDB.plan_reference_change`

workbench.pdb.PDB.plan_reference_changeValidate a source-backed graph and report the observed dependency impact of graph-contract edit intents.

**Signature:** `workbench.pdb.PDB.plan_reference_change(snapshot, changes, *, max_nodes=50000, max_edges=200000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:343](../../workbench/pdb.py#L343)

**Inputs:** snapshot: graph_contract.Snapshot returned from a reference graph reader; changes: graph_contract.ChangeSet pinned to the snapshot ID, using evidence IDs and expected revisions; max_nodes=50000, max_edges=200000.

**Returns:** Dict: status, source_sha256, snapshot_id, changeset_id, graph_integrity, valid_for_graph_planning, reasons/fatal_reasons, seed_nodes, reverse_dependency_nodes, affected_nodes/streams, inbound/outbound edge IDs, unmodeled_namespaces, invalidation_domains and false closure/emission/write flags.

**Errors and limitations:** PdbError for wrong input contract, stale source graph or exceeded limits; properly shaped but unsupported intents can return blocked_graph_planning. Only observed supported edges participate in traversal. A proposed replacement hash is not serialized bytes.

**Side effects:** Read-only; source bytes are unchanged. May cache parsed records.

**Example:**

```python
r = db.plan_reference_change(snapshot, changes)
assert r["source_sha256"] == pin and not r["write_authorized"]
```


## `ctx.pdb.procedure_reference_inventory`

ctx.pdb.procedure_reference_inventoryList historical global procedure references, including held unbacked references. Task-service form of [`PDB.procedure_reference_inventory`](#workbenchpdbpdbprocedure_reference_inventory).

**Signature:** `ctx.pdb.procedure_reference_inventory(name, **limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:299](../../workbench/context.py#L299)

**Inputs:** name: PDB input member or absolute path. limits forwarded to legacy_procedure_inventory.inspect: max_references (100000), max_symbol_bytes (64 MiB).

**Returns:** Dictionary: status, global_symbol_stream, reference_count, counts, entries, explicit_holds and scope flags.

**Errors and limitations:** Malformed global framing, missing stream or exceeded bounds raises PdbError. Unbacked references remain holds, not writable procedures. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.procedure_reference_inventory("minimal.pdb")["reference_count"] == 2
```


## `workbench.pdb.PDB.procedure_reference_inventory`

workbench.pdb.PDB.procedure_reference_inventoryList historical global procedure references, including held unbacked references.

**Signature:** `workbench.pdb.PDB.procedure_reference_inventory(**limits)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:240](../../workbench/pdb.py#L240)

**Inputs:** limits forwarded to legacy_procedure_inventory.inspect: max_references (100000), max_symbol_bytes (64 MiB).

**Returns:** Dictionary: status, global_symbol_stream, reference_count, counts, entries, explicit_holds and scope flags.

**Errors and limitations:** Malformed global framing, missing stream or exceeded bounds raises PdbError. Unbacked references remain holds, not writable procedures.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.procedure_reference_inventory()["reference_count"] == 2
```


## `workbench.pdb.PDB.procedure_references`

workbench.pdb.PDB.procedure_referencesResolve existing global S_PROCREF records to existing module procedures.

**Signature:** `workbench.pdb.PDB.procedure_references(*, require_public=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:216](../../workbench/pdb.py#L216)

**Inputs:** require_public: additionally require exact public name and section/offset match.

**Returns:** List of ProcedureReference records, including name, module_index, module_stream, module_offset, reference_offset, section, offset, length, type_index, type_field_offset, record_kind and record_end.

**Errors and limitations:** Malformed or unsupported backing record/scope raises PdbError. Does not interpret S_LPROCREF; strict name matching rejects decorated-name differences even at the same address.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert {x.name for x in db.procedure_references()} == {"main", "evaluate"}
expect_error(lambda: db.procedure_references(require_public=True))
```


## `workbench.generic_edit_plan.ProducerRegistry`

workbench.generic_edit_plan.ProducerRegistryFrozen declaration registry for per-operation producer profiles.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:236](../../workbench/generic_edit_plan.py#L236)

**Constructor:** dataclass fields.

**Inputs:** Private canonical profile JSON bytes; prefer from_mapping.

**Returns:** Immutable registry, not a certificate.

**Errors and limitations:** Profile labels do not establish compatibility.

**Side effects:** No IO or authorization.

**Example:**

```python
assert isinstance(registry, ProducerRegistry)
```


## `workbench.pdb.PDB.publics`

workbench.pdb.PDB.publicsRead S_PUB32 public records from the DBI symbol stream.

**Signature:** `workbench.pdb.PDB.publics()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:148](../../workbench/pdb.py#L148)

**Inputs:** No additional arguments.

**Returns:** List of Public records (name, segment, offset, flags, kind, record_offset).

**Errors and limitations:** Missing DBI symbol stream sentinel or malformed framing raises PdbError. Addresses are section-relative, not VAs. This does not read all local symbols or verify PSI.

**Side effects:** Read-only; caches the decoded publics and total symbol count.

**Example:**

```python
assert len(db.publics()) == 2
```


## `workbench.msf.MSF.read_stream`

workbench.msf.MSF.read_streamRead the complete logical stream using its physical block map.

**Signature:** `workbench.msf.MSF.read_stream(index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:88](../../workbench/msf.py#L88)

**Inputs:** index: zero-based stream number.

**Returns:** bytes, b"" for empty stream, None for missing stream.

**Errors and limitations:** Out-of-range index, invalid pages or truncated input raise PdbError. Allocates the full stream.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.read_stream(0) == b""
```


## `workbench.msf.MSF.read_stream_range`

workbench.msf.MSF.read_stream_rangeRead a logical byte range without materializing the entire stream.

**Signature:** `workbench.msf.MSF.read_stream_range(index, offset, length)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:94](../../workbench/msf.py#L94)

**Inputs:** index: zero-based stream; offset and length: nonnegative integer logical byte coordinates.

**Returns:** bytes of requested length; b"" for a valid zero-length range.

**Errors and limitations:** Invalid arguments, missing stream or out-of-bounds interval raise PdbError. Offset at end is valid only for zero length.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.read_stream_range(2, 0, 16) == db.msf.read_stream(2)[:16]
expect_error(lambda: db.msf.read_stream_range(2, 0, 10**9))
```


## `workbench.msf.rebuild`

workbench.msf.rebuildSerialize raw logical streams into an MSF7 container; does not establish a valid native PDB.

**Signature:** `workbench.msf.rebuild(streams, output, block_size=4096)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:190](../../workbench/msf.py#L190)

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


## `ctx.pdb.reference_graph_symbols`

ctx.pdb.reference_graph_symbolsBuild a source-byte-backed graph for TPI, IPI, DBI modules and existing global procedure references. Task-service form of [`PDB.reference_graph_symbols`](#workbenchpdbpdbreference_graph_symbols).

**Signature:** `ctx.pdb.reference_graph_symbols(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:319](../../workbench/context.py#L319)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin; require_public: request exact public association.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and module_catalog, procedure_catalog and public_identity_required.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.reference_graph_symbols("minimal.pdb")[1]["write_authorized"]
```


## `workbench.pdb.PDB.reference_graph_symbols`

workbench.pdb.PDB.reference_graph_symbolsBuild a source-byte-backed graph for TPI, IPI, DBI modules and existing global procedure references.

**Signature:** `workbench.pdb.PDB.reference_graph_symbols(*, producer='unknown', provenance='workbench PDB input', require_public=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:270](../../workbench/pdb.py#L270)

**Inputs:** producer: descriptive label; provenance: description of input origin; require_public: request exact public association.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and module_catalog, procedure_catalog and public_identity_required.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_symbols()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```


## `ctx.pdb.reference_graph_tpi`

ctx.pdb.reference_graph_tpiBuild a source-byte-backed graph for TPI records and bounded type edges. Task-service form of [`PDB.reference_graph_tpi`](#workbenchpdbpdbreference_graph_tpi).

**Signature:** `ctx.pdb.reference_graph_tpi(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:309](../../workbench/context.py#L309)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and udt_identity_catalog, fieldlist_catalog, vtshape_catalog and signature_catalog.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert ctx.pdb.reference_graph_tpi("minimal.pdb")[0].id == snapshot.id
```


## `workbench.pdb.PDB.reference_graph_tpi`

workbench.pdb.PDB.reference_graph_tpiBuild a source-byte-backed graph for TPI records and bounded type edges.

**Signature:** `workbench.pdb.PDB.reference_graph_tpi(*, producer='unknown', provenance='workbench PDB input')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:260](../../workbench/pdb.py#L260)

**Inputs:** producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and udt_identity_catalog, fieldlist_catalog, vtshape_catalog and signature_catalog.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_tpi()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```


## `ctx.pdb.reference_graph_types`

ctx.pdb.reference_graph_typesBuild a source-byte-backed graph for TPI and IPI records in distinct namespaces. Task-service form of [`PDB.reference_graph_types`](#workbenchpdbpdbreference_graph_types).

**Signature:** `ctx.pdb.reference_graph_types(name, **options)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:314](../../workbench/context.py#L314)

**Inputs:** name: PDB input member or absolute path. producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and ipi_catalog, ipi_leaf_counts, ipi_producer and namespace/relation slots.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.reference_graph_types("minimal.pdb")[1]["write_authorized"]
```


## `workbench.pdb.PDB.reference_graph_types`

workbench.pdb.PDB.reference_graph_typesBuild a source-byte-backed graph for TPI and IPI records in distinct namespaces.

**Signature:** `workbench.pdb.PDB.reference_graph_types(*, producer='unknown', provenance='workbench PDB input')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:265](../../workbench/pdb.py#L265)

**Inputs:** producer: descriptive label; provenance: description of input origin.

**Returns:** Tuple (Snapshot, summary dictionary). Summary includes source identity, graph counts/states, snapshot_id, write_authorized and ipi_catalog, ipi_leaf_counts, ipi_producer and namespace/relation slots.

**Errors and limitations:** Malformed or unsupported inputs can raise PdbError or yield explicit holds. Labels do not prove producer identity. Not a complete ABI graph or write permit.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
graph, summary = db.reference_graph_types()
assert graph.id == summary["snapshot_id"] and not summary["write_authorized"]
```


## `workbench.pdb_builder.PDBBuilder.refine`

workbench.pdb_builder.PDBBuilder.refine**Signature:** `workbench.pdb_builder.PDBBuilder.refine(*, expected_revision, changes)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:50](../../workbench/pdb_builder.py#L50)

**Inputs:** Expected snapshot manifest payload hash and explicit replacement rows with previous hashes.

**Returns:** New content revision.

**Errors and limitations:** Only qualified forward/held transitions; stale pins, identity drift or lost evidence reject.

**Side effects:** Changes staged metadata and records refinement provenance.

**Example:**

```python
pdb.add_metadata(pdb.fragment(types=[forward]))
change['previous_sha256'] = pdb.row_digest('types', 'Demo')
pdb.refine(expected_revision=pdb.snapshot()['manifest']['payload_sha256'], changes=[change])
assert pdb.snapshot()['types'] == [complete]
```


## `ctx.pdb.replace_type_namespace`

ctx.pdb.replace_type_namespaceWrite a validated same-slot indexed TPI candidate without index relocation.

**Signature:** `ctx.pdb.replace_type_namespace(source_name, graph_name, mapping, output_name, *, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:784](../../workbench/context.py#L784)

**Inputs:** source_name and graph_name: archived PDB and TPI stream; mapping and evidence as assessment; output_name: new archive member.

**Returns:** Saved validation report with passed, mapping_count, changed_streams and tpi_mode.

**Errors and limitations:** PdbError on missing mapping, unsupported record, evidence, validation or occupied output. Example deliberately rejects incomplete mapping. No arbitrary compaction or IPI/symbol remap.

**Side effects:** Creates candidate after plan; removes failed output; source unchanged.

**Example:**

```python
reject(lambda: ctx.pdb.replace_type_namespace("minimal.pdb", "graph.tpi", {}, "namespace-task.pdb", evidence=ns_evidence))
```


## `workbench.pdb.replace_type_namespace`

workbench.pdb.replace_type_namespaceWrite a validated same-slot indexed TPI candidate without index relocation.

**Signature:** `workbench.pdb.replace_type_namespace(source, graph_tpi, mapping, candidate, *, evidence)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:841](../../workbench/pdb.py#L841)

**Inputs:** source: PDB path; graph_tpi: bytes, TPI path or object with tpi_bytes; mapping and evidence as assessment; candidate: absent distinct destination path.

**Returns:** Saved validation report with passed, mapping_count, changed_streams and tpi_mode.

**Errors and limitations:** PdbError on missing mapping, unsupported record, evidence, validation or occupied output. Example deliberately rejects incomplete mapping. No arbitrary compaction or IPI/symbol remap.

**Side effects:** Creates candidate after plan; removes failed output; source unchanged.

**Example:**

```python
reject(lambda: pdb.replace_type_namespace(source, graph, {}, root / "namespace-direct.pdb", evidence=ns_evidence))
```


## `workbench.pdb_builder.PDBBuilder.row_digest`

workbench.pdb_builder.PDBBuilder.row_digest**Signature:** `workbench.pdb_builder.PDBBuilder.row_digest(family, ident)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:46](../../workbench/pdb_builder.py#L46)

**Inputs:** Collection family and staged row identity.

**Returns:** SHA-256 of canonical row bytes.

**Errors and limitations:** Unknown identity rejects.

**Side effects:** No mutation.

**Example:**

```python
pdb.add_metadata(pdb.fragment(types=[forward]))
assert len(pdb.row_digest('types', 'Demo')) == 64
```


## `workbench.pdb_builder.PDBBuilder.save`

workbench.pdb_builder.PDBBuilder.save**Signature:** `workbench.pdb_builder.PDBBuilder.save(output, *, compiler=None, compiler_cpu=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:64](../../workbench/pdb_builder.py#L64)

**Inputs:** New relative task output name ending in .pdb; optional compiler declarations and CPU.

**Returns:** Saved-file internal readback report, including SHA-256 and explicit independent-verification false. Includes a sealed `companion` only when typed-address or ABI assertions are staged.

**Errors and limitations:** Rejects research mode, stale source, invalid or held declarations, existing/colliding names and unavailable hard-link publication. Caller must not mutate concurrently.

**Side effects:** Assembles in memory, stages and checks candidate bytes, then atomically publishes and registers output.

**Example:**

```python
pdb.add_metadata(pdb.fragment(types=[complete]))
report = pdb.save('candidate/demo.pdb')
assert not report['independent_verification']
```


## `workbench.pdb_builder.PDBBuilder.snapshot`

workbench.pdb_builder.PDBBuilder.snapshot**Signature:** `workbench.pdb_builder.PDBBuilder.snapshot()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:42](../../workbench/pdb_builder.py#L42)

**Inputs:** No arguments.

**Returns:** Detached sealed current document, including source identity and content revision.

**Errors and limitations:** Source drift rejects. This is not a replay of refinement history.

**Side effects:** No output file.

**Example:**

```python
pdb.add_metadata(pdb.fragment(types=[complete]))
assert pdb.snapshot()['types'] == [complete]
```


## `workbench.symbols.SymbolIndex.stats`

workbench.symbols.SymbolIndex.statsSummarize public record, unique name and unique location counts.

**Signature:** `workbench.symbols.SymbolIndex.stats()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/symbols.py:17](../../workbench/symbols.py#L17)

**Inputs:** No additional arguments.

**Returns:** Dictionary: public_records, unique_locations, unique_names.

**Errors and limitations:** Does not count procedures or distinguish semantically equivalent names.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert index.stats() == {"public_records": 2, "unique_locations": 2, "unique_names": 2}
```


## `workbench.msf.MSF.stream_size`

workbench.msf.MSF.stream_sizeGet the logical size of one stream.

**Signature:** `workbench.msf.MSF.stream_size(index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:137](../../workbench/msf.py#L137)

**Inputs:** index: zero-based stream number.

**Returns:** Integer byte count, including zero for an empty stream; None for a missing stream.

**Errors and limitations:** Out-of-range index raises PdbError.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.msf.stream_size(2) == len(db.msf.read_stream(2))
```


## `workbench.msf.StreamSource`

workbench.msf.StreamSourceDeclare a reusable streamed MSF logical payload without materializing it in memory.

**Signature:** `workbench.msf.StreamSource(size, chunks)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/msf.py:181](../../workbench/msf.py#L181)

**Constructor:** explicit.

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


## `workbench.pdb.PDB.symbol_record_count`

workbench.pdb.PDB.symbol_record_countCount records in the global symbol stream used by publics().

**Signature:** `workbench.pdb.PDB.symbol_record_count()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:201](../../workbench/pdb.py#L201)

**Inputs:** No additional arguments.

**Returns:** Integer total including non-public records.

**Errors and limitations:** Not a count of all module-local records, functions, or unique addresses. Public decoding errors propagate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.symbol_record_count() == 5
```


## `workbench.symbols.SymbolIndex`

workbench.symbols.SymbolIndexBuild name and location indexes from decoded publics without discarding aliases.

**Signature:** `workbench.symbols.SymbolIndex(publics)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/symbols.py:3](../../workbench/symbols.py#L3)

**Constructor:** explicit.

**Inputs:** publics: iterable of Public-like records with name, segment and offset.

**Returns:** SymbolIndex with publics list and by_name/by_location mappings.

**Errors and limitations:** No uniqueness requirement; no address translation or symbol certification.

**Side effects:** Copies input iterable into an in-memory list and builds maps.

**Example:**

```python
assert SymbolIndex(db.publics()).stats()["public_records"] == 2
```


## `workbench.generic_edit_plan.EditIntent.to_dict`

workbench.generic_edit_plan.EditIntent.to_dictDecode the frozen intent into a fresh mapping.

**Signature:** `workbench.generic_edit_plan.EditIntent.to_dict()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:206](../../workbench/generic_edit_plan.py#L206)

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


## `workbench.generic_edit_plan.EditPlan.to_dict`

workbench.generic_edit_plan.EditPlan.to_dictReturn a fresh decoded plan with its digest.

**Signature:** `workbench.generic_edit_plan.EditPlan.to_dict()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:217](../../workbench/generic_edit_plan.py#L217)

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


## `workbench.generic_edit_plan.ProducerRegistry.to_dict`

workbench.generic_edit_plan.ProducerRegistry.to_dictDecode the immutable profile declaration.

**Signature:** `workbench.generic_edit_plan.ProducerRegistry.to_dict()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/generic_edit_plan.py:267](../../workbench/generic_edit_plan.py#L267)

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


## `workbench.pdb.PDB.tpi`

workbench.pdb.PDB.tpiDecode the type stream (2).

**Signature:** `workbench.pdb.PDB.tpi()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:21](../../workbench/pdb.py#L21)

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

workbench.pdb.PDB.type_countCount all records in the decoded TPI stream.

**Signature:** `workbench.pdb.PDB.type_count()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:531](../../workbench/pdb.py#L531)

**Inputs:** No additional arguments.

**Returns:** Integer length of tpi()["records"].

**Errors and limitations:** Includes unnamed and supporting records; not the number of named or complete structures. TPI parse errors propagate.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.type_count() == 12
```


## `workbench.pdb.PDB.type_find`

workbench.pdb.PDB.type_findFind records by exact type name using a lazily cached TypeIndex.

**Signature:** `workbench.pdb.PDB.type_find(name, include_forward=True)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:205](../../workbench/pdb.py#L205)

**Inputs:** name: type name; include_forward: include forward records by default.

**Returns:** List of matching TypeRecord objects; empty if no match.

**Errors and limitations:** Same TPI decode errors; duplicate names are not automatically equivalent.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
assert db.type_find("ExampleRecord", include_forward=False)[0].size == 8
```


## `workbench.pdb_builder.PDBBuilder.validate`

workbench.pdb_builder.PDBBuilder.validate**Signature:** `workbench.pdb_builder.PDBBuilder.validate()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:58](../../workbench/pdb_builder.py#L58)

**Inputs:** No arguments; uses the current staged model.

**Returns:** Semantic admission report including revision, allocation holds, held row identities and exact metadata resource usage.

**Errors and limitations:** Invalid declarations raise PdbError; a held report cannot authorize generation. No independent readback claim.

**Side effects:** No native allocation or output file.

**Example:**

```python
pdb.add_metadata(pdb.fragment(types=[complete]))
assert pdb.validate()['ready_for_allocation_research']
```


## `ctx.pdb.validate_reference_graph`

ctx.pdb.validate_reference_graphRecheck a previously obtained Snapshot against the original source bytes. Task-service form of [`PDB.validate_reference_graph`](#workbenchpdbpdbvalidate_reference_graph).

**Signature:** `ctx.pdb.validate_reference_graph(name, snapshot, *, require_complete=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:488](../../workbench/context.py#L488)

**Inputs:** name: PDB input member or absolute path. snapshot: Snapshot object, not serialized JSON; require_complete: reject any node or edge holds when true.

**Returns:** Report with status, source_sha256, snapshot_id, checked_nodes, checked_evidence, checked_edges, supported_edges, held_nodes, held_edges, checked_streams and write_authorized.

**Errors and limitations:** Wrong object, stale source, invalid graph evidence or held incomplete graph under strict mode fails. Verification is source-byte integrity, not semantic ABI proof. Input extraction errors may also propagate.

**Side effects:** May extract the input; closes its temporary reader on exit. No PDB changes.

**Example:**

```python
assert not ctx.pdb.validate_reference_graph("minimal.pdb", snapshot)["write_authorized"]
```


## `workbench.pdb.PDB.validate_reference_graph`

workbench.pdb.PDB.validate_reference_graphRecheck a previously obtained Snapshot against the original source bytes.

**Signature:** `workbench.pdb.PDB.validate_reference_graph(snapshot, *, require_complete=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb.py:338](../../workbench/pdb.py#L338)

**Inputs:** snapshot: Snapshot object, not serialized JSON; require_complete: reject any node or edge holds when true.

**Returns:** Report with status, source_sha256, snapshot_id, checked_nodes, checked_evidence, checked_edges, supported_edges, held_nodes, held_edges, checked_streams and write_authorized.

**Errors and limitations:** Wrong object, stale source, invalid graph evidence or held incomplete graph under strict mode fails. Verification is source-byte integrity, not semantic ABI proof.

**Side effects:** Read-only; no changes to input bytes.

**Example:**

```python
report = db.validate_reference_graph(snapshot)
assert report["snapshot_id"] == snapshot.id and not report["write_authorized"]
```


## `workbench.pdb_builder.PDBBuilder.verify_companion`

workbench.pdb_builder.PDBBuilder.verify_companion**Signature:** `workbench.pdb_builder.PDBBuilder.verify_companion(source, companion, *, compiler=None, compiler_cpu=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/pdb_builder.py:73](../../workbench/pdb_builder.py#L73)

**Inputs:** Saved PDB path (registered task output, archive input or absolute path), exact sealed companion dictionary and matching compiler options.

**Returns:** Readback status, saved PDB and companion SHA-256, counts, independent-verification false.

**Errors and limitations:** Rejects stale metadata, absent assertions, drifted catalog or changed native streams. Integrity checks are not authenticity or independent native certification.

**Side effects:** Read-only; reassembles expected streams in memory but creates no output.

**Example:**

```python
pdb.add_metadata(combined_metadata)
report = pdb.save('candidate/companion-demo.pdb')
assert pdb.verify_companion('candidate/companion-demo.pdb', report['companion'])['status'] == 'COMPANION_SAVED_READBACK_CHECKED'
```
