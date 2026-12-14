"""Saved-file-pinned metadata companion; no inferred ownership or native ABI proof."""
import hashlib

from workbench.errors import PdbError
from .model import _encode, stamp_fragment

SCHEMA = 'workbench.pdb.companion.v1'

def saved_companion(model, report, digest):
    """Project qualified assertions and native crosswalks after internal readback."""
    doc = model.snapshot()
    if doc['manifest']['payload_sha256'] != report['revision'] or model.source != report['source']:
        raise PdbError('PDB_COMPANION_STALE_MODEL')
    if not any(doc.get(k) for k in ('typed_addresses','abi_functions','abi_types')):
        return None
    data = report['data']
    raw_rows = {r['id']:r for r in doc.get('data_symbols',[])}
    aliases = {}
    for ident,row in data['rows'].items():
        if row['alias_of'] is not None:
            aliases.setdefault(row['alias_of'],[]).append({'declaration':raw_rows[ident], 'native':row})
    records = []
    for ident, assertion in sorted(data['typed_address_companions'].items()):
        native = data['rows'][ident]
        if native['record_kind'] != 0x110e or native['type_index'] is not None or native['linkage'] != 'unknown' or native['module_id'] is not None:
            raise PdbError('PDB_COMPANION_NATIVE_NEUTRAL_MISMATCH')
        records.append({'assertion':assertion,'declaration':raw_rows[ident], 'native':native,
                        'aliases':aliases.get(ident,[])})
    signatures = report['types']['signatures']
    identities = report['types']['identities']
    abi_functions = [{'assertion':r,'native':signatures[r['id']]} for r in doc.get('abi_functions',[])]
    abi_types = [{'assertion':r,'native':{**identities[r['id']],'udt_properties':r['udt_properties']}} for r in doc.get('abi_types',[])]
    abi_ids = {a['assertion']['id'] for a in abi_functions}
    payload = {'schema':SCHEMA,'source_sha256':doc['source_sha256'],'pdb_identity':doc['pdb_identity'],
               'metadata_revision':report['revision'],'pdb_sha256':digest,'stream_sha256':report['stream_sha256'],
               'type_declarations':doc.get('types',[]),'enum_declarations':doc.get('enums',[]),
               'function_declarations':[r for r in doc.get('functions',[]) if r['id'] in abi_ids],
               'typed_addresses':records,'abi_functions':abi_functions,'abi_types':abi_types,
               'counts':{'companion_typed_storage':len(records),'native_typed_storage_for_companion':0,
                         'native_typed_storage_total':data['typed_record_count'],'native_typed_holds':len(records)},
               'evidence_certified':False,'native_abi_certified':False,'independent_verification':False}
    return stamp_fragment(payload)

def check_companion(model, candidate, path, companion):
    """Re-admit and compare the exact catalog and saved native bytes without writing."""
    from .assemble import check_saved
    from workbench.util import file_sha256
    report = candidate.report
    digest = file_sha256(path)
    expected = saved_companion(model,report,digest)
    if expected is None or _encode(companion) != _encode(expected):
        raise PdbError('PDB_COMPANION_CATALOG_DRIFT')
    observed = check_saved(path,candidate.streams,report)
    if file_sha256(path) != digest or model.revision() != report['revision']:
        raise PdbError('PDB_COMPANION_SOURCE_DRIFT')
    return {'status':'COMPANION_SAVED_READBACK_CHECKED','pdb_sha256':digest,
            'companion_sha256':hashlib.sha256(_encode(expected)).hexdigest(),
            'counts':expected['counts'],'independent_verification':False,**observed}
