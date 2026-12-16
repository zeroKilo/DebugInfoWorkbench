"""Input ZIP: original.pdb and a sealed edits.json; never executes a target."""
def main(ctx):
    editor = ctx.pdb.edit('original.pdb')
    editor.add_metadata('edits.json')
    ctx.emit.json('findings/edit_plan.json', editor.validate())
    ctx.emit.json('findings/edit_snapshot.json', editor.snapshot())
    ctx.emit.json('findings/edit_report.json', editor.save('candidate/updated.pdb'))
