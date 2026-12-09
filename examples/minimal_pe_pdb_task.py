"""Small, read-only PE+PDB example for the single three-argument task runner.

Input ZIP: minimal.exe and minimal.pdb from tests/fixtures/minimal_pe_pdb/.
"""

def main(ctx):
    image=ctx.pe.open('minimal.exe')
    with ctx.pdb.open('minimal.pdb') as symbols:
        info=symbols.info()
        types=symbols.tpi()['records']
        publics=symbols.publics()
    result={
        'pe_kind':image.pe_kind,
        'machine':image.machine,
        'entry_point_rva':image.entry_point_rva,
        'image_base':image.image_base,
        'pdb_guid_bytes':info['guid_bytes'],
        'pdb_age':info['age'],
        'complete_type_names':sorted(r.name for r in types if r.name and not r.forward),
        'public_functions':sorted(p.name for p in publics),
        'input_files':['minimal.exe','minimal.pdb'],
    }
    ctx.emit.json('findings/minimal_pe_pdb.json',result)
    ctx.report.metric('tpi_records',len(types))
    ctx.report.metric('public_symbols',len(publics))
