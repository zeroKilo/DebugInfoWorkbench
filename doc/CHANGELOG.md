# Changelog

## 25.285.489 — stable (2026-12-22; WBCR-4 module-procedure `this` local for IDA typing)

- WBCR-4: `Editor.associate_verified_procedure(..., this_register=None, this_offset=None)` — for a newly authored non-static member `LF_MFUNCTION`, a caller-supplied verified `this` location (MSVC x64 zero-argument control: register 0x14f = RSP, offset 8; `this_offset` defaults to 0) inserts an `S_REGREL32` `this` child before the module procedure's `S_END` with the `LF_MFUNCTION` this type (payload offset 8). Without `this_register` the previous type-slot-only behavior is unchanged. Already-typed module procedures still cannot be re-typed.
- Offset fixups: insertion shifts following scope `pParent`/`pEnd`/`pNext` references (S_GPROC32/S_LPROC32, S_BLOCK32, S_SEPCODE, S_INLINESITE/S_INLINESITE2, S_THUNK32 incl. pNext), the same module's `S_PROCREF`/`S_LPROCREF` module offsets (scoped by one-based imod) and that module's DBI `cbSyms`; `Editor.save()` writes the module stream, the global symbol stream and DBI (stream 3).
- Public helpers: `workbench.module_symbols.insert_this_local`, `adjust_procref_module_offsets(symbols, inserted_at, delta, *, module_index=None)` and `adjust_dbi_module_cbuf_syms` (API inventory 498 → 501; CodeView.md sections 22 → 25; S_LPROCREF kind 0x1127, module scoping, inline-site/thunk scope fixups).
- Validation: `validate_type_candidate` / `validate_procedure_candidate` module_links path recomputes the authorized this-local insertion byte-exactly from the recorded `this_local` descriptor (module stream, S_PROCREF module offsets, DBI cbSyms); unauthorized insertions/descriptors are rejected. tests/test_module_this_local_insert.py (4), tests/test_module_this_local_editor.py (5).
- LLVM 19.1.7 readback (llvm-pdbutil dump --all): rc 0, no diagnostics on the Editor-path fixture candidate (3 `S_REGREL32` `this`, type WbThisOwner*, RSP offset 8) and on the W37 candidate built with the public helpers (1 new `S_REGREL32` `this` at 101204, type 0x3261 const UActorComponent*, RSP offset 8; still 4,756 procedure references). IDA 7.7 SP1 (`idat64 -A -Opdb:pdbida`) confirmed that W37 candidate: `get_type(0x141E5CA70) = 'bool __fastcall(UActorComponent *this)'` and Hex-Rays `UActorComponent::NeedsLoadForClient(UActorComponent *this)`; the earlier prototype run gave the same result (the synthetic Editor-path fixture was not imported into IDA).
- Tests: Windows 2,258 passed + 4 environment skips + 31 subtests (Python 3.12.14); 2,262 passed, 0 skipped, 31 subtests on Linux as the unprivileged nobody user (Python 3.13.5, WSL2 Debian). Hosted CI green: Python 3.10 + 3.13 (2026-12-23).
- Held: existing already-typed module procedures (e.g. W37 stage-1 as-is) cannot be re-typed through the Editor hook — rebuild from the untyped stage or use the public raw helpers; register/offset and this type are caller-supplied evidence; no S_FRAMEPROC writer; no combined public-procedure-batch path with this-local; IDA import is a consumer check (W37 public-helper candidate confirmed, synthetic Editor-path fixture not imported).

## 24.284.488 — stable (2026-12-22; WBCR-3 same-layout vfptr repair)

- WBCR-3: `assess_type_repair_batch` / `apply_type_repair_batch` replace_complete rows may set `same_layout_vfptr_repair=True` to admit a same-size, same-layout native vfptr repair on a root UDT with by-value (even nested) descendants. `repair.dependency_users(..., allow_nested_by_value=True)` skips the nested hold only for that flag; the new field list must be the old layout (name/offset/type/attributes, bases included) minus exactly one LF_MEMBER pointer field, plus ≥1 LF_VFUNCTAB (pointer→VTSHAPE) and ≥1 LF_ONEMETHOD; the only gap must equal that pointer field span; introducing-virtual slot offsets must be in [0, count*8). Layout-changing nested replacement remains held; without the flag the old nested hold stays.
- Docs: Types.md assess_type_repair_batch text (flag semantics), EDIT_LIMITATIONS note. Tests: tests/test_edit_same_layout_vfptr_repair.py (6). LLVM 19.1.7 readback clean (RootX LF_VFUNCTAB + LF_ONEMETHOD). Held: layout-changing nested replacement, no dedicated replace_vfptr_with_native_vtable helper, IDA acceptance external. Hosted CI pending (since 2026-12-22).

## 23.283.487 — stable (2026-12-22; WBCR-2 compiler-native vtable shape and virtual-method records)

- WBCR-2: `Editor.add_vtshape(slots)` LF_VTSHAPE (0x000a) constructor from generic slot kinds (0 near, 1 far, 2 near32, 3 far32, 4 unused, 5 near64; int count = that many near64 slots), packed two descriptors per byte, first slot in the high nibble. `add_pointer()` now accepts an LF_VTSHAPE referent (pointer→VTSHAPE).
- WBCR-2: new frozen declaration `editing.VirtualMethod(name, signature, slot_offset=None, attributes=None)` writing LF_ONEMETHOD (0x1511) field-list entries: existing LF_MFUNCTION signature, attribute mask (access bits 0-1, mprop bits 2-4, extra bits 5-9; mprop 7 rejected), signed 32-bit vbaseoff/slot_offset emitted only for introducing virtuals (mprop 4 or 6). None attributes picks 0x7 public virtual, or 0x13 public introducing virtual when slot_offset is given. Non-instance like VFuncTab; composes with LF_VFUNCTAB, LF_VTSHAPE and data fields in one UDT.
- Docs: Types.md sections (Editor.add_vtshape, VirtualMethod), DATA_STRUCTURES row (fields 223 → 227), API inventory 496 → 498, construction fragments 32 → 34; EDIT_LIMITATIONS note. Tests: tests/test_edit_vtshape_onemethod.py (7): VTSHAPE roundtrip, pointer→VTSHAPE, composition readback, attribute variants, negatives (non-LF_MFUNCTION signature, bad mask, slot_offset rules, duplicate). LLVM 19.1.7 readback clean. Held: IDA acceptance external; caller supplies slot/attribute evidence; no auto vtable discovery/RTTI. Hosted CI green: Python 3.10 + 3.13 (2026-12-22).

## 22.281.485 — stable (2026-12-22; WBCR-1 LF_VFUNCTAB field-list member writer)

- WBCR-1: `editing.VFuncTab(pointer_type)` accepted in `Editor.add_structure` / `complete_forward` fields. Emits the non-instance LF_VFUNCTAB leaf (0x1409, reserved 0, caller-supplied LF_POINTER TypeIndex) whose referent is a complete struct/class (e.g. a caller-authored slot UDT) or an LF_VTSHAPE. At most one per field list; unions reject it; no offset and no layout span. Docs: Types.md section, DATA_STRUCTURES row, API inventory 495 → 496. Tests: tests/test_edit_vfunctab.py (6). Typed vftable address-point symbol via canonical data_symbols: S_GDATA32 with the pointer TypeIndex (e.g. `??_7ExampleClass@@6B@`, type ExampleClassVTable*, addr 0001:0040) added on the vfunctab candidate after Editor.save (test test_typed_vftable_address_point_symbol). LLVM 19.1.7 readback clean. Still held: S_PUB32 public composition in the same plan, corpus qualification of data_symbols on real PDBs; IDA acceptance untested. Hosted CI green: Python 3.10 + 3.13 (2026-12-22).

## 21.280.484 — stable (2026-12-21; module audit closure, continued field-list edits, data-symbol phase 2)

- MSVC module-procedure audit closure (read-only): S_SEPCODE, S_INLINESITE/S_INLINESITE2 with S_INLINESITE_END, S_THUNK32; C13 coverage rule (wider line blocks, 42 no-line special members); 0xf6 signature 1, 0xf7 CROSSSCOPEIMPORTS, 0xf8 CROSSSCOPEEXPORTS; sparse first-start TPI read-only; decode_type readonly_profile. Modules 2 → 60/62 accepted_read_only; 2 zlib STREAM_ROLE held.
- Continuation phase 2: editing an existing compiler-continued field list — chain pins, per-fragment rebuild in place, independent chain oracle; dense-x86 0x1009→0x1008 edit saved + LLVM readback clean; growth past 65,536 bytes — a single-record field list grown by one member splits into an LF_INDEX chain (468×128-name struct: 0x100C→0x100E, LLVM readback clean). Continued growth of an already-continued owner remains held; growth fragments may compose with additions/completions.
- Data-symbol phase 2 (partial): kinds S_LDATA32/S_GTHREAD32 in addition to S_GDATA32, own data_symbol_rows budget, composition with TPI-only edits, DBI section-map address bounds, address-reuse observations. Composition with publics/procedure remains held.
- Still held: P02b growth, P04 publics/procedure composition, and the V20 holds (by-value nested UDTs, unions, bitfields, VMT, non-GDATA data semantics). Hosted CI green: Python 3.10 + 3.13 (2026-12-22).

## 20.277.481 — stable (2026-12-21; producer closure, continuation writing, derived-type members and data symbols)

- PSI name hash: COFF 8-byte short-name strlen quirk accepted read-only (LLD hashes BulkPublic::Name via strlen; the hash reads the following COFF Value bytes, recovered from DBI section contributions). Public append: 54 → 58/62.
- PSI thunk/section map layout accepted read-only (nThunks thunk map + SO section map; every thunk target maps to a public address). Public append: 58 → 62/62; the 8 new pairs saved and LLVM-verified.
- Module-procedure audit partial: GSI canonical→producer fallback, non-empty global-refs trailer, 0xf6 inlinee-lines shape; solo x86/x64 accepted (2/62), MSVC held.
- PDB-EDIT-010: LF_INDEX continuation writing for canonical additions >65,536 bytes (greedy fragments: 65524 + 8-byte LF_INDEX, final up to 65532), independent oracle and member inventory follow the chain. Completions remain single-record; existing-list edits/growth still held.
- PDB-EDIT-005 first slice: structure members may reference existing TPI LF_POINTER/LF_ARRAY/LF_MODIFIER records (record-derived width/alignment, geometry at plan time).
- PDB-EDIT-004 first slice: a data_symbols declaration adds S_GDATA32 records to the shared symbol stream and rebuilds the GSI canonically over every indexed global family (gsi.rebuild_indexed); existing-name collisions and unknown type indices rejected; LLVM readback clean.
- Held: MSVC module audit, continuation edits/growth, by-value nested UDTs/unions/bitfields/VMT. Hosted CI green: Python 3.10 + 3.13 (2026-12-21).

## 19.271.475 — stable (2026-12-21; sparse-layout public editing and documentation standards)

- Documentation standards and definitions: two-audience rules (beginner human path; AI contract layer), status vocabulary, status-wording table and a release wording checklist; automated doc-standards checker enforced by pytest. Current stale wording corrected (hosted CI green, release-candidate leftovers).
- GSI read-only qualification of the local global-symbol families: S_LDATA32, S_GTHREAD32 and S_LPROCREF accepted (previous 0x1125/0x1108/0x1107/0x110d set); the GSI record reference count is accepted as written by the compiler. 62/62 pairs, 128,803 indexed entries, families equal LLVM `--globals` counts.
- MSVC public append on the first-start sparse layout: public-only edits may read the sparse TPI layout; the producer-component audit accepts the `8KiB-first-start` scheme read-only (TPI alignment 4, IPI alignment 2 for 18-byte records). 54/58 MSVC pairs validated, saved and LLVM-verified.
- Mixed isolated-structure addition + public editing on the same 54 pairs (TPI tail unchanged, public path unchanged).
- Still held: 4 libcrypto_3/libssl_3 MSVC pairs (PSI thunk/section layout), the zlib/solo public path, module-procedure audit on the MSVC GSI layout, and field-list continuation writing. Hosted CI green: Python 3.10 + 3.13 (2026-12-20).

## 18.267.470 — stable (2026-12-20; strict MSVC image binding and real-world qualification)

- Strict 12-slot DBI debug-header image binding for MSVC PDBs (x86 slots 0, 5, 9; x64 slot 5): fixed machine-specific roles, an unused final slot, non-aliased referenced streams and the frame-zero absolute descriptor, with zero-segment and absolute-segment coordinates reported held outside ordinary address conversion.
- Configurable per-editor resource budgets (28 parameters) with positive-integer validation and candidate-size guards.
- Content-based producer admission: automatic packed-PSI detection, existing same-address (ICF) aliases and section-zero public preservation with stream-role protection.
- Optional PE/PDB binding (`pe=`, `expected_pe_sha256`) with exact identity, section-header and coordinate checks.
- Large-scale public editing: 103,441-public transactions and a 130.40 MiB source; save preparation reduced 10.16 s to 6.98 s.
- Procedure batches and pinned reassignment on x86 and x64, combined public+procedure transactions, and a read-only module-procedure audit.
- Wide inline numerics and editing at the exact 65,536-byte field-list boundary; field-list continuation reading preserved.
- Real-world MSVC corpus qualification: CPython 3.12.8 (29 x86 + 29 x64) and zlib 1.3.1 Clang/LLD builds (62 PE/PDB pairs); isolated structure additions reproduced on all 58 MSVC files; 1,109 sparse index entries verified with LLVM.
- 2,200 regression tests and 31 subtests, green as an unprivileged user on Linux (Python 3.13.5) and on Windows (Python 3.12.14); native qualification reproduced with LLVM 19.1.7 on both platforms. Hosted CI green: Python 3.10 + 3.13 (2026-12-20).

## 17.251.447 — release candidate (unified existing-PDB editing)

- Add `ctx.pdb.edit()` with one source-pinned metadata envelope, incremental staging, read-only validation and atomic publication. The former low-level service is now `ctx.pdb.edit_types()`.
- Consolidate bounded fixed-size changes, dependency-aware resizing, scalar/enum additions, forward completion, public additions and direct procedure assignments. Retain all documented producer and geometry restrictions.
- Move historical metadata migration and four exact fixture bridges into developer tooling, preserving their regression witnesses. Retain the native-unqualified GW11 fixture path explicitly.
- Maintain a [limitations register](guides/pdb/EDIT_LIMITATIONS.md) for subsequent development. CLI protocol API_VERSION remains 1.

## 16.250.446 — stable (accepted 2026-12-15; generic infrastructure and cleanup)

- Relocate root documentation and manifests; repair deterministic release verification and packaging from clean Git exports.
- Share iterative dependency algorithms and permit distinct case-sensitive C++ type identities.
- Share strict metadata transport, immutable transactional storage, streaming revisions, and atomic publication across PDB and DWARF.
- Align validation, save and resource reports; improve dependency-cycle and held-row diagnostics.
- Automatically derive supported GNU Build-ID associations; add `tools/verify_native.py` for independent native checks.
- Remove the unavailable Blueprint API, duplicate retired documentation and historical ELF/DWARF diagnostic prefixes.
- Share the implementation of three same-size PDB member editing operations, retaining operation-specific checks.
- Support independent x86 function public symbols without fabricated signatures. Existing typed x86 limits remain.
- CLI protocol API_VERSION remains 1. See [current qualification](release/PUBLIC_TEST_RESULTS.md) for verified scope.

## 15.249.445 — release candidate (unified DWARF generation)

- One canonical source-pinned DWARF model, unified semantic admission, domain-separated DIE identities, native DWARF4 lowering and shared ELF packaging.
- Public `ctx.elf.create()` lifecycle: fragments, incremental ingestion, snapshots, refinement, validation and atomic save. Existing ELF readers remain available; historical generation methods and schema/profile gates are retired.
- Preserve physical ELF symbol identities, independently evidenced extents, ARM/Thumb values, verified Build-ID, scoped types, templates, typed entries and bounded virtual-table layouts.
- Qualify 32,768 and 262,144 recovered-symbol capacities and compiler-backed ARM32 fixtures. See [current qualification](schemas/QUALIFICATION.md) for results and limits.
- Consolidate the API and metadata references. CLI runner API_VERSION remains 1. The maintainer reported hosted CI passing on 2026-12-15; formal stable promotion is separate.

## 14.248.444 — stable (accepted 2026-12-14; unified PDB generation)

- One in-memory source-pinned model, one input schema and one shared native x86/x64 generation implementation; independent native output qualification within the documented scope.
- Incremental staging, explicit refinement, saved-file validation, optional typed-address/ABI companion and isolated historical migration.
- Retire historical fresh-generation builders, graph authoring interfaces and their schema ladders. This is an intentional API change; use the [migration guide](schemas/PDB_MIGRATION.md), not a runtime fallback.
- New public [generation tutorial](tutorials/PDB_GENERATION.md) and [metadata reference](schemas/PDB_METADATA.md). Existing-PDB editing and ELF/DWARF generation remain separate.
- Local qualification includes 40,000 addressed functions, 12,000 connected structures, 40,000 IPI items, and 2,000 named parameters; the maintainer reported Python 3.10 and 3.13 CI passing on the original candidate. The final documentation revision was explicitly promoted on 2026-12-14.

- Consolidate the duplicate API signature and behavior trees into one alphabetical category reference per API family; keep machine-readable discovery and executable examples. Runtime bytes unchanged.

## 13.247.443 — stable (accepted 2026-12-10)

- Correct bounded line-free procedure-association module framing, preserving modern global-reference trailers and validating saved records.
- Complete the inventoried API and metadata references and their executable regression examples.
- Adopt the repository-local single-blank-line convention between adjacent function definitions.
- Preserve the original stable baseline and disclose historical malformed PDB controls; no expanded line-data or nonempty-reference writer support is claimed.

## 13.246.442 — public source edition

- Read-only ASLR address and direct section-mapping validation for PE32 and PE32+.
- Correct CodeView TPI name hashing for newly authored records and integrated verifiers.
- Bounded constructor, aggregate-return, variadic and callable signatures; qualified void pointers and opaque enum parameters.
- Scoped data and typed-address companions, read-only nested type declarations, x86 PE/PDB and ARM32 ELF/DWARF support.

Each capability is subject to its metadata profile and documented limitations. The public edition does not include the optional engine-package reader. See [test results](release/PUBLIC_TEST_RESULTS.md) for the verification scope.

### Documentation update

Public-facing guides clarify current contracts, remove obsolete preparation instructions and retain relevant historical format notes. No runtime or CLI changes.

### Development candidates (not stable)

P08A corrects bounded line-free association module framing. P08B applies compact one-blank-line spacing, synchronizes source references and adds a spacing regression gate; no runtime behavior change is intended relative to P08A. See [qualification record](schemas/QUALIFICATION.md).
