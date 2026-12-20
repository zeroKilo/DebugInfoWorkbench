# Unified metadata and offline migration

New PDB generation uses only `workbench.pdb.metadata.v1`. Use the [metadata field reference](PDB_METADATA.md), [unified creation](../guides/pdb/UNIFIED_CREATION.md), the [model](../../workbench/_pdb_model/model.py) and [admission](../../workbench/_pdb_model/admission.py) for exact validation. Older documents are rejected, not silently translated.

## Convert an older sealed x64 JSON document

Keep the original PE and historical metadata unchanged. Obtain the exact offline migration dependency:

- Archive: `DebugInfo_Workbench_U08B_UNIFICATION_CHECKPOINT.zip`
- SHA-256: `16c26bf8a98102e1cb562853f280b69c383dac6198cfb211689cd32a2d1ec8ce`

From the new repository root, run the [offline conversion tool](../../dev/pdb_unification/convert_legacy.py) with Python 3.10 or later (actual qualification so far: Python 3.13.5):

```text
python dev/pdb_unification/convert_legacy.py --archive U08B/DebugInfo_Workbench_U08B_UNIFICATION_CHECKPOINT.zip --source image.exe --metadata old.json --output converted.zip
```

The tool checks the exact archive SHA-256, all manifest member hashes and sizes, and the original metadata/source pins. It extracts the trusted historical archive to a temporary directory, invokes its base or extension adapter in a separate isolated Python process, checks semantic admission in that pinned version, and publishes a new ZIP containing only `flat.json` and `receipt.json`. It does not import historical modules into the new runtime or produce a PDB. The original source and metadata must remain unchanged during the conversion. The destination directory must exist and support hard links; an existing destination is never overwritten. A failed conversion does not publish an output. Temporary files are cleaned up on ordinary exit. This is process/import separation, not a sandbox for running untrusted Python code.

The receipt retains the original schema/profile and envelope pins, converted metadata revision, exact input file hashes, flat JSON hash, offline archive hash and admission status/holds. `SEMANTIC_ADMISSION_HELD` means the rows can be preserved but native allocation is not admitted. No receipt proves source truth, independent verification, or native acceptance.

Extract `flat.json` and keep the receipt, original document and original PE. Use the same source with `ctx.pdb.create()`, add the flat document, and run current `validate()` before `save()`. For a detached x64 snapshot, pass its explicit `pdb_identity` fields (excluding `mode`) as `detached_identity` to `ctx.pdb.create()`; linked snapshots must not supply a detached identity. Never change hashes just to obtain admission.

## Authored x86 graphs

The JSON converter accepts historical base and extension envelopes only. The bounded authored x86 graph converter remains in the exact U08B archive, not in the new runtime. Verify the archive pin before extraction, and use that extracted checkpoint alone as the Python import root. Supply the original `X86FreshTypeGraph` instance (or reconstruct it from the original trusted authoring code) and exact source evidence to its adapter:

```python
from dev.pdb_unification.migrate_x86 import migrate_graph
from workbench.metadata_primitives import canonical_utf8
from pathlib import Path

# graph and original_kwargs come from your original graph authoring workflow.
# original_kwargs contains expected_pe_sha256, functions, module_id,
# module_name, module_evidence and any applicable named/parameter/IPI evidence.
model, receipt = migrate_graph(Path("image.dll"), graph, **original_kwargs)
Path("flat.json").write_bytes(canonical_utf8(model.snapshot()))
Path("migration-receipt.json").write_bytes(canonical_utf8(receipt))
```

The pinned archive contains `tests/test_pdb_x86_migration.py`, including free-function and rich compiler-derived graph authoring recipes. The actual graph object preserves layout, signature and named-type evidence not necessarily present in raw TPI bytes. This is not a generic raw-TPI or compiler-PDB importer. If the original graph and evidence cannot be reproduced, author explicit flat declarations from available evidence instead of guessing missing relationships.

## Qualified scope and explicit limits

| Case | Current disposition |
|---|---|
| x64 linked and detached base profile documents | Offline conversion, 32 replay cases |
| x64 feature variants | Offline conversion, 13 replay cases |
| x64 nested IPI, parameters, data, ABI, typed-address and combined envelopes | Offline conversion, nine replay cases |
| Linked authored x86 free and rich graphs | Separate pinned graph conversion, two replay cases |
| x64 overlapping function extents | Preserve rows, hold allocation; no native output |
| x86 model with neither modules nor publics | Hold allocation; no native output |
| Linked x86 independent flags-2 function publics | Canonical metadata; module and typed declaration not required |
| Detached x86, overlapping x86 functions, non-function x86 publics or multiple modules | Reject outside bounded projection |
| x86 base/overlay/bitfield declarations, extra graph flags, method declarations or member-callable graphs outside admitted grammar | Unqualified; reject or require evidence-backed new declarations |
| x86 data/static members and ABI assertions | Reject outside admitted scope |
| Arbitrary historical schema, raw TPI, or compiler PDB as a generation input | Not accepted by the offline JSON converter |

The linked x86 typed-function projection remains bounded to one module, 256 typed functions and one uniquely named flags-2 linked public per function; typed declarations still require source code pins and signature/layout evidence. Additional independent flags-2 function publics are supported without a `function_id` or invented type or extent, including models with no module and no typed procedures. Public names must be unique. This is a canonical authoring capability, not a change to the pinned offline converters. Other target-specific restrictions are enforced by the current semantic validators. Unsupported declarations are never silently dropped or auto-repaired. Full-limit capacity and actual Python 3.10 execution were separate qualification tasks at that checkpoint.
