"""Input ZIP: image.exe and a sealed metadata.json. Never executes the PE."""
def main(ctx):
    pdb = ctx.pdb.create('image.exe')
    pdb.add_metadata('metadata.json')
    ctx.emit.json('findings/admission.json', pdb.validate())
    ctx.emit.json('findings/metadata.json', pdb.snapshot())
    result = pdb.save('candidate/image.pdb')
    ctx.emit.json('findings/saved.json', result)
    if 'companion' in result:
        ctx.emit.json('findings/companion.json', result['companion'])
        ctx.emit.json('findings/companion_verification.json',
                      pdb.verify_companion('candidate/image.pdb', result['companion']))
