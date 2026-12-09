"""Experimental typed-address companion over the strict WBCR4 scope-v2 writer.

No new native symbol carrier: reconstructed roots stay S_PUB32. Type references
are source metadata expressions, never guessed CodeView indices. Evidence is
caller-supplied; this module validates consistency, not authenticity.
"""
import copy
import hashlib
import json
from pathlib import Path
from . import fresh_metadata as fm, fresh_data_metadata as dm, fresh_pdb_data as dw
from .metadata_primitives import unique_object
from .errors import PdbError

SCHEMA = 'pe_pdb_workbench.fresh_typed_address.v1'
PROFILE = 'x64_neutral_typed_companion_v1'
CATALOG_SCHEMA = 'pe_pdb_workbench.typed_address_catalog.v1'
MAX_BYTES = 64 * 1024 * 1024


def fail(code):
    raise PdbError('FRESH_TYPED_ADDRESS_' + code)


def digest(value):
    return hashlib.sha256(fm.canonical_bytes(value)).hexdigest()


def load_document(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: fail('DUPLICATE_JSON_KEY')), parse_constant=lambda _: fail('INVALID_JSON_CONSTANT'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PdbError('FRESH_TYPED_ADDRESS_INVALID_JSON') from exc


def stamp(payload):
    fm._keys(payload, ('schema','profile','data','assertions'))
    return {**copy.deepcopy(payload), 'manifest': {'payload_sha256': digest(payload)}}


def _preflight(document, pe_path):
    fm._keys(document, ('schema','profile','data','assertions','manifest'))
    if (document['schema'],document['profile']) != (SCHEMA,PROFILE):
        fail('PROFILE')
    payload = {k:v for k,v in document.items() if k != 'manifest'}
    raw = fm.canonical_bytes(payload)
    if len(raw) > MAX_BYTES:
        fail('BYTE_BUDGET')
    if document['manifest'] != {'payload_sha256':hashlib.sha256(raw).hexdigest()}:
        fail('MANIFEST_DRIFT')
    data = document['data']
    plan = dm.preflight_scope_v2(data, pe_path)
    base = plan['base']
    identities = {x['id']:dict(x,size=(x.get('size') if family=='types' else fm._CV_ALIAS.get(x['underlying'],fm._BUILTIN.get(x['underlying'])))) for family in ('types','enums') for x in base[family]}
    input_rows = {r['id']:r for r in data['data_symbols']}
    admitted = {}
    for a in fm._rows(document['assertions'],limit=len(input_rows)):
        fm._keys(a, ('id','row_sha256','identity_kind','type','evidence'))
        ident = fm._string(a['id'])
        if ident not in input_rows or ident in admitted:
            fail('IDENTITY')
        row = plan['rows'][ident]
        if a['row_sha256'] != digest(input_rows[ident]):
            fail('ROW_PIN_DRIFT')
        if a['identity_kind'] != 'reconstructed':
            fail('IDENTITY_KIND')
        if row['linkage'] != 'unknown' or row['module_id'] is not None or row['type'] is not None or row['alias_of'] is not None or row.get('static_member_id') is not None:
            fail('NEUTRAL_ROOT_REQUIRED')
        fm._evidence(a['evidence'])
        if len(set(a['evidence'])) != len(a['evidence']):
            fail('DUPLICATE_EVIDENCE')
        # Callable expressions held deliberately: no companion-only callable
        # schema or dependency namespace is inferred from native data rows.
        width = dm._type_width(a['type'], identities, {})
        if row['extent'] is None or row['extent'] != width:
            fail('EXTENT_MISMATCH')
        admitted[ident] = copy.deepcopy(a)
    return plan, admitted


def _catalog(document, plan, assertions, report):
    records = []
    alias_index = {}
    for aid,ar in plan['rows'].items():
        if ar['alias_of'] is not None:
            alias_index.setdefault(ar['alias_of'], []).append((aid,ar))
    for ident,a in sorted(assertions.items()):
        r = plan['rows'][ident]
        n = report['data_crosswalk'][ident]
        if n['record_kind'] != 0x110e or n['type_index'] is not None or n['module_id'] is not None or n['linkage'] != 'unknown':
            fail('NATIVE_NEUTRAL_MISMATCH')
        if any(n[k] != r[k] for k in ('id','name','storage_id','rva','extent','address','scope','evidence')):
            fail('NATIVE_IDENTITY_MISMATCH')
        aliases = []
        for aid,ar in alias_index.get(ident, []):
            an = report['data_crosswalk'][aid]
            if an['record_kind'] != 0x110e or an['type_index'] is not None or an['name'] != ar['name'] or an['address'] != ar['address']:
                fail('NATIVE_ALIAS_MISMATCH')
            aliases.append({'id':aid,'name':ar['name'],'linkage':ar['linkage'],'module_id':ar['module_id'],'scope':ar['scope'],'evidence':ar['evidence']})
        records.append({'id':ident,'storage_id':r['storage_id'],'name':r['name'],'rva':r['rva'],'extent':r['extent'],
            'address':r['address'],'scope':r['scope'],'original_linkage':'unknown','original_module_id':None,
            'identity_kind':'reconstructed','type':a['type'],'type_evidence':a['evidence'],'storage_evidence':r['evidence'],
            'source_row_sha256':a['row_sha256'],'native_record_kind':'S_PUB32','native_type_index':None,
            'native_record_offset':n['global_record_offset'],'native_typed_hold':'UNKNOWN_LINKAGE_NO_QUALIFIED_NATIVE_CARRIER','aliases':aliases})
    base = plan['base']
    # Full admitted declaration catalog, not raw producer TypeIndices. This
    # preserves identity/dependency context for consumers without inferring ABI.
    out = {'schema':CATALOG_SCHEMA,'profile':PROFILE,'pe_sha256':plan['pins']['pe_sha256'],
           'base_metadata_sha256':digest(base),'scope_metadata_sha256':plan['digest'],
           'input_sha256':document['manifest']['payload_sha256'],'pdb_stream_sha256':report['stream_sha256'],
           'type_declarations':sorted((r for r in base['types'] if r['decision']!='HOLD'),key=lambda x:x['id']),
           'enum_declarations':sorted((r for r in base['enums'] if r['decision']!='HOLD'),key=lambda x:x['id']),
           'records':records,'counts':{'companion_typed_storage':len(records),'native_typed_storage_for_companion':0,
               'native_typed_storage_total':report['data_counts']['typed_storage'],'native_typed_holds':len(records)},
           'evidence_certified':False}
    return {**out,'manifest':{'payload_sha256':digest(out)}}


def build(document, pe_path, *, compiler=None):
    """Return (unchanged scope-v2 PDB candidate, independently pinned catalog)."""
    document = copy.deepcopy(document)
    plan, assertions = _preflight(document, pe_path)
    candidate = dw.build_scope_v2(document['data'], pe_path, compiler=compiler)
    return candidate, _catalog(document, plan, assertions, candidate.report)


def verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None):
    """Re-admit the pinned input, compare the catalog and audit actual saved PDB streams."""
    candidate, expected = build(document, pe_path, compiler=compiler)
    if fm.canonical_bytes(catalog) != fm.canonical_bytes(expected):
        fail('CATALOG_DRIFT')
    from .pdb import PDB
    with PDB(pdb_path) as saved:
        if len(saved.msf.streams) != len(candidate.streams):
            fail('NATIVE_STREAM_COUNT')
    result = dw.verify_saved(pdb_path, candidate.report, pe_path)
    return {'counts':expected['counts'],'saved_pdb':result,'catalog_sha256':digest(expected)}
