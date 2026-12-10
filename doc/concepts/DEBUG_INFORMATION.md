# What is debug information?

Imagine you have a compiled program that displays a person's age. The source may have a function `GetAge(const Person* person)`, but the processor only needs instructions, registers, addresses and data. A debugger can display those instructions without knowing the source-level name or the meaning of the data. Debug information supplies the additional descriptions.

```text
Source files                Compiler and linker
  names, types, code  ─────────────────────────┐
                                              │
                       ┌──────────────────────┴────────────────────┐
                       ▼                                           ▼
                  Program image                            Debug information
                  instructions/data                        names/types/locations
                       │                                           │
                       └────────── analysis tool/debugger ─────────┘
```

A compiler can store descriptions inside the program, in a separate file, or in both. Stripping removes selected information; it does not necessarily remove every exported name. Optimization can also merge, inline or eliminate source-level constructs, so there is no general one-to-one relationship between source declarations and machine instructions.

## What are we describing?

| Information | Example | Why it matters |
| --- | --- | --- |
| Function identity | `GetAge` at a verified address | Navigation and call references |
| Function signature | `int GetAge(const Person*)` | Arguments and return interpretation |
| Data identity | `current_person` at a verified address | Identifying storage |
| Type definition | `Person`, size and member offsets | Interpreting object memory |
| Type reference | A pointer to `Person` | Linking declarations together |
| Location or range | A function's start and length | Matching information to code |
| Source position | A filename and line number | Source-level debugging, if available |

A type is not necessarily a symbol at a program address. Conversely, an address-bearing symbol may have a name but no associated type. A function's name, range, parameter types and parameter names are distinct assertions. Recovering one does not automatically establish the others.

## How Windows and ELF workflows differ

For native Windows programs, the PE executable may reference a PDB, which contains CodeView records and indexing information. In the ELF ecosystem, symbols can exist in ELF symbol tables and richer descriptions in DWARF sections. Separate debug companions let us preserve the original image while supplying additional information to a compatible consumer.

PDB and DWARF have different reference systems. A CodeView TypeIndex is not a DWARF entry offset. Do not copy integer identifiers across formats or builds as though they meant the same thing.

## Where Workbench fits

Workbench accepts qualified information supplied by a task and reads or writes supported binary records. It does not derive original source from arbitrary executable bytes. When you have a declaration, reference build, documented layout or other suitable evidence, describe that evidence in metadata, validate it, and generate a candidate in a separate output location. See [Evidence and validation](EVIDENCE.md).

Try the [PE/PDB inspection tutorial](../tutorials/PE_PDB_INSPECTION.md) and the [DWARF generation tutorial](../tutorials/ELF_DWARF_COMPANION.md). Both use known examples rather than assuming a reconstructed declaration is automatically true.

Further reading: [LLVM PDB documentation](https://llvm.org/docs/PDB/index.html) and the [DWARF standard site](https://dwarfstd.org/).
