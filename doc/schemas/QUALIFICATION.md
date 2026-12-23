# Current documentation and qualification

The 25.285.489 stable edition builds on immutable 24.284.488 STABLE (accepted 2026-12-22). Historical DWARF generation paths and transitional capability gates have been removed; existing-PDB editing has one public canonical contract. V23 adds the WBCR-2 compiler-native vtable shape: Editor.add_vtshape (LF_VTSHAPE from generic slot kinds, packed nibbles), add_pointer accepting an LF_VTSHAPE referent, and the LF_ONEMETHOD virtual-method writer editing.VirtualMethod (existing LF_MFUNCTION signature, slot offset/vbaseoff, raw attribute mask) — composing LF_VFUNCTAB → LF_POINTER → LF_VTSHAPE with virtual methods and data fields. V24 adds the WBCR-3 same-layout vfptr repair: a `replace_complete` row with `same_layout_vfptr_repair=True` is admitted for a root UDT with by-value descendants only when the new field list is the old layout minus exactly one LF_MEMBER pointer field plus LF_VFUNCTAB/LF_ONEMETHOD entries and the only uncovered span is that pointer field. V25 adds WBCR-4 module-procedure `this` typing: `Editor.associate_verified_procedure(..., this_register=..., this_offset=...)` inserts an `S_REGREL32` `this` child (the LF_MFUNCTION this-pointer type at payload offset 8) before a newly authored non-static member procedure's `S_END` and shifts scope references, same-module `S_PROCREF`/`S_LPROCREF` module offsets and DBI module `cbSyms` together; `module_symbols.insert_this_local`, `adjust_procref_module_offsets` and `adjust_dbi_module_cbuf_syms` are public; validation recomputes the authorized insertion byte-exactly. See [public test results](../release/PUBLIC_TEST_RESULTS.md) for current qualification, and the historical sections below for prior PDB qualification. Hosted CI green: Python 3.10 + 3.13 (2026-12-23).

## Active reference coverage

| Inventory | Entries | Scope |
| --- | ---: | --- |
| Python API | 499 | Exact signatures, behavior and runnable fragments, including explicit rejection controls |
| Versioned input labels | 3 | One unified PDB schema, one unified DWARF schema and generic planning |
| Versioned output labels | 25 | Source-derived report construction shapes |
| Returned-record construction shapes | 27 | Not a closed grammar for dynamic nested mappings |
| Dataclasses / annotated fields | 31 / 192 | Inventoried annotations, defaults and descriptions |

Use the [API behavior reference](../api/INDEX.md), [data-contract coverage](CONTRACT_COVERAGE.md), [unified PDB metadata reference](PDB_METADATA.md) and [generation tutorial](../tutorials/PDB_GENERATION.md). Historical fresh-PDB APIs, input schemas and loaders are retired, not hidden compatibility routes. The excluded engine-package reader has no public API.

## Reproduce the reference checks

From the repository root:

```sh
python tools/build_api_inventory.py --check
python tools/build_schema_inventory.py --check
python tools/build_returned_reference.py --check
python -m pytest -q
```

The API fragment selectors partition the active inventory; the regression executes the actual Markdown fragments in disposable shared setups. Some deliberately exercise invalid or unsupported operations. These tests are not a replay of the full private historical qualification, nor a guarantee that every producer record or arbitrary metadata graph is supported.

## Native generation qualification before U10

| Checkpoint | Scope | Result |
| --- | --- | --- |
| U05F | Old/new saved semantic projection | 61/61 paired comparisons; 61/61 unified LLVM readbacks |
| U08E | Removal and offline conversion replay | 56/56 migration cases; 119/119 valid native readbacks |
| U09A | Synthetic 30,000 public symbols / 5,000 simple structures | LLVM full readback passed |
| U09B | 10,000 distinct addressed functions, 10,000 linked publics, 4,000 connected structures | Byte-identical to U09A implementation; LLVM full readback passed |
| U03 closeout | Pinned offline migration and explicit scope controls | 600 tests plus four subtests; 56/56 conversions; 119/119 valid LLVM readbacks |

These are recorded prior checkpoint results, not newly executed U10 benchmarks. Capacity fixtures establish bounded encoding and mapping behavior, not arbitrary source ABI. The U10 documentation pass retains the runtime unchanged. At that checkpoint actual Python 3.10 execution and final release qualification were still pending.

## U10 documentation qualification

The complete local regression on Python 3.13.5 passed 602 tests and four subtests. Both documented archive preparation and generation commands (x64 and x86) were exercised by the tutorial regression. LLVM 19.1.7 accepted both resulting PDBs with full readback and no detected error diagnostics. The runtime remains byte-identical to U03 closeout. These two examples add no new architecture, ABI or capacity claim.

## Known holds and historical controls

- The unified writer supports bounded linked x86 and linked/detached x64. See the [migration scope matrix](PDB_MIGRATION.md). Overlapping x64 extents and x86 models without modules or publics hold allocation. Linked x86 function publics may be emitted independently of typed declarations (flags 2, unique names, executable source addresses). Detached x86 and broader x86 non-function public/data/ABI projections remain outside admitted scope. Arbitrary raw-TPI migration is not supported.
- The historical x64 v1–v10 writer had module-framing errors. It has been removed. U05F compared 61 paired files: 35 historical outputs and all 61 unified outputs passed LLVM full readback; the 26 other historical outputs failed legacy module framing. This does not certify every historical producer file.
- Historical canonical association/string-buffer and format-only projection fixtures may still serve as internal differential controls, not standards-qualified native outputs. The frozen P08A correction qualified bounded modern line-free association records with an empty global-reference trailer. Nonempty reference trailers, unsupported line substreams and ambiguous framing remain held. Existing-PDB transactions are not the fresh generation path.
- Earlier DWARF documentation replay accepted 33 distinct payloads (52 occurrences) with LLVM/GNU tools. ELF/DWARF runtime code is unchanged by the PDB rewrite; that historical replay is not a new U10 DWARF qualification.

A successful internal save is not independent native acceptance. Check verifier diagnostics as well as exit codes, actual decoded records and exact input/output hashes. A passing native readback does not establish source truth, arbitrary ABI, live debugger import or project promotion. Keep these distinctions in every report.

## U11 release-candidate qualification

The full U10 suite and clean Git-staged versioned candidate each passed on Python 3.13.5 (602 tests and four subtests). All 123 ordinary PDB/DWARF witnesses, including the corrupted control, are byte-identical across the version-label change. The large synthetic x64 probe has 40,000 addressed functions and linked publics, 12,000 connected complete structures, 40,000 IPI identities, 2,000 name-only parameter records and eight DBI modules. Reversed incremental ingestion reproduces all 21 logical streams and physical bytes. 89 valid PDB files pass LLVM full readback, the corrupt control rejects, and 35 DWARF files pass LLVM and GNU readback. See [public results](../release/PUBLIC_TEST_RESULTS.md). The capacity is a tested representative workload, not maximum capacity or source ABI certification. The maintainer subsequently reported both hosted Python jobs passing on the original candidate. The final 14.248.444 documentation revision was accepted on 2026-12-14.
