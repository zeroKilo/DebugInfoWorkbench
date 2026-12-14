# Unified fresh PDB creation

Create one empty, source-pinned model, stage sealed declarations, validate the semantic graph, and save exactly once when desired. There is no existing PDB input and no intermediate physical PDB. Use the same task interface for linked x86 and x64. Explicit detached identity is currently x64-only and requires a source without RSDS.

```python
def main(ctx):
    pdb = ctx.pdb.create('image.exe')
    pdb.add_metadata('types.json')
    pdb.add_metadata('functions.json')
    pdb.add_metadata('globals.json')
    admission = pdb.validate()
    ctx.emit.json('findings/admission.json', admission)
    report = pdb.save('candidate/image.pdb')
    if 'companion' in report:
        ctx.emit.json('findings/companion.json', report['companion'])
        pdb.verify_companion('candidate/image.pdb', report['companion'])
```

Inputs are archive member names or explicit absolute filesystem paths in trusted task Python. Relative JSON paths are archive members, not working-directory paths. `add_metadata` accepts a sealed unified dictionary or a JSON document. `fragment(types=[...], functions=[...])` seals locally authored collections against the model's source and PDB identity. Sealing is not evidence verification. Existing historical envelopes must be migrated; they are not silently accepted as the new schema. See the [public metadata field reference](../../schemas/PDB_METADATA.md) for collection details and held boundaries.

Stage fragments in any order. Exact replays add zero rows; conflicting identities reject atomically. `snapshot()` gives a sealed document and `manifest.payload_sha256` gives its revision. `row_digest`, `refine`, and `export_refinement_audit` support explicit forward/held refinement without losing prior evidence. `validate()` checks semantic admission, not physical format acceptance. `save()` revalidates the current model rather than reusing a stale report.

Output is a new relative task output name ending in `.pdb`, not an absolute path or a predeclared `ctx.output` path. The file is staged, internally read back, and atomically published using a hard link. Existing files are never overwritten; failed saves do not register an output. Research mode cannot save a PDB. The builder is not concurrency-safe; trusted task code must not mutate it or its source concurrently. Independent LLVM verification is separate and remains required for acceptance. The returned report never claims it has run LLVM.

When admitted typed-address or ABI assertions exist, `save()` returns a sealed `companion` dictionary (`workbench.pdb.companion.v1`). It includes source and metadata revision pins, the exact saved PDB SHA-256, logical-stream hashes, semantic type and enum declarations, native record offsets and held neutral types, and ABI observations with their allocated TypeIndices. Neutral objects still have no native typed carrier. Export the dictionary explicitly as shown above; no extra file is automatically written. The full metadata snapshot remains the authoritative dependency context for replay. See the [companion task example](../../../examples/unified_pdb_companion_task.py). `verify_companion()` recomputes the candidate in memory, compares the full catalog, and reads back the existing file without writing. Supply the same compiler options used to save. A relative name resolves first to a declared task output, otherwise to an archive input; an absolute path reads that file. No independent LLVM, evidence or ABI certification is claimed. Hashes provide integrity checks, not signatures or authenticity.

Run the [generation tutorial](../../tutorials/PDB_GENERATION.md) with either bundled x64 or x86 source and matching sealed metadata. The [authoring example](../../../examples/unified_pdb_task.py) demonstrates `fragment()` on a ZIP containing `minimal.exe`, with optional sealed documents under `metadata/`; it adds a clearly hypothetical example structure. See the [API behavior reference](../../api/behavior/PDB.md) for exact signatures and the runnable [model fragments](../../../examples/api_reference_pdb_builder.py).

The historical task-service and direct fresh-PDB builders, graph authors and schema ladders have been retired. For earlier metadata, see [offline migration](../../schemas/PDB_MIGRATION.md); the runtime admits only `workbench.pdb.metadata.v1` for new generation. No compatibility wrappers or implicit migration are supplied. No stable promotion is implied.
