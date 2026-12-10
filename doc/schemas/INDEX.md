# Metadata and data contracts

A metadata document is a structured description of the information a task has established. It is not automatically extracted source code. The writer uses the facts accepted by a particular schema and profile to build debug records.

## Find the exact schema or record

- [Schema and record inventory](INVENTORY.md) — exact input/profile pairs, returned schema labels and Python record definitions.
- [Machine-readable inventory](inventory.json) — source occurrences, explicit registry capabilities and annotated fields.
- [Fresh x64 PDB base contracts v1–v17](PDB_BASE.md) — root and nested fields, version/profile differences, evidence, admission and native writer boundaries.
- [PDB extension contracts](PDB_EXTENSIONS.md) — indexed IPI, parameters, scoped data, ABI and typed-address composition.
- [Fresh ELF/DWARF and recovered symbol contracts](ELF_FRESH.md) — seven fresh profiles, two recovered catalogs, root and nested fields and evidence.
- [Reconstructed ELF/DWARF contracts](ELF_RECONSTRUCTED.md) — eighteen outer schema generations, identity, extent, scope, layout and experimental contracts.
- [Shared data and planning contracts](SHARED.md) — generic edit catalog, graph identities, evidence and direct declarations.
- [Python data structure reference](DATA_STRUCTURES.md) — all 38 dataclasses and 217 annotated fields.
- [Returned records and reports](RETURNED_RECORDS.md) — 29 versioned labels, conditional result fields and important unversioned reports.
- [Machine-readable returned-record construction index](returned_records.json) — 31 source construction shapes.
- [Data contract coverage and qualification](CONTRACT_COVERAGE.md) — scope, completed field-level references and known qualification holds.

- [Consolidated documentation qualification](QUALIFICATION.md) — executable coverage, native readback and explicitly held profiles.

## How to choose a contract

- Identify the actual source file and its architecture.
- Choose the exact schema and profile appropriate for the intended operation. Do not mix fields from different profiles.
- Bind the metadata to the source file identity where required. Preserve evidence and resolve references consistently.
- Run the corresponding preflight when available; distinguish rejection, a held record and writer admission. Successful preflight is not a substitute for saved-file verification.

## Examples and current contract sources

| Workflow | Example metadata | Contract description |
| --- | --- | --- |
| Fresh PE/PDB | [Minimal metadata](../../tests/fixtures/minimal_pe_pdb/fresh_metadata_v1.json) | [Preflight tutorial](../tutorials/PDB_METADATA_PREFLIGHT.md), [fresh metadata implementation](../../workbench/fresh_metadata.py) |
| Function signatures | — | [Signature guide](../guides/pdb/FUNCTION_SIGNATURES.md) |
| Scoped PDB data | — | [Scoped data guide](../guides/pdb/SCOPED_DATA.md) |
| ARM32 fresh DWARF | [ARM metadata](../../tests/fixtures/elf_arm32/elf_dwarf_metadata.json) | [Preflight guide](../guides/elf/DWARF_METADATA_PREFLIGHT.md), [generation guide](../guides/elf/DWARF_GENERATION.md) |
| Reconstructed ARM32 debug companion | [Typed catalog](../../tests/fixtures/elf_arm32_recovered/reconstructed_typed.json) | [Reconstruction tutorial](../tutorials/ELF_DWARF_COMPANION.md) |
| Address validation report | — | [ASLR report contract](../guides/pe/ASLR_ADDRESS_VALIDATION.md) |

The linked Python validators remain authoritative for field admission and semantic constraints. The examples contain exact fixture identities; changing a hash to match unrelated bytes does not make the accompanying assertions true. See [troubleshooting](../getting-started/TROUBLESHOOTING.md) for interpreting rejected metadata.

## Background reading

See [evidence and validation](../concepts/EVIDENCE.md) for the distinction between schema shape, evidence and independent readback.
