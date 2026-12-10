# Changelog

## 13.247.443 — public release candidate

- Correct bounded line-free procedure-association module framing, preserving modern global-reference trailers and validating saved records.
- Complete the inventoried API and metadata references and their executable regression examples.
- Adopt the repository-local single-blank-line convention between adjacent function definitions.
- Preserve the original stable baseline and disclose historical malformed PDB controls; no expanded line-data or nonempty-reference writer support is claimed.

## 13.246.442 — public source edition

- Read-only ASLR address and direct section-mapping validation for PE32 and PE32+.
- Correct CodeView TPI name hashing for newly authored records and integrated verifiers.
- Bounded constructor, aggregate-return, variadic and callable signatures; qualified void pointers and opaque enum parameters.
- Scoped data and typed-address companions, read-only nested type declarations, x86 PE/PDB and ARM32 ELF/DWARF support.

Each capability is subject to its metadata profile and documented limitations. The public edition does not include the optional engine-package reader. See [test results](../PUBLIC_TEST_RESULTS.md) for the verification scope.

### Documentation update

Public-facing guides clarify current contracts, remove obsolete preparation instructions and retain relevant historical format notes. No runtime or CLI changes.

### Development candidates (not stable)

P08A corrects bounded line-free association module framing. P08B applies compact one-blank-line spacing, synchronizes source references and adds a spacing regression gate; no runtime behavior change is intended relative to P08A. See [qualification record](schemas/QUALIFICATION.md).
