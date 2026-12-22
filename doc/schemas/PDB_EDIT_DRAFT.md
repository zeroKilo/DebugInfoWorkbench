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

The manifest hashes compact sorted-key UTF-8 canonical JSON excluding `manifest`, with strict integer and JSON-value constraints. `fragment()` calculates it. Source pin and manifest are checked on import. Do not repair a mismatched seal by merely substituting a new source hash. The snapshot sorts fixed edits by physical owner/index and old offset, resize layouts by owner index, additions by name, completions by original TypeIndex, publics by section/offset/name, and procedure batches by section/offset/name with evidence by normalized unique strings. Nested member and enum order is retained. The default source budget is 256 MiB; the default sealed document budget is 2 MiB. Resource limits below are Workbench policy, not PDB format limits.

## Execution resource policy

`ctx.pdb.edit(source, resource_limits={"public_rows": 17})` overrides the per-editor execution budget. The mapping is copied into an immutable policy; all values must be positive integers (booleans are not integers for this contract). Unknown keys, values over the implementation ceilings and inconsistent source/census counts are rejected. No configuration is encoded into the canonical metadata, revision or native PDB. The same canonical document can be used with different execution budgets. Omitted values retain the defaults below. These are execution ceilings, not a guarantee of producer, layout or capacity compatibility. Increasing a budget does not remove a semantic hold. Use the same options when reconstructing a draft for execution.

| Option | Default | Implementation ceiling |
|---|---:|---:|
| `metadata_bytes` | 2,097,152 | 67,108,864 |
| `fixed_rows` | 256 | 100,000 |
| `source_bytes` | 268,435,456 | 1,073,741,824 |
| `tpi_records` | 100,000 | 1,000,000 |
| `public_source_bytes` | 1,048,576 | 1,073,741,824 |
| `public_candidate_bytes` | 2,097,152 | 1,073,741,824 |
| `public_rows` | 16 | 1,024 |
| `existing_publics` | 32 | 1,000,000 |
| `existing_symbols` | 64 | 1,000,000 |
| `census_publics` | 64 | 1,000,000 |
| `census_symbols` | 128 | 1,000,000 |
| `source_index_bytes` | 1,048,576 | 134,217,728 |
| `candidate_index_bytes` | 1,048,576 | 134,217,728 |
| `candidate_publics` | 128 | 1,001,024 |
| `candidate_symbols` | 144 | 1,001,024 |
| `logical_bytes` | 536,870,912 | 2,147,483,648 |
| `stream_count` | 4,096 | 65,535 |
| `resize_owners` | 256 | 4,096 |
| `resize_members` | 4,096 | 8,192 |
| `addition_rows` | 64 | 4,096 |
| `completion_rows` | 64 | 4,096 |
| `type_members` | 32 | 5,461 |
| `enum_values` | 32 | 4,096 |
| `procedure_rows` | 64 | 1,024 |
| `procedure_parameters` | 16 | 4,096 |
| `procedure_evidence` | 8 | 256 |
| `data_symbol_rows` | 16 | 1,024 |
| `dependency_edges` | 1,000,000 | 8,000,000 |
| `candidate_tpi_records` | 100,000 | 1,000,000 |
| `candidate_bytes` | 1,073,741,824 | 1,073,741,824 |

All `*_bytes` values are bytes. `source_bytes` applies to the canonical editor source and fixed TPI read; `public_source_bytes` and `public_candidate_bytes` additionally govern public-append physical source and candidate sizes. `source_index_bytes` bounds individual PSI, GSI and global-symbol streams on public append; `candidate_index_bytes` bounds updated PSI and symbol streams. `existing_publics` / `existing_symbols` retain the historical writer admission caps; `census_publics` / `census_symbols` must be at least as large and govern source census. Candidate counts bound the resulting inventory. `logical_bytes` is a sum of logical stream lengths for each file, not a process RAM cap; `stream_count` limits the MSF logical directory count after it is parsed. `metadata_bytes` covers file ingestion and canonical staged snapshots; `fixed_rows` applies to fixed metadata edits. Candidate physical size is verified after staging, before publication. Source/candidate stream constraints are checked independently; invalid candidates are never published.

The resize budgets govern the exact affected owner set and members per layout. Addition and completion row counts are separate; structure members and enum values use shared per-declaration limits. Procedure row, parameter and evidence counts are configurable; exact pinned direct slots and the primitive signature restriction remain. `tpi_records` bounds the original TPI count, while `candidate_tpi_records` includes the entire appended suffix across all families. This closes the old edge case in which a procedure could append two records beyond the 100,000-record addition/completion ceiling. Set both limits when raising the admitted type count. `dependency_edges` checks graph edge counts after construction (not a preallocation memory quota) for source and candidate validation. `candidate_bytes` applies to every combined candidate, in addition to the narrower public-append physical cap; its default is a defensive 1 GiB maximum. Source and candidate TPI counts are checked using bounded header reads before decoding in the independent comparison.

### Numeric sizes and offsets

The existing-PDB editor calculates the encoded width of each new or moved member offset and each new or resized structure size. An offset may be zero. A complete structure needs a positive size consistent with the supplied layout. Record framing, natural alignment and the supported member types constrain actual sizes independently of the numeric encoding.

| Unsigned value | CodeView representation | Encoded bytes |
|---|---|---|
| 0–32,767 | Inline | 2 |
| 32,768–65,535 | `LF_USHORT` | 4 |
| 65,536–4,294,967,295 | `LF_ULONG` | 6 |
| 2³²–2⁶⁴−1 | `LF_UQUADWORD` | 10 |

An aligned field list may occupy at most 65,536 bytes including the two-byte length word. Its maximum stored length is 65,534. Four bytes of framing and at least 12 bytes per member give the policy ceiling of 5,461. Names, encoded offsets and per-member alignment can lower that count. New and completed structures with 4,097 compact members were tested using `resource_limits={"type_members": 4097}`. The editor checks the encoded length independently. It preserves unrelated continued lists and never creates a continuation to fit an oversized edit.

The metadata, row, reference and stream budgets still apply. The stated ceilings describe admission checks. Memory for graph construction and whole-stream comparison may exceed the logical file size. Archive extraction and the offline migration converter use separate transport budgets. Editor options leave the specialized legacy APIs unchanged.

## Field conventions

- `type_index` is the exact native CodeView TypeIndex; no guessed type identity or cross-file remapping. Example primitives: unsigned 32-bit `0x75`, signed 32-bit `0x74`, unsigned 16-bit `0x73`. Native `offset` values are byte offsets, except symbol coordinates are section-relative offsets.
- `record_sha256` and `field_list_sha256` hash the entire framed original native record, including length and kind. Preserve original evidence and pins.
- An ordinary scalar member mapping has exactly `name`, `offset`, `type_index`. Evidence mappings have nonempty `declaration` and `layout` strings unless otherwise stated. Evidence must come from actual source or verified research; nonempty strings are not independent ABI proof.

## Fixed member edits (`edits`)

Each row contains exactly `target` (mapping of `type_index`, `name`, `record_sha256`, `field_list_index`, `field_list_sha256`), `original` (one member mapping), `replacement` (one or two member mappings) and `evidence` (declaration/layout). The replacement spans exactly the original storage, retaining the original owner size. Complete scalar structures/classes only, unique field-list ownership, contiguous admitted layouts, no pointer editing. Two-part splits use the bounded scalar widths and the numeric offsets described above. Fixed replacement spans must end at or before byte 65,536, measured as an exclusive end offset. Names must be unique in the final layout. Default up to 256 rows. Original TypeIndices and unrelated record bytes remain unchanged.

## Resizing (`resize`)

Null or one mapping of `root_index` and `layouts`. Each layout row has exactly `index`, `name`, `record_sha256`, `field_list_index`, `field_list_sha256`, `old_size`, `size`, `alignment`, `members` and `evidence`. The evidence mapping also requires `dependency_review`. Provide all final offsets and sizes explicitly. The planner discovers all direct affected by-value owners and rejects missing or extra layouts. One scalar tail append, contiguous plain naturally aligned structures/classes with original/final alignment unchanged; existing members preserve order, names and types. Dependent offsets may change if explicit geometry agrees. Repeated and converging embedded paths are supported. Ordinary pointer-only incoming edges do not propagate size; pointers in affected layouts, padding, inheritance, arrays, modifiers, unknown leaves and unproven forward aliases are held. One root; default 256 owners and 4096 members/owner (configurable); numeric sizes as described above; shared source/candidate TPI and dependency budgets. Fixed edits can coexist on the scalar root or independent scalar owners; fixed edits on non-root affected owners are held.

An unchanged field keeps its original bytes. A moved member or a resized owner uses the appropriate numeric width and regenerated padding. A resized source owner must have a canonical size and a valid name suffix, including its decorated name when present. A combined split and resize must meet `resize_members` after merging. One tested layout specifies 4,098 members before the split and requires a final budget of 4,099.

## New types (`additions`)

Default up to 64 new named types (configurable). Structure row: `kind: "structure"`, `name`, `size`, `alignment`, `members`, `evidence`. Scalar contiguous public members only, 1–32 fields by default (configurable), a positive size matching the layout, alignment 1/2/4/8. Enum row: `kind: "enum"`, `name`, `underlying` (exact integral primitive index), `enumerators` (default 1–32 ordered `[name, integer]` pairs, configurable, within the signed/unsigned width), `evidence`. Aliased values allowed, repeated names not. Existing type names cannot collide. No new cross-type dependencies, arrays, bases, unions, pointers, padding or continuations. Each declaration appends one field list and one named type, in sorted name order. Planned indices may change before the final revision; do not use provisional indices in new declarations.

## Forward completion (`completions`)

Default up to 64 rows (configurable): `index`, `record_sha256`, `declaration` (one of the addition forms). Empty canonical LF_STRUCTURE/LF_CLASS/LF_ENUM forwards only; exact unique name and original kind preserved, including decorated unique-name properties; enum underlying index must match exactly. Ordinary pointer/reference inbound edges only, with unknown/partially decoded TPI held. No by-value owners, member pointers, complex or union completion. The original owner TypeIndex is retained; one field list is appended per completion in index order after additions. No full IPI/symbol/ABI closure claim.

## Public additions (`publics`)

Default up to 16 new rows: required `name`, `segment`, `offset`, `flags`, `evidence`; optional historical `producer_profile`. Printable ASCII name 1–128 characters, nonzero unsigned 16-bit section, unsigned 32-bit offset, flags 0–3, distinct names and addresses, evidence 12–2048 stripped characters. Omit `producer_profile` for content-based detection. The plan reports `CONTENT_DETECTED_PACKED_PSI_V1` only after observing the bounded packed GSI/PSI/DBI geometry and all five producer component readers. It includes source hash, record counts, PSI name/address coverage, GSI count and observed sections in `publics.admission`. This is a result, not a caller-selectable profile. Historical rows with `producer_profile: "SYNTHETIC_CANONICAL_PSI_V1"` retain their exact prior plan and output. A public batch without procedure edits may mix explicit and omitted labels and uses content detection for the entire batch; re-staging the same name with a different declaration remains a conflict. Automatic mode also admits existing same-address aliases in this packed zero-thunk geometry, reporting `CONTENT_DETECTED_PACKED_PSI_EXISTING_ALIASES_V1` with an adjacency count and an explicit original address-map order preservation observation. The writer merges new distinct addresses without changing the order of historical offsets, including ties; the separate oracle verifies that exact subsequence. Automatic mode additionally preserves existing section-zero publics, reporting `CONTENT_DETECTED_PACKED_PSI_EXISTING_ZERO_SECTION_V1` and `existing_zero_section_publics`; `zero_section_mapping_certified` is false. If aliases also exist, their original ordering is still verified. Section zero is not an eligible segment for new records, and it is excluded from the observed eligible segment inventory. New name/address collisions, new zero-section publics, unknown extensions, external record alignment, and the historical explicit-profile alias/section-zero cases remain rejected. Changed streams must not alias DBI module or optional debug-stream roles, or TPI/IPI hash/auxiliary stream roles. The original PDB must meet the physical checks, configurable budgets (defaults: 1 MiB source, 32 old publics, 64 old symbol records) and original section membership. PDB-only mode has no independent PE association; optional direct PE binding is described below. No arbitrary producer qualification. The writer appends S_PUB32 records and rebuilds the PSI name hash and address map. Public-only edits preserve every original symbol byte. A combined edit may also change the selected direct type slots. Both paths preserve GSI, DBI and IPI bytes. See limitations PDB-EDIT-001 and PDB-EDIT-016.

## Data symbol additions (`data_symbols`)

V21 P04: a nonempty list (at most the `data_symbol_rows` budget, default 16) of mappings with `name`, `type_index`, `segment`, `offset`, `evidence` and optional `kind`: `gdata32` (default, S_GDATA32 0x110d), `ldata32` (S_LDATA32 0x110c) or `gthread32` (S_GTHREAD32 0x1113); the record layout is the same (type u32, offset u32, segment u16, name, NUL). The segment must name a DBI section-map section and the offset must lie inside that section's length (`ADDRESS_OUT_OF_SECTION`); reuse of an address that already has a data symbol or a public is not rejected (MSVC aliases addresses) but reported in the plan as `data_symbol_address_observations` (lists of names for existing_data_symbol_clashes / public_address_clashes). Printable ASCII name 1-128 characters, distinct from every indexed global symbol name; `type_index` must be an existing TPI record index (or a supported scalar); nonzero unsigned 16-bit segment; unsigned 32-bit offset; evidence 12-2048 stripped characters. Each row becomes one appended S_GDATA32 record in the shared symbol stream; the GSI hash index is rebuilt canonically over every indexed global family. Data symbols cannot be combined with other operations (`DATA_SYMBOL_COMPOSITION_HELD`).

## Optional direct PE binding

For independently matched x86 or x64 inputs, use `ctx.pdb.edit("original.pdb", pe="image.exe", expected_pe_sha256=...)`. The PE may be a named archive member or trusted absolute path. Its exact bytes are pinned automatically; an explicit SHA-256 is optional and requires a PE input. The existing `source_bytes` budget also bounds PE input size. No PE is modified.

The editor requires a matching RSDS GUID and age, matching DBI age and machine, exact ordered PE section headers in the DBI section-header stream, and supported direct section-map descriptors. Ambiguous PE section geometry, OMAP/remapped maps, absent RSDS and mismatched pairs are rejected. This is intentionally narrower than arbitrary PE/PDB pairing. A declared new public must lie inside the virtual section extent and the matching DBI section-map extent, not raw alignment padding. Code/function flags require executable file-backed storage; flag-zero points may have zero-fill backing. Existing nonzero-section membership and all other producer checks still apply.

A successful bound plan and publication report include `pe_binding`: pinned PE digest, GUID bytes, age, architecture and a list of new public points with section, offset, RVA, preferred VA and backing/file offset. Publication rechecks the candidate's exact identity, section map and newly added public records, as well as both input hashes and the candidate pin. The binding is execution context, not part of the canonical PDB-only metadata envelope; pass the same PE again when replaying a bound transaction. The metadata revision remains unchanged. `publics.admission` still describes PDB-only producer checks; the separate `pe_binding` reports only the new point evidence. Neither report certifies original public coordinates as a whole, object extent, instruction boundaries, symbol semantics, ABI or actual loader behavior. PDB-only callers remain supported and retain their previous reports and bytes.

## Direct procedure (`procedure`)

Null, one mapping, or a nonempty list of mappings: `name`, `section`, `offset`, `record_sha256`, `return_type`, `parameters`, `evidence`. Optional `expected_type_index` explicitly pins a previously typed slot (a positive native TPI index >= 0x1000). Without it the original slot must be zero. The full framed original symbol record hash is mandatory in both cases. Return type is a supported builtin name or `void`; parameters and evidence are bounded by the per-editor budgets. Batches default to 64 rows (configurable to 1,024; maximum capacity not yet qualified), ordered by section/offset/name. Duplicate identities in a single fragment and conflicting declarations across fragments are rejected; identical previously staged rows are idempotent. Separate scalar fragments with distinct identities merge into a batch. A singleton list normalizes to the original single mapping, preserving metadata identity and report shape. Packed direct S_GPROC32/S_LPROC32 in the DBI symbol stream of an x86 (I386) or x64 (AMD64) PDB. On x86 only scalar builtin types and `void` return are admitted; explicit near64 simple-pointer types are rejected in both new and prior signatures. Previously typed slots must resolve to an existing supported primitive nonvariadic near-C LF_PROCEDURE with valid LF_ARGLIST. Each declaration appends one LF_ARGLIST/LF_PROCEDURE pair after additions and completion field lists; only the declared original four-byte slots change. Old signature records and their other consumers are preserved. No module linking, complex signature or native ABI certification. For a simultaneous public append, follow the combined procedure and public rules below (PDB-EDIT-016). For batch plans `procedure` is an ordered list; reports return `procedure_type_indices` in that same order, rather than the singleton `procedure_type_index`.

### Module-backed procedure evidence

A `procedure` declaration still targets a direct symbol in the shared DBI symbol stream. A hash from a compiler module record is outside that address space. Use the [read-only module procedure audit](../guides/pdb/EDIT_LIMITATIONS.md#v18-p05a2c-module-procedure-inspection) to inspect module ordinals, lexical scopes, type fields and public matches. It does not change the edit draft.

## Combined procedure and public editing

Use one editor and omit `producer_profile` on **every** public row. Both sets of declarations refer to the same original PDB. The following example assumes that `public_rows` and `direct_rows` already contain the evidence and record pins described above.

```python
editor = ctx.pdb.edit("original.pdb")
editor.add_metadata(editor.fragment(publics=public_rows, procedure=direct_rows))
plan = editor.validate()
report = editor.save("candidate.pdb")
```

Staging the two families separately, in either order, produces the same sealed revision. An explicit historical public profile in a combined edit fails at staging and preserves the previous revision. The standalone public writer and ordinary GSI reader retain their original scope.

The combined path requires packed, internally aligned records. Both indexes must have exact coverage and canonical ASCII bucket ordering. Every direct S_LPROC32 or S_GPROC32 record must have a nonzero section, a nonempty UTF-8 name with zero padding and a zero or supported primitive procedure TypeIndex. Direct records must be absent from both indexes. Existing S_PROCREF records remain GSI references. Public and procedure declarations have distinct identities. Adding a public creates no procedure, module association or ABI evidence.

The editor checks both plans against the same source, patches the selected four-byte fields and appends the public suffix before one native write. The saved-file check reconstructs the signatures and verifies the unchanged byte ranges, both indexes, original address ties and unrelated streams. See `publics.admission.unindexed_direct_records` and `pinned_procedure_slots` in the plan. The save report includes `verified_procedure_slots` as byte offsets in the shared symbol stream, `independent_shared_symbol_prefix_verified` and `independent_gsi_coverage_verified`. Optional PE binding covers the new public points only. Procedure-only reports retain their historical composition hold for replay compatibility.

## Reports and native acceptance

The plan is non-emitting and does not authorize output (`authorizes_native_output`, `native_abi_certified`, `independent_verification` are false). Save uses the same canonical model and independent internal oracle to check declared native differences, source and candidate identity, and unrelated streams. Its report distinguishes internal `independent_binary_proof` from independent external LLVM acceptance (`independent_verification` remains false). See `tools/verify_native.py` and the [limitations register](../guides/pdb/EDIT_LIMITATIONS.md). No unknown producer or target ABI guarantee is implied.

## Migration and retained functionality

The earlier **private** development envelopes `combined_edit.v1`–`v5` are not accepted by the public API. Explicit offline migration from a sealed private combined snapshot:

```sh
python dev/pdb_edit_migration/convert.py original.pdb old-draft.json canonical.json
```

This validates the original sealed document and source pin, normalizes into the same declared families and produces a new canonical seal. The revision changes because the envelope changes. The converter does not emit a PDB or certify semantics; revalidate before saving. The runtime accepts only the canonical combined-edit envelope. Historical envelope parsing lives exclusively in the offline converter; the original checkpoint archives preserve historical writers and revision reports. The standalone private fixed-size and resizing publication paths and their whole-candidate oracles are retained in `dev/pdb_edit_verification/` for historical regression comparisons only; the unified editor uses their shared field and comparison primitives directly. The former low-level `ctx.pdb.edit(name)` is now `ctx.pdb.edit_types(name)` with the same implementation and research-mode guard; direct `workbench.editing.Editor` / `workbench.pdb.edit` and the specialized operations remain available pending parity. No automatic fallback to a different geometry or inference of PE backing from a profile. Legacy standalone APIs still require their historical explicit profile.

[Runnable API examples](../../examples/api_reference_pdb_editor.py) · [PDB API reference](../api/PDB.md)
