# Canonical DWARF metadata

This is the input contract for `ctx.elf.create()` and the unified DWARF builder. Native generation is qualified for little-endian ELF32 ARM EABI5 ET_DYN, including Thumb, with DWARF4. The Python validators linked below define the exact admitted subset; this document is a field reference, not a C++ ABI implementation or an automatic source recovery specification.

## Envelope and lifecycle

| Field | Meaning |
| --- | --- |
| `schema` | Exact literal `workbench.dwarf.metadata.v1`. |
| `source` | Exact source pin: `sha256`, `file_size`, `elf_class`, `endianness`, `elf_type`, `machine`, `abi_flags`, `section_header_sha256`, `program_header_sha256`. Generated from the selected ELF. |
| `policy` | Exactly `language` (`c11` or `c++`) and `capacity` (`standard` or `large`). Neither selects a feature profile. |
| Row collections | Optional arrays named in the table below. Each row has an identity unique within its collection. |
| `manifest` | Exactly `payload_sha256`: SHA-256 of canonical UTF-8 JSON of the document without `manifest`. Object keys sorted, compact separators, non-ASCII retained. Array order is preserved for sealing; the model sorts top-level rows by identity for snapshots. |

Use `fragment(**collections)` to seal locally authored rows, `add_metadata()` to accumulate them, `snapshot()` for a persistent checkpoint, `validate()` for non-emitting admission, and `save()` to publish a new companion. Exact row replay is idempotent; conflicting identities reject the whole addition. Staging permits unresolved references; validation does not. Do not edit the source pin to force metadata to match an unrelated ELF. See [creation guide](../guides/elf/UNIFIED_CREATION.md), [transport contract](../../workbench/_dwarf_model/contract.py), [staging implementation](../../workbench/_dwarf_model/model.py), and [source-pinned runnable fixture](../../tests/fixtures/elf_arm32_recovered/canonical_dwarf.json).

An identity is a nonempty string of at most 160 characters, without whitespace or control characters. References are objects with exactly `family` and `id`, e.g. `{"family":"types","id":"int"}`. Valid reference domains are units, types, functions, publics, original_symbols, recovered_symbols, aliases, namespaces and objects; each reference site restricts the allowed domains. `null` is only accepted at explicitly nullable sites. Never substitute a name or raw address for a reference. Original physical identities are `original:<table_section_index>:<symbol_index>`; these identify actual rows rather than a unique spelling or address. Overlay identities are described below.

JSON accepts dictionaries with string keys, arrays, strings, integers, booleans and null (not floating point); depth is bounded at 64 and integer bit length at 128. Standard capacity is 32 MiB of canonical metadata; large is 256 MiB. Per-collection limits remain independent. Evidence lists used in the admitted source/type/semantic contracts contain nonblank strings, generally at most 32 entries of at most 512 characters (see the exact validator for each site). Record where the assertion was observed and what it establishes; evidence text alone does not prove a layout.

## Collections

Unless noted, fields listed are required for an admitted row; type/function state and conditional fields are detailed below. IDs in the identity column are strings, not references.

| Collection | Identity | Limit | Other fields / meaning |
| --- | --- | ---: | --- |
| `units` | `id` | 1 | `name`: compilation-unit label. Required for declaration-bearing metadata; no fabricated unit for symbol-only output. |
| `types` | `id` | 100,000 | `state`, `kind`, `evidence` and conditional type fields below. |
| `functions` | `id` | 262,144 | `state`, `unit`, `name`, `parameters`, `return_type`, `evidence`; conditional `symbol`, `owner`, `method`, `declaration_only`. |
| `publics` | `id` | 262,144 | `symbol` reference to a selected original, recovered or alias row. No duplicate public selection of the same symbol identity. |
| `original_symbols` | `id` | 262,144 | `table`, `table_section_index`, `symbol_index`, `name`, `raw_value`, `address`, `size`, `section_index`, `binding`, `visibility`, `raw_other`, `kind`, `isa`. Exact source observation. |
| `recovered_symbols` | `id` | 32,768 / 262,144 | `name`, `kind`, `section_index`, `address`, `raw_value`, `isa`, `size`, `binding`, `visibility`, `evidence`. |
| `aliases` | `id` | 4,096 | `target_id` symbol reference, `name`, `raw_value`, `size`, `binding`, `visibility`, `evidence`. |
| `extent_supplements` | `symbol_id` | 4,096 | Original symbol ID (string); `raw_value`, `size`, `evidence`. |
| `namespaces` | `id` | 10,000 | `name`, `parent` (namespace ref or null), `evidence`. |
| `type_placements` | `id` | 100,000 | Existing type ID; `parent` (namespace/type ref or null), `access` (public/protected/private for aggregate parent, otherwise null), `evidence`. |
| `function_contracts` | `id` | 262,144 | Existing function ID; `namespace` (namespace ref or null), `prototype` (`fixed`, `variadic`, `unprototyped`), `evidence`. |
| `objects` | `id` | 262,144 | `name`, `type`, `namespace` (namespace ref or null), `symbol` (original/recovered ref), `evidence`. |
| `vtables` | `owner` | 1,024 | Existing aggregate type ID; `name`, `table_type`, `pointer_type`, `symbol_id`, `address_point_offset`, `slots`, `evidence`. |
| `full_vtables` | `owner` | 1,024 | Same owner ID as table; `object_id`, `full_type`, `evidence`. |
| `entry_identities` | `symbol_id` | 65,536 | `symbol_ref`, `name`, `entry_address`, `isa`, `section_index`, `section_vma`, `source_sha256`, `semantic_policy`, `address_attribute`. |
| `typed_entry_only` | `function_id` | 65,536 | Existing function ID; `symbol_id` (recovered symbol ref), `evidence`. |
| `options` | `id` | 2 | `value`; accepted IDs `gnu_build_id`, `cu_metadata`. |

## Types and states

`RETAIN_COMPLETE` denotes a complete admitted declaration. `EMIT_TRUE_EMPTY_FORWARD` is allowed for named struct/class/union/enum declarations with no invented storage or fields; `forward_kind_evidence` may preserve evidence for the nominal kind. `HOLD` carries identity, kind, evidence, optional name and `hold_reason`, not an invented complete payload. A held dependency cannot supply required native storage. `refine()` supports monotonic state promotion, append-only evidence and preservation of existing facts; an actual forward refinement requires `forward_kind_evidence`. Superseded hold/forward evidence can remain in the canonical row and is partitioned from native attributes.

| Complete kind | Fields in addition to `id`, `state`, `kind`, `evidence` (and name where applicable) |
| --- | --- |
| `base` | `name`, `size`, `encoding`. Signed/unsigned 1/2/4/8 bytes; float 4/8; boolean/char/signed_char/unsigned_char 1; utf 2/4; complex_float 8/16. |
| `pointer`, `reference`, `rvalue_reference` | `target` type reference (null for void pointer), `size` exactly 4. |
| `typedef`, `const`, `volatile`, `restrict` | `target` type reference or supported void form; `size` matches target where sized; typedef has `name`. Restrict requires a supported pointer target. |
| `array` | `size`, `element`, exactly one of `count` or `dimensions` (1–16 positive dimensions), optional `index_type` integral base reference. Size equals element size times dimensions. |
| `enum` | `name`, `size`, `underlying` integral/UTF base reference, `enumerators` nonempty array of `{name,value}` with distinct names and representable integer values, optional boolean `enum_class` (C++ only when true). |
| `struct`, `class`, `union` | `name` (unless anonymous), `size`, `fields`, `layout_evidence` exactly `SOURCE_VERIFIED`, optional `bases`, `vfptr`, `anonymous`, `anonymous_evidence`, `template`. |
| `subroutine` | `return_type` type reference or null for void, `parameters` array of type references, `variadic` boolean. No name or size. At most 1,024 parameters; variadic requires a fixed parameter. |

By-value storage dependencies must be finite and resolved; recursive pointers to valid nominal types are supported. Transparent typedef/qualifier chains must terminate. No inferred parameter storage or local variables are generated.

Aggregate members are objects with `type` (type ref), `offset` (byte offset), `evidence`, and `name` unless `anonymous_member:true` points to an anonymous aggregate. Optional `access` is public/protected/private. Bitfields use `bit_size` and `data_bit_offset` (absolute bit offset in the aggregate); `packed_bitfield:true` selects the supported packed geometry, not an unrestricted layout exception. Non-bitfield members must fit their storage; overlap is rejected except supported union and explicitly witnessed base occupancy cases. Union members begin at bit/byte offset zero in the admitted subset.

Bases use `type`, `offset`, `access`, `virtual:false`, `evidence`; optional `overlap_layout` has `kind` (`empty_base` or `tail_padding`), `occupied_size`, `evidence` and must match the supported direct leaf-base geometry. `vfptr` contains `offset`, `size:4`, `evidence`. Anonymous aggregates use `anonymous:true`, `anonymous_evidence`, and omit the name. A template owner is a named nonanonymous struct/class with `template:{arguments,evidence}`; 1–16 ordered arguments have `kind` (`type` or `value`), `name`, `type`, `evidence`, plus integer `value` for a value argument. Supported value types are integral base/enum types, with range checks. See [type admission](../../workbench/_dwarf_model/type_admission.py) and [monotonic refinement](../../workbench/_dwarf_model/refinement.py).

## Symbols, addresses and functions

Symbol kind is `function` or `object`; ISA is `arm`, `thumb`, or `data`. Addresses and raw values are unsigned 32-bit values; ARM code is word aligned, Thumb code halfword aligned with raw value bit 0 set, and data has identical raw/address values. Original size zero is a physical observation. Recovered entry-only functions use `size:null`; a positive recovered extent must fit its section and segment without prohibited overlap. Binding is 0–2, visibility 0–3. Original physical rows must match all source observations, including raw `st_other`. Alias target chains must be acyclic, match positive physical extents and avoid name collisions. An extent supplement may provide a positive effective extent for an original zero-size function without modifying its physical `st_size`. See [source admission](../../workbench/_dwarf_model/admission.py) and [reference contracts](../../workbench/_dwarf_model/references.py).

Complete function rows require `unit` ref, `name`, `parameters` (0–1,024 objects with `type` and optional distinct `name`), `return_type` (type ref or null), and `evidence`. Definitions need a concrete function symbol reference; `declaration_only:true` must omit it. Held functions carry evidence and are not emitted. The optional `function_contracts` row defaults to a fixed prototype at global scope if absent. C11 unprototyped functions have no parameters; C++ unprototyped is rejected. C11 variadic functions require a fixed parameter. Typed objects require exact complete storage size matching the symbol, not just a plausible name or address.

Methods use `owner` type reference and `method:{kind,const,access,evidence}`. `kind` is `static` or `instance`, `const` is boolean; instance methods additionally require `this_type` pointer reference (pointer to const owner for const methods). Static methods cannot have a receiver or const qualification. Virtual methods require `virtuality:"virtual"`, `vtable_slot` (integer 0–1,024), `slot_evidence`; primary vfptr geometry and ownership are checked. Scoped identity, signature collisions, linkage, receiver and forward-owner limits are validated by [semantic admission](../../workbench/_dwarf_model/semantic_admission.py).

## Entry-only definitions, tables and options

`entry_identities` describes a unique, extent-unknown concrete function with no typed definition: `symbol_id` is `symbol-ref:` plus SHA-256 of canonical JSON array `[family,id]` for `symbol_ref`; the source identity, entry and section facts must match. `semantic_policy` must be `identity_only_noncertifying`; `address_attribute` is `entry_pc` or `low_pc`. Ambiguous entry addresses are held. `typed_entry_only` binds a typed definition to an extent-unknown recovered symbol with explicit evidence; the DIE has no invented extent or argument locations. No duplicate typed/identity-only claims for the same function.

A `vtables` row uses type references for `table_type` and `pointer_type`, an original-symbol ref for `symbol_id`, `address_point_offset:8`, and 1–1,024 ordered `slots`, each `{method,evidence}` with a function reference. Supported physical primary tables have a two-word zero header, zero addends, source-bound ARM ABS32 relocations, 4-byte slots and matching callable signatures. A `full_vtables` row adds a typed object reference `object_id` and `full_type` reference matching the whole storage including the header. No secondary tables or arbitrary RTTI layouts are admitted. See [physical virtual-table admission](../../workbench/_dwarf_model/virtual_admission.py).

`options` accepts:

- `gnu_build_id`: optional assertion, lowercase hex string of 1–64 bytes; uniquely verified against the actual source note and segment mappings. Omit it for automatic discovery of a supported named note. Explicit mismatches reject; unqualified automatically discovered notes are held and reported. No ID is synthesized, and automatic discovery does not insert a metadata row or change its revision.
- `cu_metadata`: `{synthetic_name,ranges}` where name is a string or null and ranges is an array (at most 65,536) of `{symbol_id,start,end}`. `symbol_id` is a concrete symbol ref with a known effective typed function extent; start inclusive, end exclusive. Nonempty ranges cover the typed definitions, disallow overlaps, and must cover any separately admitted `low_pc` entry identity.

## Independent acceptance and old documents

See [creation and verification](../guides/elf/UNIFIED_CREATION.md) for admission/save reports and LLVM/GNU commands. A passing model is not independent native verification. The builder is single-threaded, source-pinned, and writes no output until save. The canonical schema is not an implicit migration format. See [offline migration](DWARF_MIGRATION.md) for previous development envelopes and retired profiles.
