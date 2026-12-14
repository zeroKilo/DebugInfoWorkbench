"""Read-only unified metadata validation. Input: image.exe, metadata.json."""
def main(ctx):
    model = ctx.pdb.create('image.exe')
    model.add_metadata('metadata.json')
    ctx.emit.json('findings/unified_admission.json', model.validate())
    ctx.report.note('Metadata validated; no native PDB has been written.')
