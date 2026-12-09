"""Experimental input ZIP: combined_abi.json and image.dll."""
def main(ctx):
    from workbench import fresh_combined_abi as cb
    doc=cb.load_document(ctx.input('combined_abi.json'))
    pe=ctx.input('image.dll')
    candidate,catalog=cb.build(doc,pe)
    path=candidate.write(ctx.emit.path('experimental/combined.pdb'))
    result=cb.verify_saved(doc,pe,path,catalog)
    ctx.emit.json('findings/combined_abi_catalog.json',catalog)
    ctx.emit.json('findings/pdb_manifest.json',candidate.report)
    ctx.emit.json('findings/combined_abi_verification.json',result)
    ctx.report.note('Combined bounded ABI and scoped-data output; neutral companion types are not native PDB typed records.')
