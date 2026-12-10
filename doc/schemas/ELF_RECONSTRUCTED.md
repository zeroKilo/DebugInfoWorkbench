# Reconstructed ELF/DWARF input contracts

The reconstructed writer creates a detached ELF32 ARM EABI5 DWARF 4 companion from selected original and explicitly recovered symbol identities plus optional type/function declarations. It never writes the input ELF or promises automatic debugger attachment. Unlike the fresh DWARF writer, it accepts recovered identity IDs rather than physical symbol-table coordinates in function references. It checks consistency of caller evidence, not the truth of an original ABI declaration.

## Exact schema and profile pairs

Prefix every schema suffix in the table with `workbench.elf_dwarf.reconstructed_metadata.`. Prefix each profile suffix with `elf32_arm_eabi5_dwarf4_detached_`. Use the entire string. Numbered profiles are cumulative; experimental profiles are opt-in, not defaults. The nested DWARF catalog always uses fresh v7, even when the outer schema is v1. The outer capability registry enables additional nested fields.

| Schema suffix | Profile suffix | Newly available capability / required outer keys |
| --- | --- | --- |
| v1 | recovered | Selected physical symbols, recovered symbols, typed free-function definitions |
| v2 | recovered_alias_extents | `aliases`, `extent_supplements` |
| v3 | recovered_alias_extents_build_id | `gnu_build_id` (mandatory real build ID) |
| v4 | recovered_callables | Callable types, qualifiers, rvalue references, void pointers; `gnu_build_id` may now be null |
| v5 | recovered_extended_types | Multidimensional arrays, explicit index types, UTF/complex base types, void wrappers |
| v6 | recovered_scoped_types | `scopes`: nominal C++ namespace and type placements |
| v7 | recovered_function_contracts | `function_contracts`: fixed/variadic/unprototyped functions |
| v8 | recovered_methods | C++ method definitions/declarations and receiver-only forward owners |
| v9 | recovered_globals | `objects`: fixed-address global object definitions |
| v10 | recovered_packed_bitfields | Explicit absolute packed bit positions |
| v11 | recovered_union_bitfields | Union bitfield overlays |
| v12 | recovered_base_overlaps | Evidenced direct leaf-base empty/tail-padding overlap |
| v13 | recovered_typed_vptrs | `vtables`: single leaf primary address-point tables |
| v14 | recovered_full_vtables | `full_vtables`: complete primary-table object layouts |
| v15 | recovered_entry_identities | `entry_identities`, `cu_metadata`: unknown-extent identity-only DIEs and optional synthetic CU metadata |
| experimental_typed_entry_v1 | typed_entry_experimental | `typed_entry_only`: explicit typed entry definitions without known extent |
| experimental_typed_entry_v2 | typed_entry_anonymous_experimental | Anonymous aggregates and unnamed aggregate members |
| experimental_typed_entry_v3 | typed_entry_templates_experimental | Structured template type/value argument identities |

See the [outer validator and writer](../../workbench/elf_reconstructed_dwarf.py), [fresh nested validator](../../workbench/elf_dwarf_metadata.py) and [fresh and recovered contracts](ELF_FRESH.md). The profile names identify admitted subsets, not the full generality of DWARF or C++.

## Required envelope and identity model

The outer document must have exactly the keys registered for its version; collections introduced by earlier versions remain required even when empty. Base keys are `schema`, `profile`, `symbols`, `original_ids`, `language`, `dwarf`. Additional keys are listed in the table above. No unregistered outer fields are accepted. `language` is `c11` or `c++`. The file loader caps ordinary metadata at 32 MiB; the nested recovered-symbol v2 profile enables up to 256 MiB and 262,144 recovered rows. Direct Python calls do not apply the JSON byte limit. See [capacity rules](../../workbench/elf_capacity.py).

- `symbols` is the complete recovered-symbol envelope (v1 or v2), with exact source hash, file geometry and recovered rows; see [ELF_FRESH.md](ELF_FRESH.md). Every admitted recovered row is selected for emission.
- `original_ids` selects unique original IDs from that source inventory, e.g. `original:1:1`; only defined named STT_FUNC/STT_OBJECT with supported binding, section/segment and range geometry may be selected. An original ID encodes physical identity, not merely a name or address.
- `dwarf` is null (symbol-only output) or exactly `{schema, profile, source, units, types, functions, publics}`. Use `workbench.elf_dwarf.fresh_metadata.v7` / `elf32_arm_eabi5_dwarf4_detached_verified_forward_kinds`, one unit, and `publics: []`. The nested source pin must match the source inventory. The fresh v7 type states, evidence and layout rules apply; outer extensions below selectively relax or extend these rules.
- A retained function definition uses `symbol: {id, name, raw_value}` referencing a selected symbol. The ID, exact name and raw ELF value must match; the private rewritten inventory index is not part of the input contract. A declaration-only function omits `symbol`. Held functions are reported and not emitted. Reserve the type ID prefixes `function:`, `method_decl:`, `method_def:`, `this:` for the encoder.

For ARM and Thumb the raw symbol value and normalized code address differ when the Thumb marker bit is set. Exact physical function size is retained separately from any DWARF-only extent evidence. Typed definitions cannot overlap or share an ID; ordinary definitions require a nonzero verified code range. Alias names do not authorize a second typed body. No original table bytes, arbitrary program-header copying, code rewriting, locals, or original source-line tables are promised by this detached format.

## Alias and extent extensions (v2–later)

`aliases` and `extent_supplements` are arrays of at most 4,096 rows each. Each alias row has `id` (`alias:` prefix, unique), `target_id` (selected identity), `name`, `raw_value`, `size`, `binding` (0–2), `visibility` (0–3), `evidence`. Target must have a known nonzero physical extent. Name/address identity must be distinct; size and raw value must be exactly coextensive with the target. Conflicting range/kind geometry is held. Alias evidence is not inferred from nearby symbol names. The alias is a physical symbol, not a second typed definition.

Each supplement has `symbol_id`, `raw_value`, `size`, `evidence`. It must reference a selected zero-size original function; a positive independently evidenced extent must match ISA alignment, stay within the mapped section and not overlap other source ranges/supplements. It supplies the private DWARF code range only: the emitted physical ELF `st_size` remains zero. Both extensions require nonempty evidence (1–32 strings of at most 512 bytes as checked by the recovered-symbol string validator). See [extension admission](../../workbench/elf_reconstructed_extents.py).

`gnu_build_id` is lowercase even-length hex (1–64 bytes), mandatory in v3, nullable in v4 and later. When supplied, the exact unique GNU note must exist in the source with verified note bytes, section geometry, a read-only LOAD and NOTE segment mapping, and no duplicates or file overlap. The original note is preserved, not generated from the companion. A source containing an allocated `.note.gnu.build-id` is not accepted by profiles which do not preserve it. See [build-ID validator](../../workbench/elf_build_id.py).

## Additional nested type expressions (v4–v5)

Common `id`, `kind`, `state`, `evidence` and conditional `name` follow fresh v7. For a complete type, additional rules are:

| Kind or field | Contract |
| --- | --- |
| `subroutine` (v4) | `return_type` (type ID or null for explicit void), `parameters` (type IDs, up to 1,024), boolean `variadic`; no `size` or `name`; variadic requires at least one fixed parameter |
| `pointer` (v4) | `size: 4`, `target` type ID or explicit null for void pointer; cannot target a reference through transparent wrappers |
| `reference`, `rvalue_reference` (v4) | `size: 4`, target ID; rvalue references require C++; no reference-to-reference |
| `const`, `volatile`, `restrict`, `typedef` (v4) | `target` and matching storage size if target has storage; no size for a storage-free callable alias; named typedefs; restrict is bounded to pointer targets; const/volatile cannot qualify a reference or callable |
| Void wrappers (v5) | `typedef`, `const`, `volatile` may explicitly target null with no size; no storage or by-value use |
| `array` (v5) | `element`, `size`, either positive `count` or `dimensions` (1–16 positive counts, each and their product at most 0x7fffffff; mutually exclusive with `count`); optional `index_type` must be a representable signed/unsigned integer base. Product times element size equals array size; no reference elements or nested-array element in the multidimensional representation |
| `base` (v5) | Exact supported width/encoding pairs: signed/unsigned 1/2/4/8; float 4/8; boolean/char/signed_char/unsigned_char 1; utf 2/4; complex_float 8/16 |
| `enum` (v5) | Underlying integer/character/UTF encoding, same size, exact enum-class flag and range-checked enumerators |

A callable type describes a prototype, not a storage object or recovered function identity. Explicit null return type means void; an absent or unknown declaration cannot be converted into a guessed void signature. Transparent wrappers and typedefs do not excuse dependency cycles or invalid storage. See the [nested validator](../../workbench/elf_dwarf_metadata.py) for exact kind and parameter restrictions.

## Nominal scopes and function contracts (v6–v8)

`scopes` has exactly `namespaces` and `types`. A namespace row has `id`, simple `name`, `parent` (namespace ID or null), `evidence`. Type placement has `id` (nonheld nominal struct/class/union/enum/typedef ID), `parent` (null or `{kind: namespace|type, id}`), `access` (null at CU/namespace, explicit public/protected/private inside a complete aggregate), `evidence`. Cover every emitted nominal type exactly once, not every pointer or primitive. Namespace max 10,000, placement max 100,000. No missing parents, cycles, duplicate scope identities or conflicting sibling names. C++ is required for v6; v7+ permits C with empty namespaces and root placements only. See [scope planner](../../workbench/elf_dwarf_scopes.py).

`function_contracts` covers every nonheld nested function exactly once: `{id, namespace, prototype, evidence}`. `namespace` is null or an existing C++ namespace ID; namespaced functions require a simple name. `prototype` is `fixed`, `variadic`, or `unprototyped`. Explicit return type is required. At most 1,024 parameters; C variadic functions require a fixed parameter, unprototyped functions are C-only with no parameters. Methods use fixed prototypes and null namespace, with ownership expressed by the nested function `owner` and `method` object. See [function contract planner](../../workbench/elf_dwarf_function_contracts.py).

From v8, definitions of methods may use a complete owner or an evidenced forward receiver-only instance owner. A forward instance owner is not an implicit complete class: no class layout or synthetic member declaration is inferred. Forward static definitions are held except for the explicit experimental typed-entry case. Definitions require a linkage identity distinct from the simple method name; no explicit `this` parameter is allowed in the parameter array (use `method.this_type`). Ordinary instance/static receiver and const constraints follow [fresh v7](ELF_FRESH.md). Virtual slots remain held until v13.

## Fixed global data (v9)

`objects` has up to 262,144 rows `{id, name, type, namespace, symbol, evidence}`. The name is simple, namespace null or an admitted namespace ID; the symbol reference has `{id,name,raw_value}`. Require a selected non-alias object symbol with a known nonzero size in ordinary file-backed or NOBITS storage, no TLS. The type must be complete with exactly that size; reference and subroutine storage types (including transparent wrappers) are held. One typed object per symbol, unique nonoverlapping physical ranges and nonconflicting scope/linkage names. The emitted location is the fixed link-time address, not a runtime expression or load address. See [object planner](../../workbench/elf_dwarf_globals.py).

## Layout extensions (v10–v12)

For ordinary bitfields, the declared offset indicates the naturally aligned storage-unit start. v10 permits `packed_bitfield: true` only with `bit_size` and `data_bit_offset`, plus normal `name`, `type`, `offset`, `access`, `evidence`. Here `offset == data_bit_offset // 8`, denoting the first occupied byte, not an asserted allocation unit. Integer bases of 1/2/4/8 bytes (including admitted typedef chains) are supported in the packed case; width and occupied bits must fit, and non-union fields cannot overlap. v11 adds union bitfields starting at byte and bit zero, allowing overlap only within that union. Neither admits arbitrary overlapping ordinary struct fields.

From v12 a direct nonvirtual base row may add `overlap_layout: {kind, occupied_size, evidence}`. `kind` is `empty_base` (complete size-one leaf, no fields, occupied size zero) or `tail_padding` (nonempty leaf with ordinary scalar fields, exact maximum occupied prefix, strictly smaller than full size). The owner and base are bounded nonpolymorphic layouts; nested base/aggregate occupancy and virtual inheritance remain held. Full base size is not silently shortened in its own DIE. Requires C++ for an overlap declaration. See [nested geometry validation](../../workbench/elf_dwarf_metadata.py).

## Typed primary virtual tables (v13–v14)

`vtables` (up to 1,024 rows) contains `{owner,name,table_type,pointer_type,symbol_id,address_point_offset,slots,evidence}`. `owner` must be a complete leaf struct/class with verified `vfptr` at offset zero, no bases; `table_type` is a distinct complete slot struct, `pointer_type` a four-byte pointer to it. The member `name` must not conflict with existing names. `address_point_offset` is exactly 8. `slots` is a nonempty array of `{method,evidence}` (at most 1,024); slot fields occupy four bytes each and use pointers to fixed `subroutine` signatures matching the method's receiver/parameters/return. All virtual methods and vptr owners must be covered exactly once.

The selected symbol must be an original `.dynsym` `_ZTV` object with exact table size (8 + 4 per slot), file-backed non-executable storage, null two-word header, and zero-addend slot words with exact `R_ARM_ABS32` relocations to original method symbols. The validator reads the pinned ELF bytes. Unsupported relocation encodings, aliases, unverified virtual inheritance, secondary tables and runtime resolution are held. The generated address-point type models the slots only. See [vtable planner](../../workbench/elf_dwarf_vtables.py).

`full_vtables` (v14) has exactly one `{owner,object_id,full_type,evidence}` row per admitted primary table. The v9 object must reference the same table symbol and complete full type at exact size/address with root placement. `full_type` is a separate complete struct: `offset_to_top` signed four-byte base at 0, `rtti` opaque four-byte void pointer at 4, and exact slot names/types at 8 plus each slot offset. All fields public, no bitfields, bases or vptr. This is a conservative null-header layout, not inferred RTTI class identity. See [full-table planner](../../workbench/elf_dwarf_full_vtables.py).

## Entry-only definitions and synthetic compilation units (v15)

`entry_identities` is an array of up to 65,536 exact records:

| Key | Requirement |
| --- | --- |
| `symbol_id`, `name` | Selected unique function identity and exact name; unknown extent and no typed definition |
| `entry_address`, `isa` | Exact normalized address, `arm` or `thumb`, consistent with raw symbol value |
| `section_index`, `section_vma`, `source_sha256` | Exact inspected section and source identity |
| `semantic_policy` | `identity_only_noncertifying` |
| `address_attribute` | `entry_pc` or `low_pc` |

Ambiguous same-address function identities are held, not resolved arbitrarily. These DIEs have no verified return type, parameters or code extent; absence of a type may be displayed by a consumer as void. Prefer explicit entry identity interpretation rather than treating an importer display as a certified prototype.

`cu_metadata` is null or `{synthetic_name, ranges}`. The optional name is null or starts with `reconstructed://`, 16–255 UTF-8 bytes, no control characters. Each range is `{symbol_id,start,end}` for a selected typed function's exact normalized half-open code interval. Up to 65,536 rows, no duplicates or overlap. If nonempty, cover all ranged typed definitions; any low-PC-only entry must lie within a verified interval. Do not assign arbitrary original compilation-unit names or ranges.

## Explicit experimental extensions

`experimental_typed_entry_v1` introduces `typed_entry_only` (nonempty, up to 65,536 rows, each `{function_id,symbol_id,evidence}`). Every row must refer to an actual retained definition with a unique recovered function address, physical size unknown, no alias or overlap with ranged typed definitions. Each row is consumed exactly once. Emit a typed `DW_AT_entry_pc` definition with ELF `st_size=0`; no high/low PC extent, range or parameter location is asserted. Nonempty CU ranges are incompatible with typed-entry-only definitions. This permits evidenced forward static entry definitions; it does not make arbitrary unknown prototypes admissible.

Experimental v2 adds `anonymous: true`, `anonymous_evidence` to a complete native aggregate with no `name`. An unnamed aggregate member uses `anonymous_member: true`, `type` (complete anonymous aggregate ID), `offset`, `access`, `evidence` and no `name` or bitfield fields. All storage/dependency/scope checks still apply; injected member-name collisions are rejected. Anonymous types require explicit placement, not a fabricated nominal name.

Experimental v3 adds `template: {arguments,evidence}` on nonheld named class/struct specializations (not anonymous). Use the base simple name, not a pre-rendered parameter list. `arguments` contains 1–16 records `{kind,name,type,evidence}` for `kind: type`; `kind: value` additionally requires integer `value`. Parameter names are unique identifiers. Type IDs resolve to admitted types; values fit the exact signed/unsigned or character base (or enum underlying base) up to 64 bits. The scope planner derives bounded spelling from type and scope identities, including qualifiers, and checks specialization identity collisions. No invented parameter names, inferred templates, anonymous template arguments or arbitrary expressions. The older experimental profiles also allow a limited source-spelled single-level qualified or single-argument complete class name at CU scope; that spelling alone is not structured template evidence.

## Executable example and result contract

From the repository root, using the shipped synthetic fixture:

```python
from pathlib import Path
from workbench import elf_reconstructed_dwarf as rd

root = Path('tests/fixtures/elf_arm32_recovered')
source = root / 'witness.stripped.so'
document = rd.load_document(root / 'reconstructed_typed.json')
assert rd.preflight(document, source)['status'] == 'READY_FOR_RECONSTRUCTED_EMISSION'
blob, report = rd.build(document, source)
assert report['status'] == 'EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN'
assert report['counts']['typed_definitions'] == 3
assert report['physical_symbols_written'] == 5
assert not report['auto_attachment_available']
assert blob.startswith(b'\x7fELF')
```

Preflight runs the checked plan and encoding in memory; no candidate is published. Rejection returns `status: REJECTED`, issues, empty `symbols` and `typed_functions`; `build` raises `DwarfMetadataError` rather than returning a candidate. Successful build returns bytes plus an audit containing source/metadata digests, original selection and crosswalks, held rows, typed definitions, version-specific capability reports and limitations. The companion hash/size, physical count and DWARF counts appear on build. Optional `producer` is separately checked; changing the label is not evidence that the generator is a different compiler.

The public [contract tests](../../tests/test_dwarf_reconstructed_contracts.py) exercise 17 envelopes, v3 rejection on a source lacking a note, alias and identity-only cases, typed entries, anonymous aggregates and structured template arguments. The real v3 note and other historical feature fixtures are replayed separately against the frozen baseline during qualification. In particular, a typedef-backed bitfield still requires a placement for the typedef itself: the historical omitted-placement control is rejected with `NOMINAL_PLACEMENT_REQUIRED`; adding the explicit root placement permits the same bitfield declaration without erasing its typedef identity. Empty extension arrays test envelope compatibility, not the newly enabled semantic feature. Native readback of a synthetic companion is distinct from original-program ABI verification. Use `llvm-dwarfdump --verify candidate.debug` and `readelf -W --debug-dump=info candidate.debug` on a saved result; do not infer original declarations from the fact that both readers accept it.
