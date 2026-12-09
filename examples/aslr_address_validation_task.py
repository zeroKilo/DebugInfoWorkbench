"""Offline x64 example; ZIP inputs witness.exe and witness.pdb.

Choose load bases appropriate to the target architecture. This does not
perform live debugger attachment, alter a PE, or certify symbol identity.
"""
def main(ctx):
    report = ctx.pe.validate_aslr_addresses('witness.exe', 'witness.pdb',
        load_bases=[0x180000000, 0x7ff6a8fc0000])
    ctx.emit.json('findings/aslr_addresses.json', report)
    ctx.report.metric('address_records', len(report['records']))
