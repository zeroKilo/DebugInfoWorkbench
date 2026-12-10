# Data contract coverage and qualification

The [inventory](INVENTORY.md) defines a reproducible baseline for the versioned schema labels and explicit input profile pairs in the public runtime. It is not a complete formal grammar. A schema ID identifies a contract; it does not certify the data, the source evidence, or the output of a writer.

## Coverage baseline

| Family | Input schema IDs | Detailed field reference |
| --- | ---: | --- |
| Fresh x64 PDB base | 17 | [Documented](PDB_BASE.md), all 32 profile pairs exercised; legacy framing limitation recorded |
| PDB extensions, including x86 parameter names | 10 | [Documented](PDB_EXTENSIONS.md), nine x64 and one x86 representative inputs exercised |
| Fresh DWARF and recovered symbols | 9 | [Documented](ELF_FRESH.md), all nine pairs exercised |
| Reconstructed DWARF | 18 | [Documented](ELF_RECONSTRUCTED.md); representative envelopes and historical feature witnesses exercised |
| Generic edit catalog | 1 | [Documented](SHARED.md); four row families and held planning exercised |
| Total | 55 | 55 documented; none pending |

29 additional schema labels identify returned records, all documented in the [returned-record reference](RETURNED_RECORDS.md), with 31 source construction shapes. These inventory classifications are not mutually exclusive runtime roles: the disposable same-size projection reuses its label for a distinct exact plan input. The dataclass inventory lists 38 definitions and 217 annotated fields (including private implementation records). All 38 dataclasses and 217 annotated fields are documented in the [data structure reference](DATA_STRUCTURES.md). These are separate measures, not additional input schemas. The `workbench.minimal-pe-pdb-fixture.v1` fixture manifest label is test-fixture data, not a runtime generation schema.

## Detailed reference and source map

| Batch | Scope | Source of truth |
| --- | --- | --- |
| PDB generation (documented) | Fresh base, all schema/profile differences, IPI, parameters, scoped data, typed-address and ABI composition | [Fresh metadata](../../workbench/fresh_metadata.py), [IPI](../../workbench/fresh_ipi_metadata.py), [scoped data](../../workbench/fresh_data_metadata.py), [parameter names](../../workbench/fresh_parameter_names.py), [typed address](../../workbench/fresh_typed_address.py), [ABI](../../workbench/fresh_abi_metadata.py), [combined ABI](../../workbench/fresh_combined_abi.py) |
| ELF/DWARF (documented) | Seven fresh and eighteen reconstructed schema generations, two recovered-symbol schemas, nested metadata | [Fresh validator](../../workbench/elf_dwarf_metadata.py), [reconstructed validator](../../workbench/elf_reconstructed_dwarf.py), [recovered symbols](../../workbench/elf_recovered_symbols.py), [capacity](../../workbench/elf_capacity.py) |
| Shared contracts (documented) | [Evidence, type expressions, graph identities, generic edit catalog, x86 declarations and unversioned Python inputs](SHARED.md) | [Graph contract](../../workbench/graph_contract.py), [edit plan](../../workbench/generic_edit_plan.py), [catalog](../../workbench/generic_catalog_import.py), [x86 symbols](../../workbench/fresh_x86_symbols.py), [x86 IPI](../../workbench/fresh_x86_ipi.py) |
| Returned data (documented) | [Reports, plans, admission states, record views, raw mapping and record fields](RETURNED_RECORDS.md) | [API behavioral reference](../api/behavior/INDEX.md), [capabilities](../../workbench/capability_matrix.py), [seed audit](../../workbench/seed_audit.py) |
| Consolidation | Positive and rejected examples, semantic constraints, navigation, independent native readback where applicable | [Existing tutorials](../tutorials/INDEX.md), [public tests](../../tests/README.md) |

## Contracts without a versioned schema literal

The scanner deliberately does not infer a schema from every dictionary or Python argument. The [shared contract reference](SHARED.md) covers the common input declarations below. Important unversioned returned mappings are covered in the returned-record reference. Operation-specific dynamic nested fields remain source-linked; this is not a claim that every nested mapping has been identified.

| Contract family | Starting source |
| --- | --- |
| Input archive format/version and file manifest; output manifest and progress metrics | [Archive](../../workbench/archive.py), [runner](../../workbench/runner.py), [context](../../workbench/context.py) |
| Graph snapshot schema_version, change sets and identity namespaces | [Graph contract](../../workbench/graph_contract.py) |
| Direct x86 graph, function and IPI rows; optional x86 parameter document | [x86 graph](../../workbench/fresh_x86_types.py), [x86 symbols](../../workbench/fresh_x86_symbols.py), [x86 IPI](../../workbench/fresh_x86_ipi.py) |
| Native signature, layout and CodeView record declarations | [Signatures](../../workbench/signatures.py), [layout](../../workbench/layout.py), [editing](../../workbench/editing.py), [CodeView](../../workbench/codeview.py) |
| Existing-PDB transaction arguments, expected evidence and candidate results | [PDB behavior](../api/behavior/PDB.md) |
| Research database, dependency policies and journal evidence | [Research](../../workbench/research.py), [dependencies](../../workbench/dependencies.py), [journal](../../workbench/journal.py) |
| Address and architecture declarations | [ASLR](../../workbench/aslr.py), [PE target profile](../../workbench/pe_target_profile.py) |

## Qualification rules

For each detailed contract, identify its entrypoint, architecture, root and nested required/optional fields, exact types and valid values, identity and reference rules, byte/row budgets, source and manifest pins, held/unsupported states, result shape, and a tested example. Explain conditional rules rather than translating a profile's feature list into a fictitious schema. Keep original input bytes unchanged. Distinguish rejected input, read-only preflight, writer output and independent verification. See the [consolidated qualification record](QUALIFICATION.md) for the retained legacy fixture and profile limitations.

Regenerate the literal inventory using `python tools/build_schema_inventory.py`; check it using `python tools/build_schema_inventory.py --check`. Run `python -m pytest -q tests/test_schema_inventory.py` for drift and fixture checks. A successful inventory regeneration only verifies the declared static scan scope.
