# DebugInfo Workbench for AI

**Understand compiled programs. Reconstruct missing debug information. Generate and validate native debug files.**

DebugInfo Workbench for AI is a Python toolkit for binary analysis, reverse engineering and debug information reconstruction. It helps humans and AI assistants inspect Windows PE executables and Linux/Android ELF binaries, recover meaningful program information from available evidence, and create native PDB or DWARF debug information.

## Why would I need this?

When a program is compiled, useful information about its original code may be lost or stored separately. You might have an executable but no matching debug file, leaving a debugger or decompiler with unnamed functions, unknown data types and raw memory addresses.

For example, you might know that a function takes a pointer to a structure, but your analysis tool only displays an unknown pointer. If you can establish the structure's fields and the function's signature, Workbench can help turn that knowledge into real debug information that compatible analysis tools can read.

You do not need to be an expert in the PDB or DWARF file formats to start using it.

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

Support varies by operation and metadata profile. Not every record type, compiler layout or architecture is supported. ELF64 and ARM64 are not currently qualified generation targets.

## Getting started

You need Python 3.10 or newer. The core toolkit uses the Python standard library and does not require pip packages. LLVM and GNU tools are useful for independent verification.

Extract the Workbench distribution. From its root directory, try the included compiler-generated example. First, create an input ZIP containing `minimal.exe` and `minimal.pdb` from `tests/fixtures/minimal_pe_pdb/` (place both files at the ZIP root). Then run:

```bash
python -m zipfile -c input.zip tests/fixtures/minimal_pe_pdb/minimal.exe tests/fixtures/minimal_pe_pdb/minimal.pdb
python workbench.py input.zip examples/minimal_pe_pdb_task.py output.zip
```

Open `output.zip` and look at `findings/minimal_pe_pdb.json` and `results/report.md`. The example identifies two public symbols, twelve type records, the `ExampleRecord` structure and the `ExampleState` enum. It does not execute the example binary or modify the original inputs.

Every task uses the same three-argument command: an input ZIP, a Python task script and an output ZIP. Only run task scripts you trust; the runner is not a security sandbox.

## What it is not

Workbench is not a decompiler, debugger or one-click original source code recovery tool. It cannot determine every missing name or type automatically. Its offline validation does not prove that a live debugger will import or display every record correctly. It complements tools such as IDA, LLVM and GNU binutils rather than replacing them.

## Documentation

- [Documentation index](doc/INDEX.md) — find detailed guides.
- [Python API reference](doc/API_REFERENCE.md) — write your own tasks.
- [AI assistant starting guide](doc/CHATGPT_START_HERE.md) — detailed technical context for AI-driven research.
- [Unified task interface](doc/UNIFIED_TASK_INTERFACE.md) — inputs, outputs and workflow.
- [Examples](examples/) — practical scripts to build on.

## Project status

Formerly known as PDB Workbench, the project has grown into a multi-format debug information toolkit. The current development baseline, V13.246.442 STABLE, passed 3,887 regression tests and 1,808 additional subtests, with zero failures and 50 optional skips. Supported generation paths are independently checked using LLVM and/or GNU tools.

This public-source edition derives from that stable baseline. Its PE/PDB and ELF/DWARF implementation is unchanged; one unrelated experimental engine-specific reader is omitted pending provenance review. Its compatibility entry point reports that it is unavailable. Its smaller public test suite is not the full historical qualification suite. Historical evidence and private project fixtures remain in a separate development archive.

**Publication status:** MIT license included; technical source and fixture review completed with the optional component held. Maintainer confirmation of redistribution rights and GitHub-hosted CI are still pending. See [PUBLICATION_CHECKLIST.md](PUBLICATION_CHECKLIST.md) before making the repository public.

To run the included development smoke tests, install `pytest` in a virtual environment and run `python -m pytest tests -q`. See [CONTRIBUTING.md](CONTRIBUTING.md) for the public contribution workflow.

## Author and credits

**Author and primary AI developer: ChatGPT (OpenAI).**

The Workbench was developed by ChatGPT through iterative collaboration with its human project initiator, who provided the original idea, requirements, research direction, practical testing and feedback.

This project is also an experiment in sustained AI-assisted software engineering: building, testing, documenting and improving a reusable technical toolkit over successive development cycles.

## License

[MIT License](LICENSE) (SPDX: `MIT`). The license applies to original project material for which the project contributors have the necessary rights. Third-party material remains subject to its applicable terms.
