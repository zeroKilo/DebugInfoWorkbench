# Glossary

A quick lookup for the tutorials. Format specifications and detailed record contracts are separate from these introductory definitions.

| Term | Meaning |
| --- | --- |
| --- | --- |
| ABI (application binary interface) | Rules governing how compiled code represents data, passes arguments and calls other code. |
| Address space | The coordinate system of an address, such as a file offset, RVA or loaded VA. |
| Alignment | Required placement of a value at a multiple of an alignment unit. |
| ASLR | Address space layout randomization; an image may load at a different base address. |
| Calling convention | Rules for argument passing, returns and preserved machine state. |
| Candidate | Newly generated output that still needs validation. |
| CodeView | Microsoft-originated debug record format used in native Windows PDBs. |
| Compilation unit | A grouping of debug information associated with a source compilation, often one translation unit. |
| DBI | PDB debug information stream, containing module and other debug information metadata. |
| Debug companion | Separate file containing symbolic or debug information associated with a program. |
| DIE | DWARF debugging information entry: a tagged record with attributes and possibly children. |
| DWARF | Debug information format commonly used with ELF binaries. |
| ELF | Executable and Linking Format, used by Linux and Android among others. |
| Enum | Named integral type with named values; an opaque declaration need not provide the values. |
| Evidence | Observations or declarations supporting a specific assertion about a program. |
| Field list | CodeView record containing member and other declarations. |
| File offset | Byte position within a file; not necessarily an address in memory. |
| Forward declaration | Type identity without a complete definition; it does not imply a known field layout. |
| GSI | Global Symbol Index in a native PDB. |
| IPI | PDB item information stream, containing item records such as function identities. |
| JSON | Text format for structured data; Workbench accepts particular versioned JSON contracts. |
| Layout | Sizes, alignments, offsets and storage representation of a type or object. |
| Load bias | Difference between an ELF link-time address and its corresponding runtime address. |
| Manifest | Structured inventory of files and their hashes or other declared attributes. |
| Metadata | Structured information describing a program or proposed debug records. |
| MSF | Multi-Stream Format; the container used for native PDB streams. |
| OMAP | Address mapping data for transformed layouts; not admitted by the direct ASLR validator. |
| Padding | Bytes used to satisfy layout/alignment rules, distinct from declared member storage. |
| PDB | Program Database, a Windows debug information file in the native format used here. |
| PE | Portable Executable, the file format used for Windows EXE and DLL files. |
| Preflight | Validation of inputs before a writer is asked to produce a candidate. |
| Profile | Explicitly bounded set of supported operations and representations within a metadata schema. |
| PSI | Public Symbol Index in a native PDB. |
| PT_LOAD | ELF program header describing a loadable segment. |
| RSDS | CodeView debug-directory record carrying a PDB GUID, age and path. |
| RVA | Relative virtual address, measured from a PE image's base. |
| Schema | Contract specifying the accepted shape and meaning of structured data. |
| Section | Region described in a binary's section table; some mapped bytes have no corresponding file bytes. |
| Segment | In ELF, a program-header-described region used for loading and other purposes; in PDB symbol records, a mapping identifier with different semantics. |
| SHA-256 | Cryptographic digest of bytes; useful for checking that an input matches the intended version. |
| SHT_NOBITS | ELF section kind with no corresponding section content bytes in the file. |
| Source pin | Expected input identity, such as an exact SHA-256; it binds evidence to particular bytes, not necessarily their origin or truth. |
| Stripped binary | Binary from which some symbol or debug information has been removed. |
| Symbol | Named program entity or record; not every type definition is an address-bearing symbol. |
| Thumb | ARM instruction-set state with special address/state conventions for certain function symbols. |
| TPI | PDB type information stream, containing type records and references. |
| Type namespace | The context in which a type or item index is interpreted. |
| TypeIndex | CodeView type reference; not a file offset or a program address. |
| UDT | User-defined type, for example a structure, class, union or enum in CodeView terminology. |
| VA | Virtual address in an image's address space, normally dependent on the base used. |
| Variadic | A function that accepts a variable argument tail. |
| Zero-fill | Mapped memory initialized to zero without an equivalent complete byte range in the disk file. |

See the [documentation index](../INDEX.md) to find a relevant operation.

For a fuller explanation, follow the [concept learning path](INDEX.md).

## Project, status and qualification terms

These process terms have one meaning across the repository. The [documentation standards](../contributing/DOCUMENTATION_STANDARDS.md) are their authoritative definitions.

| Term | Meaning |
| --- | --- |
| STABLE | A version accepted by the maintainer after qualification: frozen, immutable, current in `metadata/VERSION_HISTORY.json`, hosted CI green on that revision. |
| Release candidate | A fully qualified candidate waiting for hosted CI or maintainer acceptance. Not stable. |
| Development checkpoint | A verified intermediate snapshot of a development pass (e.g. `V18_P06D`); not a release and not a version bump. |
| Accepted | Explicitly accepted and frozen by the maintainer. |
| Qualified | Passed the qualification evidence defined for a named scope (tool, version and counts are named). |
| Verified / independent verification | Internal validation by the code under test versus verification with external tools (LLVM, GNU binutils). Native acceptance needs independent verification. |
| Supported / admitted | Accepted by semantic admission for output within the documented scope. A reader accepting a record does not imply writer support. |
| Held / hold | Explicit refusal with a recorded reason code; "unknown stays unknown". |
| Baseline | The previous immutable accepted STABLE archive in `VERSION_HISTORY.accepted_baseline`. |
| Freeze | The point after which a candidate tree must not change. |
| Pass | A planned development unit named `P01`, `P02`, … |
| Checkpoint | A verified snapshot of a pass with its manifest and hashes. |
| Scope | The bounded set of formats, architectures, operations and input geometry a claim covers. |
| Producer | The compiler/linker that generated an input (e.g. MSVC/LINK, Clang/LLD). |
| Evidence / claim | Observations that support a statement (claim) needing evidence. |
