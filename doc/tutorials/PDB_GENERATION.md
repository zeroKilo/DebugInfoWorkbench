# Generate a native PDB from sealed metadata

This tutorial uses the same generation task for PE32+ (x64) and PE32 (x86). It reads neutral compiler-derived fixtures, not a live process, and requires no compiler. Start with [installation](../getting-started/INSTALLATION.md) and [the validation-only tutorial](PDB_METADATA_PREFLIGHT.md) if you have not run a Workbench task before.

## 1. Prepare the inputs

Run from the repository root with fresh filenames. The archive members have the same names in both cases; only the source and its matching sealed metadata change.

**x64:**

```sh
python -c "from zipfile import ZipFile; z=ZipFile('pdb64-input.zip','w'); z.write('tests/fixtures/minimal_pe_pdb/minimal.exe','image.exe'); z.write('tests/fixtures/unified_pdb_preflight.json','metadata.json'); z.close()"
python workbench.py pdb64-input.zip examples/unified_pdb_save_task.py pdb64-output.zip
```

**x86:**

```sh
python -c "from zipfile import ZipFile; z=ZipFile('pdb32-input.zip','w'); z.write('tests/fixtures/unified_pdb_x86/x86_rich.dll','image.exe'); z.write('tests/fixtures/unified_pdb_x86/rich_metadata.json','metadata.json'); z.close()"
python workbench.py pdb32-input.zip examples/unified_pdb_save_task.py pdb32-output.zip
```

The extension of the archive member is just a name; architecture is determined by the PE. Do not mix the x64 and x86 metadata. The [x86 declarations](../../tests/fixtures/unified_pdb_x86/rich_metadata.json) are a sealed snapshot of the existing rich x86 regression recipe; its [C++ source](../../tests/fixtures/unified_pdb_x86/x86_rich.cpp) is included. These fixtures demonstrate bounded supported declarations, not automatic recovery of arbitrary compiler ABI.

## 2. Understand the task

Open [the task](../../examples/unified_pdb_save_task.py). The core workflow is:

```python
pdb = ctx.pdb.create('image.exe')
pdb.add_metadata('metadata.json')
pdb.validate()
pdb.save('candidate/image.pdb')
```

These four calls belong inside `main(ctx)`. Additional `add_metadata()` calls may stage other sealed fragments for the same source. A validation result is not a native PDB; save revalidates the current model before creating the physical file. Use the same API with either architecture.

## 3. Inspect the result

Open either output ZIP:

| Member | Meaning |
| --- | --- |
| `findings/admission.json` | Semantic checks and explicit holds |
| `findings/metadata.json` | Sealed accumulated snapshot, reusable with the exact source |
| `candidate/image.pdb` | Native saved PDB |
| `findings/saved.json` | Saved-file readback, hashes and output qualification flags |
| `findings/companion.json` and `findings/companion_verification.json` | Only if the admitted model produces a companion; not automatic native typed data |
| `results/manifest.json` | Task output inventory |

The x64 fixture includes `ExampleRecord`, `ExampleState` and the addressed `main` procedure. The x86 fixture demonstrates rich types and member/function signatures, with source-pinned code extents. Neither original PE is modified or executed.

Extract the PDB and run an independent verifier, for example:

```sh
llvm-pdbutil dump --all candidate/image.pdb
```

Check the decoded types, function names and section-relative addresses against the expected metadata. Check both diagnostic streams as well as the return code. Internal save validation does not run LLVM or certify arbitrary source evidence or debugger import. Save the reports and source hashes alongside any candidate you intend to accept.

## 4. Author your own declarations

Read [the unified creation guide](../guides/pdb/UNIFIED_CREATION.md) and [the metadata field reference](../schemas/PDB_METADATA.md). Keep uncertain facts held, use `fragment()` for locally authored rows, and export a snapshot for later sessions. For historical metadata, use the separate [offline migration route](../schemas/PDB_MIGRATION.md); do not change old schema names or hashes to force admission.
