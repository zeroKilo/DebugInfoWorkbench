# Changelog

## 13.246.442 — public source edition

- Read-only ASLR address and direct section-mapping validation for PE32 and PE32+.
- Correct CodeView TPI name hashing for newly authored records and integrated verifiers.
- Bounded constructor, aggregate-return, variadic and callable signatures; qualified void pointers and opaque enum parameters.
- Scoped data and typed-address companions, read-only nested type declarations, x86 PE/PDB and ARM32 ELF/DWARF support.

Each capability is subject to its metadata profile and documented limitations. The public edition does not include the optional engine-package reader. See [test results](../PUBLIC_TEST_RESULTS.md) for the verification scope.

### Documentation update

Public-facing guides clarify current contracts, remove obsolete preparation instructions and retain relevant historical format notes. No runtime or CLI changes.
