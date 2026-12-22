# Qualification record

**21.280.484 — stable (2026-12-21).** Based on immutable 20.277.481 STABLE. The 24-item limitations register, including the inherited GW11 native-format defect, remains authoritative for scope.

## V21 qualification (2026-12-21)

Module-procedure audit closure (read-only): scope vocabulary S_SEPCODE/S_INLINESITE(2)/S_INLINESITE_END/S_THUNK32, C13 coverage rule (wider line blocks; 42 compiler-generated special members have no line block), 0xf6 signature 1, 0xf7, 0xf8, read-only sparse first-start TPI, decode_type readonly_profile (x86 conventions, variadic count encoding, static members), explicit max_records 1,000,000 for 4 pairs → modules 60/62 accepted_read_only; the 2 zlib full pairs stay MODULE_AUDIT_STREAM_ROLE (no module streams). Continuation phase 2: editing a compiler-continued field list (dense-x86 0x1009→0x1008) — chain pins, per-fragment rebuild, independent chain oracle; saved + LLVM 19.1.7 readback clean — and growth past 65,536 bytes: a 468×128-name struct grown by one member splits into an LF_INDEX chain (0x100C→0x100E, LLVM readback clean). Continued growth of an already-continued owner remains held; growth fragments may compose with additions/completions (see test). Data-symbol phase 2 partial: kinds gdata32/ldata32/gthread32, own data_symbol_rows budget, composition with TPI-only edits (additions/completions), DBI section-map address bounds (ADDRESS_OUT_OF_SECTION) and address-reuse observations; composition with publics/procedure held. Windows 2,229 passed + 4 environment skips + 31 subtests (Python 3.12.14); 2,233 passed, 0 skipped, 31 subtests on Linux as the unprivileged nobody user (Python 3.13.5, WSL2 Debian). Hosted CI pending (since 2026-12-21).

**20.277.481 — stable (2026-12-21).** Based on immutable 19.271.475 STABLE. The 24-item limitations register, including the inherited GW11 native-format defect, remains authoritative for scope.

## V20 qualification (2026-12-21)

Producer closure: the read-only PSI audit accepts the COFF 8-byte short-name strlen hash quirk (9/13/6/1 buckets on zlib/solo x86/x64; 58 →) and the PSI thunk/section map layout (4 libcrypto/libssl pairs); public append is accepted_read_only on 62/62 pairs, the 8 new pairs saved and LLVM 19.1.7 read-back clean. Module-procedure audit: partial — solo x86/x64 accepted (2/62); MSVC still held (scope terminator S_SEPCODE, C13 range, budget). LF_INDEX continuation writing: a canonical addition with a 65,536+-byte field list is split into linked LF_FIELDLIST fragments (LLVM read-back shows LF_FIELDLIST 65532 → LF_INDEX continuation). Structure members may reference existing TPI LF_POINTER/LF_ARRAY/LF_MODIFIER types. Data symbol additions: a data_symbols declaration appends one S_GDATA32 record per row to the shared symbol stream and rebuilds the GSI canonically over all indexed global families (fixture: saved, LLVM 19.1.7 read-back shows S_GDATA32 g_counter, no diagnostics). Composition with other operations is held. Tests: 2,219 passed + 4 environment skips + 31 subtests on Windows (Python 3.12.14); 2,223 passed, 0 skipped, 31 subtests on Linux as the unprivileged nobody user (Python 3.13.5, WSL2 Debian). Hosted CI green: Python 3.10 + 3.13 (2026-12-21).

**19.271.475 — stable (2026-12-21).** Based on immutable 18.267.470 STABLE. The 24-item limitations register, including the inherited GW11 native-format defect, remains authoritative for scope.

## V19 qualification (2026-12-21)

Documentation standards: doc/contributing/DOCUMENTATION_STANDARDS.md defines the two audiences, the status vocabulary, wording rules and the release checklist; tools/check_doc_standards.py is enforced by tests/test_documentation_standards.py. GSI read-only audit: 62/62 pairs verified (128,803 indexed entries; S_LDATA32, S_GTHREAD32 and S_LPROCREF now accepted; family counts equal LLVM --globals counts). MSVC public append on the first-start sparse layout: 54/58 MSVC pairs validated, saved and read back clean with LLVM 19.1.7 (public count +1, all other counts, GUID and age preserved). Mixed isolated-structure addition + public: 54/54 pairs. Still held: the 4 libcrypto_3/libssl_3 MSVC pairs (PSI thunk/section layout) and the public path of the zlib/solo pairs. Tests: 2,200 passed + 4 environment skips + 31 subtests on Windows (Python 3.12.14); 2,204 passed, 0 skipped, 31 subtests on Linux as the unprivileged `nobody` user (Python 3.13.5, WSL2 Debian). Hosted CI green: Python 3.10 + 3.13 (2026-12-20).

**18.267.470 — stable (2026-12-20).** Based on immutable 17.251.447 STABLE. The 24-item limitations register, including the inherited GW11 native-format defect, remains authoritative for scope.

## V18 local and native qualification (2026-12-20)

The V18 tree adds 11 regression tests (2,200 total plus 31 subtests). The complete suite passed on Python 3.12.14 on Windows (four environment skips) and as the unprivileged `nobody` user on Python 3.13.5 in WSL2 Debian with zero skips. Native qualification used LLVM 19.1.7 on both platforms against the 62-pair project corpus (CPython 3.12.8 MSVC plus zlib 1.3.1 Clang/LLD): 131 LLVM readbacks, 1,109 sparse index entries, 40 negative identity/geometry controls and 169 LLVM arity confirmations. All ten archived P06C evidence reports reproduce byte-identically; `gates.json` changes exactly the 58 MSVC strict-binding holds from `ASLR_UNSUPPORTED_DBI_DEBUG_HEADER` to `accepted_read_only`. Hosted CI green: Python 3.10 + 3.13 (2026-12-20).

## P09A — CI test permission correction (2026-12-16)

The first hosted Python 3.13 run reported 1 failed, 1,654 passed, 1 skipped and 31 passed subtests. The single failure was `test_research_and_source_guard`: the test attempted to modify a staged input deliberately extracted with mode 0444. The original local run used root and did not reveal the defect. Reproduced under an unprivileged Linux account; the corrected test temporarily enables owner writing only in the disposable test fixture, restores its original read-only mode, verifies the changed digest and requires specific source-drift diagnostics from validation and save. It also checks the original input and absence of an emitted candidate. All 20 public-editor tests passed unprivileged after the correction. Runtime source, runtime version and native format qualification are unchanged. The P09A candidate is distinct from the original P09 archive; hosted requalification remains required.

## V17 local qualification

- Clean-extracted versioned candidate regression: 1,656 tests and 31 subtests passed on Python 3.13.5, in four disjoint groups (465 ELF/DWARF, 385 PDB generation, 542 editing, 264 shared/documentation/integrity). Python 3.10 syntax parsing succeeds for all 309 repository Python files; actual Python 3.10 runtime and hosted checks are separate.
- Fresh generation and same-size editing: 40 generated PDBs reproduce the qualified V16 bytes, including the case-sensitive C++ identity and 10,000-structure witnesses. The two edit source fixtures and two compiler reference PDBs also pass LLVM full readback (44 checks). The truncated control is rejected.
- Fresh DWARF: 48 ordinary/compiler-backed companions, 32,768- and 262,144-symbol capacity companions and a 10,000-structure companion reproduce the qualified bytes and pass LLVM 19.1.7 and GNU readelf (51 each). The large-capacity run required a separate retry after an interrupted attempt; overflow rejection is verified. Capacity is limited to the documented profiles.
- All 82 archived canonical editing transactions reproduce their metadata snapshots, plans/reports (apart from the historical envelope revision), native bytes and deterministic repeats. LLVM accepts all 164 source/candidate checks; the additional 28 direct-procedure symbol-record readbacks pass. Five relocated exact-fixture cases pass ten further source/candidate LLVM checks. GW11 remains native-unqualified: its source and candidate both fail LLVM with the inherited string-buffer diagnostic, although the original internal oracle and historical bytes are reproduced. That pair is excluded from successful native counts.
- The 495-entry API reference, five runtime input schema identifiers (including internal/read-only contracts), 24-item limitations register, runtime source ledger and deterministic package are retained. The final package includes all restored regression inputs in the Git export. No new producer admission or ABI claim is made.

## Prior V16 release qualification

**16.250.446 — stable, accepted 2026-12-15.** The maintainer reported the hosted checks passing; the tested release archive was frozen byte-for-byte. CLI runner API_VERSION remains 1.

## Historical V16 local qualification

- Python 3.13.5 / pytest 9.0.2: release regression covers 1,141 collected tests and four subtests. The clean-extraction results are retained in the separate P08 qualification archive. Python 3.10 syntax parsing succeeds for all 265 repository Python files; actual Python 3.10 execution remains a hosted CI task.
- 48 ordinary and compiler-backed DWARF companions, two recovered-symbol capacity companions (32,768 and 262,144), and a 10,000-structure native DWARF witness reproduce previously qualified bytes. Fresh LLVM 19.1.7 `llvm-dwarfdump --verify` and GNU binutils 2.44 readback pass for all 51. The recovered-symbol capacity tests reject additional rows atomically. Capacity tests are not claims of arbitrary ABI coverage.
- 29 existing PDB generation fixtures, three new independent x86-public cases, six same-size member edits, one case-sensitive C++ type witness and one 10,000-structure PDB reproduce qualified bytes. The two edit source fixtures and two independent compiler reference PDBs also pass full LLVM 19.1.7 readback, giving 44 successful PDB readbacks in all. A deliberately corrupted PDB control rejects. The PDB count includes source/reference files, not just generated candidates.
- The 499-entry API reference, three input schema labels, generated inventories, runtime source hashes, and single-blank-line source convention are covered by the repository tests. The public package uses a relocated exact manifest and deterministic build tool. The GitHub Actions matrix covers Python 3.10 and 3.13 and clean Git export packaging; hosted V16 results were subsequently reported passing.

Native replay scripts, reports and logs are retained in a separate qualification checkpoint, together with the pinned development archives. Internal development artifacts and external tool binaries are not included in this repository ZIP. This local qualification does not imply stable promotion or actual debugger import certification.

## Prior V15 qualification

The 15.249.445 release candidate passed 978 tests and four subtests locally, 50 LLVM/GNU DWARF checks and 37 selected LLVM PDB readbacks. The maintainer subsequently reported all GitHub checks passing on 2026-12-15. Those are historical results.

## Prior accepted PDB qualification

The frozen 14.248.444 distribution retains the unified PDB qualification. The original U11 release candidate's synthetic x64 workload included 40,000 addressed functions and linked publics, 12,000 connected complete structures, 40,000 IPI items, 2,000 named parameters and eight DBI modules; reversed incremental ingestion reproduced the output bytes. 89 valid saved PDBs (44 distinct) passed LLVM full readback and the corrupted control rejected. The final D03 revision passed 602 tests and four subtests locally; the maintainer subsequently reported hosted Python 3.10 and 3.13 checks passing and explicitly accepted the release. These are historical results, not fresh E09 capacity tests.

## Explicit scope limits

The native DWARF writer supports the documented ARM32 little-endian EABI5 ET_DYN/DWARF4 subset, including Thumb. Virtual-table relocation admission is limited to qualified primary-table geometry and relocation types. Complex inheritance, other architectures, unsupported ABI layout variants and unknown source data remain outside qualification. The PDB writer supports bounded x86 linked and x64 linked/detached generation. The optional engine-package reader remains unavailable. See [qualification scope](../schemas/QUALIFICATION.md), [PDB migration matrix](../schemas/PDB_MIGRATION.md), and [DWARF metadata](../schemas/DWARF_METADATA.md). Native acceptance does not establish source truth or authorize stable promotion.
