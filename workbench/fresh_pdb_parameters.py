"""Experimental name-only S_LOCAL PDB construction, no storage inference.

The wrapper may contain either unchanged v16 metadata or an unchanged v1/v2/v3
IPI envelope. In both cases its TPI, IPI, public and procedure *type* records
are produced through the existing frozen builders.
"""
from . import (fresh_parameter_names, fresh_type_plan,
               fresh_ipi_plan, fresh_pdb_g3)
from .errors import PdbError


def build(document, pe_path, *, compiler=None):
    admission,pins,admitted_ipi=fresh_parameter_names._preflight(document,pe_path)
    base=admission['base_metadata']
    ipi_doc=admission['ipi_metadata']
    if ipi_doc is not None:
        plan=fresh_ipi_plan._build_admitted(ipi_doc,pe_path,admitted_ipi,pins,
            hash_stream_index=12+len(base['modules']), static_members=True)
        graph=plan.graph
    else:
        plan=None
        graph=fresh_type_plan._build_admitted(base,pe_path,pins)
    candidate=fresh_pdb_g3._assemble(base,pe_path,pins,graph,
        ipi_plan=plan,compiler=compiler,parameter_plan=admission)
    if candidate.report['parameter_metadata_sha256']!=admission['metadata_sha256']:
        raise PdbError('FRESH_PARAMETER_ADMISSION_DRIFT')
    return candidate
