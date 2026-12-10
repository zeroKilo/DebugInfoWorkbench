"""Read-only ELF32 ARM inspection.

    python workbench.py input.zip examples/elf_inventory_task.py output.zip

Input ZIP includes fixture.stripped.so. Does NOT write a DWARF companion.
"""

def main(ctx):
    inv = ctx.elf.inspect('fixture.stripped.so')
    ctx.emit.json('findings/elf_inventory.json', inv.summary())
    ctx.report.metric('elf_profile','ELF32_ARM_EABI5_READ_ONLY')
    ctx.report.metric('dynamic_symbols',inv.summary()['dynamic_symbol_count'])
    ctx.report.note('Read-only inventory and source pin; no DWARF generated')
