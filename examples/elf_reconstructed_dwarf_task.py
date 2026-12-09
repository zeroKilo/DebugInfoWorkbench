"""Opt-in fresh companion: input source ELF and explicit reconstructed catalog."""
def main(ctx):
    data,report=ctx.elf.build_reconstructed_dwarf('reconstructed.json','witness.stripped.so')
    ctx.emit.bytes('candidates/witness.so.debug',data)
    ctx.emit.json('findings/reconstructed_dwarf.json',report)
    ctx.report.metric('physical_symbols',report['physical_symbols_written'])
    ctx.report.metric('typed_definitions',report['counts']['typed_definitions'])
    ctx.report.note('Detached ELF/DWARF companion; source unmodified; manual association.')
