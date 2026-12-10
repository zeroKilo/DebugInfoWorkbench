# Inspect an ARM32 ELF library

ELF is a file format used by Linux and Android among other systems. Shared libraries often have the `.so` extension. This tutorial uses a small stripped, little-endian ARM32 library. The Workbench host can be x86-64: the binary is parsed, not executed.

## Run the example

```sh
python -m zipfile -c elf-input.zip tests/fixtures/elf_arm32/fixture.stripped.so
python workbench.py elf-input.zip examples/elf_inventory_task.py elf-output.zip
```

Open `findings/elf_inventory.json` inside `elf-output.zip`. The `status` field is `ELF32_ARM_EABI5_READ_ONLY`; `elf_class` is 32 and `endianness` is `little`. `has_debug_info` is false for this stripped fixture. `section_count`, `segment_count` and `dynamic_symbol_count` summarize existing records, not reconstructed definitions.

## Understand the calls

The [actual task](../../examples/elf_inventory_task.py) uses `ctx.elf.inspect('fixture.stripped.so')` to return an inventory object and `inv.summary()` to produce a JSON-friendly dictionary. It does not create any companion file. The report includes a source hash, useful for checking which binary was inspected.

This reader's qualified scope is not every ELF file. In particular, do not assume ELF64 or arbitrary machine architectures are supported. See [metadata preflight](../guides/elf/DWARF_METADATA_PREFLIGHT.md) before creating debug information.

Next: [generate a DWARF companion](ELF_DWARF_COMPANION.md).

## Background reading

See [ELF](../concepts/ELF.md) and [addresses](../concepts/ADDRESSES.md) to understand the section, segment and symbol fields.
