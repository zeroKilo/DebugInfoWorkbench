"""V12 Pass 08: source-pinned, experimental saved x86 MSF7/CodeView PDB.

This opt-in producer assembles *previously validated* x86 TPI and function /
public symbol streams via the proven generic MSF7/DBI/indexed-TPI serializers.
It must not bypass pe32 source identity, signed machine ids or function bytes.
Independent LLVM and IDA 7.7 x86 consumer acceptance remain separate gates.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct

from . import fresh_metadata, fresh_pdb_g3, fresh_x86_symbols, gsi
from .errors import PdbError
from .pe import PE
from .pe_target_profile import WINDOWS_X86, for_pe


def _fail(code):
    raise PdbError('FRESH_X86_PDB_'+code)


def build(pe_path, graph, symbol_plan, *, ipi_plan=None):
    """Produce a fresh candidate PDB from a verified x86 source and graph.

    Only original PE section headers are copied. No code/image modification or
    original producer-stream transplantation is performed. No synthetic PDB
    success claim is made merely from this assembly step.
    """
    from .fresh_x86_types import X86FreshTypeGraph
    if type(graph) is not X86FreshTypeGraph or type(symbol_plan) is not fresh_x86_symbols.X86Symbols:
        _fail('X86_GRAPH_AND_SYMBOL_PLAN_REQUIRED')
    raw=Path(pe_path).read_bytes()
    source_digest=hashlib.sha256(raw).hexdigest()
    if source_digest!=symbol_plan.report['pe_sha256']:
        _fail('PE_PIN_MISMATCH')
    pe=PE(pe_path)
    if for_pe(pe,allow_x86=True) is not WINDOWS_X86:
        _fail('SOURCE_MACHINE_MISMATCH')
    identity=fresh_metadata.pe_identity(pe_path,allow_x86=True)
    if identity['rsds'] is None or identity['rsds']!=symbol_plan.report['pe_rsds']:
        _fail('RSDS_PIN_MISMATCH')
    result=graph.build()
    if hashlib.sha256(result.tpi_bytes).hexdigest()!=symbol_plan.report['tpi_sha256']:
        _fail('TPI_PIN_MISMATCH')
    # Revalidate independently (including every exact function code hash) so
    # a stale/modified symbol plan cannot be used to assemble a PDB.
    keys={'id','name','public_name','rva','length','code_sha256','signature_index','evidence'}
    funcs=[{k:v for k,v in row.items() if k in keys}
           for row in symbol_plan.report['source_functions']]
    fresh=fresh_x86_symbols.build(pe_path,graph,
              expected_pe_sha256=source_digest,functions=funcs,
              module_name=symbol_plan.report['module_name'],
              compiler=symbol_plan.report.get('compiler'),
              parameter_document=symbol_plan.report.get('parameter_document'))
    if (symbol_plan.module_stream!=fresh.module_stream or
        symbol_plan.global_stream!=fresh.global_stream or
        symbol_plan.public_positions!=fresh.public_positions or
        symbol_plan.report!=fresh.report):
        _fail('SYMBOL_PLAN_DRIFT')
    # Opt-in x86 IPI; require an independently validated, source-pinned plan.
    ipi_stream=fresh_pdb_g3._empty_ipi()
    ipi_hash=None
    if ipi_plan is not None:
        from .fresh_x86_ipi import X86IpiPlan, build as build_ipi
        if type(ipi_plan) is not X86IpiPlan:
            _fail('IPI_PLAN_TYPE_INVALID')
        doc=ipi_plan.report
        # Regenerate from validated original plan metadata and graph; byte
        # equality prevents forged binary records or stale type references.
        entries=[{'function_id':fid,'name':row['name'],'kind':row['kind'],
                  'owner':row['owner'],'evidence':row['evidence']}
                 for fid,row in doc['items'].items()]
        hold_rows=[{'function_id':fid,'reason':h['reason'],'evidence':h['evidence']}
                   for fid,h in doc['holds'].items()]
        verified=build_ipi(fresh,graph,items=entries,holds=hold_rows)
        if (ipi_plan!=verified or
            verified.report['source_pe_sha256']!=source_digest or
            verified.report['tpi_sha256']!=hashlib.sha256(result.tpi_bytes).hexdigest()):
            _fail('IPI_PLAN_DRIFT')
        ipi_stream=ipi_plan.ipi_stream
        ipi_hash=ipi_plan.hash_stream
    # The existing G3 serializer is architecture-neutral for the indexed
    # streams, section headers, publics and source-contribution geometry.
    # Explicitly override x64 machine ids only at the two machine-specific
    # record-writing boundaries, leaving the original x64 path untouched.
    tpi,tpi_hashes=fresh_pdb_g3._tpi_indexed(result.tpi_bytes)
    sections=pe.sections
    contributors=[]
    for row in fresh.report['source_functions']:
        address=row['address']; sec=sections[address['segment']-1]
        contributors.append(fresh_pdb_g3._seccontrib({
               'segment':address['segment'],'offset':address['offset'],
               'length':row['length'],'characteristics':sec['characteristics']},0))
    if not contributors:
        _fail('NO_FUNCTION_CONTRIBUTIONS')
    first=fresh.report['source_functions'][0]
    loc=first['address']; sec=sections[loc['segment']-1]
    first_contribution=fresh_pdb_g3._seccontrib({
        'segment':loc['segment'],'offset':loc['offset'],
        'length':first['length'],'characteristics':sec['characteristics']},0)
    # PDB DBI module descriptor uses a stream index of 11 and records the
    # symbols length excluding the four-byte CV signature.
    module_info=fresh_pdb_g3._module_info(fresh.report['module_name'],11,
                           len(fresh.module_stream)-4,first_contribution)
    dbi=fresh_pdb_g3._dbi(identity['rsds']['age'],module_info,contributors,
              sections,1,strict_modules=True,target_machine=WINDOWS_X86.machine)
    module=fresh.module_stream
    glob=fresh.global_stream
    psi=fresh_pdb_g3._public_psi(fresh.public_positions)
    gsi_data=gsi.rebuild(glob)
    names_index=12
    streams=[b'',fresh_pdb_g3._info(identity['rsds'],names_index),tpi,
             dbi,ipi_stream,b'',gsi_data,psi,glob,
             tpi_hashes,fresh_pdb_g3._section_headers(sections,pe),
             module,fresh_pdb_g3._names_stream()]
    if ipi_hash is not None:
        streams.append(ipi_hash)
    expected_streams=14 if ipi_hash is not None else 13
    if len(streams)!=expected_streams:
        _fail('STREAM_LAYOUT_INVALID')
    report={'status':'X86_G8_EXPERIMENTAL_SAVED_PDB','pe_sha256':source_digest,
            'pe_rsds':identity['rsds'],'machine':WINDOWS_X86.machine,
            'source_functions':fresh.report['source_functions'],
            'function_count':fresh.report['function_count'],
            'module_count':1,'pdb_stream_count':len(streams),
            'tpi_records':result.record_count,
            'tpi_sha256':hashlib.sha256(tpi).hexdigest(),
            'dbi_sha256':hashlib.sha256(dbi).hexdigest(),
            'module_sha256':hashlib.sha256(module).hexdigest(),
            'globals_sha256':hashlib.sha256(glob).hexdigest(),
            'ipi_policy':'explicit_partial' if ipi_plan is not None else 'empty_unqualified',
            'ipi_count':ipi_plan.report['item_count'] if ipi_plan is not None else 0,
            'ipi_held':ipi_plan.report['held_count'] if ipi_plan is not None else 0,
            'ipi_sha256':hashlib.sha256(ipi_stream).hexdigest(),
            'parameter_name_count':(fresh.report['parameter_plan']['parameter_name_count']
                                    if fresh.report['parameter_plan'] else 0),
            'semantic_acceptance':'pending_LLVM_IDA'}
    return fresh_pdb_g3.Candidate(report,tuple(streams))
