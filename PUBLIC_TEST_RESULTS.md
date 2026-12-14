# Release candidate qualification

**14.248.444 — candidate, not stable.** The immutable accepted baseline is 13.247.443 STABLE (2026-12-10). The unified generation API intentionally replaces the historical fresh-PDB builder and metadata ladder; the CLI runner protocol remains API_VERSION=1. The release version is proposed for this incompatible generation API change.

## Local verification

- U10 full regression and versioned release candidate from a disposable clean Git-staged tree: each 602 passed and four subtests on Python 3.13.5. All 123 ordinary native regression outputs (including the corrupted control) match byte-for-byte; the two large capacity files were generated from identical serializer code before the version-label change.
- U11 synthetic capacity: 40,000 distinct code extents and linked publics, 12,000 connected complete structures and distinct procedure signatures, 40,000 IPI items, 2,000 named parameters, eight DBI modules, 60,000 native TPI records. All code hashes checked. Exact replay with reversed collection/batch/row order, idempotent duplicate ingestion and atomic conflict rejection. Physical output 10,006,528 bytes, SHA-256 `a2a8a805930377b54bb8f8064f4f16a6f0ef263e69da63050cf9fe61813d4955`. All 21 logical streams and physical bytes match. Both outputs pass LLVM full readback. The fixture establishes bounded encoding capacity, not recovered source ABI, maximum limits or a performance guarantee.
- 89 valid saved PDBs (44 distinct) pass LLVM 19.1.7 full readback; corrupted control rejects. 35 generated DWARF files (16 distinct) pass LLVM `--verify` and GNU `readelf --debug-dump=info --wide`. Both return codes and diagnostics inspected.
- Actual Python 3.10 execution remains pending: local interpreter not installed, installation attempt failed due to DNS. Python 3.10 syntax compatibility is not a substitute for runtime testing. The included GitHub Actions matrix covers 3.10 and 3.13. This was the state of local qualification at U11. The maintainer subsequently reported both hosted jobs passing for the original 14.248.444 candidate. This documentation revision has not yet been run in hosted CI.

## D03 documentation-only revision

- Local Python 3.13.5 full regression: 602 passed and four subtests. Focused API and schema tests: 35 passed. All 505 authored entries and literal executable fragments preserved; all fragments run by the regression suite. The 15 duplicate category signature files and separate coverage JSON are retired. Inventory bytes unchanged.
- All 164 runtime source files match the original U11 release candidate byte for byte. The original candidate's independently verified native witnesses and capacity results remain historical evidence; D03 does not claim a new independent native verification run.
- All 505 A–Z anchors, 1,710 local documentation links and 657 source-line references were checked; no missing targets. External URLs were not retested. Python 3.10 syntax compatibility passed; hosted CI replay of D03 is pending. The original candidate is preserved separately.

## Prior qualification retained in frozen checkpoints

U05F: 61/61 saved semantic comparisons, 61/61 unified LLVM readbacks, 26 historical framing failures corrected by the new path. U08E/U03 closeout: 56/56 offline conversions (54 JSON, two authored x86 graphs), 119/119 valid native readbacks. U10: both tutorial architectures independently accepted. The original source archives, previous ledgers, archived plan and evidence remain separate from this repository distribution. The exact U08B archive is a required offline migration dependency (see [migration guide](doc/schemas/PDB_MIGRATION.md)); it is not a runtime dependency.

## Explicit holds

See [qualification scope](doc/schemas/QUALIFICATION.md) and [migration matrix](doc/schemas/PDB_MIGRATION.md). Detached x86, general x86 public/data/ABI variants, empty x86 modules, overlapping x64 extents, arbitrary raw-TPI migration, unsupported producer framing and maximum-scale capacities remain outside qualification. This does not constitute a full private historical regression, live debugger import certification, source ABI verification or stable promotion.
