# Addresses, file offsets, RVAs and ASLR

When you see `0x140001234`, first ask **which address space is this?** A file offset counts bytes from the beginning of a disk file. A virtual address identifies a location in a mapped image. A relative virtual address (RVA) is measured from the PE image base. They are not interchangeable.

## PE address calculation

Consider a simplified section whose RVA is `0x1000`, file offset is `0x400`, raw size is `0x600`, and mapped virtual size is `0x800`. A symbol at section-relative offset `0x234` maps as follows:

```text
File:   section raw start 0x400  + 0x234 = file offset 0x634
Image:  section RVA      0x1000 + 0x234 = RVA         0x1234
Memory: loaded base + RVA                           = VA
```

At preferred base `0x140000000`, the VA is `0x140001234`. At a simulated alternate base `0x180000000`, the same RVA gives VA `0x180001234`. The section-relative offset and RVA are unchanged.

This simple formula requires the correct section mapping and bounds. If the symbol offset were `0x700`, it would be in the example's mapped virtual tail, but past the raw file-backed bytes. A file offset calculated mechanically from the raw start would not identify that object. Some mappings require additional checks, and header addresses are a separate case.

### Try a real example

Runnable from the repository root; the bundled executable is inspected, not run:

```python
from workbench.pe import PE

image = PE('tests/fixtures/minimal_pe_pdb/minimal.exe')
assert image.image_base == 0x140000000
assert image.entry_point_rva == 0x1020
assert image.rva_to_offset(image.entry_point_rva) == 0x420
assert image.va_to_rva(0x140001020) == 0x1020
print(hex(image.image_base + image.entry_point_rva))
```

Expected output: `0x140001020`. The helper `va_to_rva` uses the image's **preferred** base; for a runtime address subtract the separately verified current load base, not the preferred base. The basic `rva_to_offset` helper searches raw section ranges; a successful conversion alone is not full mapping or pair validation.

## ASLR and identity

Address space layout randomization (ASLR) may cause an image to be loaded at a different address. The presence of base relocations and the actual loader's behavior are separate facts from address arithmetic. Never assume a simulated base is usable by a real loader merely because an addition is within the address width.

Native PDB records can describe section-relative locations, so validate the PE/PDB section mapping and the input identities first. The [read-only ASLR guide](../guides/pe/ASLR_ADDRESS_VALIDATION.md) explains the supported direct mappings, record families, zero-fill storage and explicit holds. OMAP or unusual mappings are not silently treated as direct ones. `ctx.pe.validate_aslr_addresses` reports simulated calculations, not a live debugger result.

## ELF addresses are different

For a loaded ELF shared object, use its link-time virtual addresses and the verified load bias. A loadable segment describes how file-backed and memory-only bytes relate to its virtual address. Within a file-backed segment, `file_offset = p_offset + (link_time_va - p_vaddr)`; only use it after checking the segment and its extent. A runtime virtual address is `load_bias + link_time_va`, where the bias must be established for that specific mapping. The first mapping's start is not necessarily the bias. Relocatable ELF objects have other address semantics.

ARM Thumb function symbol values may encode the instruction-set state in the low bit. Keep the original value and the canonical code address distinct; see [ELF](ELF.md).

## Common errors

- Passing an absolute VA as a section-relative PDB offset.
- Using a PE RVA formula on an ELF symbol without understanding its address space.
- Treating a zero-fill location as a file-backed byte range.
- Using a stale preferred base as the runtime base.
- Reusing an address or section index from a different build.

References: [Microsoft PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format), [ELF ABI](https://gabi.xinuos.com/) and [Arm ABI](https://github.com/ARM-software/abi-aa). For concrete field definitions see [PE](PE.md) and [ELF](ELF.md).
