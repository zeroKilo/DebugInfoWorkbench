# DebugInfo Workbench — Known limitations and development backlog

Historical table: V17 P09 release candidate, 2026-12-15. V18 development status is appended below; current accepted baseline 25.285.489 STABLE (immutable 24.284.488).

This is an initial consolidated register of open limitations identified in the V17 plan, disposition reports, public qualification notes, current public-append source and P07D qualification. It is not an exhaustive audit of every API or historical release. IDs are proposed stable tracking identifiers. Priority/order and future version assignment are proposals, not approved scope. Existing qualified legacy functionality must be preserved until equivalent coverage exists. An implementation limit is not a format limit. Evidence-backed rejection of unsupported inputs is intentional; expand admission only with independent verification. No runtime or accepted checkpoint is changed by this register.

## Existing-PDB editing

| ID | Open limitation | Current status / evidence | Proposed closure requirement |
|---|---|---|---|
| PDB-EDIT-001 | Public append limited to SYNTHETIC_CANONICAL_PSI_V1 | P07C; only bounded synthetic packed GSI/PSI/DBI geometry; 1 MiB source, <=32 old publics, <=64 old symbol records, <=16 additions, printable ASCII names 1–128 chars, flags 0–3, existing nonzero segment slots; no independent PE mapping | Qualify real MSVC and LLVM producer files, section/address evidence, alternate index geometries, correct name/flag handling, large workloads and independent PSI/GSI/stream comparison. Replace synthetic-only gate for proven cases. |
| PDB-EDIT-002 | Direct existing procedure type assignment scope (partially resolved) | P07D integrated one original zero slot in a packed S_GPROC32/S_LPROC32 record, x64 DBI machine only; exact record and source pins, builtin C-near signature, <=16 parameters; 12 legacy byte-parity cases and two mixed type cases, independent LLVM full and explicit GSI record readbacks. No reassignment of an already typed record, multiple procedure rows, richer signatures, or module associations. | Qualify batch assignment, additional producer/framing and architecture profiles, richer signatures and explicitly pinned reassignment separately. Public composition tracked by PDB-EDIT-016. |
| PDB-EDIT-003 | Module procedure and C13/DBI editing | Specialized existing paths; module, IPI and producer restrictions; no general cross-stream writer | Qualify producer/module records and reference changes; retain old paths until parity. |
| PDB-EDIT-004 | Existing global/static data symbol additions or changes | No general existing-PDB integration writer identified; fresh generation is separate | Qualify typed data record insertion/updates and addresses, GSI and related index/stream effects. |
| PDB-EDIT-005 | Complex new types | Unified additions are contiguous scalar structures and integral enums; legacy batch/typed/VMT paths are broader | Integrate dependency-ordered UDTs, pointers, arrays, bases, unions, bitfields, VMT signatures and supported reference types with parity. |
| PDB-EDIT-006 | Forward completion restrictions | P07B supports canonical empty class/struct/enum forms; holds by-value/array/member-pointer paths, unknown leaves, ambiguous names, union and complex geometry | Extend exact inbound and identity evidence; preserve existing unique names, enum base and native indices; qualify complex cases independently. |
| PDB-EDIT-007 | Resizing and fixed editing geometry | P06C: one scalar-tail growth root, contiguous naturally aligned layouts, same original/final alignment; no shrink, padding, pointer-containing affected layout, complex storage or dependent-owner fixed edits | Prove explicit layouts for additional geometry and multiple roots; exercise mixed edits and negative cases. |
| PDB-EDIT-008 | Legacy forward-index and alignment-changing growth parity | P06C disposition: explicit child-forward mapping and some pointer-only admission paths remain legacy; alignment-changing legacy leaf confirmed with LLVM | Replay preserved legacy profiles and qualify matching explicit evidence and layout checks. |
| PDB-EDIT-009 | General pointer retarget / field-slot retarget | Specialized pointer and member-type operations retained | Integrate exact record-slot and reference evidence and independent differential parity. |
| PDB-EDIT-010 | Field-list continuation and large native records | Deferred; unsupported continuation paths and record overflow remain held | Qualify continuation decoding/writing, references, hash/sparse offsets, large structures and malformed controls. |
| PDB-EDIT-011 | Unknown/partial records and incomplete dependency closure | TPI observations not complete IPI/symbol/producer/ABI closure; name-only aliases unproven | Extend parsers and cross-stream evidence, keep unresolved paths held, verify no unrelated changes. |
| PDB-EDIT-012 | Namespace replacement / format-only operations | Distinct legacy paths retained | Review separately; preserve supported bijective replacement and format-only semantics, do not imply arbitrary relocation. |
| PDB-EDIT-013 | Legacy fixture-specific bridges and public lifecycle | P08C: canonical lifecycle and offline historical migration; GW08, GW09, GW10 and GW12 moved to developer verification with exact P08B parity; GW11 retained pending PDB-EDIT-017. Broader specialized paths remain. | Preserve specialized capabilities lacking parity; retire remaining exact fixture bridge after qualification and audit. |
| PDB-EDIT-014 | Fixed edit and addition resource budgets | 256 fixed rows, 256 growth owners, 100000 TPI records, 256 MiB source, 2 MiB combined snapshot; 64 additions, 32 fields/enum values each; completion limit 64 (maximum not separately exercised); operation-specific limits apply | Profile scaling; distinguish format limits from configurable resource ceilings; positive and negative capacity tests. |
| PDB-EDIT-015 | Legacy hashless UDT decorated-name loss | New P07B completion preserves decorated names; old Editor path not changed | Retire or correct affected legacy path when qualified replacement is available; preserve witnesses. |
| PDB-EDIT-016 | Direct procedure and public append composition | P07D reproducible hold: the synthetic direct-record source is rejected by public append with `PUBLIC_APPEND_WRITE_PRODUCER_COMPONENT_HOLD`; the combined v5 draft rejects staging both operations with `PDB_EDIT_COMBINED_PUBLIC_PROCEDURE_COMPOSITION_HELD` and preserves its prior revision. | Qualify shared producer admission and independently prove exact prefix except pinned four-byte slots, appended publics, and rebuilt PSI while preserving GSI, DBI, unaffected records and all other streams. Keep standalone paths intact until qualified. |
| PDB-EDIT-017 | Historical GW11 invalid native source/candidate | Exact V6.146.271 source and candidate reproduce the internal enum + member-method oracle; LLVM 19.1.7 full readback rejects both with `Expected string buffer size`. P08C retains the fixture-limited path; not native-qualified. | Diagnose malformed native string/module stream geometry, qualify an independently generated valid witness, compare enum and method semantics, and retire the exact fixture bridge without discarding specialized method functionality. |

## Fresh generation, architecture and shared tooling

| ID | Open limitation | Current status / evidence | Proposed closure requirement |
|---|---|---|---|
| PDB-GEN-001 | Higher x86 typed-function capacity | Deferred in V17 roadmap | Large independent native readbacks and scaling/limit tests. |
| PDB-GEN-002 | x86 data and multiple modules | Deferred; broader x86 data/non-function/ABI and detached x86 profiles not admitted in current qualification notes | Qualify address and type bindings, DBI/module layout, GSI/PSI and independent LLVM readback. |
| DWARF-001 | Multiple compilation units | Deferred in V17 roadmap | Qualify cross-unit references, per-unit identities and layout, native LLVM/GNU verification. |
| DWARF-002 | Refinement history | Deferred in V17 roadmap | Qualify explicit evidence-backed revision/refinement semantics and deterministic replay. |
| ELF-001 | ELF64 and AArch64 | Deferred in V17 roadmap | Add architecture-aware readers/writers and independent compiler-backed ABI fixtures, LLVM/GNU readback. Review x86-64 ELF separately. |
| CORE-001 | Configurable resource budgets | Deferred in V17 roadmap; existing bounded operation-specific limits | Centralize configurable budgets where appropriate, preserve structural format limits, benchmark resource use and test rejection/rollback. |
| CORE-002 | Concurrent filesystem mutation | Source/revision/candidate pins currently scoped to single-process workflow, not arbitrary concurrent filesystem guarantees | Define concurrency contract; test source/output races and safe publication without weakening existing checks. |

## Tracking rules (proposed)

- Record new limitations with a stable ID, precise scope, source/checkpoint, status, reproduction or evidence, and measurable closure criteria.
- Classify as missing capability, resource limit, producer restriction, legacy parity gap, defect, or qualification gap. Distinguish temporary test bounds from native format limits.
- Update the register at each verified checkpoint; do not mark an item resolved merely because it was consolidated or a test fixture passed. Narrow the item if only a subset is qualified.
- P07 and P08 are complete within their bounded scope; P09 qualifies the release candidate. All remaining entries are deferred candidates; review priorities before assigning them to V18+.
- Preserve three newest verified iterations per family, immutable accepted baselines and required dependency metadata. Keep pinned reproductions for closed defects and retained specialized paths.

## Current status

P08C retains a canonical-only combined runtime and moves four exact fixture bridges offline; GW11 remains limited and native-unqualified. No native admission widening. Historical migration is explicitly offline. See the [editing contract](../../schemas/PDB_EDIT_DRAFT.md). Legacy specialized APIs remain pending parity review.


## V18 P02B development update

The canonical editor now accepts 28 immutable per-editor resource options (see the [execution resource policy](../../schemas/PDB_EDIT_DRAFT.md#execution-resource-policy)). PDB-EDIT-001, PDB-EDIT-002, PDB-EDIT-014 and CORE-001 have partial resource-policy progress, not unrestricted producer or capacity support. Local native witnesses cover 17 added public symbols, 65 type additions, 65 forward completions, 257 resize owners, 17 direct procedure parameters and 9 evidence references, and 468 fields within one native field-list record. The original producer restrictions, inline numeric representation, single field-list framing, single untyped direct slot and public/procedure composition hold remain. Four larger compiler PDBs have only passed read-only preparation with explicit budgets. Separate archive transport limits and post-construction graph/physical candidate checks are not total RAM or disk quotas. All 24 historical tracking IDs remain open or partially addressed. P03 targets content-based producer admission; P04 targets independently verified large native transactions.

## V18 P03A development update

PDB-EDIT-001 partially addressed: the canonical public append declaration no longer requires a producer label. The source-pinned plan reports content-detected packed PSI geometry after the existing component, coverage, alignment, stream-role and identity checks. An omitted label does not expand the accepted geometry, waive resource budgets, infer PE section binding or certify native ABI. Historical explicit declarations and standalone APIs remain compatible. See the [public additions contract](../../schemas/PDB_EDIT_DRAFT.md#public-additions-publics). Alternate layouts, independent PE section evidence and large native write qualification remain held. All 24 limitation IDs remain tracked.

### V18 P04A

PDB-EDIT-001 partially addressed: optional direct PE binding checks the exact RSDS GUID/age, DBI machine/age, ordered section headers and direct section map on both source and candidate. New public points must lie within the mapped virtual and DBI extent; code flags require executable file backing. PDB-only compatibility, existing-section membership and all producer/identity collision restrictions remain. Detached, remapped and ambiguous PE pairs are not qualified; no symbol semantic or ABI evidence is inferred. See [optional direct PE binding](../../schemas/PDB_EDIT_DRAFT.md#optional-direct-pe-binding).

### V18 P05A1

PDB-EDIT-002 partially addressed: the canonical direct-procedure path accepts source-pinned batches and explicitly pinned reassignment of supported existing primitive near-C signatures. A shared old signature and unrelated symbol slots remain unchanged. The new `procedure_rows` resource option raises the configurable option count to 29; defaults are 64 rows. No change to x64 packed direct-slot admission, primitive signature scope, or the public/procedure composition hold (PDB-EDIT-016). Module-backed procedure editing and arbitrary calling conventions remain deferred. See the [direct procedure contract](../../schemas/PDB_EDIT_DRAFT.md#direct-procedure-procedure).

### V18 P05A2a

PDB-EDIT-002: packed direct procedure assignments and pinned reassignment now admit x86 in addition to x64. Controlled direct records on a compiler-produced x86 PDB base, with indexed and hashless TPI and mixed enum edits, qualify this geometry. The x86 path rejects explicit near64 simple-pointer types in new and original signatures. This does not certify compiler-emitted direct records, module-backed editing, public/procedure composition, or x86 calling conventions other than primitive near-C.


## V18 P05A2b update

PDB-EDIT-016 is partially resolved for [combined procedure and public editing](../../schemas/PDB_EDIT_DRAFT.md#combined-procedure-and-public-editing). The canonical editor can append distinct public symbols while assigning or reassigning pinned direct procedure slots on the same packed x86 or x64 source. Every public row must use automatic selection. Both indexes must exclude the direct records. The verifier checks the complete original symbol prefix apart from those slots and preserves all historical address ties. PDB-EDIT-001 and PDB-EDIT-002 retain their other limits. Module-backed procedures, indexed direct records, arbitrary hash layouts and native ABI inference remain outside this scope. All 24 tracking IDs remain in the register.

## V18 P05A2c module procedure inspection

The developer tool `tools/inspect_module_procedures.py` traces indexed `S_PROCREF` and `S_LPROCREF` entries into compiler module streams. It reads a pinned PDB and prints JSON. A successful report grants no write permission. From the repository root, try the included x64 example.

```sh
python tools/inspect_module_procedures.py tests/fixtures/module_procedures/multi-x64.pdb --sha256 0e425fe4d35cc8f52b6a1596ef1e63aa5fc701204aa8b75e46e9d13b2d413846
```

An accepted reference has a unique physical target. The one-based module number selects a zero-based DBI descriptor. The record offset starts at the beginning of that module stream, including its four-byte signature. Both `alpha` and the first overload of `scale` begin at offset 148 in different object modules. Match the module stream and record offset together. Only the original record identifies its type field at offset +28. A zero TypeIndex remains untyped. A public at the same section and offset can have a different name, be one of several aliases or be absent altogether. The report separates these cases without demangling or choosing a public alias.

The bounded audit accepts the observed x86 and x64 layouts with an indexed TPI, a conventional GSI, a zero-thunk PSI, executable section contributions, C13 line and checksum subsections, and empty global-reference trailers. Each lexical scope must close at its own framed terminator. The multiset of procedure ranges must match the C13 ranges for each object, including duplicates. The check covers line block lengths and procedure extents. It does not validate every source line or checksum, recover a source-level ABI, bind a PE, or establish complete IPI and named-stream dependencies. Unsupported geometry or conflicting evidence exits with a diagnostic. The `--max-records` option bounds the principal record scans, default 200,000. The `--max-report-entries` option limits displayed links, default 1,024. All links are checked before truncation.

The existing `procedure_references()` reader continues to return global references only. It now requires an actual record boundary and the matching scope end, checks UTF-8 before comparing names and preserves the earlier line-free framing convention. The ordinary GSI profile retains its local-reference restriction. The canonical editor still accepts only its previously qualified direct slots. Specialized module paths retain their existing narrower eligibility rules. PDB-EDIT-003 remains open.

## V18 P05B — Existing type edits

Structure sizes and member offsets can cross the inline numeric boundary. See [numeric sizes and offsets](../../schemas/PDB_EDIT_DRAFT.md#numeric-sizes-and-offsets) for the widths and budgets. A 65,536-byte framed field list fits for fixed edits, growth, merged edits, additions and forward completions. The stored length excludes its own two bytes. A 65,540-byte list fails even when the member count fits the requested budget. The fixed edit contract still bounds replacement spans to the first 65,536 bytes. Individual layout restrictions still apply.

The reader follows the terminal `LF_INDEX` reference after its reserved word and validates the target and chain. The editor preserves compiler continuations. It rejects edits of continued layouts and of fragments shared with another field list. The [compiler fixtures](../../../tests/fixtures/numeric_types/README.md) demonstrate an independent type edit alongside a continued list.

Before editing types the canonical workflow checks the known stream roles. It requires the supported PDB Info 20000404 named-stream map. TPI and its writable hash must be separate from symbol and index streams, module streams, optional DBI debug streams, the IPI hash and auxiliary stream, and named streams. Unknown producer extensions and unrestricted ABI inference remain outside the tested scope. The limitations register retains all 24 entries, including PDB-EDIT-006, PDB-EDIT-007, PDB-EDIT-010, PDB-EDIT-011 and PDB-EDIT-014.

## V18 P06A — Read-only inventory of local PE and PDB files

Run `python tools/inventory_pdb.py DIRECTORY > inventory.json` from the repository root.
Use a stationary local directory containing ordinary files. The tool scans `.pdb`, `.exe`,
`.dll`, `.pyd`, `.sys` and `.ocx` recursively, case-insensitively. It rejects symlinks,
individual inputs over 256 MiB and, by default, more than 4,096 inputs or 2 GiB total.
An invalid file may produce a coded hold. Directory access, limit and pin failures abort
the scan. The report contains relative filenames, identities and hashes. Review it before sharing.

Repeat with `--expected-manifest-sha256 HEX` using the reported `manifest_sha256`.
The digest covers sorted relative paths and file SHA-256 values. Directory membership
and file hashes are checked again after scanning. Grouping requires matching GUID,
positive age and x86 or x64 machine, including matching DBI age. The PE needs a single
CodeView entry. Multiple matching files remain ambiguous even when byte-identical.
Compiler labels summarize framed C or C++ records plus a separate linker record.
They do not prove that every module came from the same toolchain.

Read `identity_pairs`, `section_maps` and the per-pair `held` counts separately.
A valid identity may lack a supported section map. Both the inventory and the strict
binding paths recognize the 12-slot debug header layout with an absent final slot,
fixed machine-specific roles (x86 slots 0, 5, 9; x64 slot 5), distinct non-aliased
referenced streams and a frame-zero absolute descriptor. They require the complete PE
section-header copy and direct map. Zero, absolute and out-of-range coordinates remain
unresolved and are reported as held, never projected to RVAs.
The coordinate digest covers physical records including duplicates, ordered by family,
segment, offset and procedure size (zero for other families). Counts are per record,
so aliases can share an address. This is a diagnostic tool. Editor admission, ABI
checks and publication requirements remain unchanged.

## V18 P06B — Reading procedure and argument counts

Use `db.reference_graph_tpi()` to inspect references without assigning a source
prototype. Each procedure and method in `summary["signature_catalog"]` keeps its
own encoded `arity`. The fields `argument_list_index`, `argument_list_count`,
`counts_match` and `terminal_no_type` describe its link to the original argument list.
The list's own row contains `argument_type_indices` in physical order, including
duplicates and a possible terminal zero. One list can serve several signatures.

```python
graph, summary = db.reference_graph_tpi()
catalog = {row["type_index"]: row for row in summary["signature_catalog"]}
for row in catalog.values():
    if row.get("counts_match") is False:
        args = catalog[row["argument_list_index"]]
        print(row["type_index"], row["arity"], args["argument_type_indices"])
check = db.validate_reference_graph(graph)
assert not check["write_authorized"]
```

An ordinary `LF_PROCEDURE` with a nonzero return type index, convention byte 0 or 7,
no function options and a declared count of zero can point at a list containing
exactly one zero index. The graph preserves that entry as a held reference. It marks
the procedure partial with `SIGNATURE_ZERO_COUNT_NO_TYPE_ABI_UNRESOLVED` and
increments `zero_count_no_type_procedures` in the summary counts. When present, this
count is per procedure, even if several procedures share one list.

An empty list and a counted terminal zero remain distinct. The signature graph
rejects other count mismatches, including mismatches on `LF_MFUNCTION`, and a zero
before the end of a list. A stored zero alone cannot distinguish a function with
unspecified arguments from a variadic declaration. The strict procedure decoder,
direct replacement checks, native writer and type index admission rules retain their
existing requirements. A graph with these holds fails `require_complete=True`.

## V18 P06C — Sparse type indexes and one structure addition

The type information stream (TPI) can point to the first record starting in each occupied 8 KiB block. A record spanning a complete block contributes no start in that block. The reader compares the physical pairs with this rule, the crossing-record rule and a stride of 16. It reports all matches and the first difference for each other rule. Inspection never authorizes a write.

A new write path requires an unambiguous first-start table, 262143 hash buckets and an empty adjustment region at the end of the sparse table. It accepts a single isolated structure with 1 to 32 supported scalar members. Validation checks the original hashes, stream roles and type bytes. A separate comparison verifies the old record prefix, all new records, sparse addresses and all unrelated streams. Use a separate output file. No public-symbol edits, mixed operations or inferred procedure prototypes are qualified by this path.

The existing crossing-record writer retains its previous header convention with an empty adjustment region at the start of the sparse table. A short table can match several rules during inspection. Ambiguity with the new trailing adjustment convention blocks writing. Independent checks of PE binding and global symbol indexing still apply.

## V18 P06D — Strict image binding on the 12-slot debug header

`aslr.validate()` and the optional `ctx.pdb.edit(..., pe=...)` binding now validate the
24-byte, 12-slot DBI optional debug header in strict mode, with the same checks the
inventory previously applied: fixed machine-specific roles (x86 slots 0, 5, 9; x64
slot 5), an unused final slot, non-aliased referenced streams (no overlap with module,
DBI global/public/symbol, TPI or IPI hash/aux streams), absent remap slots, the exact
section-header stream and the frame-zero absolute descriptor. Zero-segment and
absolute-segment symbol records stay outside ordinary address conversion and are
reported per row as `held_zero_segment` / `held_absolute_descriptor`; the overall
report status is `resolved_with_held` when only such holds remain. New public
coordinates still require a real section. This admits binding inspection, not
address-based edits; native LLVM verification on the project corpus is separate.

## V19 P02 — GSI local symbol families (read-only)

The read-only producer GSI audit accepts S_LDATA32 (0x110c), S_GTHREAD32 (0x1113) and S_LPROCREF (0x1127) besides the previous indexed families. The per-record reference count is accepted as the compiler wrote it; only the synthetic canonical profile still requires 1. All 62 pairs verify (128,803 indexed entries), and the family counts equal the LLVM `--globals` record counts. This remains a read-only audit and does not authorize a GSI rewrite.

## V19 P03 — Public append on the first-start sparse layout

A public-only edit does not write the type stream, so it may now read the first-start sparse TPI layout. The producer-component audit accepts the 8 KiB-first-start scheme read-only: TPI records with 4-byte alignment and IPI records with 2-byte alignment (MSVC writes 18-byte IPI records). 54 of the 58 MSVC pairs validate, save and pass an independent LLVM 19.1.7 readback (public count +1, all other counts, GUID and age preserved). Held: the 4 libcrypto_3/libssl_3 pairs (`PRODUCER_PSI_UNSUPPORTED_THUNK_OR_SECTION_LAYOUT` — a PSI with a thunk map and section map), the zlib/solo public path, and the module-procedure audit on the MSVC GSI layout.

## V19 P04 — Mixed structure addition + public editing

One isolated structure addition may be combined with public additions on the same 54 MSVC pairs: the TPI tail is the same two-record addition and the public differential is unchanged. 54/54 validated, saved and LLVM-read-back clean.

## V20 P01a — PSI name hash: the 8-byte COFF short-name strlen quirk (read-only)

LLVM/LLD 19 hashes `BulkPublic::Name` through a C string (strlen). A COFF short name of exactly 8 bytes has no NUL terminator, so the V1 hash also reads the following COFF symbol fields — the object-relative Value (little endian, stopped at the first NUL byte). The read-only PSI audit derives that Value as public offset minus the covering DBI section-contribution offset and accepts only that computed bucket. It explains 9/13/6/1 mismatching buckets on zlib x86/x64 and solo x86/x64. With it, public append validates, saves and passes an LLVM 19.1.7 readback for the four zlib/solo pairs: 58 of 62 pairs are accepted_read_only. The 4 libcrypto_3/libssl_3 pairs remain held (PSI thunk/section layout). The module audit on solo now stops at MODULE_AUDIT_C13_EXTENT.

## V20 P01b — PSI thunk/section map layout (read-only)

The PSI header may carry a thunk map and a section map (PSGSIHDR: nThunks, cbSizeOfThunk, isectThunkTable, offThunkTable, nSects). The read-only audit validates the exact tail geometry (nThunks×4 + nSects×8), the monotonic section map (SO off/isect), that every thunk target maps to an S_PUB32 address through the section map, and that no public address lies inside the thunk slot region. All four libcrypto_3/libssl_3 pairs pass (7294/1185/7198/1185 targets verified). The public append writer carries the original extension words and thunk/section tail; a new public inside the thunk slot region is refused. Public append is accepted_read_only on 62 of 62 pairs; all four saved candidates passed the LLVM 19.1.7 readback (public +1, rest unchanged).

## V20 P01c — module-procedure audit on the MSVC layout (partial, not qualified)

Read-only audit tool only: the GSI check now falls back from the canonical profile to the producer profile (real refcounts); the global-refs trailer (u32 byte length + offsets, each a global symbol record start) is accepted in addition to the empty Clang/LLD trailer; 0xf6 inlinee-lines subsections are shape-checked (signature 0, 12-byte entries). Solo/x86 and solo/x86_64 pass the module audit (2/62). MSVC still fails: 45 × scope terminator (S_SEPCODE 0x1132 / inline-site scopes are not handled by module_symbols._procedure_starts), 10 × C13_PROCEDURE_RANGES, 2 × module symbol record budget, 1 × C13_EXTENT, 2 × stream role (zlib). The module audit is NOT qualified for MSVC; P01c is partial.

## V20 P02 — field-list continuation writing (canonical additions)

A canonical structure/enum addition whose field list exceeds 65,536 bytes is now written as LF_INDEX-linked LF_FIELDLIST fragments: a non-final fragment takes up to 65524 padded leaf bytes plus an 8-byte LF_INDEX (0x1404, reserved 0, target = next fragment index); the final fragment may use up to 65532 bytes. The owner keeps the total count and first field-list index; indices are consecutive and the plan row records fragment_count. Completions remain single-record. Independent oracle and member inventory follow the chain (TypeIndex.members(..., follow_continuations=True)); default reader behaviour is unchanged. Qualified by a 469-member × 128-char-name addition (2 fragments, LLVM 19.1.7 readback shows LF_FIELDLIST 65532 → LF_INDEX continuation) and the 65540-byte boundary test. Edits/growth/resize of existing field lists still reject >65,536-byte results.

## V20 P03 — PDB-EDIT-005 first slice: members from existing derived TPI types

A canonical new structure may now have members whose type_index references an existing TPI LF_POINTER, LF_ARRAY or LF_MODIFIER record (>= 0x1000): pointer width from its attributes, array size from the record and alignment from its element, modifier passthrough. Geometry is validated at plan time from the record-derived widths/alignments. Existing structures/enums by value, function pointers, new derived-type records (no LF_POINTER/LF_ARRAY synthesis), nested UDTs, bases, unions, bitfields and VMT remain held.

## V20 P04 — PDB-EDIT-004 first slice: S_GDATA32 data symbol additions

A `data_symbols` declaration adds one S_GDATA32 record per row to the shared symbol stream (name, existing TypeIndex, segment, offset, evidence) and rebuilds the GSI hash index canonically over every indexed global family (gsi.rebuild_indexed, reading S_UDT/S_CONSTANT/data/reference names through the producer audit). Existing indexed name collisions and unknown type indices are rejected; data symbols cannot be combined with other operations. Verified on the synthetic fixture: save -> S_GDATA32 present, GSI rebuilt, LLVM 19.1.7 readback clean. Only S_GDATA32 (not S_LDATA32/S_GTHREAD32/TLS) and no composition; the address is not checked against other symbols or sections.

## V21 P01 — MSVC module-procedure audit closure (read-only)

The read-only module audit now accepts the MSVC scope vocabulary: S_SEPCODE (0x1132), S_INLINESITE 0x114d / S_INLINESITE2 0x115d closed by S_INLINESITE_END 0x114e, S_THUNK32 (0x1102); C13 line blocks may be wider than a code range (containment check; 42 MSVC compiler-generated special members have no line block and are counted), 0xf6 InlineeSourceLineEx signature 1, 0xf7 CROSSSCOPEIMPORTS, 0xf8 CROSSSCOPEEXPORTS; read-only sparse first-start TPI inspection; decode_type(..., readonly_profile=True) for x86 conventions / variadic count encoding / static members. Audit result: modules 2 -> 60/62 accepted_read_only; the 2 zlib full pairs stay MODULE_AUDIT_STREAM_ROLE (no module streams). Writer paths keep strict defaults.

## V22 P01 — WBCR-1: LF_VFUNCTAB field-list member writer

`editing.VFuncTab(pointer_type)` may be placed in the fields of `Editor.add_structure` / `complete_forward`: it emits the non-instance LF_VFUNCTAB leaf (0x1409, reserved 0, LF_POINTER TypeIndex) whose referent is a complete struct/class or an LF_VTSHAPE. No offset/span; at most one per field list; unions reject it; the vfptr area is uncovered unless declared otherwise (allow_gaps). A typed vftable address point is added through the canonical existing-PDB editor data_symbols (S_GDATA32 with the pointer TypeIndex at the vftable address) after the VFuncTab candidate is saved. Held: S_PUB32 public composition in the same plan, corpus qualification of data_symbols on real PDBs, IDA acceptance untested, no LF_ONEMETHOD/RTTI synthesis.

## V23 P01 — WBCR-2: LF_VTSHAPE constructor, pointer→VTSHAPE, LF_ONEMETHOD writer

`Editor.add_vtshape(slots)` appends an LF_VTSHAPE (0x000a) from generic slot kinds (0..5; int count = near64) and `add_pointer()` accepts an LF_VTSHAPE referent. `editing.VirtualMethod(name, signature, slot_offset=None, attributes=None)` writes an LF_ONEMETHOD (0x1511) with an existing LF_MFUNCTION signature and raw attribute mask; slot_offset (signed 32-bit vbaseoff) is required for introducing virtuals (mprop 4 or 6) and rejected otherwise. Non-instance; composes with LF_VFUNCTAB and data fields. Held: IDA acceptance external; slot descriptors and attribute masks are caller-supplied evidence; no automatic vtable discovery or RTTI synthesis; no LF_METHODLIST writer.

## V24 P01 — WBCR-3: same-layout vfptr repair admission

A `replace_complete` repair row may set `same_layout_vfptr_repair=True`: the nested by-value hold (`nested_by_value_owner_geometry_unsupported`) is skipped only for that flag and only when size is unchanged, the new field list equals the old layout minus exactly one LF_MEMBER pointer field plus LF_VFUNCTAB/LF_ONEMETHOD entries, and the only uncovered span is that pointer field (same width). Layout-changing replacements of nested/by-value targets remain held; no dedicated replace_vfptr_with_native_vtable helper; IDA acceptance external.

## V25 P01 — WBCR-4: module-procedure `this` local for member LF_MFUNCTION typing

IDA's PDB plugin adds an implicit member `this` only when the procedure symbol has a `this` data child; workbench-typed module procedures had none. `Editor.associate_verified_procedure(..., this_register=None, this_offset=None)` now accepts a caller-verified `this` local location (MSVC x64 zero-argument control: register 0x14f = RSP, offset 8) for a newly authored non-static member LF_MFUNCTION and inserts an `S_REGREL32` `this` record (the LF_MFUNCTION this-pointer type from payload offset 8) before the procedure's `S_END`, shifting following scope pParent/pEnd/pNext references, the same module's S_PROCREF/S_LPROCREF module offsets and its DBI cbSyms; `Editor.save()` writes module, symbol and DBI (stream 3) streams, and validation recomputes the authorized bytes exactly. Public helpers: `module_symbols.insert_this_local`, `adjust_procref_module_offsets(..., module_index=...)`, `adjust_dbi_module_cbuf_syms`. Held: the hook only patches an existing untyped module procedure slot, so an already-typed candidate (e.g. W37 stage-1 as-is) cannot be retrofitted through it — rebuild from the untyped stage or use the public raw helpers; register/offset and this type are caller-supplied evidence; no S_FRAMEPROC writer; IDA acceptance of the shipped generic path is external (the earlier prototype was confirmed in IDA 7.7 SP1); no combined public-procedure-batch path with this-local.
