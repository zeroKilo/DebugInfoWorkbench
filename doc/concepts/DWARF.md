# DWARF: describing programs with entries and attributes

DWARF is a standardized debug information format used by compilers and debuggers on many platforms. It is independent of ELF as a specification, although ELF files often carry DWARF sections. A DWARF version is not an ELF class: DWARF v4 and DWARF v5 are revisions of the debug format, while ELF32 and ELF64 describe an object-file representation.

## Entries form a description graph

A Debugging Information Entry (DIE) has a tag indicating what it describes, attributes with values, and possibly children. References connect related entries. A compilation unit groups descriptions. A type is usually described once and referenced from functions, fields or variables that use it.

```text
Illustrative compilation unit
  DW_TAG_compile_unit
     ├── DW_TAG_base_type             int
     ├── DW_TAG_structure_type        Person
     │     └── DW_TAG_member          age --> int
     ├── DW_TAG_pointer_type          --> Person
     └── DW_TAG_subprogram            GetAge --> return type int
           └── DW_TAG_formal_parameter person --> pointer type
```

The indentation denotes child relationships, while arrows denote references. Actual order and reference forms depend on the encoding. Attributes can describe names, byte sizes, member locations, code ranges and types. Names and addresses are optional in some cases, so a parsed DIE is not automatically a complete description.

## Where entries are encoded

| Section commonly encountered | Role |
| --- | --- |
| `.debug_info` | Unit headers and encoded DIEs |
| `.debug_abbrev` | Abbreviation declarations describing tags and attribute encodings |
| `.debug_str` | Shared string data |
| `.debug_line` | Source line information, when present |
| `.debug_ranges`, `.debug_rnglists` | Range-list representations used by different revisions |
| `.debug_loc`, `.debug_loclists` | Location-list representations used by different revisions |

Not all sections are mandatory or emitted by Workbench. An abbreviation describes the shape of an entry; it is not a type index. A DIE reference is interpreted according to its form and context, not as a program address. Variable locations can be expressions rather than simple addresses.

## Inspecting a generated companion

The [companion tutorial](../tutorials/ELF_DWARF_COMPANION.md) produces a separate `witness.so.debug` with the supplied fixture's link-time identities. After running that tutorial, compare the symbol table and DIE descriptions:

```sh
readelf -Ws companion-result/candidates/witness.so.debug
readelf --debug-dump=info companion-result/candidates/witness.so.debug
```

The first command reports named ELF symbols and the second reports three `DW_TAG_subprogram` entries and associated type/parameter information. These are complementary views. A name in a symbol table is not necessarily a typed DWARF subprogram. The fixture's original binary remains unchanged.

## Workbench scope

The supported detached fresh and reconstructed companions use bounded DWARF v4 generation for little-endian ARM32 ELF shared objects. The [metadata preflight](../guides/elf/DWARF_METADATA_PREFLIGHT.md), [generation guide](../guides/elf/DWARF_GENERATION.md) and [tutorial](../tutorials/ELF_DWARF_COMPANION.md) describe different supported paths. Do not assume arbitrary compilation units, source line recovery, location expressions, arbitrary inheritance, or every standard tag are supported by the writer. Newer DWARF standards do not by themselves extend the Workbench.

Association with the source program and successful importer display remain separate from format validation. See [Evidence and validation](EVIDENCE.md).

References: [DWARF Standards Committee](https://dwarfstd.org/) (select the required standard version there), [GNU readelf](https://sourceware.org/binutils/docs/binutils/readelf.html).
