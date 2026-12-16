# Historical V17 standalone editor witnesses

These private P05/P06B standalone publication paths and their whole-candidate oracles are retained for regression comparisons only. They are not task API entrypoints or alternate production workflows. Shared field encoders and independent expected-field reconstruction stay in the runtime and are used by the unified editor. Original checkpoint archives remain the source of historical native byte and revision evidence. The offline metadata migration is separately located in `dev/pdb_edit_migration`.

## GW12 exact catalog witness

The historical fixed 20-intent catalog writer and independent oracle now live here. They are restricted to the original SHA-pinned synthetic fixture and fixed metadata; they are not a general catalog editing API. The public read-only `plan_catalog_edits` remains available. Run `python -m pytest -q tests/test_gw12_relocated.py` from the repository root to exercise the exact source, repeat publication, negative controls and independent readback. The historical API descriptions are archived in `GW12_historical_api.md`.

## Recovered GW08–GW12 witnesses

The original fixture bytes and positive/negative tests were recovered from the immutable V6.146.271 experimental distribution (SHA-256 `1982bb3cb931d63e1c33fba5270823ff6c3ec4a79aab133ffdce05baa5bcace0`). The native outputs of the relocated GW08 mixed candidate, GW09 completion, GW10 indexed-IPI bridge and GW12 catalog match P08B exactly. GW09 differs from V6.146.271 only in the corrected CodeView name-hash value. The bounded synthetic IPI batch conversion and read-only catalog planner remain in the public runtime. The fixture-only methods intentionally no longer exist on `PDB` or `PDBService`; their historical descriptions are retained here, not as public documentation.

Run `python -m pytest -q tests/test_legacy_gw* tests/test_gw12_relocated.py` to replay the original native operations and independent oracles. Original task-API-specific tests are archived in the development checkpoint; the removed interfaces are tested for absence. The recovered compiler C++ reference sources are illustrative evidence; no fixture executable is executed.

GW11 remains in the runtime as an explicitly limited historical path. Its exact source and candidate reproduce the historical internal oracle, but LLVM 19.1.7 full readback rejects both with `Expected string buffer size`. The recovered GW11 test is an internal regression, not a native qualification. Track repair and disposition under PDB-EDIT-017.
