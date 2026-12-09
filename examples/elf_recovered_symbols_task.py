"""V10-R01 read-only source-pinned recovered symbol admission."""
def main(ctx):
    report = ctx.elf.preflight_recovered_symbols('recovered.json','witness.stripped.so')
    ctx.emit.json('findings/recovered_symbols.json', report)
    ctx.report.metric('symbol_admission_status',report['status'])
    ctx.report.metric('recovered_admitted',report['counts']['recovered_admitted'])
    ctx.report.note('Read-only admission; no ELF or DWARF file emitted.')
