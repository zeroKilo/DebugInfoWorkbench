# Validation API behavior

The [journal and validation example](../../../examples/api_reference_journal_validation.py) sets up disposable output journals and synthetic candidate PDBs. Internal record checks are distinct from independent native-format acceptance; no API in this chapter authorizes seed promotion.

## `workbench.capability_matrix.integrated_capabilities`

Read the descriptive registry of bounded integrated candidate operation families.

**Signature:** `workbench.capability_matrix.integrated_capabilities(operation=None)`

[Implementation](../../../workbench/capability_matrix.py#L102) · [Declared signature](../inventory/Validation.md#workbenchcapability_matrixintegrated_capabilities)

**Inputs:** operation: optional exact registered operation ID (not method name).

**Returns:** Isolated JSON-ready mapping with operation_count, rows, common guards, holds and explicit false write/admission flags.

**Errors and limitations:** Unknown operation raises ValueError. Does not inspect a source or prove operation eligibility.

**Side effects:** No file reads/writes; returned rows are copies.

**Example:**

```python
r = integrated_capabilities("5a_tpi_struct_append")
assert r["operation_count"] == 1 and not r["source_specific_eligibility_proven"]
r["integrated_candidate_families"].clear()
assert integrated_capabilities("5a_tpi_struct_append")["operation_count"] == 1
reject(lambda: integrated_capabilities("unknown"))
```


## `workbench.capability_matrix.producer_readonly_capabilities`

Inspect actual producer geometry and report the scope of readback without granting writes.

**Signature:** `workbench.capability_matrix.producer_readonly_capabilities(pdb, **limits)`

[Implementation](../../../workbench/capability_matrix.py#L120) · [Declared signature](../inventory/Validation.md#workbenchcapability_matrixproducer_readonly_capabilities)

**Inputs:** pdb: open PDB instance with file path; limits forwarded to producer profile inspection.

**Returns:** JSON-ready report with source digest, producer readback, integrated families and explicit admission holds.

**Errors and limitations:** Profile inspection errors propagate; source hash change during inspection rejects. Successful readback does not resolve decorated identity or grant canonical rebuild, full graph writes or promotion.

**Side effects:** Reads source twice for hash and performs inspection; no writes.

**Example:**

```python
with pdb.open(source) as obj:
    r = producer_readonly_capabilities(obj)
assert r["source_sha256"] == pin and not r["canonical_rebuild_authorized"]
```


## `workbench.seed_audit.audit_seed_candidate`

Collect a deterministic evidence-neutral pre-promotion report for a PDB pair.

**Signature:** `workbench.seed_audit.audit_seed_candidate(source_pdb, candidate_pdb, evidence_manifest=None, ida_types_export=None)`

[Implementation](../../../workbench/seed_audit.py#L82) · [Declared signature](../inventory/Validation.md#workbenchseed_auditaudit_seed_candidate)

**Inputs:** source_pdb, candidate_pdb; evidence_manifest optional mapping or JSON path; ida_types_export optional text/TSV path.

**Returns:** Schema workbench.seed_audit.v1 with source/candidate digests, changed streams, inventory, type rows, claims and holds. Always promotion_authorized=False and gate BLOCKED_EXTERNAL_CERTIFICATION.

**Errors and limitations:** Malformed manifest/parser errors may raise. Caller evidence claims remain separate from verified statuses. Importer text observes name/size only; counts include helpers, templates and procedure type records rather than unique typed functions.

**Side effects:** Reads inputs only.

**Example:**

```python
r = audit_seed_candidate(source, type_candidate, {"types": {type_name: {"independent_reader_passed": True}}})
assert not r["promotion_authorized"]
row = next(t for t in r["types"] if t["name"] == type_name)
assert row["external_claims"]["independent_reader_passed"] and not row["statuses"]["independent_reader_passed"]
```


## `workbench.seed_audit.write_audit`

Serialize a seed audit to deterministic JSON and optional Markdown summary.

**Signature:** `workbench.seed_audit.write_audit(report, json_path, markdown_path=None)`

[Implementation](../../../workbench/seed_audit.py#L166) · [Declared signature](../inventory/Validation.md#workbenchseed_auditwrite_audit)

**Inputs:** report from audit_seed_candidate; json_path, optional markdown_path; parent directories must exist.

**Returns:** The supplied json_path.

**Errors and limitations:** Rejects existing output whose hash equals reported source/candidate hash. This guard relies on report digests; not a general no-overwrite or atomic publication mechanism. Use distinct fresh output paths.

**Side effects:** Writes/replaces report text, not PDB bytes.

**Example:**

```python
assert write_audit(audit, root / "audit.json", root / "audit.md") == root / "audit.json"
assert json.loads((root / "audit.json").read_text()) == audit
reject(lambda: write_audit(audit, source))
```


## `workbench.validation.certified_type_regression`

Check preservation of selected unique complete declarations, field-list bytes and original publics.

**Signature:** `workbench.validation.certified_type_regression(source, candidate, type_names, *, expected_publics=None)`

[Implementation](../../../workbench/validation.py#L274) · [Declared signature](../inventory/Validation.md#workbenchvalidationcertified_type_regression)

**Inputs:** source, candidate, type_names iterable; optional expected_publics count. Names must identify unique complete definitions in both files.

**Returns:** passed, errors, checked_certified_types, public_records_preserved.

**Errors and limitations:** Parser errors can propagate. This checks named record bytes and immediate field-list payload, not recursive semantic closure or independent certification.

**Side effects:** Read-only.

**Example:**

```python
assert certified_type_regression(source, type_candidate, [type_name], expected_publics=public_count)["passed"]
assert not certified_type_regression(source, type_candidate, ["NoSuchDocumentationType"])["passed"]
```


## `workbench.validation.check_pdb`

Run selected internal MSF/TPI/field-list/public record checks.

**Signature:** `workbench.validation.check_pdb(path, expected_sha256=None, expected_publics=None)`

[Implementation](../../../workbench/validation.py#L5) · [Declared signature](../inventory/Validation.md#workbenchvalidationcheck_pdb)

**Inputs:** path; optional exact file SHA-256 and public-record count.

**Returns:** Mapping passed, checks, errors, info (identity and decoded inventory).

**Errors and limitations:** Internal exceptions typically reported in errors; digest calculation is outside catch and may raise. Count/decode checks are not complete native-format or ABI validation.

**Side effects:** Read-only.

**Example:**

```python
assert check_pdb(source, expected_sha256=pin, expected_publics=public_count)["passed"]
assert not check_pdb(source, expected_publics=public_count+1)["passed"]
```


## `workbench.validation.compare_pdb`

Compare logical stream bytes, not MSF physical allocation.

**Signature:** `workbench.validation.compare_pdb(left, right)`

[Implementation](../../../workbench/validation.py#L37) · [Declared signature](../inventory/Validation.md#workbenchvalidationcompare_pdb)

**Inputs:** left, right PDB paths.

**Returns:** identical_streams, changed_streams (index, sizes, digests), left_count, right_count.

**Errors and limitations:** Parsing exceptions propagate. Missing and absent streams can both appear as None; check stream counts separately. Logical identity is not whole-file hash identity.

**Side effects:** Read-only.

**Example:**

```python
assert compare_pdb(source, source)["identical_streams"]
assert not compare_pdb(source, type_candidate)["identical_streams"]
```


## `workbench.validation.require_metrics`

Check caller-provided expected metrics against actual mapping.

**Signature:** `workbench.validation.require_metrics(actual, expected)`

[Implementation](../../../workbench/validation.py#L263) · [Declared signature](../inventory/Validation.md#workbenchvalidationrequire_metrics)

**Inputs:** actual, expected dictionaries; expected keys should be sortable string names.

**Returns:** passed, errors, checked (sorted expected names).

**Errors and limitations:** Missing or unequal values report errors. Extra actual values ignored. Does not calculate metrics or assess evidence.

**Side effects:** No file operations.

**Example:**

```python
assert require_metrics({"types": 2, "extra": 1}, {"types": 2})["passed"]
assert not require_metrics({}, {"types": 2})["passed"]
```


## `workbench.validation.validate_procedure_candidate`

Apply the type-candidate guard with explicitly staged direct or module procedure type-slot links.

**Signature:** `workbench.validation.validate_procedure_candidate(source, candidate, *, allow_changed_indices=(), direct_links=(), module_links=(), allowed_repairs=None)`

[Implementation](../../../workbench/validation.py#L302) · [Declared signature](../inventory/Validation.md#workbenchvalidationvalidate_procedure_candidate)

**Inputs:** source, candidate; allow_changed_indices, direct_links, module_links, allowed_repairs. Link dictionaries come from the corresponding Editor transaction; do not infer allowed offsets from the candidate alone.

**Returns:** Same result shape as validate_type_candidate.

**Errors and limitations:** Wrong slot identities or unapproved changes fail; no external signature or ABI certification.

**Side effects:** Read-only.

**Example:**

```python
assert validate_procedure_candidate(direct_source, direct_candidate, direct_links=direct_links)["passed"]
assert not validate_procedure_candidate(direct_source, direct_candidate)["passed"]
```


## `workbench.validation.validate_public_procedure_batch_candidate`

Validate saved canonical procedure associations and original record preservation for a whole batch.

**Signature:** `workbench.validation.validate_public_procedure_batch_candidate(source, candidate, links, *, allowed_repairs=None)`

[Implementation](../../../workbench/validation.py#L402) · [Declared signature](../inventory/Validation.md#workbenchvalidationvalidate_public_procedure_batch_candidate)

**Inputs:** source, candidate, links: nonempty exact Editor.public_links sequence; allowed_repairs: optional specific historical type actions.

**Returns:** passed, errors, info, checking each appended link, indexes, module records and stream preservation.

**Errors and limitations:** Empty or mismatched batch fails. Narrow producer scope; legacy example is an internal control only, not LLVM format acceptance.

**Side effects:** Read-only.

**Example:**

```python
assert validate_public_procedure_batch_candidate(canonical, batch_candidate, batch_links)["passed"]
assert not validate_public_procedure_batch_candidate(canonical, batch_candidate, [])["passed"]
```


## `workbench.validation.validate_public_procedure_candidate`

Check a saved single canonical public-to-procedure association.

**Signature:** `workbench.validation.validate_public_procedure_candidate(source, candidate, link)`

[Implementation](../../../workbench/validation.py#L312) · [Declared signature](../inventory/Validation.md#workbenchvalidationvalidate_public_procedure_candidate)

**Inputs:** source, candidate, link: single-link build report from public_procedures.build (includes staged expected stream bytes); the batch Editor.public_links rows alone lack those bytes.

**Returns:** passed, errors, info. Checks stream changes, preserved publics, module/global append and indexes.

**Errors and limitations:** Narrow single-link comparator; not a general indexed producer or ABI validator. The legacy canonical fixture used here is an internal contract control, not LLVM-qualified.

**Side effects:** Read-only.

**Example:**

```python
assert validate_public_procedure_candidate(canonical, single_candidate, single_link)["passed"]
assert not validate_public_procedure_candidate(canonical, canonical, single_link)["passed"]
```


## `workbench.validation.validate_type_candidate`

Check narrow candidate TPI edits against preserved source records and explicitly allowed slots.

**Signature:** `workbench.validation.validate_type_candidate(source, candidate, allow_changed_indices=(), allowed_symbol_patches=(), allowed_module_patches=(), allowed_repairs=None)`

[Implementation](../../../workbench/validation.py#L50) · [Declared signature](../inventory/Validation.md#workbenchvalidationvalidate_type_candidate)

**Inputs:** source, candidate; allow_changed_indices, allowed_symbol_patches, allowed_module_patches, allowed_repairs: transaction-specific exact allowances, not broad bypass switches.

**Returns:** passed, errors, info including counts and changed logical streams when parsed.

**Errors and limitations:** Unsupported geometry, unauthorized bytes or inconsistent record metadata report failure. This internal parser check is not external LLVM acceptance or native evidence validation.

**Side effects:** Read-only.

**Example:**

```python
assert validate_type_candidate(source, type_candidate)["passed"]
assert not validate_type_candidate(direct_source, direct_candidate)["passed"]
```

