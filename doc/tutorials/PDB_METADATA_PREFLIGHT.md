# Validate metadata for a fresh PDB

This tutorial shows a **read-only** check of the facts used to generate a PDB, rather than immediately writing one. The supplied compiler fixture includes a small JSON document describing a structure, an enum, one function and a public symbol. It is bound to the exact executable using its source hash and identity.

## Run the preflight

From the repository root, use fresh filenames:

```sh
python -c "from zipfile import ZipFile; z=ZipFile('preflight-input.zip','w'); z.write('tests/fixtures/minimal_pe_pdb/minimal.exe','image.exe'); z.write('tests/fixtures/minimal_pe_pdb/fresh_metadata_v1.json','fresh_metadata.json'); z.close()"
python workbench.py preflight-input.zip examples/fresh_pdb_preflight_task.py preflight-output.zip
```

Open `findings/fresh_metadata_preflight.json` in the output ZIP. It contains the status `G1_PREFLIGHT_ONLY` (a historical machine-readable identifier), `counts.types` equal to 1, and `authorizes_pdb_writing` equal to false. No candidate PDB is produced. The [example task](../../examples/fresh_pdb_preflight_task.py) uses `ctx.pdb.preflight_fresh_metadata(...)` and serializes the returned plan.

## Understand the metadata

Open [fresh_metadata_v1.json](../../tests/fixtures/minimal_pe_pdb/fresh_metadata_v1.json) in a JSON-aware editor. This is the original v1 fresh-PDB contract for this x64 fixture, not a template for every other architecture or profile. This tutorial performs preflight only. For new x64 native output, use the appropriate modern framing profile (v11 or later); see the [base contract](../schemas/PDB_BASE.md) and [qualification record](../schemas/QUALIFICATION.md).

| Part of the document | What it describes |
| --- | --- |
| `schema`, `profile` | The exact versioned contract and allowed representation. |
| `pe` | Identity of the source PE, including SHA-256 and embedded CodeView information. |
| `types`, `enums` | Evidence-backed type definitions and named enum values. |
| `modules`, `functions`, `publics` | Qualified module identities, function declarations and public address records. |
| `manifest` | A digest of the canonical metadata payload. |

For example, the `ExampleRecord` structure has a declared size of eight bytes. Its `value` field starts at offset zero, and `state` at offset four. The `state` field refers to the enum identity `State`, not an arbitrary number or memory address. These are assertions established for the included fixture; a generic parser cannot establish them for a different executable.

Do not change a source pin or manifest digest merely to make validation pass. Find the mismatched input or substantiate the changed metadata first. The exact [v1 validator](../../workbench/fresh_metadata.py) defines the accepted shape and semantic checks. The [metadata reference](../schemas/INDEX.md) connects this example to other profiles. For a first end-to-end generation exercise, try the [DWARF companion tutorial](ELF_DWARF_COMPANION.md).
