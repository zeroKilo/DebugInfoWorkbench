# External specifications and tools

These are sources for understanding the formats independently of Workbench. Prefer the standard or producer documentation appropriate to your input version and architecture. The linked documents describe capabilities beyond this project's supported profiles.

## Windows native formats

| Resource | What to read it for |
| --- | --- |
| [Microsoft PE/COFF format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) | Image headers, sections, addresses and data directories |
| [LLVM native PDB overview](https://llvm.org/docs/PDB/index.html) | PDB container and stream organization |
| [LLVM MSF file format](https://llvm.org/docs/PDB/MsfFile.html) | Blocks and stream directory |
| [LLVM TPI/IPI streams](https://llvm.org/docs/PDB/TpiStream.html) | Record namespaces, layout and indexing |
| [LLVM DBI stream](https://llvm.org/docs/PDB/DbiStream.html) | Modules, mappings and stream references |
| [LLVM CodeView type records](https://llvm.org/docs/PDB/CodeViewTypes.html) | Type record categories and encodings |
| [LLVM CodeView symbol records](https://llvm.org/docs/PDB/CodeViewSymbols.html) | Symbol records and references |
| [Microsoft PDB repository](https://github.com/microsoft/microsoft-pdb) | Producer implementation material and record definitions; not an exhaustive normative format specification |

LLVM's native PDB documentation is a technical format reference from an independent implementation, not a claim that Microsoft publishes a complete PDB standard. The Microsoft repository is useful primary producer evidence; its source is subject to its own terms.

## ELF, DWARF and ABI

| Resource | What to read it for |
| --- | --- |
| [ELF generic ABI](https://gabi.xinuos.com/) | ELF headers, symbols, sections and loading segments; note revision/draft status |
| [DWARF Standards Committee](https://dwarfstd.org/) | Versioned DWARF standards, including v4 and later versions |
| [Arm ABI specifications](https://github.com/ARM-software/abi-aa) | Select AAPCS32 for procedure calls and AAELF32 for ELF conventions |
| [Microsoft x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention) | Windows x64 argument and return handling |
| [Microsoft argument passing and naming conventions](https://learn.microsoft.com/en-us/cpp/cpp/argument-passing-and-naming-conventions) | Platform-specific calling convention overview |

## Independent tools

- [LLVM llvm-pdbutil](https://llvm.org/docs/CommandGuide/llvm-pdbutil.html): inspect native PDB streams, types, symbols and indices. Available operations depend on the installed LLVM version.
- [GNU readelf](https://sourceware.org/binutils/docs/binutils/readelf.html): inspect ELF headers, symbols and DWARF records.

The explanations and simplified diagrams in [Concepts](../concepts/INDEX.md) are original teaching material based on these public references and the repository's own fixture observations. They are not copies of external specifications or replacements for them.
