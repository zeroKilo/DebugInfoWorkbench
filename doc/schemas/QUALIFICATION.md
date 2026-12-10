# Consolidated documentation qualification

This record describes the documented public snapshot of runtime 13.246.442 and the subsequent P08A association correction, P08B formatting and proposed 13.247.443 public release candidate. It is not a new stable runtime release or a claim that every possible input is accepted. Read the [API behavior reference](../api/behavior/INDEX.md) and [data-contract coverage](CONTRACT_COVERAGE.md) for scope.

## Reference coverage

| Inventory | Entries | Scope |
| --- | ---: | --- |
| Python API | 575 | Exact names, signatures, behavior and runnable fragments, including explicit held/rejected controls |
| Versioned input labels | 55 | Field reference and representative admission tests |
| Versioned output labels | 29 | Source construction shapes and report tests |
| Returned-record construction shapes | 31 | Source-derived, not a closed grammar of dynamic nested mappings |
| Dataclasses / annotated fields | 38 / 217 | Declared annotations, defaults and descriptions |

The API fragment selectors partition the inventory exactly: every entry appears once in the fragment selection, and the public tests execute the actual Markdown fragments in disposable shared setups. One intentionally unavailable interface is checked as an expected exception, not presented as supported. The schema inventory is a role classification; a format-only plan reuses a returned-record label. For dynamically constructed nested fields, consult the linked implementation and the operation-specific tests; do not infer missing values from similar profiles.

## Reproduce the public documentation checks

From the repository root:

```sh
python tools/build_api_inventory.py --check
python tools/build_schema_inventory.py --check
python tools/build_returned_reference.py --check
python -m pytest -q
```

The documentation suite tests input preservation, admission, conditional output shapes and representative native record generation. Its examples are not all standalone scripts and some intentionally exercise rejected operations. The full historical private suite is separate.

## Independent native readback and known holds

The consolidation replay inspected the retained native witnesses from the documentation batches available in the private verification archives, deduplicated by SHA-256. These are previous saved witnesses, not fresh generation of each example. LLVM 19.1.7 `llvm-pdbutil dump --all` accepted 69 of 88 distinct PDB payloads (93 of 133 archived occurrences); LLVM `llvm-dwarfdump --verify` and GNU `readelf --debug-dump=info` accepted all 33 distinct DWARF payloads (52 occurrences). Both stdout and stderr were checked for diagnostic messages as well as process return codes. No new ABI or capacity claim follows from this readback.

| Retained limitation | Distinct rejected PDB payloads | Disposition |
| --- | ---: | --- |
| Fresh x64 v1–v10 module framing | 10 | Historical bytes preserved; v11+ is recommended for new output ([base contract](PDB_BASE.md)) |
| Legacy canonical association and GW11 string-buffer fixtures | 7 | Internal transaction controls only; not native format qualified |
| Legacy format-only projection | 2 | Source and candidate rejected; report contract only |

A separate modern v11 public-only probe exposed an additional limitation of the bounded shared-signature association writer: the source has a 24-byte declared symbol region and a four-byte zero global-reference-size trailer. Internal admission and candidate differential succeed, but the candidate moves the old trailer into the symbol region and leaves an `S_END` record where the trailer belongs. LLVM 19.1.7 prints `Error loading module stream 0. The PDB file is corrupt. Invalid module stream` on stdout even with exit code zero. This new candidate is not included in the retained-witness totals and is **not independently qualified**. The public-only source passes full readback. This describes the frozen baseline, not the corrected P08A candidate. P08A classifies the two bounded line-free layouts from the DBI count and actual framed records, appends before the modern zero GlobalRefsSize trailer, and reconstructs and checks the resulting streams in the saved-record differentials. Modern single, shared-signature batch and heterogeneous-member examples pass LLVM full readback. Nonempty reference trailers, unsupported line substreams and ambiguous or invalid framing remain held; the legacy signature-exclusive profile remains an internal contract control, not a standards-qualified producer profile. The historical malformed fixtures and fresh v1–v10 native limitations are unchanged. See `tests/test_modern_association_framing.py` for the new regression.

A passing native readback is not proof of correct evidence, arbitrary native ABI, debugger import, or seed promotion. A historical fixture may continue to be useful as an internal differential control without being eligible for standards-conformant native output. The public reference is complete within its explicit inventory scope, with these holds disclosed. The P08B source-formatting checkpoint preserves runtime AST and non-layout token equivalence relative to P08A. Final release qualification is separate.

## Public release candidate qualification

P08C synchronizes the proposed release identifier 13.247.443 and retains API_VERSION=1. See [public regression results](../../PUBLIC_TEST_RESULTS.md) for the clean public test and paired historical private regression scope, including the two resealed package checks. The public edition is not the full private distribution, and candidate qualification is not stable promotion or publication.
