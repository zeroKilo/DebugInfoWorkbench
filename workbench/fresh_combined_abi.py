"""Opt-in composition of the bounded ABI and neutral typed-address envelopes.

All metadata is re-admitted in the same call. No public admission token, native
neutral type carrier or original module ownership is fabricated.
"""
import copy
import json
from pathlib import Path
from . import fresh_abi_metadata as abi, fresh_typed_address as ta, fresh_metadata as fm
from . import fresh_data_metadata as dm, fresh_pdb_data as dw
from .metadata_primitives import unique_object
from .errors import PdbError

SCHEMA = 'pe_pdb_workbench.fresh_combined_abi.v1'
PROFILE = 'x64_indexed_abi_scoped_companion_v1'
CATALOG_SCHEMA = 'pe_pdb_workbench.combined_abi_catalog.v1'
MAX_BYTES = 64 * 1024 * 1024


def fail(code):
    raise PdbError('FRESH_COMBINED_ABI_' + code)


def load_document(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: fail('DUPLICATE_JSON_KEY')), parse_constant=lambda _: fail('INVALID_JSON_CONSTANT'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PdbError('FRESH_COMBINED_ABI_INVALID_JSON') from exc


def stamp(payload):
    fm._keys(payload, ('schema','profile','abi','typed_address'))
    return {**copy.deepcopy(payload), 'manifest': {'payload_sha256':abi.digest(payload)}}


def build(document, pe_path, *, compiler=None):
    document = copy.deepcopy(document)
    fm._keys(document, ('schema','profile','abi','typed_address','manifest'))
    if (document['schema'],document['profile']) != (SCHEMA,PROFILE):
        fail('PROFILE')
    payload = {k:v for k,v in document.items() if k != 'manifest'}
    raw = fm.canonical_bytes(payload)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    if document['manifest'] != {'payload_sha256':abi.digest(payload)}:
        fail('MANIFEST_DRIFT')
    a = document['abi']; t = document['typed_address']
    abi_plan, ipi, pins = abi._preflight(a,pe_path)
    data_plan, assertions = ta._preflight(t,pe_path)
    # Full equality, not merely a match of names or TypeIndices.
    if data_plan['ipi'] is None or fm.canonical_bytes(data_plan['ipi']) != fm.canonical_bytes(a['ipi']):
        fail('IPI_ENVELOPE_MISMATCH')
    if (data_plan['pins']['pe_sha256'],data_plan['pins']['metadata_sha256']) != (pins['pe_sha256'],pins['metadata_sha256']):
        fail('SOURCE_PIN_MISMATCH')
    # Reuse the independently admitted IPI plan; no nested admission is exported.
    candidate = dw._build_admitted(t['data'],pe_path,data_plan,ipi,compiler=compiler,scope_v2=True,_abi_plan=abi_plan)
    report = candidate.report
    abi._annotate(candidate,a,abi_plan,{'signatures':{k:{'type_index':v['tpi_signature_index']} for k,v in report['ipi_crosswalk'].items()},'identity_crosswalk':report['crosswalk']})
    report.update(combined_schema=SCHEMA,combined_profile=PROFILE,combined_input_sha256=document['manifest']['payload_sha256'])
    inner = ta._catalog(t,data_plan,assertions,report)
    catalog = {'schema':CATALOG_SCHEMA,'profile':PROFILE,'combined_input_sha256':report['combined_input_sha256'],
               'abi_metadata_sha256':report['abi_metadata_sha256'],'abi_function_options':report['abi_function_options'],
               'abi_udt_properties':report['abi_udt_properties'],'typed_address_catalog':inner,'evidence_certified':False}
    return candidate,{**catalog,'manifest':{'payload_sha256':abi.digest(catalog)}}


def verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None):
    from .pdb import PDB
    candidate, expected = build(document,pe_path,compiler=compiler)
    if fm.canonical_bytes(catalog) != fm.canonical_bytes(expected):
        fail('CATALOG_DRIFT')
    with PDB(pdb_path) as saved:
        if len(saved.msf.streams) != len(candidate.streams):
            fail('NATIVE_STREAM_COUNT')
    result=dw.verify_saved(pdb_path,candidate.report,pe_path)
    return {'saved_pdb':result,'counts':expected['typed_address_catalog']['counts'],'catalog_sha256':abi.digest(expected)}
