# Unified PDB metadata (`workbench.pdb.metadata.v1`)

The sole fresh PDB generation input is a flat, source-bound JSON document. The [creation guide](../guides/pdb/UNIFIED_CREATION.md) explains the task lifecycle; the [generation tutorial](../tutorials/PDB_GENERATION.md) supplies runnable x64 and x86 examples. This reference describes the admitted vocabulary and links conditional constraints to the validators. It is not a substitute for semantic validation or an exhaustive machine-readable grammar.

## Document envelope

| Key | Contract |
| --- | --- |
| `schema` | Exact literal `workbench.pdb.metadata.v1`. |
| `source_sha256` | SHA-256 of the entire original PE, not a section hash. |
| `pdb_identity` | Required for detached x64; optional on linked fragments, mandatory in exported snapshots. Must equal the model identity: `mode`, `guid_bytes`, `age`, `path`. |
| `manifest` | Exactly `{"payload_sha256": "…"}`: hash of canonical UTF-8 JSON with the manifest omitted. |
| Collections below | Optional arrays of row objects; omitted arrays are empty. No other root keys or profile field. |

Canonical JSON uses sorted keys, compact `,`/`:` separators, unescaped Unicode encoded as strict UTF-8, and no nonfinite numbers. Values are objects, lists, strings, integers, booleans or null; no floats. Use `pdb.fragment(**collections)` rather than manually computing hashes. The helper seals declarations but does not check their truth. JSON inputs reject duplicate object keys. Linked PDB identity is derived from the exact RSDS record. Detached x64 requires a PE without RSDS and caller-supplied `guid_bytes` (nonzero 32 lowercase hex digits in raw byte order), `age` (1 to 2^32−1) and nonempty UTF-8 `path` (at most 2048 bytes, no NUL); the snapshot adds `mode: detached_no_rsds`. Linked snapshots use `mode: linked`. No PE is rewritten.

## Flat collections

The first eight collections share a global entity-ID namespace. All other collections key rows independently or refer back to entities. IDs are nonempty strings, at most 2048 characters, without NUL; data sections use a 1-based PE segment number. Entity IDs are stable semantic identifiers, not native TypeIndices or RVAs. Duplicate rows inside one fragment reject; identical replays across fragments add no rows. Conflicting rows reject the entire addition.

In the following table, optional fields are shown separately. Conditional and nested rules are in the linked validators.

| Collection | Required row keys | Optional row keys |
| --- | --- | --- |
| `modules` | `id`, `name`, `evidence` | — |
| `types` | `id`, `name`, `kind`, `decision`, `size`, `fields`, `evidence` | `bases`, `layout_evidence`, `overlap_groups` |
| `enums` | `id`, `name`, `decision`, `underlying`, `values`, `evidence` | `unique_name`, `opaque_underlying_evidence` |
| `functions` | `id`, `name`, `rva`, `length`, `module_id`, `return_type`, `parameters`, `evidence` | `method`, `variadic`, `variadic_evidence`, `calling_convention`, `signature_evidence`, `code_sha256` |
| `publics` | `id`, `name`, `rva`, `flags`, `evidence` | `function_id` |
| `callable_types` | `id`, `return_type`, `parameters`, `calling_convention`, `pointer_width`, `evidence` | — |
| `data_symbols` | `id`, `storage_id`, `name`, `rva`, `extent`, `type`, `linkage`, `scope`, `module_id`, `evidence`, `alias_of` | `static_member_id` |
| `static_members` | `id`, `owner_id`, `name`, `type`, `extent`, `access`, `evidence` | — |
| `ipi_items` | `function_id`, `kind`, `name`, `scope`, `owner_identity`, `public_ids`, `evidence` | — |
| `ipi_holds` | `function_id`, `reason_code`, `reason`, `public_ids`, `evidence` | — |
| `parameter_sources` | `id`, `text`, `sha256` | — |
| `parameter_names` | `function_id`, `rva`, `source_id`, `declaration`, `source_argument_count`, `names`, `evidence` | — |
| `data_sections` | `segment`, `evidence` | — |
| `abi_functions` | `id`, `row_sha256`, `function_options`, `observations` | — |
| `abi_types` | `id`, `row_sha256`, `udt_properties`, `observations` | — |
| `typed_addresses` | `id`, `row_sha256`, `identity_kind`, `type`, `evidence` | — |
| `policies` | `id`, `coverage`, `forward_static` | — |

`ipi_items`, `ipi_holds`, and `parameter_names` are keyed by `function_id`; `data_sections` is keyed by `segment`; all others by `id`. IPI item and hold identities are mutually exclusive. Evidence references are nonempty strings; they describe provenance rather than constituting proof themselves.

## Types and layout

Fresh-generation type and enum names (including enum unique names) use exact case-sensitive semantic identity. Exact duplicate names and exact unique-name conflicts still reject. Native CodeView name hashing may map distinct spellings to the same bucket; that is not semantic equality. This does not change archive filename checks or existing-PDB edit policies.

The three declaration decisions are `RETAIN_COMPLETE`, `EMIT_TRUE_EMPTY_FORWARD` and `HOLD`. A type kind is `struct`, `class` or `union`. A complete UDT has a positive byte size and qualified physical geometry; forward and held UDTs have `size: null`, empty fields and no layout assertions. Enums use an admitted integer primitive and `{name, value}` entries within its signed or unsigned width. Forward and held enums have no values. Qualified opaque forward enums require explicit underlying-type evidence; ordinary incomplete by-value types reject. Access, where admitted, is `public`, `protected` or `private`.

A field has `name`, `offset` (byte offset) and `type` (expression); optional `access`, `slot_evidence`, `bitfield`. A base has `identity`, `offset`, `access`. A bitfield has `length` and `position` in bits. An overlap group has `members`, `offset`, `size`, `evidence`. Layout evidence, where required, has `source`, `size`, `alignment`, `members`. See [type validation](../../workbench/_pdb_model/validate_types.py) for exact geometric, architecture and member-evidence conditions. Do not fill unexplained gaps with invented fields. Pointer recursion is legal; by-value cycles reject.

| Expression example | Interpretation |
| --- | --- |
| `{"builtin":"uint32"}` | Admitted primitive (e.g. `int32`, `uint8`, `bool`, `float32`; exact list is in the validator and CodeView builtin table). |
| `{"identity":"Record"}` | Named type by value. |
| `{"identity":"Record","indirection":"pointer"}` | Pointer to the named type. |
| `{"pointer":{"identity":"Record"}}` | Recursive pointer form; width follows architecture. |
| `{"reference":{"identity":"Record"},"rvalue":true}` | Rvalue reference; omit `rvalue` for lvalue. |
| `{"modifier":{"builtin":"int32"},"const":true}` | Qualified value; `volatile` is also admitted in bounded contexts. |
| `{"array":{"builtin":"uint8"},"count":8}` | Eight-byte field array; optional `stride`, `index_type` must satisfy the validator. |
| `{"pointer":{"callable":"Callback"}}` | Callable pointer to an admitted callable row, only in qualified contexts. |

Arrays are bounded storage expressions, not direct addressed function returns/parameters. `array_count` is the alternative root field shorthand. `void`, exact CodeView primitive aliases and callable types have role-specific restrictions. The [type validator](../../workbench/_pdb_model/validate_types.py) and [admission](../../workbench/_pdb_model/admission.py) jointly enforce these rules.

## Addressed declarations and extensions

- **Functions and publics:** RVAs are canonical image-relative byte addresses, not file offsets or runtime VAs. Length is bytes, and must map to executable source storage. `parameters` is an ordered array of type expressions; `return_type` is one expression. x64 defaults to `near_c`; x86 free functions require explicit `cdecl`, `stdcall` or `fastcall`, `signature_evidence` and `code_sha256` for the exact extent. Method owner, receiver and calling convention are validated together. x64 variadic declarations require `variadic: true`, evidence and fixed arguments. Public flags are 0–3; linked function publics require the function bit and matching RVA. See [symbol validation](../../workbench/_pdb_model/validate_symbols.py).
- **IPI:** optional policy `{ "id":"ipi", "coverage":"strict_full", "forward_static":false }` or `explicit_partial`. Selected items and holds must together cover all functions; strict-full has no holds. Item `kind` is `free`, `instance` or `static`, with qualified scope/owner and exact linked public IDs. A hold preserves a reason and evidence. Forward static ownership is limited to qualified partial x64. See [extension validation](../../workbench/_pdb_model/validate_extensions.py).
- **Parameter names:** source text is pinned by SHA-256 of its UTF-8 bytes. `declaration` must occur in that source and parse against the addressed signature. Each name row has `index` (zero-based fixed argument ordinal), `name`, `parameter_type`, `location: null`, `evidence`. No register or stack placement is inferred. See [extension validation](../../workbench/_pdb_model/validate_extensions.py).
- **Data:** linkage is `external`, `internal` or `unknown`; scope is `{kind, name}` (`global`, `file`, `namespace`, `class` under conditional rules). `extent` is bytes, storage and aliases must match physical geometry, and typed definitions must match their declarations. Unknown linkage requires null type/module and no static-member ID; companion assertions may preserve a semantic type without inventing a native typed symbol. See [data validation](../../workbench/_pdb_model/validate_data.py).
- **ABI:** x64 only, exact row hash (`pdb.row_digest`) plus observations `{reference, observed_value, row_sha256}`. Bounded function options are 0, 1, 2 and UDT properties 0, 2, with additional contextual restrictions. A typed-address assertion also pins the underlying row. See [ABI validation](../../workbench/_pdb_model/validate_abi.py) and [data validation](../../workbench/_pdb_model/validate_data.py). These are explicit assertions, not source ABI inference.

## Validation and capacity boundaries

Staging limits are 512 MiB of canonical metadata and 650,000 top-level rows. Semantic admission further limits sections to 128, types and enums to 100,000 each, functions and publics to 262,144 each, modules to 256, callable types to 4,096, and total nested list entries to 1,250,000. Individual evidence lists have at most 32 entries of at most 2048 characters, with stricter local checks. Physical record geometry is bounded (no unchained record over 65,536 bytes including the record length). These are guards, not a benchmark or guaranteed maximum accepted model. x86 remains bounded to linked identity, at most one module and 256 typed functions with one unique flags-2 linked public each. Independent flags-2 function publics may also be staged without a `function_id`, including public-only models with no module; their names must be unique and their RVAs must map to executable file-backed storage. No function extent or signature is inferred. Overlapping x86 extents, detached identity, data/static members and ABI assertions are outside that scope. x86 models without modules or publics and overlapping x64 function extents hold allocation. Review [the migration scope matrix](PDB_MIGRATION.md) for additional bounds.

`validate()` reports `SEMANTIC_ADMISSION_CHECKED` or `SEMANTIC_ADMISSION_HELD`, or raises for invalid input. A checked report has `ready_for_allocation_research: true` but `authorizes_native_output: false`; it is not permission to bypass saved-file checks. `save()` revalidates, refuses held allocation, assembles and reads back the candidate before publishing a new file. Export snapshot and refinement audit separately; neither report is independent LLVM acceptance. See [model](../../workbench/_pdb_model/model.py), [admission](../../workbench/_pdb_model/admission.py), [assembler](../../workbench/_pdb_model/assemble.py) and [public builder](../../workbench/pdb_builder.py).

## Tested declarations

Use [the sealed x64 example](../../tests/fixtures/unified_pdb_preflight.json) or [the sealed rich x86 example](../../tests/fixtures/unified_pdb_x86/rich_metadata.json) with their exact bundled sources. The [base](../../tests/fixtures/unified_pdb_base.json) and [extension](../../tests/fixtures/unified_pdb_extensions.json) fixture catalogs contain direct row recipes and expected saved semantics; those catalogs are test envelopes, not themselves PDB metadata input. See [public base tests](../../tests/test_pdb_base_public.py) and [extension tests](../../tests/test_pdb_extension_public.py). Do not reseal mismatched evidence just to make a source pin pass.
