# Release candidate qualification

**16.250.446 — candidate, not stable.** Based on 15.249.445, whose hosted checks the maintainer reported passing on 2026-12-15. The immutable accepted 14.248.444 archive is retained; formal promotion of V16 is separate. CLI runner API_VERSION remains 1.

## Current local qualification

- Python 3.13.5 / pytest 9.0.2: release regression covers 1,141 collected tests and four subtests. The clean-extraction results are retained in the separate P08 qualification archive. Python 3.10 syntax parsing succeeds for all 265 repository Python files; actual Python 3.10 execution remains a hosted CI task.
- 48 ordinary and compiler-backed DWARF companions, two recovered-symbol capacity companions (32,768 and 262,144), and a 10,000-structure native DWARF witness reproduce previously qualified bytes. Fresh LLVM 19.1.7 `llvm-dwarfdump --verify` and GNU binutils 2.44 readback pass for all 51. The recovered-symbol capacity tests reject additional rows atomically. Capacity tests are not claims of arbitrary ABI coverage.
- 29 existing PDB generation fixtures, three new independent x86-public cases, six same-size member edits, one case-sensitive C++ type witness and one 10,000-structure PDB reproduce qualified bytes. The two edit source fixtures and two independent compiler reference PDBs also pass full LLVM 19.1.7 readback, giving 44 successful PDB readbacks in all. A deliberately corrupted PDB control rejects. The PDB count includes source/reference files, not just generated candidates.
- The 499-entry API reference, three input schema labels, generated inventories, runtime source hashes, and single-blank-line source convention are covered by the repository tests. The public package uses a relocated exact manifest and deterministic build tool. The GitHub Actions matrix covers Python 3.10 and 3.13 and clean Git export packaging; hosted V16 results remain pending.

Native replay scripts, reports and logs are retained in a separate qualification checkpoint, together with the pinned development archives. Internal development artifacts and external tool binaries are not included in this repository ZIP. This local qualification does not imply stable promotion or actual debugger import certification.

## Prior V15 qualification

The 15.249.445 release candidate passed 978 tests and four subtests locally, 50 LLVM/GNU DWARF checks and 37 selected LLVM PDB readbacks. The maintainer subsequently reported all GitHub checks passing on 2026-12-15. Those are historical results.

## Prior accepted PDB qualification

The frozen 14.248.444 distribution retains the unified PDB qualification. The original U11 release candidate's synthetic x64 workload included 40,000 addressed functions and linked publics, 12,000 connected complete structures, 40,000 IPI items, 2,000 named parameters and eight DBI modules; reversed incremental ingestion reproduced the output bytes. 89 valid saved PDBs (44 distinct) passed LLVM full readback and the corrupted control rejected. The final D03 revision passed 602 tests and four subtests locally; the maintainer subsequently reported hosted Python 3.10 and 3.13 checks passing and explicitly accepted the release. These are historical results, not fresh E09 capacity tests.

## Explicit scope limits

The native DWARF writer supports the documented ARM32 little-endian EABI5 ET_DYN/DWARF4 subset, including Thumb. Virtual-table relocation admission is limited to qualified primary-table geometry and relocation types. Complex inheritance, other architectures, unsupported ABI layout variants and unknown source data remain outside qualification. The PDB writer supports bounded x86 linked and x64 linked/detached generation. The optional engine-package reader remains unavailable. See [qualification scope](../schemas/QUALIFICATION.md), [PDB migration matrix](../schemas/PDB_MIGRATION.md), and [DWARF metadata](../schemas/DWARF_METADATA.md). Native acceptance does not establish source truth or authorize stable promotion.
