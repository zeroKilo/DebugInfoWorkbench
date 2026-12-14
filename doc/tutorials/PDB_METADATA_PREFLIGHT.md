# Validate metadata for a fresh PDB

This tutorial uses the unified in-memory model for a read-only semantic check. The bundled fixture describes a structure, an enum, one function and a public symbol. It is sealed against the exact source PE and PDB identity.

## Run the validation-only task

From the repository root, use fresh filenames:

```sh
python -c "from zipfile import ZipFile; z=ZipFile('preflight-input.zip','w'); z.write('tests/fixtures/minimal_pe_pdb/minimal.exe','image.exe'); z.write('tests/fixtures/unified_pdb_preflight.json','metadata.json'); z.close()"
python workbench.py preflight-input.zip examples/unified_pdb_preflight_task.py preflight-output.zip
```

Open `findings/unified_admission.json` in the output ZIP. Its status is `SEMANTIC_ADMISSION_CHECKED`, `ready_for_allocation_research` is true, and `authorizes_native_output` is false. No candidate PDB is produced. The [example task](../../examples/unified_pdb_preflight_task.py) creates a model, adds the sealed metadata and calls `validate()` without `save()`.

## Understand the metadata

Open [unified_pdb_preflight.json](../../tests/fixtures/unified_pdb_preflight.json). The `workbench.pdb.metadata.v1` document contains flat collections rather than nested historical profile envelopes.

| Part of the document | What it describes |
| --- | --- |
| `schema` | The unified metadata contract. |
| `source_sha256`, `pdb_identity` | Exact executable and PDB identity pins. |
| `types`, `enums` | Evidence-backed type definitions and enum values. |
| `modules`, `functions`, `publics` | Qualified module identities, function declarations and public addresses. |
| `manifest` | SHA-256 of the canonical metadata payload. |

For example, `ExampleRecord` has size eight bytes, `value` starts at offset zero, and `state` at offset four. The latter refers to the enum identity `State`. These declarations describe the included fixture, not arbitrary binaries. Do not change a source pin or manifest digest simply to make validation pass. Find the mismatched source or substantiate the changed declarations first. For the complete workflow and independent native readback, see the [generation tutorial](PDB_GENERATION.md) and [metadata field reference](../schemas/PDB_METADATA.md).
