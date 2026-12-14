"""Generate one detached DWARF companion from source-pinned canonical metadata."""
def main(ctx):
    dwarf = ctx.elf.create('witness.stripped.so', language='c11')
    dwarf.add_metadata('canonical_dwarf.json')
    ctx.emit.json('findings/admission.json', dwarf.validate())
    ctx.emit.json('findings/metadata.json', dwarf.snapshot())
    ctx.emit.json('findings/saved.json', dwarf.save('candidate/witness.so.debug'))
