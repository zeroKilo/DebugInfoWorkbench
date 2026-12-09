"""Opt-in G1 read-only task: PE + manifest-pinned new-PDB metadata.

    python workbench.py input.zip examples/fresh_pdb_preflight_task.py output.zip

Input members: image.exe, fresh_metadata.json. Produces diagnostic plan only,
NOT a Microsoft PDB. G2-G6 must pass before writer release.
"""

def main(ctx):
    plan=ctx.pdb.preflight_fresh_metadata('fresh_metadata.json','image.exe')
    ctx.emit.json('findings/fresh_metadata_preflight.json',plan)
    ctx.report.metric('fresh_metadata_g1',plan['status'])
    ctx.report.metric('fresh_metadata_type_count',plan['counts']['types'])
    ctx.report.note('G1 only: no PDB output or TypeIndex allocation is authorized')
