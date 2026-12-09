# Snapshot notes

This repository-preparation snapshot is based on **13.246.442 STABLE** (originally PDB Workbench). One unrelated optional engine-specific reader is excluded pending provenance review; its context entry point fails explicitly. The native binary/debug-information implementation is unchanged. The complete history is retained in the private development archive. No V14 promotion or new runtime qualification is claimed.

Recent qualified features include ASLR arithmetic and mapping validation, corrected CodeView TPI name hashing, bounded aggregate-return/constructor/variadic and callable signatures, opaque enum parameters, scoped data, typed-address companions, x86 PE/PDB support, and ARM32 ELF/DWARF support. Each is subject to its specific profile and limitations.
