# Metadata and data contracts

A metadata document is a structured description of the information a task has established. It is not automatically extracted source code. The writer uses the facts accepted by a particular schema and profile to build debug records.

## Find the exact schema or record

- [Schema and record inventory](INVENTORY.md) — exact active input IDs, returned schema labels and Python record definitions.
- [Machine-readable inventory](inventory.json) — source occurrences, annotated fields.
- [Unified PDB metadata](PDB_METADATA.md) — current envelope, flat rows, types and conditional validation.
- [Offline PDB migration](PDB_MIGRATION.md) — pinned conversion of retired formats and explicit scope limits.
- [Unified DWARF metadata](DWARF_METADATA.md) — canonical envelope, row families, types and semantic constraints.
- [Offline DWARF migration](DWARF_MIGRATION.md) — pinned historical conversion and development envelope cleanup.
- [Unified DWARF creation](../guides/elf/UNIFIED_CREATION.md) — canonical staged metadata and native companion generation.
- [Canonical existing-PDB edit metadata](PDB_EDIT_DRAFT.md) — single public envelope and bounded edit lifecycle.
- [Shared data and planning contracts](SHARED.md) — generic edit catalog, graph identities, evidence and direct declarations.
- [Python data structure reference](DATA_STRUCTURES.md) — current annotated dataclasses.
- [Returned records and reports](RETURNED_RECORDS.md) — current versioned labels, conditional result fields and important unversioned reports.
- [Machine-readable returned-record construction index](returned_records.json) — source construction shapes.
- [Data contract coverage and qualification](CONTRACT_COVERAGE.md) — scope, completed field-level references and known qualification holds.

- [Consolidated documentation qualification](QUALIFICATION.md) — executable coverage, native readback and explicitly held profiles.

## How to choose a contract

- Identify the actual source file and its architecture.
- Choose the exact active schema for the intended operation. Retired metadata requires offline migration.
- Bind the metadata to the source file identity where required. Preserve evidence and resolve references consistently.
- Run the corresponding preflight when available; distinguish rejection, a held record and writer admission. Successful preflight is not a substitute for saved-file verification.

## Examples and current contract sources

| Workflow | Example metadata | Contract description |
| --- | --- | --- |
| Unified fresh PE/PDB | [Sealed x64 metadata](../../tests/fixtures/unified_pdb_preflight.json), [sealed x86 metadata](../../tests/fixtures/unified_pdb_x86/rich_metadata.json) | [Field reference](PDB_METADATA.md), [generation tutorial](../tutorials/PDB_GENERATION.md) |
| Unified ARM32 ELF/DWARF | [Canonical metadata](../../tests/fixtures/elf_arm32_recovered/canonical_dwarf.json) | [Field reference](DWARF_METADATA.md), [unified creation guide](../guides/elf/UNIFIED_CREATION.md) |
| Function signatures | — | [Signature guide](../guides/pdb/FUNCTION_SIGNATURES.md) |
| Scoped PDB data | — | [Scoped data guide](../guides/pdb/SCOPED_DATA.md) |
| Address validation report | — | [ASLR report contract](../guides/pe/ASLR_ADDRESS_VALIDATION.md) |

The linked Python validators remain authoritative for field admission and semantic constraints. The examples contain exact fixture identities; changing a hash to match unrelated bytes does not make the accompanying assertions true. See [troubleshooting](../getting-started/TROUBLESHOOTING.md) for interpreting rejected metadata.

## Background reading

See [evidence and validation](../concepts/EVIDENCE.md) for the distinction between schema shape, evidence and independent readback.
