"""Opt-in fresh PDB with compiler-style direct TPI procedures and indexed IPI.

No donor PDB. The envelope is independently admitted and the nested v16
catalog retains its original layout/identity rules. Experimental until the
saved-file, scale and external importer gates complete.
"""
from . import fresh_ipi_metadata, fresh_ipi_plan, fresh_pdb_g3
from .errors import PdbError


def build(document, pe_path, *, compiler=None):
    admission,pins=fresh_ipi_metadata._preflight(document,pe_path)
    base=document['metadata']
    # Stream IDs 0..10 fixed, module streams starting at 11, then /names.
    plan=fresh_ipi_plan._build_admitted(document,pe_path,admission,pins,hash_stream_index=12+len(base['modules']),static_members=True)
    candidate=fresh_pdb_g3._assemble(base,pe_path,pins,plan.graph,ipi_plan=plan,compiler=compiler)
    if candidate.report['ipi_metadata_sha256']!=admission['metadata_sha256']:
        raise PdbError('FRESH_IPI_ADMISSION_DRIFT')
    candidate.report['ipi_schema']=admission['schema']
    candidate.report['ipi_profile']=admission['profile']
    return candidate
