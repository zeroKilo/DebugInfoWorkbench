"""Read-only source-pinned canonical symbol admission."""
def main(ctx):
    dwarf = ctx.elf.create('witness.stripped.so', language='c11')
    dwarf.add_metadata('canonical_dwarf.json')
    report = dwarf.validate()
    ctx.emit.json('findings/recovered_symbols.json', report)
    ctx.report.metric('symbol_admission_status', report['status'])
    ctx.report.metric('symbols_admitted', report['counts']['symbols'])
    ctx.report.note('Read-only admission; no ELF or DWARF file emitted.')
