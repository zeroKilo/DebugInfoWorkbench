"""Experimental G3 creation task (not a release-approved seed).

python workbench.py input.zip examples/fresh_pdb_g3_task.py output.zip
Input ZIP: image.exe, fresh_metadata.json; no source PDB required.
"""

def main(ctx):
    candidate=ctx.pdb.build_fresh_pdb_g3('fresh_metadata.json','image.exe')
    candidate.write(ctx.emit.path('experimental/fresh_candidate_G3.pdb'))
    ctx.emit.json('findings/fresh_g3_manifest.json',candidate.report)
    ctx.report.metric('fresh_pdb_g3','EXPERIMENTAL_NOT_RELEASE_CERTIFIED')
    ctx.report.metric('fresh_pdb_g3_type_count',candidate.report['type_count'])
    ctx.report.metric('fresh_pdb_g3_public_count',candidate.report['symbol_count'])
    ctx.report.note('G3 experimental saved PDB; independent DIA/IDA acceptance not passed')
