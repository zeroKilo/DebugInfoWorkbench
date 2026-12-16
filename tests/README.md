# Public smoke and regression tests

Run `python -m pytest tests -q` from the repository root after installing `requirements-dev.txt` in a virtual environment. The included tests exercise both formats, saved-PDB and detached DWARF generation, ASLR arithmetic, input preservation and the portable runner. Most are unchanged baseline test modules. The ASLR test module is limited to the shipped minimal native fixture and synthetic cases; a new DWARF smoke test uses existing generic metadata. These tests cover selected operations; they are not exhaustive format qualification.

## Sample fixture provenance

- `fixtures/minimal_pe_pdb/`: original small dependency-free C++ example, Clang/LLD 17 artifacts and a frozen source/artifact hash manifest. Build commands are included. No program execution is required.
- `fixtures/elf_arm32/`: small generic ARM32 C++ example and stripped ELF compiler output from the baseline.
- `fixtures/elf_arm32_recovered/`: small C source and its matching full/stripped ARM32 outputs, with generic metadata used for recovered symbols and detached debug information. Source and metadata originate from the frozen baseline.

The `fixtures/elf_arm32_build_id/` fixture is the existing E06A2 Clang 17 ARM32 C++ compiler witness (unoptimized, SHA-256 `be9453a23cbcb7ab84e8b7c54885cbe2159240b50ca97cad6fdb0d65a4e9064c`), reused byte-for-byte to test source-derived Build-ID association. Its matching synthetic C++ source is included.

The latter two original fixture sets retain their historical source pins; rebuilding with another toolchain can change their hashes. The public snapshot retains these hash-pinned synthetic artifacts without editing their bytes. Some debug records contain neutral historical build-directory and toolchain paths. See [source provenance](../doc/release/SOURCE_PROVENANCE.md) for source and dependency information.

## Transitional unified PDB test migration (U07A/U07B)

`test_pdb_base_public.py` exercises the single public `ctx.pdb.create()` lifecycle using the flat, source-pinned `fixtures/unified_pdb_base.json` declarations. Its 14 normalized expected native projections are taken from the frozen U05F old/new saved-PDB comparison receipts, with receipt and archive hashes retained in the fixture. The extra signature, rejection and deterministic runner controls do not need the legacy metadata adapters. `pdb_semantic_projection.py` is the shared decoded-record projection; `pdb_saved_byte_oracle.py` independently checks the restricted linked x64 base geometry without Workbench imports and requires modern module framing. These are bounded synthetic witnesses, not exhaustive ABI qualification. The old-schema fixture factories and parity tests were retained in the earlier checkpoints for migration; U08C retires them from the active suite.

## Unified extension and x86 public tests (U07C)

`test_pdb_extension_public.py` exercises 15 flat source-pinned witnesses, including IPI full/partial/forward-static identities, parameter names, named-only and typed objects, static definitions and aliases, typed-address holds, ABI options, and two PE32 cases. The expected projections are taken from saved legacy/unified comparisons, with all thirteen x64 expectations matched against U07A/U07B saved-file receipts. The two PE32 sources in `fixtures/unified_pdb_x86/` are synthetic, dependency-free DLLs generated from the accompanying C++ source using the pre-existing compiler fixture recipes (clang-cl targeting i686-pc-windows-msvc, /Z7 /Od, and lld-link /dll /noentry /nodefaultlib /debug). No fixture is executed. The source DLLs are pinned; rebuilding may change their RSDS identity and hashes. The verification package preserves the compiler PDBs, original authored migration snapshots and paired native outputs. The two public x86 cases no longer require a local compiler. The retired migration-specific fixtures and tests in U08B may require optional compiler tools. The typed data and nonzero ABI rows are synthetic encoding controls, not claims about the source's actual native ABI.

The U07D1 consolidated tests use the frozen `unified_pdb_base.json`, `unified_pdb_extensions.json` and `unified_pdb_reports.json` expectations. The populated detached synthetic PE comes from the existing `minimal.obj` fixture linked without debug information; its SHA-256 matches the U05F source witness. The ordinary x86 record tests reuse the frozen PE32 inputs. The legacy migration tests were distinct from permanent unified behavior coverage.

U07D2/U08A: ordinary association fixtures use the unified assembler, the shared transport checks use the unified fragment loader, and an isolated subprocess blocks every historical fresh-generation import while producing base x64, combined x64 and rich x86 PDBs. The old task-service builder and preflight names are required to be absent. Historical migration and documentation cases were temporarily retained in U08A and are retired from the active suite in U08C/U08D.

U08C: the historical generation and migration test modules are retired from the active suite. The pinned U08B archive remains the offline migration dependency; see [migration notes](../doc/schemas/PDB_MIGRATION.md). The frozen public/native semantic tests remain active.

## Unified public generation tutorial

`test_unified_pdb_tutorial.py` runs the two actual command pairs from [the PDB generation tutorial](../doc/tutorials/PDB_GENERATION.md) in disposable directories. The rich x86 sealed `fixtures/unified_pdb_x86/rich_metadata.json` is derived from the exact frozen `x86_rich` extension recipe, not newly inferred ABI. Both outputs are checked against saved metadata and native expectations; the x86 projection is compared in full. Source and metadata files remain unchanged.

## Unified DWARF generation

The active canonical fixtures and tests exercise source binding, declarations, native symbol geometry, semantic admission and the public builder. The `elf_arm32_virtuals` fixture is a synthetic compiler-backed virtual-table example; the canonical cases retain exact source hashes. Historical profile fixtures and migration implementations are retained in offline checkpoints, not the public runtime. See [DWARF metadata](../doc/schemas/DWARF_METADATA.md).

`test_pdb_x86_publics.py` uses the pinned compiler-built `public_functions.dll` and its bundled C++ source to check public-only and mixed typed/untyped generation, without inventing function extents or types. The independent compiler PDB and LLVM logs are retained in the development qualification checkpoint.

## Existing-PDB editing

The canonical editor regression tests cover bounded type and symbol edits, transactional staging and no-overwrite publication. The recovered GW08–GW12 exact synthetic inputs are retained for developer-only replay except the GW11 legacy bridge, whose original and edited PDBs fail independent LLVM readback. The fixture binaries are never executed. See the [limitations register](../doc/guides/pdb/EDIT_LIMITATIONS.md).
