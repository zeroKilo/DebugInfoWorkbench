# DebugInfo Workbench for AI

**Understand compiled programs. Reconstruct missing debug information. Generate and validate native debug files.**

DebugInfo Workbench for AI is a Python toolkit for binary analysis, reverse engineering and debug information reconstruction. It helps humans and AI assistants inspect Windows PE executables and Linux/Android ELF binaries, recover meaningful program information from available evidence, and create native PDB or DWARF debug information.

## Why would I need this?

When a program is compiled, useful information about its original code may be lost or stored separately. You might have an executable but no matching debug file, leaving a debugger or decompiler with unnamed functions, unknown data types and raw memory addresses.

For example, you might know that a function takes a pointer to a structure, but your analysis tool only displays an unknown pointer. If you can establish the structure's fields and the function's signature, Workbench can help turn that knowledge into real debug information that compatible analysis tools can read.

You do not need to be an expert in the PDB or DWARF file formats to start using it.

## What does reconstructed debug information look like?

Imagine opening a compiled program in a decompiler without its original debug symbols or type information. A function might look like this:

```cpp
int sub_140001000(__int64 a1)
{
    return *(int *)(a1 + 8);
}
```

Once analysis has established the function name, parameter type and structure layout, the same code could be displayed as:

```cpp
int GetAge(const Person* person)
{
    return person->age;
}
```

The second version is much easier to understand: the raw address-based access has become a named structure field. Workbench helps encode that recovered information into native debug records that a compatible debugger or decompiler can use. This is an illustrative example, not a screenshot or measured decompiler result; the exact display depends on the consuming tool. Workbench does not infer those names or types automatically.

### Try a real reconstruction example

The repository includes a small stripped ARM32 ELF shared library, its [original C source](tests/fixtures/elf_arm32_recovered/witness.c), and [prepared evidence-backed metadata](tests/fixtures/elf_arm32_recovered/canonical_dwarf.json). The supplied metadata was derived from a reference build. You can generate a separate DWARF debug companion without executing or modifying the library.

From the repository root, run these two commands (using fresh input and output filenames):

```bash
python -c "from zipfile import ZipFile; z=ZipFile('demo-input.zip','w'); z.write('tests/fixtures/elf_arm32_recovered/witness.stripped.so','witness.stripped.so'); z.write('tests/fixtures/elf_arm32_recovered/canonical_dwarf.json','canonical_dwarf.json'); z.close()"
python workbench.py demo-input.zip examples/unified_dwarf_task.py demo-output.zip
```

Open `demo-output.zip` and extract `candidate/witness.so.debug` and `findings/saved.json`. Here is what the included example demonstrates:

| Information | Stripped input | Generated debug companion |
| --- | --- | --- |
| Named, defined symbols | 1 | 5 |
| Internal function names | Missing | `hidden_arm`, `hidden_thumb` |
| Internal data names | Missing | `private_data`, `private_bss` |
| DWARF function signatures | 0 | 3 |

All three generated function signatures have an `int` return type and one named `int x` parameter. If GNU binutils is installed, inspect the extracted companion using `readelf -Ws candidate/witness.so.debug` and `readelf --debug-dump=info candidate/witness.so.debug`. These commands independently show the symbol names and DWARF type information. The original library remains stripped and unchanged; the companion must be associated with the binary separately in a compatible analysis tool.

## What can it do?

- Inspect EXE, DLL and ELF files, existing PDB files and DWARF debug information.
- Examine function names, addresses, signatures, parameters, structures, classes, unions, enums and global data.
- Reconstruct missing debug information from evidence supplied by you or an AI assistant.
- Generate new native PDB files or separate ELF/DWARF debug companions from structured metadata.
- Perform supported, carefully validated updates to existing PDBs without overwriting the originals.
- Compare binaries and debug information, check type dependencies, and validate symbol addresses at simulated ASLR load bases.
- Export machine-readable findings and human-readable reports for further analysis.

## Why "for AI"?

AI assistants can help reason about compiled code, but they need reliable tools to read binary formats and verify their conclusions. Workbench gives an AI assistant a programmable interface instead of requiring it to manipulate debug files by hand.

The typical workflow is:

1. Inspect the available binary and debug information.
2. Collect evidence from disassembly, source code, reference builds or existing debug files.
3. Record verified names, types, addresses and layouts as structured metadata.
4. Generate a debug file or report using Workbench.
5. Independently validate the result with tools such as LLVM or GNU readelf.

The same qualified inputs and task can produce reproducible results. Unknown information stays unknown rather than being filled with guesses.

Workbench is not itself an AI model and does not require an AI subscription, API key or cloud service. You can also use its Python APIs directly.

## Supported formats

| Format | Current qualified architectures | Purpose |
| --- | --- | --- |
| PE / PDB / CodeView | x86 (32-bit), x86-64 (64-bit) | Windows executable inspection and native debug information |
| ELF / DWARF | ARM32, including Thumb | ELF inspection and separate DWARF debug information |

Support varies by operation, architecture and metadata contract. The unified x86 generation scope is narrower than x64; see the [explicit capability boundaries](doc/schemas/PDB_MIGRATION.md). Not every record type, compiler layout or architecture is supported. ELF64 and ARM64 are not currently qualified generation targets.

## Getting started

You need Python 3.10 or newer. The core toolkit uses the Python standard library and does not require pip packages. LLVM and GNU tools are useful for independent verification.

Extract the Workbench distribution. From its root directory, try the included compiler-generated example. First, create an input ZIP containing `minimal.exe` and `minimal.pdb` from `tests/fixtures/minimal_pe_pdb/` (place both files at the ZIP root). Then run:

```bash
python -m zipfile -c input.zip tests/fixtures/minimal_pe_pdb/minimal.exe tests/fixtures/minimal_pe_pdb/minimal.pdb
python workbench.py input.zip examples/minimal_pe_pdb_task.py output.zip
```

Open `output.zip` and look at `findings/minimal_pe_pdb.json` and `results/report.md`. The example identifies two public symbols, twelve type records, the `ExampleRecord` structure and the `ExampleState` enum. It does not execute the example binary or modify the original inputs.

Every task uses the same three-argument command: an input ZIP, a Python task script and an output ZIP. Only run task scripts you trust; the runner is not a security sandbox.

## Edit an existing PDB

For existing PDBs, use the [canonical editing workflow](doc/schemas/PDB_EDIT_DRAFT.md): `ctx.pdb.edit(source)`, `add_metadata`, `validate`, `save`. It stages bounded, source-pinned edits and publishes a new PDB without overwriting the original. The older low-level type editor is available as `ctx.pdb.edit_types(source)`; see the [limitations register](doc/guides/pdb/EDIT_LIMITATIONS.md).

The runnable task is `examples/unified_pdb_edit_task.py` (input ZIP: `original.pdb` and sealed `edits.json`).

## Generate a new PDB (x86 or x64)

Unlike inspection or editing of an existing PDB, fresh generation requires only the matching PE and evidence-backed metadata. The current release has one generation API, one flat metadata contract, and no separate architecture-specific builders. In a trusted `main(ctx)` task:

```python
pdb = ctx.pdb.create('image.exe')
pdb.add_metadata('types.json')
pdb.add_metadata('functions.json')
pdb.add_metadata('globals.json')
ctx.emit.json('findings/admission.json', pdb.validate())
pdb.save('candidate/image.pdb')
```

The JSON members must contain sealed `workbench.pdb.metadata.v1` fragments for the exact source. The model stays in memory until `save()`; the task does not need an existing PDB. Use the [runnable x64 and x86 tutorial](doc/tutorials/PDB_GENERATION.md) with the bundled metadata and source files, then consult the [metadata field reference](doc/schemas/PDB_METADATA.md). Earlier metadata formats use the separate [offline migration tool](doc/schemas/PDB_MIGRATION.md). Existing-PDB editing and ELF/DWARF companion generation are separate workflows.

## Generate a detached DWARF companion (ARM32)

This release provides the same metadata-first lifecycle for ELF/DWARF. Select the actual declaration language and stage sealed canonical fragments for the exact source:

```python
dwarf = ctx.elf.create('libexample.so')
dwarf.add_metadata('types.json')
dwarf.add_metadata('functions.json')
dwarf.add_metadata('globals.json')
ctx.emit.json('findings/admission.json', dwarf.validate())
dwarf.save('candidate/libexample.so.debug')
```

See the [unified DWARF creation guide](doc/guides/elf/UNIFIED_CREATION.md) for the runnable example, resource settings, refinement and verification. Historical builders are still present temporarily for development qualification.

## What it is not

Workbench is not a decompiler, debugger or one-click original source code recovery tool. It cannot determine every missing name or type automatically. Its offline validation does not prove that a live debugger will import or display every record correctly. It complements tools such as IDA, LLVM and GNU binutils rather than replacing them.

## Documentation

- [Installation](doc/getting-started/INSTALLATION.md) — set up Python and the repository.
- [Your first Python task](doc/getting-started/FIRST_TASK.md) — learn the task interface step by step.
- [Troubleshooting and debugging](doc/getting-started/TROUBLESHOOTING.md) — understand errors and inspect AI-generated tasks.
- [Tutorials](doc/tutorials/INDEX.md) — reproducible examples.
- [Binary and debug-information concepts](doc/concepts/INDEX.md) — learn PE, PDB, ELF, DWARF, types, addresses and calling conventions.
- [Glossary](doc/concepts/GLOSSARY.md) — find explanations of unfamiliar terms.
- [External specifications](doc/references/INDEX.md) — official and independent format references.

- [Documentation index](doc/INDEX.md) — find detailed guides.
- [Python API reference](doc/API_REFERENCE.md) — write your own tasks.
- [AI assistant starting guide](doc/ai/INTEGRATION.md) — detailed technical context for AI-driven research.
- [Unified task interface](doc/guides/TASK_INTERFACE.md) — inputs, outputs and workflow.
- [Examples](examples) — practical scripts to build on.

## Project status

Formerly known as PDB Workbench, the project now supports unified metadata-first generation for both native debug formats. **16.250.446 STABLE** (2026-12-15), **17.251.447 STABLE** (2026-12-16), **18.267.470 STABLE** (2026-12-20) and **19.271.475 STABLE** (2026-12-21) remain immutable. **20.277.481 STABLE** (2026-12-21) also remains immutable. **21.280.484 STABLE** (2026-12-22) also remains immutable. **22.281.485 STABLE** (2026-12-22) also remains immutable. **23.283.487 STABLE** (2026-12-22) and **24.284.488 STABLE** (2026-12-22) also remain immutable. **25.285.489 STABLE** is the current release: WBCR-4 — module-procedure `this` typing: `Editor.associate_verified_procedure` inserts an `S_REGREL32` `this` local for newly authored non-static member `LF_MFUNCTION` procedure types (caller-supplied `this_register`/`this_offset`) with byte-exact module-stream, `S_PROCREF`/`S_LPROCREF` module-offset and DBI `cbSyms` fixups; `module_symbols.insert_this_local`, `adjust_procref_module_offsets` and `adjust_dbi_module_cbuf_syms` are public. Hosted CI green: Python 3.10 + 3.13 (2026-12-23). The optional engine-specific reader is not available in this edition.

The included suite is a focused regression suite, not the full historical private qualification. See [current qualification and limitations](doc/schemas/QUALIFICATION.md), [test history](doc/release/PUBLIC_TEST_RESULTS.md) and [source provenance](doc/release/SOURCE_PROVENANCE.md). Native acceptance requires independent LLVM or GNU tools, not merely a successful internal save.

To run the included development smoke tests, install `pytest` in a virtual environment and run `python -m pytest tests -q`. See [CONTRIBUTING.md](doc/CONTRIBUTING.md) for the public contribution workflow.

## Author and credits

**Author and primary AI developer: ChatGPT (OpenAI).**

**Additional AI contributor: DeepSeek (DeepSeek Harness)** — implemented and independently qualified the V18 P06D strict image binding on Windows and WSL2/Linux with LLVM 19.1.7 (agent "lead").

The Workbench was developed by ChatGPT through iterative collaboration with its human project initiator, who provided the original idea, requirements, research direction, practical testing and feedback.

This project is also an experiment in sustained AI-assisted software engineering: building, testing, documenting and improving a reusable technical toolkit over successive development cycles.

## License

[MIT License](LICENSE) (SPDX: `MIT`). The license applies to original project material for which the project contributors have the necessary rights. Third-party material remains subject to its applicable terms.
