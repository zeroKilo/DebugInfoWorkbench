"""Input ZIP: image.dll and sealed unified metadata.json with companion assertions."""
def main(ctx):
    pdb = ctx.pdb.create('image.dll')
    pdb.add_metadata('metadata.json')
    ctx.emit.json('findings/admission.json', pdb.validate())
    result = pdb.save('candidate/combined.pdb')
    ctx.emit.json('findings/saved.json', result)
    if 'companion' in result:
        catalog = result['companion']
        ctx.emit.json('findings/companion.json', catalog)
        checked = pdb.verify_companion('candidate/combined.pdb', catalog)
        ctx.emit.json('findings/companion_verification.json', checked)
    ctx.emit.json('findings/metadata.json', pdb.snapshot())
