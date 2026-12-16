# DebugInfo Workbench — Known limitations and development backlog

Snapshot: V17 P09 release candidate, 2026-12-15. Baseline: V16.250.446 STABLE (immutable).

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
