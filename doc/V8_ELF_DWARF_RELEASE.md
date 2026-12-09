> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# Workbench v8.191.348 — ELF/DWARF release scope

API_VERSION=1. The canonical command remains `python workbench.py input.zip task.py output.zip`.
Prior v7.183.336 STABLE is immutable. PDB writer and producer admission rules are unchanged.

## Supported scope

Fresh detached DWARF v4 companions for little-endian ELF32 ARM EABI5 ET_DYN, with exact source SHA, section geometry and original symbol identities. Metadata profiles v1–v7 remain available; use v7 for explicitly evidenced forward kinds, exact enum representation, bitfields, nonvirtual inheritance, owner/receiver method relationships and a restricted virtual-slot model. Older profile outputs remain unchanged. Reports retain historical `EXPERIMENTAL_DWARF_*` status identifiers for API compatibility; these are profile names, not a claim that a target reconstruction is accepted.

The writer supports one compilation unit, verified base/integral, pointer/reference, typedef, fixed arrays, complete native structures/classes/unions, empty forwards, enums, nonvirtual multiple bases, naturally aligned bitfields, ordinary and static/const member functions and restricted virtual methods. It emits only admitted evidence, not invented native layouts. Source ELF is read-only. No full source reconstruction, ELF rewriting, source-line/local variable recovery, virtual inheritance, arbitrary nested vtable/override/pure-virtual reconstruction, or packed bitfield layout is certified. A typed artificial vptr is intentionally not emitted.

## Portable task interface

- `ctx.elf.inspect(name, expected_sha256=...)` inventories the source.
- `ctx.elf.preflight_dwarf_metadata(metadata_name, elf_name)` validates the catalog.
- `ctx.elf.build_fresh_dwarf(metadata_name, elf_name)` returns `(bytes, report)`; use `ctx.emit.bytes` and `ctx.emit.json` to save output.
- Latest schema: `workbench.elf_dwarf.fresh_metadata.v7`; profile: `elf32_arm_eabi5_dwarf4_detached_verified_forward_kinds`.
- Input JSON cap 32 MiB; upper validation bounds are not measured capacity claims. Verified synthetic capacity: 25,000 typed functions / 31,500 physical symbols. PDB 200k capacity remains a separate prior qualification.
- Example: `examples/elf_r06b_forward_kind_task.py`; source and metadata fixtures under `tests/fixtures/elf_arm32/`.

## Independent and Windows qualification

R07C established 297 ELF/DWARF tests and 1,776 version-neutral legacy tests on the development source (45 optional skips); 52 frozen-release tests passed separately on v7. R08B saved IDA 7.7 SP1 readback: 10 types (9 complete, 1 forward), 11 typed functions, 19 declared fields including six bitfields, two base placements, three enumerators. Exact saved addresses, sizes and signatures verified. Automatic collection passed. See `evidence/v8_r08c/ida/` and its `verify.py`.

IDA limitations: scoped/unsigned enum representation, accessibility and native class-owned method/vtable attachment were not proven by the saved snapshots. The virtual class has correct size and field offset but the vptr storage is shown as a gap. Virtual slot records 0 and 1 were independently checked in DWARF, not in IDA. No 25k interactive IDA import was tested. No project-specific binary or seed is accepted by this generic release.

Import the detached companion with IDA's Load DWARF File plugin. The original target should be loaded first; no debuglink or build-id is fabricated. The exact successful consolidated Windows kit and evidence are retained. Do not run manual acceptance repeatedly unless new behavior requires it.

## Historical evidence

Root historical development JSON manifests are snapshots of their original checkpoints, not current release manifests. Original handoffs are under `evidence/historical_handoffs/`. The final `RELEASE_MANIFEST.json` is authoritative for the release tree. Prior docs and PDB-specific qualification scope remain historical.

## Final R08C acceptance

The v8 release candidate was extracted and all 185 test modules accounted for: 15 ELF/DWARF modules (297 passed), 170 historical and release-specific modules (1,832 passed, 45 optional skips), for 2,129 passed in total and no failures. Two overlapping legacy modules were deduplicated. The final-scale portable task again generated the identical R07B companion under two hash seeds; its result ZIP differs from the historical R07B ZIP because the reported tool version is now v8.191.348. The original 200k PDB stress qualification is inherited from v7; the current regression reran its capacity unit tests, not the entire previous standalone stress job. Historical incomplete test runs and the initial stale-counter test failures are retained separately, not counted as passes. Release packaging adds evidence only after the tested candidate, plus this note and ledger status; release-specific tests replay on the final archive.
