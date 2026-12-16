# Canonical existing-PDB editing — metadata and lifecycle

Use `ctx.pdb.edit(source)` for supported changes to an **existing original PDB**. This is separate from `ctx.pdb.create(PE)` for fresh generation. The original source stays immutable. The editor stages changes in memory, validates them, and publishes one candidate with a separate native record/stream comparison. Independent LLVM verification remains required before acceptance.

## Task workflow

```python
def main(ctx):
    editor = ctx.pdb.edit('original.pdb')
    editor.add_metadata('edits.json')
    editor.add_metadata('types.json')
    ctx.emit.json('edit-plan.json', editor.validate())
    ctx.emit.json('edit-snapshot.json', editor.snapshot())
    ctx.emit.json('edit-report.json', editor.save('updated.pdb'))
```

The input JSON documents must be sealed for the exact original source, not a hypothetical intermediate output. The optional `expected_source_sha256` argument pins the source in addition to the task archive's own hash. `fragment(...)` seals local declarations; `add_metadata` accepts a sealed dictionary or a named/absolute JSON path. `snapshot()` is a detached dictionary, `revision()` its payload SHA-256. Exact replay adds zero rows. Conflicts reject an entire incoming fragment. Cross-family semantic conflicts can be discovered at `validate()`; save revalidates. Research mode allows staging and validation, not save. Save requires an absent relative `.pdb` task output, and a filesystem supporting atomic hard-link publication. Source, revision, candidate and output policy are rechecked before publication. No existing output is overwritten; failed save may create parent directories but does not register a candidate. Single-threaded task use only; not a concurrent-filesystem guarantee.

## One public envelope

All fields are required (use empty arrays and null for unused families):

```json
{
  "schema": "workbench.pdb.edit.v1",
  "source_sha256": "<64 lowercase hex characters from original PDB>",
  "edits": [],
  "resize": null,
  "additions": [],
  "completions": [],
  "publics": [],
  "procedure": null,
  "manifest": {"payload_sha256": "<canonical payload SHA-256>"}
}
```

The manifest hashes compact sorted-key UTF-8 canonical JSON excluding `manifest`, with strict integer and JSON-value constraints. `fragment()` calculates it. Source pin and manifest are checked on import. Do not repair a mismatched seal by merely substituting a new source hash. The snapshot sorts fixed edits by physical owner/index and old offset, resize layouts by owner index, additions by name, completions by original TypeIndex, publics by section/offset/name, and procedure evidence by its normalized unique strings. Nested member and enum order is retained. The source budget is 256 MiB; the sealed document budget is 2 MiB. Resource limits below are Workbench policy, not PDB format limits.

## Field conventions

- `type_index` is the exact native CodeView TypeIndex; no guessed type identity or cross-file remapping. Example primitives: unsigned 32-bit `0x75`, signed 32-bit `0x74`, unsigned 16-bit `0x73`. Native `offset` values are byte offsets, except symbol coordinates are section-relative offsets.
- `record_sha256` and `field_list_sha256` hash the entire framed original native record, including length and kind. Preserve original evidence and pins.
- An ordinary scalar member mapping has exactly `name`, `offset`, `type_index`. Evidence mappings have nonempty `declaration` and `layout` strings unless otherwise stated. Evidence must come from actual source or verified research; nonempty strings are not independent ABI proof.

## Fixed member edits (`edits`)

Each row contains exactly `target` (mapping of `type_index`, `name`, `record_sha256`, `field_list_index`, `field_list_sha256`), `original` (one member mapping), `replacement` (one or two member mappings) and `evidence` (declaration/layout). The replacement spans exactly the original storage, retaining the original owner size. Complete scalar structures/classes only, unique field-list ownership, contiguous admitted layouts, no pointer editing. Two-part splits use the bounded scalar widths and inline offsets. Names must be unique in the final layout. Up to 256 rows. Original TypeIndices and unrelated record bytes remain unchanged.

## Resizing (`resize`)

Null or one mapping of `root_index` and `layouts`. Each layout row has exactly `index`, `name`, `record_sha256`, `field_list_index`, `field_list_sha256`, `old_size`, `size`, `alignment`, `members` and `evidence`. The evidence mapping also requires `dependency_review`. Provide all final offsets and sizes explicitly. The planner discovers all direct affected by-value owners and rejects missing or extra layouts. One scalar tail append, contiguous plain naturally aligned structures/classes with original/final alignment unchanged; existing members preserve order, names and types. Dependent offsets may change if explicit geometry agrees. Repeated and converging embedded paths are supported. Ordinary pointer-only incoming edges do not propagate size; pointers in affected layouts, padding, inheritance, arrays, modifiers, unknown leaves and unproven forward aliases are held. One root, 256 owners, 4096 members/owner, 32767-byte maximum owner size, 100000 TPI records, and dependency reader budgets. Fixed edits can coexist on the scalar root or independent scalar owners; fixed edits on non-root affected owners are held.

## New types (`additions`)

Up to 64 new named types. Structure row: `kind: "structure"`, `name`, `size`, `alignment`, `members`, `evidence`. Scalar contiguous public members only, 1–32 fields, size 1–32767, alignment 1/2/4/8. Enum row: `kind: "enum"`, `name`, `underlying` (exact integral primitive index), `enumerators` (1–32 ordered `[name, integer]` pairs within the signed/unsigned width), `evidence`. Aliased values allowed, repeated names not. Existing type names cannot collide. No new cross-type dependencies, arrays, bases, unions, pointers, padding or continuations. Each declaration appends one field list and one named type, in sorted name order. Planned indices may change before the final revision; do not use provisional indices in new declarations.

## Forward completion (`completions`)

Up to 64 rows: `index`, `record_sha256`, `declaration` (one of the addition forms). Empty canonical LF_STRUCTURE/LF_CLASS/LF_ENUM forwards only; exact unique name and original kind preserved, including decorated unique-name properties; enum underlying index must match exactly. Ordinary pointer/reference inbound edges only, with unknown/partially decoded TPI held. No by-value owners, member pointers, complex or union completion. The original owner TypeIndex is retained; one field list is appended per completion in index order after additions. No full IPI/symbol/ABI closure claim.

## Public additions (`publics`)

Up to 16 new rows: `name`, `segment`, `offset`, `flags`, `producer_profile`, `evidence`. Printable ASCII name 1–128 characters, nonzero unsigned 16-bit section, unsigned 32-bit offset, flags 0–3, distinct names and addresses, evidence 12–2048 stripped characters. The only admitted producer profile is `SYNTHETIC_CANONICAL_PSI_V1`; the original PDB must meet the existing packed GSI/PSI/DBI constraints, 1 MiB source, 32 old publics, 64 old symbol records and original section membership. No independent PE association or arbitrary producer qualification. The writer appends S_PUB32 records, rebuilds PSI name hash and address map, preserves existing records and GSI/DBI/IPI bytes. See limitations PDB-EDIT-001 and PDB-EDIT-016.

## Direct procedure (`procedure`)

Null or one mapping: `name`, `section`, `offset`, `record_sha256`, `return_type`, `parameters`, `evidence`. The hash covers the full framed original symbol record; return type is a supported builtin name or `void`, parameters 0–16 builtin names, evidence 1–8 nonempty external reference strings. Exactly one originally zero type slot in a uniquely matched packed direct S_GPROC32/S_LPROC32 in the DBI symbol stream of an x64 PDB. LF_ARGLIST and LF_PROCEDURE are appended after additions and completion field lists; only the declared original four-byte type slot changes. No module linking, pretyped slot overwrite or native ABI certification. Direct procedure plus public append is explicitly rejected as a producer-composition hold (PDB-EDIT-016).

## Reports and native acceptance

The plan is non-emitting and does not authorize output (`authorizes_native_output`, `native_abi_certified`, `independent_verification` are false). Save uses the same canonical model and independent internal oracle to check declared native differences, source and candidate identity, and unrelated streams. Its report distinguishes internal `independent_binary_proof` from independent external LLVM acceptance (`independent_verification` remains false). See `tools/verify_native.py` and the [limitations register](../guides/pdb/EDIT_LIMITATIONS.md). No unknown producer or target ABI guarantee is implied.

## Migration and retained functionality

The earlier **private** development envelopes `combined_edit.v1`–`v5` are not accepted by the public API. Explicit offline migration from a sealed private combined snapshot:

```sh
python dev/pdb_edit_migration/convert.py original.pdb old-draft.json canonical.json
```

This validates the original sealed document and source pin, normalizes into the same declared families and produces a new canonical seal. The revision changes because the envelope changes. The converter does not emit a PDB or certify semantics; revalidate before saving. The runtime accepts only the canonical combined-edit envelope. Historical envelope parsing lives exclusively in the offline converter; the original checkpoint archives preserve historical writers and revision reports. The standalone private fixed-size and resizing publication paths and their whole-candidate oracles are retained in `dev/pdb_edit_verification/` for historical regression comparisons only; the unified editor uses their shared field and comparison primitives directly. The former low-level `ctx.pdb.edit(name)` is now `ctx.pdb.edit_types(name)` with the same implementation and research-mode guard; direct `workbench.editing.Editor` / `workbench.pdb.edit` and the specialized operations remain available pending parity. No automatic fallback or inference from a historical profile.

[Runnable API examples](../../examples/api_reference_pdb_editor.py) · [PDB API reference](../api/PDB.md)
