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

Output is a new relative task output name ending in `.pdb`, not an absolute path or a predeclared `ctx.output` path. The file is staged, internally read back, and atomically published using a hard link. Existing files are never overwritten; failed saves do not register an output. Research mode cannot save a PDB. The builder is not concurrency-safe; trusted task code must not mutate it or its source concurrently. Independent LLVM verification is separate and remains required for acceptance. The returned report never claims it has run LLVM. Use the optional [native verification utility](../NATIVE_VERIFICATION.md) to check the saved candidate separately.

When admitted typed-address or ABI assertions exist, `save()` returns a sealed `companion` dictionary (`workbench.pdb.companion.v1`). It includes source and metadata revision pins, the exact saved PDB SHA-256, logical-stream hashes, semantic type and enum declarations, native record offsets and held neutral types, and ABI observations with their allocated TypeIndices. Neutral objects still have no native typed carrier. Export the dictionary explicitly as shown above; no extra file is automatically written. The full metadata snapshot remains the authoritative dependency context for replay. See the [companion task example](../../../examples/unified_pdb_companion_task.py). `verify_companion()` recomputes the candidate in memory, compares the full catalog, and reads back the existing file without writing. Supply the same compiler options used to save. A relative name resolves first to a declared task output, otherwise to an archive input; an absolute path reads that file. No independent LLVM, evidence or ABI certification is claimed. Hashes provide integrity checks, not signatures or authenticity.

Run the [generation tutorial](../../tutorials/PDB_GENERATION.md) with either bundled x64 or x86 source and matching sealed metadata. The [authoring example](../../../examples/unified_pdb_task.py) demonstrates `fragment()` on a ZIP containing `minimal.exe`, with optional sealed documents under `metadata/`; it adds a clearly hypothetical example structure. See the [API behavior reference](../../api/PDB.md) for exact signatures and the runnable [model fragments](../../../examples/api_reference_pdb_builder.py).

The historical task-service and direct fresh-PDB builders, graph authors and schema ladders have been retired. For earlier metadata, see [offline migration](../../schemas/PDB_MIGRATION.md); the runtime admits only `workbench.pdb.metadata.v1` for new generation. No compatibility wrappers or implicit migration are supplied. No stable promotion is implied.

### Common builder reports

Both builders return `status`, `revision`, `source_sha256`, `independent_verification` and `authorizes_native_output` from `validate()`. Successful `save()` reports share `status`, `revision`, `source_sha256`, `sha256`, `size`, `independent_verification` and `seed_promotion_authorized`. The status values and native-specific diagnostics remain format-specific. The publication implementation rechecks mode, output registry, destination containment and source/revision immediately before linking the staged file. Failed saves do not register an output; rollback of a published file after a staging-cleanup failure checks its inode identity. These checks are single-threaded task guards, not guarantees against concurrent filesystem mutation. See [returned records](../../schemas/RETURNED_RECORDS.md).

### Resource accounting and held rows

`validate()` includes a `resources` mapping: `canonical_bytes` (exact UTF-8 bytes of the sealed canonical snapshot, including the manifest), `rows` (top-level declaration rows), and `collections` (per-family `used`, `staging_limit`, and `admission_limit`). Global byte and row counters use `used` and `limit`. A null limit means no separate configured limit in that category, not unlimited native capacity. Nested rows, evidence, native record sizes, ABI restrictions and reader limits remain separate. Counts include held rows and overlays; they are not counts of emitted native records. `held_rows` lists canonical identities by family, not a global allocation hold. The PDB IPI hold collection describes only the omitted item identity, not an omitted typed procedure; DWARF entry holds refer to the entry overlay identity, with physical symbol keys separately reported. Existing backend-specific diagnostics are retained. The report is available after semantic validation, not a pre-admission resource query.

### Function names before signatures (x86 and x64)

During research, you may know a function's exact name and RVA before recovering its return type, parameters or length. For example, the compiler-backed x86 fixture `public_functions.dll` contains `_increment` at RVA `0x1000`. With this exact source in the input archive, the following task emits one function public without claiming a typed procedure:

```python
def main(ctx):
    pdb = ctx.pdb.create('public_functions.dll')
    pdb.add_metadata(pdb.fragment(publics=[{
        'id': 'increment-public',
        'name': '_increment',
        'rva': 0x1000,
        'flags': 2,
        'evidence': ['compiler PDB public record for this fixture'],
    }]))
    pdb.validate()
    pdb.save('publics.pdb')
```

This emits an `S_PUB32` symbol and its public index entry, not an `S_GPROC32` procedure, parameter storage or a synthetic module. On linked x86, independent function publics can coexist with fully typed functions. Typed functions retain the existing one-linked-public requirement, source code hash and signature evidence, and 256 typed-function limit. Non-function x86 publics and multiple modules remain outside the qualified scope. Never use these example addresses for a different source.
