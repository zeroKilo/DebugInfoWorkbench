# Release candidate qualification

**15.249.445 — candidate, not stable.** Based on immutable 14.248.444 STABLE, accepted on 2026-12-14. This release intentionally replaces the historical fresh and reconstructed DWARF generation APIs with one canonical builder. The CLI runner protocol remains API_VERSION=1. The previous unified PDB generation API remains available.

## Current local qualification

- Python 3.13.5 / pytest 9.0.2: 978 collected tests passed, including 468 ELF/DWARF/schema tests and 510 remaining tests, plus four passing subtests. The groups are disjoint and cover the entire suite. Testing used a clean source staging tree.
- 48 ordinary and compiler-backed DWARF companions were regenerated via the public builder and reproduced twice; two additional symbol-only capacity companions were regenerated at 32,768 and 262,144 recovered symbols. All 50 match their frozen qualified native bytes. Both capacity tests reject overflow atomically.
- All 50 pass fresh LLVM 19.1.7 `llvm-dwarfdump --verify` and GNU binutils 2.44 `readelf -W -h -S -s -n --debug-dump=info`, with diagnostics checked. The capacity tests are recovered-symbol capacity tests, not fully typed DIE capacity tests.
- 37 selected saved PDB outputs (27 distinct hashes) from the current public base, extension, detached, typed companion and tutorial tests pass LLVM 19.1.7 `llvm-pdbutil dump --all`. An intentionally corrupted physical-container control rejects. This is a fresh bounded native readback, not a replay of every historical PDB qualification witness.
- The 500-entry API reference, three input schema labels, generated inventories, runtime source hashes, and single-blank-line source convention are covered by the repository tests. Python 3.10 syntax parsing succeeds for all 251 Python files. Python 3.10 runtime is not installed locally; the included GitHub Actions matrix covers 3.10 and 3.13. Hosted execution of this release candidate remains pending.

The complete native replay scripts, reports and logs are retained in a separate qualification checkpoint, together with the pinned development archives. Internal development artifacts and external tool binaries are not included in this repository ZIP. This local qualification does not imply stable promotion or actual debugger import certification.

## Prior accepted PDB qualification

The frozen 14.248.444 distribution retains the unified PDB qualification. The original U11 release candidate's synthetic x64 workload included 40,000 addressed functions and linked publics, 12,000 connected complete structures, 40,000 IPI items, 2,000 named parameters and eight DBI modules; reversed incremental ingestion reproduced the output bytes. 89 valid saved PDBs (44 distinct) passed LLVM full readback and the corrupted control rejected. The final D03 revision passed 602 tests and four subtests locally; the maintainer subsequently reported hosted Python 3.10 and 3.13 checks passing and explicitly accepted the release. These are historical results, not fresh E09 capacity tests.

## Explicit scope limits

The native DWARF writer supports the documented ARM32 little-endian EABI5 ET_DYN/DWARF4 subset, including Thumb. Virtual-table relocation admission is limited to qualified primary-table geometry and relocation types. Complex inheritance, other architectures, unsupported ABI layout variants and unknown source data remain outside qualification. The PDB writer supports bounded x86 linked and x64 linked/detached generation. The optional engine-package reader remains unavailable. See [qualification scope](doc/schemas/QUALIFICATION.md), [PDB migration matrix](doc/schemas/PDB_MIGRATION.md), and [DWARF metadata](doc/schemas/DWARF_METADATA.md). Native acceptance does not establish source truth or authorize stable promotion.
