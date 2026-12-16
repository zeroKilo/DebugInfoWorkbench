# Historical GW12 API — retired from public runtime

Original P08B entries preserved as development evidence. Use the developer-only `generic_catalog_fixture.assess` and `publish_fixture` paths instead. Historical links and example calls below describe the previous API, not the current runtime.

## `ctx.pdb.assess_fixture_catalog`

ctx.pdb.assess_fixture_catalogCheck exact GW12 fixed 20-intent fixture catalog and regenerated held plan.

**Signature:** `ctx.pdb.assess_fixture_catalog(source_name, catalog_name, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:223`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:95`

**Inputs:** catalog: fixed catalog mapping; plan: exact recomputed catalog plan, expected_source_sha256: pinned fixture digest.

**Returns:** Status EXACT_SYNTHETIC_20_INTENT_ELIGIBLE, intent_count, catalog_sha256 and profile; writer_admission_via_plan=False.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** Read-only.

**Example:**

```python
r = db.assess_fixture_catalog(plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["intent_count"] == 20 and not r["writer_admission_via_plan"]
```

## `ctx.pdb.integrate_fixture_catalog`

ctx.pdb.integrate_fixture_catalogPublish the exact GW12 mixed catalog transaction.

**Signature:** `ctx.pdb.integrate_fixture_catalog(source_name, catalog_name, output_name, *, plan, expected_source_sha256)`

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/context.py:231`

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

**Kind:** method · **Scope:** `fixture-limited` · **Implementation:** `workbench/pdb.py:101`

**Inputs:** output: absent separate PDB path. catalog: fixed mapping; plan: exact freshly rebuilt catalog plan; expected_source_sha256: pinned source.

**Returns:** Independent saved-catalog differential including candidate_sha256 and exact_fixture_only.

**Errors and limitations:** Exact source hash and fixed profile only. Unsupported/stale sources, mismatched plans or occupied output reject with PdbError. No original-producer, native ABI or debugger certification.

**Side effects:** One disposable candidate; no source mutation.

**Example:**

```python
r = db.integrate_fixture_catalog(root / "catalog-direct.pdb", plan=catalog_plan, expected_source_sha256=pin, catalog=catalog)
assert r["exact_fixture_only"]
```

