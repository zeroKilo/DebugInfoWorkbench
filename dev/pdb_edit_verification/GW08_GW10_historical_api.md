# Historical GW08–GW10 API — retired from public runtime

Original P08B entries preserved as development evidence. Use the SHA-pinned developer verification routines; these old method calls are intentionally unavailable.

## `ctx.pdb.assess_fixture_indexed_ipi_forward`

ctx.pdb.assess_fixture_indexed_ipi_forwardAssess GW10 exact indexed nonempty-IPI scratch UDT adapter.

**Signature:** `ctx.pdb.assess_fixture_indexed_ipi_forward(name, *, plan, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:386`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:67`

**Inputs:** plan: digest-verified read-only plan; expected_source_sha256: exact source digest. The exact producer profile GW10_EXACT_INDEXED_NONEMPTY_IPI_FIXTURE_V1 and one or two original unreferenced targets 0x100d, 0x100f; no PE dependency.

**Returns:** Fixture eligibility report including selected_type_indices and explicit_holds.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification. Public example intentionally rejects an unrelated source.

**Side effects:** Read-only; plan remains held.

**Example:**

```python
reject(lambda: db.assess_fixture_indexed_ipi_forward(plan=plan, expected_source_sha256=pin))
```

## `ctx.pdb.integrate_fixture_forward_completion`

ctx.pdb.integrate_fixture_forward_completionComplete the exact GW09 fixture forward in its existing slot and append the fixed by-value owner.

**Signature:** `ctx.pdb.integrate_fixture_forward_completion(source_name, output_name, *, profile, expected_target_record_sha256, expected_source_sha256=None)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:250`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:59`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:395`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:72`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:236`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:50`

**Inputs:** output: absent separate PDB path. expected_source_sha256: exact fixture pin; profile: SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80 or COMPILER_NATIVE_7_PUBLICS_INDEXED_V80, matching the source.

**Returns:** Independent proof with new_type_records=6, new_public_symbols=1, candidate_sha256 and changed_logical_streams.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Creates disposable candidate; source unchanged.

**Example:**

```python
r = db.integrate_fixture_mixed_candidate(root / "mixed-direct.pdb", expected_source_sha256=pin, profile=mixed_profile)
assert r["new_type_records"] == 6 and r["new_public_symbols"] == 1
```

