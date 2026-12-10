# Fresh ELF/DWARF and recovered-symbol input contracts

The fresh writer consumes supported ELF32 little-endian ARM EABI5 shared objects and produces a detached DWARF 4 companion. It does not write the source ELF, evaluate runtime relocations, or certify caller-supplied declarations. Recovered-symbol admission is a separate read-only operation. Reconstructed DWARF combines a symbol catalog with additional declarations; its outer schema is not interchangeable with these fresh profiles.

## Exact fresh schema and profile pairs

Each identifier below is prefixed by `workbench.elf_dwarf.fresh_metadata.`; each profile is prefixed by `elf32_arm_eabi5_dwarf4_detached`. Capabilities are cumulative, but the newer rules may impose additional required fields on old records. Use the complete strings in a document (not just the suffix).

| Schema suffix | Profile suffix (empty for v1) | Introduced contract |
| --- | --- | --- |
| v1 | — | Physical original symbols, base types, enums, native aggregates, indirect types, arrays and typedefs |
| v2 | `_access_bases` | Member access and explicit nonvirtual bases |
| v3 | `_access_bases_bitfields` | Bitfields and exact signed/unsigned character encoding |
| v4 | `_cxx_methods` | Instance/static methods, const class types and receiver metadata |
| v5 | `_cxx_virtual_slots` | Bounded introducing virtual slots and vptr layout evidence |
| v6 | `_exact_enum_identity` | Explicit enum scoped identity and signed-character range handling |
| v7 | `_verified_forward_kinds` | Source-qualified forward DIE kind evidence |

See the [fresh validator](../../workbench/elf_dwarf_metadata.py) and [native writer](../../workbench/elf_dwarf_writer.py). Their registry contains the exact seven pairs. The schema label is an admission contract, not a declaration that all DWARF 4 features are supported.

## Envelope and source pin

| Key | Shape and requirement |
| --- | --- |
| `schema`, `profile` | Exact matching strings from the registry |
| `source` | Required object with the nine fields below; no extra fields |
| `units` | Array of at most 256 records, default empty |
| `types` | Array of at most 100,000 records, default empty |
| `functions`, `publics` | Arrays of at most 262,144 records each, default empty |

`source` contains `sha256` (whole-file digest), `file_size` (bytes), `elf_class` (32), `endianness` (`little`), `elf_type` (3/ET_DYN), `machine` (40/EM_ARM), `abi_flags` (actual flags), `section_header_sha256` and `program_header_sha256` (raw table digests). Values and value types must match the inspected source. The JSON file loader limits metadata to 32 MiB, rejects duplicate keys, nonfinite constants and malformed JSON. These file-size limits belong to the file loader; passing a Python object directly is not equivalent to loading a bounded file.

Each collection has its own identity namespace. An ID is a nonempty string of at most 160 characters without whitespace; duplicates in a collection are rejected. `units` rows contain `id` and `name` only. Their names label metadata grouping, not reconstructed original file paths. Ordinary fresh names use the validator's nonblank 255-character rule and exclude ASCII control characters below 0x20. Evidence is a nonempty list of nonblank strings, each at most 512 characters; satisfying the shape does not establish truth. Boolean fields are booleans, not integer substitutes. Sizes and offsets use integer byte counts unless explicitly identified as bit positions.

## Types

Common fields are `id`, `kind`, `state`, `evidence` and conditional `name`. Native and enum definitions require a name. The three states have different payload rules:

| State | Meaning |
| --- | --- |
| `RETAIN_COMPLETE` | Emit a supported definition; payload depends on kind |
| `EMIT_TRUE_EMPTY_FORWARD` | Emit only a named struct/class/union/enum declaration; no size, members, bases or underlying layout; v7 also requires `forward_kind_evidence` |
| `HOLD` | Do not emit a type; optional `hold_reason`; no complete payload |

| Complete kind | Payload fields and constraints |
| --- | --- |
| `base` | `size` (1, 2, 4 or 8), `encoding` (`signed`, `unsigned`, `float`, `boolean`, `char`; v3 adds `signed_char`, `unsigned_char`, each one byte) |
| `enum` | `size`, `underlying` (base type ID of same size), nonempty `enumerators` with unique `name` and integer `value`; v6 requires boolean `enum_class`; values checked against underlying signedness and width |
| `struct`, `class`, `union` | Positive `size`, `layout_evidence: SOURCE_VERIFIED`, `fields` array; v2 adds `bases` for struct/class; v5 adds optional `vfptr` on struct/class |
| `pointer`, `reference` | `size: 4`, `target` type ID; true incomplete targets permitted, held targets rejected |
| `array` | `size`, `element` type ID, positive `count`; size equals element size times count |
| `typedef` | `size`, `target` with matching size |
| `const` | v4 onward; `size`, `target` with matching size; fresh contract restricts target to struct/class |

Sizes of complete definitions are positive and at most 0x7fffffff. By-value dependencies require complete types and cannot form cycles; pointer/reference edges permit forward identities and break storage recursion. This validator checks bounded layout consistency; it does not infer unknown offsets, certify ABI or prove every byte is a named field.

### Aggregate geometry

A field has `name`, `type`, `offset`, `evidence`, plus required `access` from v2 (`public`, `protected`, `private`). Type references must resolve to admissible storage. Ordinary field intervals must fit the owner and not overlap other fields, bases or an asserted vptr; ordinary union fields begin at offset zero and may overlap. Empty field arrays are possible; they do not prove an original class is empty.

A v2 base has `type`, `offset`, `access`, `virtual: false`, `evidence`. Up to eight direct bases, each a distinct complete class/struct type. Base ranges must fit and cannot overlap. Virtual inheritance, inferred access and reused tail padding are not supported by this fresh contract.

A v3 bitfield adds both `bit_size` (positive width) and `data_bit_offset` (absolute bit position within owner) to a normal field. `offset` denotes its aligned storage-unit start. Storage must be an admitted integer base of 1, 2 or 4 bytes; width must fit storage, unit must fit owner and occupied bits cannot overlap. Separate nonoverlapping bitfields may share a storage unit. Union bitfields and packed unaligned storage are not supported here. Do not apply reconstructed-profile extensions to these fresh rows.

A v5 `vfptr` object contains `offset`, `size: 4`, `evidence`. It must be aligned, in bounds and nonoverlapping with base/field storage. This is audited layout evidence, not an instruction to fabricate a typed vptr member.

## Functions and symbols

A retained function has `id`, `state`, `unit` (existing unit ID), `name`, `return_type` (type ID or null for void), `parameters` (array of objects containing `type` and optional `name`), and `evidence`. A definition requires `symbol`; a declaration-only record sets `declaration_only: true` and must omit `symbol`. Optional `owner` refers to a struct/class. From v4 an owner requires a `method` object. `HOLD` functions require evidence but bypass normal definition admission; a function cannot use the empty-forward state.

The `method` object has `kind` (`instance` or `static`), `const` (boolean), `access`, `evidence`. An instance requires `this_type` identifying a complete four-byte pointer to its owner, or a pointer to a matching const owner for const methods. A static method has `const: false` and no `this_type`. The fresh v4+ method owner must be complete. Repeated owner/name/kind/const/parameter-type signatures are rejected. The v5 method may specify `virtuality: virtual`, `vtable_slot` (integer 0–1024), `slot_evidence`. Virtual slots require an instance method, unique slot in its owner, a verified vptr and no base list. These are bounded introducing-slot declarations, not complete VMT recovery. Nonvirtual methods must omit slot fields.

A symbol reference has `table`, `index`, `raw_value`, `name`. For the ordinary fresh profile the table is `.dynsym` or `.symtab`; the nonnegative physical index and exact name/value must match a defined symbol. Function definitions require STT_FUNC, executable section geometry and a nonzero in-bounds code range. Raw Thumb symbol value and normalized code address are distinct. A public row contains `id`, `symbol`, `evidence`, selecting a defined function or object. One physical identity may have one public and one typed function row, but duplicate public or duplicate typed claims are rejected.

## Admission and generation example

From the repository root:

```python
from pathlib import Path
from workbench import elf_dwarf_metadata as meta
from workbench import elf_dwarf_writer as writer

root = Path('tests/fixtures/elf_arm32')
source = root / 'fixture.stripped.so'
document = meta.load_document(root / 'elf_dwarf_metadata.json')
report = meta.preflight(document, source)
assert report['status'] == 'READY_WITH_HELDS'
assert not report['issues']
blob, result = writer.build(document, source)
assert result['held_types_not_emitted'] == ['t_held_virtual']
assert blob.startswith(b'\x7fELF')
```

The original fixture is a partial compiler-backed catalog; its withheld and forward rows are intentional. The preflight status is `REJECTED`, `READY_WITH_HELDS`, `PREFLIGHT_VALID` or `VALID_EMPTY_OR_PARTIAL_CATALOG`. Reports include issues (up to 500), canonical metadata/source digests, counts, complete/forward/held IDs and physical symbol crosswalks. The historical `writer_available: false` is a preflight report field, not evidence that the separate writer does not exist. The writer rejects preflight issues; it can emit an admitted partial catalog with holds excluded. It returns bytes and a report including companion digest/size, profile, counts and hold IDs. Fresh output has no implicit build-id/debuglink attachment; use explicit association. No inferred source lines or local variables are added.

The [contract tests](../../tests/test_dwarf_fresh_contracts.py) exercise all seven profile pairs and the six version boundaries. Added layout and method declarations are explicitly hypothetical examples, not claims about the source ELF. The v7 example corrects the forward kind to `struct` from the bundled C++ source. A valid sample at each profile does not certify every possible record shape or high-capacity limit.

## Recovered ELF symbol catalogs

See the [recovered validator](../../workbench/elf_recovered_symbols.py) and [capacity loader](../../workbench/elf_capacity.py). This is separate from fresh DWARF admission; it validates caller-supplied symbol identities, not discovered symbols, and writes nothing.

| Schema | Profile | Recovered row limit | File loader limit |
| --- | --- | ---: | ---: |
| `workbench.elf_recovered_symbols.v1` | `elf32_arm_eabi5_link_time_symbols` | 32,768 | 32 MiB |
| `workbench.elf_recovered_symbols.v2` | `elf32_arm_eabi5_link_time_symbols_large` | 262,144 | 256 MiB |

The large profile is opt-in and does not change symbol semantics. The exact root fields are `schema`, `profile`, `address_space: elf_link_time_va`, `source` (same nine keys, exact inspected values), `recovered` (array). Each recovered row has exactly these eleven fields:

| Field | Contract |
| --- | --- |
| `id` | Unique `recovered:`-prefixed nonempty suffix; no whitespace; at most 160 UTF-8 bytes |
| `name` | Nonblank lossless UTF-8, max 4096 bytes; no ASCII control characters or DEL |
| `kind` | `function` or `object` |
| `section_index` | Positive actual allocated section index |
| `address` | Normalized unsigned 32-bit link-time virtual address |
| `raw_value` | Unsigned 32-bit ELF symbol value |
| `isa` | `arm`, `thumb` for functions, `data` for objects |
| `size` | Positive unsigned 32-bit extent or null for unknown |
| `binding` | Integer 0, 1 or 2 (local, global, weak) |
| `visibility` | Integer 0–3 (default, internal, hidden, protected) |
| `evidence` | 1–32 nonblank strings, each at most 512 UTF-8 bytes; no controls/DEL |

ARM function addresses and known sizes align to four bytes; Thumb to two. The raw Thumb value sets bit zero; other raw values equal the normalized address. Unknown extent reserves only a point for collision checks and does not establish a typed range. Sections must be mapped uniquely inside a PT_LOAD segment with consistent file offsets and allocation. Functions require executable file-backed storage; objects require supported non-executable PROGBITS/NOBITS storage, with NOBITS outside the file-backed range. Overlapping allocated sections, ambiguous loads, TLS storage, overflow, and recovered overlaps with original or other recovered ranges are rejected. Aliases and extent supplements belong to the separate reconstructed envelope. Original physical identities are retained individually as `original:<table-section-index>:<symbol-index>`, including aliases, undefined rows and raw record bytes, subject to original count/name budgets (262,144 records; 4096 bytes per name; 32 MiB total original name bytes).

```python
from pathlib import Path
from workbench import elf_recovered_symbols as recovered

root = Path('tests/fixtures/elf_arm32_recovered')
document = recovered.load_document(root / 'recovered.json')
report = recovered.preflight(document, root / 'witness.stripped.so')
assert report['status'] == 'READY_FOR_R02_SYMBOL_EMISSION'
assert report['counts']['recovered_admitted'] == 4
```

On row rejection the returned admitted recovered list is empty; an early envelope rejection also returns no originals. On success the crosswalk includes section/segment identity, file offset (null for NOBITS), origin, source digest, name bytes, extent status and range end. The report does not authorize runtime rebasing or certify supplied evidence. Both variants are exercised by the tests above, including the low-bit Thumb rejection. No large-scale capacity claim is made by this four-row example.
