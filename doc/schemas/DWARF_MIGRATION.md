# Offline DWARF metadata migration

The released-generation path is the canonical builder only. Historical fresh and reconstructed schema readers, profile switches and builders are not supported runtime interfaces. The V15 migration checkpoints preserve the old conversion code and reference evidence: E03A through E03B4 convert the 25 historical profiles, and E08A1 preserves the historical regression environment before removal. E08A2 preserves the canonical transport envelope before its final simplification. Keep the corresponding source ELF and original evidence with the archived metadata.

Use the exact pinned checkpoint appropriate to the original document, in an isolated offline development environment. Check the original document manifest, exact source pin and admitted row identities. Do not load old documents into the active builder by changing a schema label or replacing their source hashes. A successful old-format conversion does not waive current semantic admission.

For **pre-E08B canonical development documents only**, the policy included a transitional `capabilities` list. E08B removes that list and retains exactly `language` and `capacity`. The unreleased v1 schema label is retained; the old envelope now rejects with `POLICY_PIN`. After verifying the original manifest and source pin in the pinned environment, transfer the unchanged row collections into a new builder using the exact same source, language and capacity. Seal each collection with `fragment`, stage it with `add_metadata`, then compare all rows and source pins. Record the old and new manifest hashes. Run `validate()` and native verification on the result. The development checkpoint contains the witness replay script and logs; it is not a public compatibility adapter.

The metadata revision necessarily changes after the envelope is simplified. Native bytes need not change: E08B replays all 50 qualified native companions and checks byte equality and LLVM verification. Source evidence, declaration state, physical identities and semantic validation are unchanged. Retain the original checkpoint, and never reseal an unverified or unrelated source.

## Current diagnostic names

Development-pass numbers are no longer part of ELF/DWARF error prefixes. The underlying rejection conditions and exception classes are unchanged. If a task matches error text, update its prefix from the old development name to the current operation name. The old names are not runtime aliases.

| Operation | Current prefix |
| --- | --- |
| ELF source reading | `ELF_READ_` |
| DWARF reading | `DWARF_READ_` |
| DWARF binary encoding | `DWARF_ENCODE_` |
| ELF companion packing | `ELF_PACK_` |
| Source Build-ID verification | `ELF_BUILD_ID_` |

## Pinned offline references

These archives are separate development artifacts, not runtime dependencies. Verify the SHA-256 before extraction.

| Archive | SHA-256 |
| --- | --- |
| `DebugInfo_Workbench_V15_E03B4_MIGRATION_CLOSEOUT_CHECKPOINT.zip` | `d9a9bff4d4fd129293d48313e1c2212067f9688449b9a18b6f92d0c2e1c23e1d` |
| `DebugInfo_Workbench_V15_E08A1_NATIVE_PRIMITIVES_CHECKPOINT.zip` | `9aab9549a41d7c348a76ea5bc897a4678bf865c9dc2699607632aa69dec24c14` |
| `DebugInfo_Workbench_V15_E08A2_LEGACY_REMOVAL_CHECKPOINT.zip` | `7f464fb293747a42025187c1123351d9ca78247223fd4999bd8be472289ab833` |
