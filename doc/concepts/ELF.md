# ELF: sections, segments and symbols

The Executable and Linking Format (ELF) represents executable images, shared libraries and relocatable objects on many platforms. This chapter uses an ARM32 shared library because that is the qualified Workbench ELF target, not because ELF itself is ARM-specific.

## Two views of a file

```text
ELF header
   ├── program headers ──> segments: the loading view
   │       PT_LOAD: file bytes, virtual address, memory size
   └── section headers ──> sections: the linking/analysis view
           .text, .data, .bss, .dynsym, .debug_info, ...
```

One loadable segment can cover multiple sections. Some sections, such as debug information, are not part of the loaded image. A section table and program header table are different descriptions; a section index is not a segment index. The general ELF format includes cases without either of these tables, depending on file kind.

| Field | What it tells you |
| --- | --- |
| ELF class | 32-bit or 64-bit ELF representation |
| Data encoding | Little-endian or big-endian byte order |
| Machine | Target architecture |
| Type | Object, executable, shared object, or another declared file kind |
| Flags | Architecture-specific ABI information |
| `p_filesz` / `p_memsz` | Amount of file data and memory extent in a segment |
| `sh_type` / `sh_size` | Section kind and declared extent |

The file header's class is not a full calling convention. Use architecture and ABI flags alongside the declarations.

## Symbols and their addresses

ELF symbol tables contain names (via string-table references), values, sizes, binding, visibility and section associations. `.dynsym` supplies dynamic-linking symbols; `.symtab`, when present, may include many more local and global records. The same source entity may occur in multiple physical tables. Undefined symbols refer to definitions elsewhere. A symbol's size can be zero or insufficient evidence for the entire code range.

The value field's interpretation depends on the object kind and architecture. In the supported ARM ELF shared-object case, function symbol values may use a low-bit Thumb marker. The link-time code address is the value with that marker removed where applicable, not an instruction at an odd byte offset. Workbench keeps `raw_value`, `code_address` and `thumb` separate.

## Inspect a real zero-fill section

Runnable from the root:

```python
from workbench.elf import inspect

inv = inspect('tests/fixtures/elf_arm32_recovered/witness.stripped.so')
assert inv.summary()['elf_class'] == 32
bss = next(s for s in inv.sections if s['name'] == '.bss')
assert bss['type'] == 8 and bss['size'] == 4  # SHT_NOBITS
assert inv.segments[4]['file_size'] == 4
assert inv.segments[4]['mem_size'] == 8
print(bss['size'], inv.segments[4]['mem_size'])
```

Expected output: `4 8`. The last four bytes of that loadable segment are not supplied as four object bytes from the file. The section's declared file offset does not make an SHT_NOBITS section file-backed. See [Addresses](ADDRESSES.md).

## Workbench scope

`ctx.elf.inspect(name)` is the task wrapper for [the read-only ELF inspector](../../workbench/elf.py). The current qualified reader covers bounded little-endian ELF32 ARM EABI5 input; generation profiles narrow the contract further to particular image types, identities and records. ELF64, ARM64 and arbitrary big-endian targets are not qualified generation targets. A detached debug companion does not modify the source ELF.

Continue with [DWARF](DWARF.md), the [ELF inspection tutorial](../tutorials/ELF_INSPECTION.md), or the [companion tutorial](../tutorials/ELF_DWARF_COMPANION.md).

References: [ELF generic ABI](https://gabi.xinuos.com/) (the linked site includes draft revisions), [Arm ABI specifications](https://github.com/ARM-software/abi-aa), [GNU readelf manual](https://sourceware.org/binutils/docs/binutils/readelf.html).
