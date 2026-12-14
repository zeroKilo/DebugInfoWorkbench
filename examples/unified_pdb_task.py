"""Input ZIP: minimal.exe and one or more sealed unified metadata fragments.

The sample declaration is hypothetical, not a reconstruction of the PE's ABI.
"""
def main(ctx):
    pdb = ctx.pdb.create('minimal.exe')
    # Optional sealed fragments from earlier research, in any ingestion order.
    for name in sorted(ctx.files.list()):
        if name.startswith('metadata/') and name.endswith('.json'):
            pdb.add_metadata(name)
    pdb.add_metadata(pdb.fragment(types=[{
        'id': 'doc:ExampleValue', 'name': 'ExampleValue', 'kind': 'struct',
        'decision': 'RETAIN_COMPLETE', 'size': 4,
        'fields': [{'name': 'value', 'offset': 0, 'type': {'builtin': 'uint32'}}],
        'evidence': ['Synthetic documentation declaration, not recovered native ABI.'],
    }]))
    admission = pdb.validate()
    ctx.emit.json('findings/unified_admission.json', admission)
    ctx.emit.json('findings/unified_metadata.json', pdb.snapshot())
    report = pdb.save('candidate/unified.pdb')
    ctx.emit.json('findings/unified_saved.json', report)
    ctx.report.metric('candidate_saved', True)
