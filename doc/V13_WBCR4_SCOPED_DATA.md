> Historical technical contract retained for reference. Check the current runtime and profile before using it. Historical evidence archives are not distributed in this snapshot.

# WBCR4 — V13.241.426 scoped STABLE qualification

Opt-in `pe_pdb_workbench.fresh_data_metadata.v2` with `x64_non_tls_scoped_objects_v2`; use `fresh_data_metadata.preflight_scope_v2` and `fresh_pdb_data.build_scope_v2(document, pe_path)`. Existing v1 API and output remain unchanged. See P04 (historical or external reference not included in this snapshot) for native record details and P05 (historical or external reference not included in this snapshot) for capacity reproduction. Unknown linkage emits flags-zero S_PUB32, no inferred type/module/export visibility. Qualified namespace-internal typed objects emit S_LDATA32 with their module identity. Preserve storage IDs through fresh metadata promotion.

Full initial versioned regression: 3,731 passed, 5 release-identity failures, 40 skipped, 1,616 subtests passed, 255 modules. The five failures were stale current-counter assertions. Corrected only these historical test expectations and replayed all five affected modules: 12 passed, zero failures. No native runtime changes after full regression. Promotion-specific documentation/header assertions replayed on final sealed extraction. The initial run and targeted replay are separate, not additive.

Capacity: 100,000 publics, 5,000 procedures, 1,000 unique data objects including 200 unknown-linkage names, 800 typed. LLVM 19.1.7 full dump accepted, zero stderr; repeat builds byte-identical. Four v1 PDBs unchanged; report differences limited to actual_generator version label. Prior stable V13.240.424 and all historical runtime ledgers immutable. Function-local statics, TLS, addressless constants and legacy v1 empty PSI not newly qualified. No target data qualification or IDA consumer approval claimed.

Next maintenance cycle: OPT R005 — DWARF generation performance.
