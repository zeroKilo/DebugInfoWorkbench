# PE: the Windows executable format

Portable Executable (PE) is the native image format used for Windows `.exe` and `.dll` files. It describes the contents of the image and information needed to load it. It is related to the COFF object-file format, but an object file is not a loaded PE image.

## What is inside a PE?

```text
Disk file (simplified, not to scale)
 ┌───────────────────────────────┐
 │ DOS header / stub             │  e_lfanew points to PE signature
 │ PE signature + COFF header    │  machine, section count
 │ Optional header              │  entry point, image base, directories
 │ Section table                │  raw and virtual ranges
 ├───────────────────────────────┤
 │ .text       instructions      │
 │ .rdata      read-only data    │
 │ .data       initialized data │
 │ other section bytes          │
 └───────────────────────────────┘
```

Section names are conventions, not proof of their contents or purpose. An image can use different names. The optional header is required for ordinary executable images despite its historical name. PE32 and PE32+ differ in some field sizes and layouts; inspect both the header kind and the machine field.

| Header concept | Meaning |
| --- | --- |
| Machine | Target instruction-set architecture |
| Entry point RVA | Image-relative entry location, not necessarily source-language `main` |
| ImageBase | Preferred base for loading |
| SizeOfImage | Declared image extent in memory |
| SectionAlignment / FileAlignment | Alignment used for mapped sections and disk layout |
| Data directories | Locators and sizes for information such as imports, exceptions and debug metadata; not all are present |

## Inspect the section table

The Workbench [PE reader](../../workbench/pe.py) exposes `sections` as a list of dictionaries. Its basic fields are:

| Key | Meaning |
| --- | --- |
| `name` | Display name of section |
| `rva` | Relative virtual start |
| `virtual_size` | Declared virtual size |
| `raw_size` | Size of the disk byte range |
| `offset` | Disk offset of the raw range |
| `characteristics` | PE section flags, as an integer |

Runnable example:

```python
from workbench.pe import PE

image = PE('tests/fixtures/minimal_pe_pdb/minimal.exe')
text = image.sections_by_name('.text')[0]
assert image.pe_kind == 'PE32+'
assert text['rva'] == 0x1000
assert text['offset'] == 0x400
print(text['name'], hex(text['rva']), hex(text['offset']))
```

Expected output: `.text 0x1000 0x400`. The raw size may include alignment bytes. Do not infer the size of a function from that raw size. The complete header bytes, not just displayed section names, matter when qualifying a matched pair.

## Debug records and function ranges

A PE debug directory can contain a CodeView RSDS record with PDB identity information. Matching the embedded GUID and age to a PDB is a useful identity check, but it does not establish that every symbol or type is correct. The path in a debug record is a producer path, not a guarantee of where the matching PDB currently resides.

On supported AMD64 images, exception table entries provide begin/end RVAs and unwind information RVAs. They are useful evidence for code ranges, but not a full inventory of source functions. Small functions, fragments, and other compiler decisions can complicate the relationship. See the [PE source](../../workbench/pe.py) for the strict `runtime_functions()` helper and its separate diagnostics.

## Workbench scope

The native PE/PDB generation profiles are bounded to supported x86 and x64 cases. For basic read-only inspection use `ctx.pe.open(name)`; for checked pair mapping and alternate load-base arithmetic see [ASLR validation](../guides/pe/ASLR_ADDRESS_VALIDATION.md). These operations do not execute the PE. Do not assume a readable image is admitted by all candidate-generation APIs.

Reference: [Microsoft PE/COFF format documentation](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format). Continue with [Addresses](ADDRESSES.md) or [PDB](PDB.md).
