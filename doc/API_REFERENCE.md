# Python API reference

Start with the [detailed API behavior reference](api/behavior/INDEX.md) for documented usage and runnable examples, or the [alphabetical API signature inventory](api/INDEX.md) or search the [global A–Z index](api/A-Z.md). A [machine-readable inventory](api/inventory.json) is also available for editors and AI assistants. These source-derived entries identify task methods, direct Python interfaces, returned classes and restricted paths. The separate behavior reference now covers all 575 inventoried entries; consult the linked implementation and qualified guides for exact profile admission, output fields and errors.

| Operation | Python source / example |
| --- | --- |
| Trusted task runner, context, archive | [runner](../workbench/runner.py), [archive](../workbench/archive.py), [minimal example](../examples/minimal_pe_pdb_task.py) |
| PE inspection and address translation | [PE](../workbench/pe.py), `ctx.pe.open(name)` |
| PDB inspection and types | [PDB](../workbench/pdb.py), [types](../workbench/types.py), `ctx.pdb.open(name)` |
| Fresh graph and source-pinned generation | [fresh graph](../workbench/fresh.py), [metadata](../workbench/fresh_metadata.py), [IPI](../workbench/fresh_ipi_metadata.py), [fresh task](../examples/fresh_pdb_ipi_task.py) |
| Combined ABI and typed-address companion | [combined](../workbench/fresh_combined_abi.py), [companion](../workbench/fresh_typed_address.py), [task](../examples/fresh_combined_abi_task.py) |
| ARM32 ELF inventory | [ELF](../workbench/elf.py), [inventory task](../examples/elf_inventory_task.py) |
| Detached ELF/DWARF | [reconstructed DWARF](../workbench/elf_reconstructed_dwarf.py), [task](../examples/elf_reconstructed_dwarf_task.py) |
| Read-only simulated ASLR validation | [ASLR](../workbench/aslr.py), [guide](guides/pe/ASLR_ADDRESS_VALIDATION.md) |

Use `python workbench.py input.zip task.py output.zip`. Define `main(ctx)`, use `ctx.input(name)` for file paths, and `ctx.emit.json`, `ctx.emit.bytes` or other documented emission APIs for outputs. Input names refer to archive members; the task is trusted Python, not sandboxed. The [unified task interface](guides/TASK_INTERFACE.md) contains more detailed usage examples.

All metadata must be evidence-backed, source-bound and admitted by the exact supported profile. A successful parse does not authorize editing, an accepted type does not establish a correct layout for an unrelated binary, and companion-only typing is not native typed data. See [AGENTS.md](../AGENTS.md) for validation and preservation rules.

## Background reading

The [concept chapters](concepts/INDEX.md) explain terms used by these APIs. For format specifications and independent tools see [External references](references/INDEX.md).
