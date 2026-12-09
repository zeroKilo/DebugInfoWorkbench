"""Fresh linked PDB + IPI. Input ZIP: image.exe, ipi_metadata.json.

python workbench.py input.zip examples/fresh_pdb_ipi_task.py output.zip
"""
def main(ctx):
    candidate=ctx.pdb.build_fresh_pdb_ipi('ipi_metadata.json','image.exe')
    candidate.write(ctx.emit.path('experimental/fresh_candidate_IPI.pdb'))
    ctx.emit.json('findings/fresh_ipi_manifest.json',candidate.report)
    ctx.report.metric('fresh_ipi_items',candidate.report['ipi_item_count'])
    ctx.report.note('Experimental compiler-style linked direct-TPI PDB with IPI. No seed or importer certification.')
