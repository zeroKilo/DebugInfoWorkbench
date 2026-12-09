# Minimal, matching Windows-x64 PE/PDB reference pair

This folder contains a **real compiler-generated, static-only example**, with source and frozen build artifacts:

| File | Purpose |
|---|---|
| `minimal.cpp` | C++ declarations, enum, structure, const-reference function, and entry point |
| `minimal.exe` | Minimal PE32+ AMD64 console image (no CRT or ordinary imports) |
| `minimal.pdb` | Linker-produced MSF7/PDB debug symbols matching `minimal.exe` |
| `minimal.obj` | Compiler-produced COFF object with `/Z7` CodeView debugging |
| `fixture_manifest.json` | Frozen SHA-256 values and independently checkable semantic assertions |
| `build.cmd` / `build.sh` | Optional reproduction commands for LLVM Clang/LLD |

## Rebuild

From this directory, with `clang-cl` and `lld-link` 17 (or a compatible version) installed, run `build.cmd` on Windows or `bash build.sh` on Linux. Rebuilding overwrites the *local* binaries in this folder; preserve the distributed originals if comparing hashes. Compile with `/Brepro /Z7 /Od` and link with `/Brepro /debug:full /pdbaltpath:minimal.pdb`, so the EXE's RSDS debug path is portable. Different toolchains may produce different binary hashes: compare semantic expectations before assuming a byte-level regression.

## What it proves

The EXE carries an `RSDS` CodeView debug directory whose GUID and age match the **PDB Info** stream. The PDB includes complete `ExampleRecord` (8 bytes), `ExampleState`, a member reference parameter and two public functions (`main` and `evaluate`). The fixture is deliberately small and not a demonstration of import/relocation rewriting. Existing more complex test fixtures remain in the sibling directories.

To run it through the standard Workbench task interface, build an input ZIP containing `minimal.exe` and `minimal.pdb`, then run:

```text
python workbench.py input.zip examples/minimal_pe_pdb_task.py output.zip
```

This file pair is an **initial reference fixture**, not the complete Pass 0 architecture corpus. No independent IDA import is implied.
