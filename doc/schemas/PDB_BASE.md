# Fresh x64 PDB metadata — base contract (v1–v17)

Runtime 13.247.443. This reference describes the base document consumed by [`fresh_metadata.preflight`](../../workbench/fresh_metadata.py#L522), [`fresh_type_plan.build`](../../workbench/fresh_type_plan.py#L27) and [`fresh_pdb_g3.build`](../../workbench/fresh_pdb_g3.py#L271). It does not describe the ten additional IPI, parameter, data, ABI and composition envelopes; those have separate admission rules. See the [schema inventory](INVENTORY.md) for all exact identifiers. The base is x64 PE32+ only (machine 34404 / 0x8664); the separate x86 builder is not enabled by changing `machine`.

## Choosing the version and profile

The schema is exactly `pe_pdb_workbench.fresh_metadata.vN` with N replaced by a registered version number. The table gives **complete** profile strings (not prefixes or inferred suffixes). A dash is not an allowed profile. Features are cumulative according to the explicitly registered schema ladder, except where a rule specifies another mode. Select an explicitly supported version satisfying the independently established facts and output requirements. For new native output use the v11-or-later module framing, not the legacy v1–v10 writer (see readback findings below). Changing version is not a conversion of legacy public rows or source identity.

| Version | Linked profile | Detached profile | Added capability |
| --- | --- | --- | --- |
| v1 | `msf7_codeview_pe_x64` | — | Linked RSDS; typed publics, primitive/UDT references, native layouts and bounded bitfields. |
| v2 | — | `msf7_codeview_pe_x64_detached` | Detached source without RSDS; separate PDB identity. No linked v2 profile. |
| v3 | `msf7_codeview_pe_x64_publics` | `msf7_codeview_pe_x64_detached_publics` | Explicit public flags and optional association; name-only publics and aliases. |
| v4 | `msf7_codeview_pe_x64_large_publics` | `msf7_codeview_pe_x64_detached_large_publics` | Larger transport and row budgets; physical public identity and longer public names. |
| v5 | `msf7_codeview_pe_x64_member_functions` | `msf7_codeview_pe_x64_detached_member_functions` | Member signatures with complete owners, optional native declaration. |
| v6 | `msf7_codeview_pe_x64_forward_method_owners` | `msf7_codeview_pe_x64_detached_forward_method_owners` | Receiver-only empty forward UDT owners and native field access. |
| v7 | `msf7_codeview_pe_x64_recursive_type_expressions` | `msf7_codeview_pe_x64_detached_recursive_type_expressions` | Recursive pointer, reference and modifier expressions. |
| v8 | `msf7_codeview_pe_x64_arrays_enum_forwards` | `msf7_codeview_pe_x64_detached_arrays_enum_forwards` | Array expression nodes and genuine empty enum forwards. |
| v9 | `msf7_codeview_pe_x64_native_layouts` | `msf7_codeview_pe_x64_detached_native_layouts` | Measured multiple nonvirtual bases and native unions. |
| v10 | `msf7_codeview_pe_x64_rich_member_declarations` | `msf7_codeview_pe_x64_detached_rich_member_declarations` | Overload groups and evidenced introducing virtual method declarations. |
| v11 | `msf7_codeview_pe_x64_module_streams` | `msf7_codeview_pe_x64_detached_module_streams` | Strict module symbol framing and DBI EC names (writer-side change). |
| v12 | `msf7_codeview_pe_x64_primitive_aliases` | `msf7_codeview_pe_x64_detached_primitive_aliases` | Exact fundamental CodeView primitive aliases. |
| v13 | `msf7_codeview_pe_x64_exact_cv_roles` | `msf7_codeview_pe_x64_detached_exact_cv_roles` | Exact enum underlying/unique-name and array-index roles; wchar primitive. |
| v14 | `msf7_codeview_pe_x64_verified_overlays` | `msf7_codeview_pe_x64_detached_verified_overlays` | Witnessed direct-field overlays; named callable pointer fields and exact void-pointer callable return. |
| v15 | `msf7_codeview_pe_x64_exact_simple_pointer_fields` | `msf7_codeview_pe_x64_detached_exact_simple_pointer_fields` | Exact near64 simple-pointer primitives in direct native fields. |
| v16 | `msf7_codeview_pe_x64_250k_functions` | `msf7_codeview_pe_x64_detached_250k_functions` | Explicit high-capacity profile; larger budgets; special extension modes remain separate. |
| v17 | `msf7_codeview_pe_x64_bounded_signature_parameters` | `msf7_codeview_pe_x64_detached_bounded_signature_parameters` | Bounded variadic signatures, qualified void pointers, callable pointer parameters and opaque enum ABI widths. |

## Root fields and content pins

Every root key is required unless explicitly marked optional. JSON objects reject unknown keys, duplicate keys (at load time) and non-finite numeric constants. `stamp(payload)` accepts the root without `manifest`, then returns a shallow copy with a computed manifest; it does not perform full admission. Do not edit the nested payload after stamping.

| Field | Type and contract |
| --- | --- |
| `schema`, `profile` | Exact pair from the table. |
| `pe` | Linked or detached source identity, as below. |
| `modules` | Array of module rows. |
| `types` | Array of UDT rows. |
| `enums` | Array of enum rows. |
| `functions` | Array of typed, address-backed function rows. |
| `publics` | Array of public identity rows (v1/v2 shape differs from v3+). |
| `callable_types` | Optional array, v14+ only; named signatures, not function addresses. |
| `manifest` | Object with exactly `payload_sha256`: lowercase 64-hex digest of canonical UTF-8 JSON of the other root keys. |

Canonical serialization is sorted keys, compact separators `,` and `:`, `ensure_ascii=False`, `allow_nan=False`. Array order remains part of the digest. A new valid manifest does not prove that the declared facts are true.

### PE identity

Linked `pe`: exactly `sha256` (lowercase 64 hex), `machine` (34404), `rsds` (object with exactly `guid_bytes`, `age`, `embedded_path`). `guid_bytes` is the 16 raw RSDS GUID bytes as lowercase 32 hex characters, **not** a UUID display string. `age` is the actual positive RSDS age. `embedded_path` is the actual UTF-8 RSDS path, not the desired output filename. These fields must exactly match `pe_identity(source)`; the returned `sections` entry is not included in the document.

Detached `pe`: exactly `sha256`, `machine`, `identity_mode` (`detached_no_rsds`), `section_headers_sha256` (lowercase 64 hex over concatenated raw section headers in file order), `section_count` (1–128) and `pdb_identity` (`guid_bytes`, `age`, `path`). The source must have no embedded RSDS; a malformed or conflicting RSDS is not treated as absent. The new PDB identity GUID is nonzero raw 16-byte hex, age 1–2^32−1, path nonempty and at most 2048 UTF-8 bytes. It belongs to the new PDB, not to the source executable. A detached candidate needs manual loading by the consumer. Use `pe_identity(source, allow_no_rsds=True)` and `PE(source).raw_section_headers` to establish source pins. Never alter the original executable to satisfy a detached profile.

### Budgets and primitive values

| Limit | v1–v3 | v4–v15 | v16–v17 |
| --- | ---: | ---: | ---: |
| Transport and canonical payload bytes | 4 MiB | 64 MiB | 512 MiB |
| Individual ordinary row lists | 100,000 | 100,000 | 100,000 |
| Functions/publics per list at preflight | 100,000 | 100,000 | 262,144 |
| Aggregate catalog rows (modules/types/enums/functions/publics) | No additional aggregate check | 150,000 | 650,000 |
| Counted nested rows (top-level evidence, fields, bases, values, parameters, overlap groups) | No additional aggregate check | 250,000 | 1,250,000 |
| Public name limit | 2048 characters | 4096 UTF-8 bytes | 4096 UTF-8 bytes |
| G3 function count | 1024 | 1024 | 262,144 |
| G3 module and section counts | 256 modules / 128 sections | 256 / 128 | 256 / 128 |

The capacity mode also checks the 256-module limit at preflight. These are admission ceilings, not guarantees of successful allocation at every combination; individual CodeView records and writer-specific byte bounds also apply. G3 uses a 512-byte UTF-8 limit for ordinary symbol names, even when the preflight string limit is larger. `callable_types` has an additional 4096-row ceiling and each callable at most 64 parameters. The aggregate nested-row counter is not a generic recursive JSON node counter.

Integers must be JSON integers, not Boolean values or floats (`type(x) is int`). Ordinary `_number` bounds default to 0–4294967295. Most strings must be nonempty after trimming, contain no NUL and have at most 2048 characters; canonical encoding is strict UTF-8. Evidence fields are arrays of 1–32 such strings identifying supporting material. This validates the presence and shape of evidence references, not their authenticity. IDs are unique across modules, types, enums, functions, publics and callable rows. Type and enum display names share a case-insensitive uniqueness namespace. Field and enumerator names are unique within their owners (exact case). Neither IDs nor evidence strings are raw CodeView TypeIndices.

## Modules and UDTs

Module row: `id`, `name`, `evidence` (all required). Module `name` is a string describing the module; no original compiler identity is inferred by preflight. `compiler` is a separate optional writer argument, not a document key.

UDT row: `id`, `name`, `kind`, `decision`, `size`, `fields`, `evidence`; optional `bases` in all versions, `overlap_groups` from v14. `kind` is `struct` or `class`, plus `union` from v9. `decision` is one of:

| Decision | Required layout | Reference behavior |
| --- | --- | --- |
| `RETAIN_COMPLETE` | Integer `size` 1–2^24, real `fields` array | Complete by-value or indirect references subject to geometry. |
| `EMIT_TRUE_EMPTY_FORWARD` | `size: null`, empty fields and no bases | Pointer/reference and qualified receiver uses only; no invented layout. |
| `HOLD` | `size: null`, empty fields and no bases | Cannot be referenced; omitted from native allocation. |

A complete declaration can contain unoccupied byte ranges; this validator does not independently prove that every gap is alignment padding. By-value UDT/enum dependencies are topologically ordered, and cycles fail; pointer/reference recursion is allowed. No evidence of layout is inferred from a name alone.

Field: exactly `name`, `offset`, `type`; optional `bitfield` in all versions, `access` from v6 and `slot_evidence` from v14. `offset` is bytes from owner start, 0 to size−1. `type` is a reference/expression below; positive width must fit completely within size. `access` is `public`, `protected` or `private` (default public when absent). `bitfield` is exactly `length` (1 to storage bits), `position` (0 to storage bits−1); position plus length must fit. Only a direct `{"builtin": "intN"}` or `uintN` storage primitive is supported (N=8,16,32,64). Two bitfields may share the same exact `(offset,width)` only if their masks are disjoint. No partial storage overlap, base collision or ordinary field collision is inferred away.

Base: exactly `identity`, `offset`, `access`; complete UDT identity, offset in bytes, same three access values. At most one base through v8, eight from v9; v9+ rejects duplicate direct base identities and overlapping base ranges. No virtual bases or guessed empty-base layout. A union has no bases, at least one field, every arm offset 0, no bitfields and maximum arm width equal to declared size.

### Direct-field overlays (v14+)

At most 16 `overlap_groups` on a complete non-union UDT. Each group is exactly `members` (2–16 distinct ordinary field names, each in only one group), `offset` (minimum field start), `size` (maximum end minus minimum start, positive), `evidence` (1–32 references). All group members must be connected by actual overlaps; identical or fully contained ranges are allowed, partial crossing ranges are rejected. No bitfields, base collisions, unrelated fields or implicit unions. All overlapping ordinary pairs must belong to a qualifying group. A group documents multiple views of storage; it is not a license to invent a layout.

## Enums

Required `id`, `name`, `decision`, `underlying`, `values`, `evidence`; optional `unique_name` from v13, `opaque_underlying_evidence` from v17. `underlying` must be a signed/unsigned integer primitive (`int8`, `uint8`, `int16`, `uint16`, `int32`, `uint32`, `int64`, `uint64`), plus the eight fundamental aliases from v13. No `bool`, floating-point, char, wchar or pointer underlying type. `values` is an array of exactly `name`, `value` rows with unique names and integer values fitting the signed/unsigned width; duplicate numeric values are allowed. A held enum has no values; an empty forward enum is allowed from v8 and has no values. A complete enum with zero values is distinct from an empty forward; v17 emits an explicit empty field list.

`unique_name` is a distinct, nonempty string, at most 4096 UTF-8 bytes in addition to the ordinary string bound; case-insensitive conflicts with any display name or another enum unique name reject admission. `opaque_underlying_evidence` is exactly `underlying`, `width` (1–8, equal to underlying primitive width), `references` (evidence list). This is only for an empty forward enum in v17. It allows certain direct addressed signature positions without creating an enum layout or enumerators. See function rules below.

## Type references and expressions

Legacy leaf object: exactly one of `builtin` or `identity` is required. Optional `indirection` is `value` (default) or `pointer`. Optional `array_count` is an integer 1–65535 and is restricted to direct fields. Builtin sizes are: `int8`, `uint8`, `bool`, `char` = 1; `int16`, `uint16` = 2; `int32`, `uint32`, `float32` = 4; `int64`, `uint64`, `float64` = 8; `void` = 0 (return only in legacy mode). Pointer size is 8. `identity` must resolve to a declared non-held UDT or enum; a direct by-value use needs complete storage. Indirection does not certify the pointee's layout. Leaf `array_count` multiplies the element width.

Recursive nodes (v7+, arrays v8+) have exactly one operator key with a nested reference object. Maximum recursive depth is 16. The keys below are literal JSON keys, not a C++ parser.

| Node | Required keys | Optional keys / conditions |
| --- | --- | --- |
| Pointer | `pointer` | Nested type; no direct reference node as referent; width 8. Pointer to `void` admitted in expression mode. |
| Reference | `reference` | `rvalue` Boolean (default false); no reference-to-reference or direct callable reference; no void referent; width 8. |
| Modifier | `modifier` | `const`, `volatile` Booleans, at least one true; cannot qualify a reference or callable; v17 permits qualified void only in the supported indirect signature position. |
| Array (v8+) | `array`, `count` | `stride` (must equal element size), `index_type` (default `uint32`, alternatively `uint64`, plus exact integral aliases from v13). Count 1–65535; complete positive element width, total ≤ 2^24; no array of references. |
| Callable reference (v14+) | `callable` | Identity of a named callable; only as the immediate referent of a top-level pointer field or, in v17, pointer parameter. |

A recursive leaf `array_count` is still restricted to depth zero and field context. A nested array requires complete by-value element layout even under a pointer. Qualifier position matters: `{"pointer":{"modifier":{"builtin":"int32"},"const":true}}` is pointer-to-const, whereas `{"modifier":{"pointer":{"builtin":"int32"}},"const":true}` is const pointer. Do not flatten these shapes. Preflight is not a guarantee of later graph allocation for every admitted expression combination.

Exact primitive aliases (v12+): `cv_schar`, `cv_uchar` (1), `cv_short`, `cv_ushort` (2), `cv_long`, `cv_ulong` (4), `cv_quad`, `cv_uquad` (8). `cv_wchar` (2) from v13. These preserve CodeView identity rather than merely width. The eight integral aliases are also allowed in array index and enum underlying roles from v13 (wchar excluded). `cv_64pvoid` is a callable-return primitive in the v14 callable contract; from v15 the direct-field-only simple pointer primitives are `cv_64pvoid`, `cv_64puchar`, `cv_64pushort`, `cv_64pfloat32`, `cv_64pint32`, all width 8. Use a direct builtin leaf, no `array_count`, no additional indirection, not under a nested operator. Do not substitute a newly allocated pointer record where an exact simple TypeIndex is required.

### Named callable types (v14+)

Each `callable_types` row requires `id`, `return_type`, `parameters`, `calling_convention`, `pointer_width`, `evidence`. Convention is exactly `near_c`, width integer 8, `parameters` is an array of at most 64 type expressions (no void parameter; array expressions not admitted by this contract). `return_type` follows the callable-specific return rules. Every declared callable must be used. No nested callable composition, method owner, raw TypeIndex or by-value callable field. A pointer field of shape `{"pointer":{"callable":"signature-id"}}` needs `slot_evidence`, an aligned 8-byte slot within a non-union owner, and no bitfield. Evidence on a non-callable field is rejected. v17 allows the same pointer shape as a direct fixed parameter in an addressed function without slot evidence. Callable definitions themselves do not support variadic signatures.

## Functions and methods

Function row: `id`, `name`, `rva`, `length`, `module_id`, `return_type`, `parameters`, `evidence`. Optional `method` from v5; optional `variadic` and `variadic_evidence` from v17. `rva` is a positive integer relative to the image, in the file-backed raw region of an executable section. `length` is positive and the extent must fit within that section's raw size. `module_id` references an existing module; parameters is an ordered array of type references, excluding the implicit receiver. `return_type` is a reference in return context. No runtime VA, range inferred from another function, or original PDB type index is accepted here. The address mapping does not independently establish a function boundary.

Method object: required `owner_identity` (UDT, not enum or union), `is_static` Boolean, `this_const` Boolean, `this_adjust` integer 0, `calling_convention` `near_c`. Static methods cannot have a const receiver. Optional `declaration`; from v6 `receiver_only_evidence` is required only for nonstatic empty-forward owners, which cannot have a native declaration. A forward static owner is not admitted by the public base preflight; the IPI/ABI extensions have separate evidence and mode gates. For an ordinary static method, the base graph uses LF_PROCEDURE, not an asserted LF_MFUNCTION owner relationship. See the [signature guide](../guides/pdb/FUNCTION_SIGNATURES.md) for extension context.

Method declaration: `name`, `access`, `evidence` (all required). Name uses ordinary string checks and a 4096-byte ceiling; access is one of the three native access values. Cannot collide with a data member. Before v10 declaration names are distinct per owner. From v10: optional `method_kind` (`vanilla` default, `introducing_virtual`, `pure_introducing_virtual`), `vftable_offset_bytes`, `vfptr_offset`, `virtual_slot_evidence`. Virtual kinds require all three slot fields, nonstatic method, slot offset 0–65528 aligned to 8, vfptr offset within owner size minus 8 and an explicit field at that offset of type `{"pointer":{"builtin":"void"}}`. Slot evidence is mandatory, and vanilla must omit these three fields. Duplicate owner/vfptr/slot identities are rejected; overloads cannot differ only in return type (owner/name/receiver qualifier/parameter sequence/variadic key). No inferred secondary vtable, this adjustment or overriding slot layout.

v17 `variadic: true` and `variadic_evidence` must occur together, with 1–4096 fixed parameters. Trailing native variadic sentinel is emitted by the writer; do not put it in `parameters`. Virtual variadics and opaque-enum variadic combinations are held. Qualified void pointers and named callable-pointer parameters are supported in the specific addressed signature positions. A v17 forward enum with `opaque_underlying_evidence` may occur as a direct parameter or free-function return only, exactly `{"identity":"id"}`, not a member return, variadic signature, field or by-value base. Its width is not promoted to complete storage. ABI function options belong to the separate ABI envelope.

## Public symbols

v1/v2 require `id`, `name`, `kind`, `rva`, `function_id`, `evidence`. `kind` is `function` or `data`; function must link to an existing function with the same name and RVA; data must use `function_id: null`. The public record flags become 2 for function, 0 for data.

v3+ instead require `id`, `name`, `rva`, `flags`, `evidence`, with optional `function_id` (absent or null for independent publics). Integer flags are 0,1,2,3 (code and function bits only). Nonzero flags require an executable section. A non-null association must match the function RVA and have bit 2; its display name may differ. Publics have no function extent or native type merely because flags designate code. v3 prohibits duplicate names; v4+ allows same-name distinct records keyed by `(name, segment, offset, flags)` but rejects physical duplicates. A public-only entry is not counted as a typed procedure. Data-object types and storage identities require the separate data envelope.

## Results and limitations

`preflight(document, source)` returns a read-only `fresh_metadata_preflight.v1` report: `metadata_sha256`, `pe_sha256`, `rsds`, counts, dependency order, held and forward IDs, function and public addresses, `crosswalk_state: NOT_ALLOCATED_G2_REQUIRED`, `authorizes_pdb_writing: false`, `status: G1_PREFLIGHT_ONLY`. Address rows contain 1-based segment and section-relative offset; function rows include length. v3+ includes public associations and flags; v4+ budgets and row totals; v5+ member function details and counts; v14+ callable dependencies; detached mode includes its separate PDB identity and manual-load flag. Error codes start with `FRESH_METADATA_` for deliberate validation rejections; malformed Python values are not guaranteed to map to one specific diagnostic.

`fresh_type_plan.build` allocates new TypeIndices and returns `TypePlan(report, tpi_bytes)`: the raw TPI is **not** a complete PDB. `fresh_pdb_g3.build` runs admission and allocation, returns a `Candidate(report, streams)`, and `Candidate.write(path)` publishes without overwriting an existing file. Original PE and original PDB are not rewritten. Writer limits can be stricter than preflight (e.g. reserved names, TPI cannot be empty on ordinary base path, record sizes, supported native encoding). Candidate reports do not certify release promotion or consumer import. Verify saved native output independently. See [PDB generation tutorial](../tutorials/PDB_METADATA_PREFLIGHT.md) and [PDB behavior](../api/behavior/PDB.md).

### Historical versus current native framing

The base writer deliberately preserves the v1–v10 module-stream encoding for those exact profiles. The v11 transition adds the zero-length global-reference trailer (outside DBI `SymByteSize`) and DBI EC names. In the P07B1 replay the v1–v10 common and feature candidates were internally generated successfully, but LLVM 19.1.7 `dump --all` rejected them with `Unexpected error processing modules: Stream Error: The stream is too short to perform the requested operation.` This is a writer/profile-specific limitation, distinct from the earlier canonical existing-PDB fixture failures. For new output requiring full LLVM readback, use v11+ with correctly formed metadata and verified source identity. All 29 current-framing witnesses passed full readback, including the same eight pre-v11 feature examples replayed under the v11 profile. All 55 witnesses passed the selected types/IDs/globals/publics dump. A selected dump is not full readback, and the modern replay does not retroactively qualify old bytes. No compatibility mode has been changed. A full qualification of historical v1–v10 native output remains out of scope for this reference.

## Runnable examples

From repository root, execute `python -m pytest -q tests/test_pdb_base_contracts.py`. These tests use the bundled compiler fixture, and optionally link its object **without** debug information for a new detached test image when `lld-link` is available. The source fixture remains immutable. The version ladder test uses a small common declaration set across every registered pair, not every possible feature combination; separate tests exercise version-gated positive and negative shapes, including replaying the eight historical feature shapes with v11 framing. The relinked fixture’s declared function extent is checked against the exact bytes of the original fixture. The synthetic version-specific declarations establish metadata and record behavior, not independently established ABI claims for the fixture's machine code. A full base document is available in [fresh_metadata_v1.json](../../tests/fixtures/minimal_pe_pdb/fresh_metadata_v1.json).
