# Documentation

DebugInfo Workbench for AI is a Python toolkit for inspecting compiled programs and producing evidence-backed native debug information. You do not need to understand binary formats before running your first task.

## Start learning

1. [Installation and setup](getting-started/INSTALLATION.md) — download, check Python and open a terminal.
2. [Your first task](getting-started/FIRST_TASK.md) — create an input ZIP, write a small Python script and inspect its output.
3. [Troubleshooting and debugging](getting-started/TROUBLESHOOTING.md) — understand exceptions, reports and rejected metadata.
4. [Tutorials](tutorials/INDEX.md) — inspect a Windows executable and PDB, generate native x86/x64 PDBs, inspect an ARM ELF library, and generate a separate DWARF companion.
5. [Glossary](concepts/GLOSSARY.md) — look up terms as you encounter them.

## Find a technical contract

- [Python API reference](API_REFERENCE.md) — shared entry point for Python interfaces, including the [detailed behavior reference](api/INDEX.md).
- [Alphabetical signature inventory](api/INDEX.md) and [global A–Z index](api/A-Z.md) — locate an exact method, class or direct import.
- [Data and metadata reference](schemas/INDEX.md) — source identities, schemas, profiles and validator behavior.
- [Documentation qualification and limitations](schemas/QUALIFICATION.md) — tested scope and known legacy/native format holds.
- [Independent native readback](guides/NATIVE_VERIFICATION.md) — common PDB and ELF verification command and reports.
- [Task interface](guides/TASK_INTERFACE.md) — archive contract, task modes and Python-only settings.
- [Format concepts](concepts/INDEX.md) — conceptual orientation and scope.

## Format-specific guides

These guides describe precise, bounded operations. A qualified reader does not imply writer support for the same records. Check the profile and architecture requirements before generating a candidate.

### PE (Windows executables)

- [Simulated load-base address validation](guides/pe/ASLR_ADDRESS_VALIDATION.md)

### PDB and CodeView

- [Unified in-memory PDB creation](guides/pdb/UNIFIED_CREATION.md)
- [Unified metadata field reference](schemas/PDB_METADATA.md)
- [Historical metadata migration](schemas/PDB_MIGRATION.md)
- [Indexed IPI generation](guides/pdb/IPI_GENERATION.md)
- [Function signatures and ABI options](guides/pdb/FUNCTION_SIGNATURES.md)
- [Type-name hashing](guides/pdb/TYPE_HASHING.md)
- [Scoped data](guides/pdb/SCOPED_DATA.md)
- [Nested type declarations](guides/pdb/NESTED_TYPES.md)

### ELF and DWARF

- [Unified DWARF creation](guides/elf/UNIFIED_CREATION.md)
- [Canonical DWARF metadata](schemas/DWARF_METADATA.md)
- [Offline DWARF migration](schemas/DWARF_MIGRATION.md)


## AI-assisted use

Read [AGENTS.md](../AGENTS.md) and the [AI integration guide](ai/INTEGRATION.md). Both humans and AI use the same technical references. The AI guide adds evidence handling and review steps, not a separate API contract.

## Contributing and maintenance

- [Contributing](CONTRIBUTING.md)
- [Writing documentation](contributing/DOCUMENTATION.md)
- [Documentation standards and definitions](contributing/DOCUMENTATION_STANDARDS.md)
- [Changelog](CHANGELOG.md)
- [Change requests](WORKBENCH_REQUESTS.md) and [request template](WORKBENCH_CHANGE_REQUEST_TEMPLATE.md)
- [Public regression results](release/PUBLIC_TEST_RESULTS.md)
- [Repository release maintenance](release/PACKAGING.md)

## Further reading

- [External specifications and independent tools](references/INDEX.md) — Microsoft, LLVM, ELF ABI, DWARF and Arm sources.
