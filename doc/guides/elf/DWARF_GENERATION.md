> Historical profile reference. Check the current runtime before using it.

# Fresh ELF/DWARF generation (v7 profile)

API_VERSION=1. The canonical command remains `python workbench.py input.zip task.py output.zip`.
This guide describes the historical v7 metadata profile.

## Supported scope

Fresh detached DWARF v4 companions for little-endian ELF32 ARM EABI5 ET_DYN, with exact source SHA, section geometry and original symbol identities. Metadata profiles v1–v7 remain available; use v7 for explicitly evidenced forward kinds, exact enum representation, bitfields, nonvirtual inheritance, owner/receiver method relationships and a restricted virtual-slot model. Older profile outputs remain unchanged. Reports retain historical `EXPERIMENTAL_DWARF_*` status identifiers for API compatibility; these are profile names, not a claim that a target reconstruction is accepted.

The writer supports one compilation unit, verified base/integral, pointer/reference, typedef, fixed arrays, complete native structures/classes/unions, empty forwards, enums, nonvirtual multiple bases, naturally aligned bitfields, ordinary and static/const member functions and restricted virtual methods. It emits only admitted evidence, not invented native layouts. Source ELF is read-only. No full source reconstruction, ELF rewriting, source-line/local variable recovery, virtual inheritance, arbitrary nested vtable/override/pure-virtual reconstruction, or packed bitfield layout is certified. A typed artificial vptr is intentionally not emitted.

## Portable task interface

- `ctx.elf.inspect(name, expected_sha256=...)` inventories the source.
- `ctx.elf.preflight_dwarf_metadata(metadata_name, elf_name)` validates the catalog.
- `ctx.elf.build_fresh_dwarf(metadata_name, elf_name)` returns `(bytes, report)`; use `ctx.emit.bytes` and `ctx.emit.json` to save output.
- Profile schema: `workbench.elf_dwarf.fresh_metadata.v7`; profile: `elf32_arm_eabi5_dwarf4_detached_verified_forward_kinds`.
- Input JSON cap 32 MiB; upper validation bounds are not measured capacity claims. Verified synthetic capacity: 25,000 typed functions / 31,500 physical symbols. PDB 200k capacity remains a separate prior qualification.
- Example: `examples/elf_reconstructed_dwarf_task.py`; source and metadata fixtures under `tests/fixtures/elf_arm32/`.

## Consumer limitations

Historical IDA 7.7 SP1 tests verified selected saved addresses, sizes and signatures. Scoped/unsigned enum presentation, native method/vtable attachment and virtual pointer display were not fully established. Use the Load DWARF File plugin with the original target loaded first. The companion does not fabricate a debuglink or build-id. Consumer behavior is separate from native DWARF validity.

## Background reading

See [ELF](../../concepts/ELF.md), [DWARF](../../concepts/DWARF.md), [type layout](../../concepts/TYPE_LAYOUT.md) and [ABI](../../concepts/ABI.md).
