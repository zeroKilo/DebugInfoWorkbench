# Data contract coverage and qualification

The [inventory](INVENTORY.md) defines a reproducible baseline for the versioned schema labels and explicit input profile pairs in the public runtime. It is not a complete formal grammar. A schema ID identifies a contract; it does not certify the data, the source evidence, or the output of a writer.

## Coverage baseline

| Family | Input schema IDs | Detailed field reference |
| --- | ---: | --- |
| Unified PDB | 1 | [Unified metadata](PDB_METADATA.md); base, extension and x86 semantic fixtures |
| Fresh DWARF and recovered symbols | 9 | [Documented](ELF_FRESH.md), all nine pairs exercised |
| Reconstructed DWARF | 18 | [Documented](ELF_RECONSTRUCTED.md); representative envelopes and historical feature witnesses exercised |
| Generic edit catalog | 1 | [Documented](SHARED.md); four row families and held planning exercised |
| Total | 29 | One unified PDB schema, unchanged ELF and planning families |

25 additional schema labels identify returned records; see the [returned-record reference](RETURNED_RECORDS.md). The [data structure reference](DATA_STRUCTURES.md) covers current inventoried dataclasses. Historical schemas and qualification remain in the pinned migration checkpoint, not in runtime. The `workbench.minimal-pe-pdb-fixture.v1` label remains fixture data.

## Detailed reference and source map

| Batch | Scope | Source of truth |
| --- | --- | --- |
| PDB generation | Flat x86/x64 metadata, types, IPI, parameters, scoped data and ABI assertions | [Unified model](../../workbench/_pdb_model/model.py), [admission](../../workbench/_pdb_model/admission.py) |
| ELF/DWARF (documented) | Seven fresh and eighteen reconstructed schema generations, two recovered-symbol schemas, nested metadata | [Fresh validator](../../workbench/elf_dwarf_metadata.py), [reconstructed validator](../../workbench/elf_reconstructed_dwarf.py), [recovered symbols](../../workbench/elf_recovered_symbols.py), [capacity](../../workbench/elf_capacity.py) |
| Shared contracts | [Evidence, type expressions, graph identities and planning](SHARED.md) | [Graph contract](../../workbench/graph_contract.py), [edit plan](../../workbench/generic_edit_plan.py), [catalog](../../workbench/generic_catalog_import.py) |
| Returned data (documented) | [Reports, plans, admission states, record views, raw mapping and record fields](RETURNED_RECORDS.md) | [API behavioral reference](../api/behavior/INDEX.md), [capabilities](../../workbench/capability_matrix.py), [seed audit](../../workbench/seed_audit.py) |
| Consolidation | Positive and rejected examples, semantic constraints, navigation, independent native readback where applicable | [Existing tutorials](../tutorials/INDEX.md), [public tests](../../tests/README.md) |

## Contracts without a versioned schema literal

The scanner deliberately does not infer a schema from every dictionary or Python argument. The [shared contract reference](SHARED.md) covers the common input declarations below. Important unversioned returned mappings are covered in the returned-record reference. Operation-specific dynamic nested fields remain source-linked; this is not a claim that every nested mapping has been identified.

| Contract family | Starting source |
| --- | --- |
| Input archive format/version and file manifest; output manifest and progress metrics | [Archive](../../workbench/archive.py), [runner](../../workbench/runner.py), [context](../../workbench/context.py) |
| Graph snapshot schema_version, change sets and identity namespaces | [Graph contract](../../workbench/graph_contract.py) |
| Native signature, layout and CodeView record declarations | [Signatures](../../workbench/signatures.py), [layout](../../workbench/layout.py), [editing](../../workbench/editing.py), [CodeView](../../workbench/codeview.py) |
| Existing-PDB transaction arguments, expected evidence and candidate results | [PDB behavior](../api/behavior/PDB.md) |
| Research database, dependency policies and journal evidence | [Research](../../workbench/research.py), [dependencies](../../workbench/dependencies.py), [journal](../../workbench/journal.py) |
| Address and architecture declarations | [ASLR](../../workbench/aslr.py), [PE target profile](../../workbench/pe_target_profile.py) |

## Qualification rules

For each detailed contract, identify its entrypoint, architecture, root and nested required/optional fields, exact types and valid values, identity and reference rules, byte/row budgets, source and manifest pins, held/unsupported states, result shape, and a tested example. Explain conditional rules rather than translating a profile's feature list into a fictitious schema. Keep original input bytes unchanged. Distinguish rejected input, read-only preflight, writer output and independent verification. See the [consolidated qualification record](QUALIFICATION.md) for the retained legacy fixture and profile limitations.

Regenerate the literal inventory using `python tools/build_schema_inventory.py`; check it using `python tools/build_schema_inventory.py --check`. Run `python -m pytest -q tests/test_schema_inventory.py` for drift and fixture checks. A successful inventory regeneration only verifies the declared static scan scope.
