# API starting reference — V13.246.442

This is the public snapshot's starting reference, not the full historical API inventory. Exact signatures, supported profiles, record admission and error behavior are defined by the linked Python modules and the qualified guides. Read the source before authoring a new task.

| Operation | Python source / example |
| --- | --- |
| Trusted task runner, context, archive | [runner](../workbench/runner.py), [archive](../workbench/archive.py), [minimal example](../examples/minimal_pe_pdb_task.py) |
| PE inspection and address translation | [PE](../workbench/pe.py), `ctx.pe.open(name)` |
| PDB inspection and types | [PDB](../workbench/pdb.py), [types](../workbench/types.py), `ctx.pdb.open(name)` |
| Fresh graph and source-pinned generation | [fresh graph](../workbench/fresh.py), [metadata](../workbench/fresh_metadata.py), [IPI](../workbench/fresh_ipi_metadata.py), [fresh task](../examples/fresh_pdb_ipi_task.py) |
| Combined ABI and typed-address companion | [combined](../workbench/fresh_combined_abi.py), [companion](../workbench/fresh_typed_address.py), [task](../examples/fresh_combined_abi_task.py) |
| ARM32 ELF inventory | [ELF](../workbench/elf.py), [inventory task](../examples/elf_r01_inventory_task.py) |
| Detached ELF/DWARF | [reconstructed DWARF](../workbench/elf_reconstructed_dwarf.py), [task](../examples/elf_reconstructed_dwarf_task.py) |
| Read-only simulated ASLR validation | [ASLR](../workbench/aslr.py), [guide](ASLR_ADDRESS_VALIDATION.md) |

Use `python workbench.py input.zip task.py output.zip`. Define `main(ctx)`, use `ctx.input(name)` for file paths, and `ctx.emit.json`, `ctx.emit.bytes` or other documented emission APIs for outputs. Input names refer to archive members; the task is trusted Python, not sandboxed. The [unified task interface](UNIFIED_TASK_INTERFACE.md) contains more detailed examples and historical notes.

All metadata must be evidence-backed, source-bound and admitted by the exact supported profile. A successful parse does not authorize editing, an accepted type does not establish a correct layout for an unrelated binary, and companion-only typing is not native typed data. See [AGENTS.md](../AGENTS.md) for validation and preservation rules.
