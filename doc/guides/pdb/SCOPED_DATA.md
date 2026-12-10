# PDB scoped data (v2 profile)

Opt-in `pe_pdb_workbench.fresh_data_metadata.v2` with `x64_non_tls_scoped_objects_v2`; use `fresh_data_metadata.preflight_scope_v2` and `fresh_pdb_data.build_scope_v2(document, pe_path)`. Existing v1 API and output remain unchanged. Unknown linkage emits flags-zero S_PUB32, no inferred type/module/export visibility. Qualified namespace-internal typed objects emit S_LDATA32 with their module identity. Preserve storage IDs through fresh metadata promotion.

Historical synthetic capacity: 100,000 publics, 5,000 procedures and 1,000 data objects (200 unknown-linkage names and 800 typed objects). LLVM 19.1.7 accepted the saved PDB. Function-local statics, TLS and addressless constants are outside this profile.

## Background reading

See [debug information](../../concepts/DEBUG_INFORMATION.md), [CodeView symbols](../../concepts/CODEVIEW.md) and [evidence](../../concepts/EVIDENCE.md).
