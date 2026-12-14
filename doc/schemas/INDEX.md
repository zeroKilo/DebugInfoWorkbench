# Metadata and data contracts

A metadata document is a structured description of the information a task has established. It is not automatically extracted source code. The writer uses the facts accepted by a particular schema and profile to build debug records.

## Find the exact schema or record

- [Schema and record inventory](INVENTORY.md) — exact input/profile pairs, returned schema labels and Python record definitions.
- [Machine-readable inventory](inventory.json) — source occurrences, explicit registry capabilities and annotated fields.
- [Unified PDB metadata](PDB_METADATA.md) — current envelope, flat rows, types and conditional validation.
- [Offline PDB migration](PDB_MIGRATION.md) — pinned conversion of retired formats and explicit scope limits.
- [Fresh ELF/DWARF and recovered symbol contracts](ELF_FRESH.md) — seven fresh profiles, two recovered catalogs, root and nested fields and evidence.
- [Reconstructed ELF/DWARF contracts](ELF_RECONSTRUCTED.md) — eighteen outer schema generations, identity, extent, scope, layout and experimental contracts.
- [Shared data and planning contracts](SHARED.md) — generic edit catalog, graph identities, evidence and direct declarations.
- [Python data structure reference](DATA_STRUCTURES.md) — current annotated dataclasses.
- [Returned records and reports](RETURNED_RECORDS.md) — current versioned labels, conditional result fields and important unversioned reports.
- [Machine-readable returned-record construction index](returned_records.json) — source construction shapes.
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
| Unified fresh PE/PDB | [Sealed x64 metadata](../../tests/fixtures/unified_pdb_preflight.json), [sealed x86 metadata](../../tests/fixtures/unified_pdb_x86/rich_metadata.json) | [Field reference](PDB_METADATA.md), [generation tutorial](../tutorials/PDB_GENERATION.md) |
| Function signatures | — | [Signature guide](../guides/pdb/FUNCTION_SIGNATURES.md) |
| Scoped PDB data | — | [Scoped data guide](../guides/pdb/SCOPED_DATA.md) |
| ARM32 fresh DWARF | [ARM metadata](../../tests/fixtures/elf_arm32/elf_dwarf_metadata.json) | [Preflight guide](../guides/elf/DWARF_METADATA_PREFLIGHT.md), [generation guide](../guides/elf/DWARF_GENERATION.md) |
| Reconstructed ARM32 debug companion | [Typed catalog](../../tests/fixtures/elf_arm32_recovered/reconstructed_typed.json) | [Reconstruction tutorial](../tutorials/ELF_DWARF_COMPANION.md) |
| Address validation report | — | [ASLR report contract](../guides/pe/ASLR_ADDRESS_VALIDATION.md) |

The linked Python validators remain authoritative for field admission and semantic constraints. The examples contain exact fixture identities; changing a hash to match unrelated bytes does not make the accompanying assertions true. See [troubleshooting](../getting-started/TROUBLESHOOTING.md) for interpreting rejected metadata.

## Background reading

See [evidence and validation](../concepts/EVIDENCE.md) for the distinction between schema shape, evidence and independent readback.
