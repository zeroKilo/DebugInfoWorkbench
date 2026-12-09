"""Experimental, opt-in ABI overlay over an admitted x64 indexed-IPI catalog.

Assertions pin source rows, not independent evidence authenticity. No changes
are made to the base schema or its public builders. No target certification.
"""
import copy
import hashlib
import json
from pathlib import Path
from .metadata_primitives import unique_object
from . import fresh_metadata as fm, fresh_ipi_metadata, fresh_ipi_plan, fresh_pdb_g3
from .errors import PdbError

SCHEMA = 'pe_pdb_workbench.fresh_abi_metadata.v1'
PROFILE = 'x64_indexed_ipi_bounded_abi_v1'
MAX_BYTES = 64 * 1024 * 1024  # experimental envelope transport bound


def _fail(code):
    raise PdbError('FRESH_ABI_' + code)


def digest(value):
    return hashlib.sha256(fm.canonical_bytes(value)).hexdigest()


def load_document(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        _fail('BYTE_BUDGET')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=lambda pairs: unique_object(pairs, lambda _: _fail('DUPLICATE_JSON_KEY')), parse_constant=lambda _: _fail('INVALID_JSON_CONSTANT'))
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PdbError('FRESH_ABI_INVALID_JSON') from exc


def stamp(payload):
    fm._keys(payload, ('schema','profile','ipi','functions','types'))
    return {**copy.deepcopy(payload), 'manifest': {'payload_sha256': digest(payload)}}


def _preflight(document, pe_path):
    fm._keys(document, ('schema','profile','ipi','functions','types','manifest'))
    if (document['schema'], document['profile']) != (SCHEMA, PROFILE):
        _fail('PROFILE')
    fm._keys(document['manifest'], ('payload_sha256',))
    payload = {k:v for k,v in document.items() if k != 'manifest'}
    raw = fm.canonical_bytes(payload)
    if len(raw) > MAX_BYTES:
        _fail('BYTE_BUDGET')
    if hashlib.sha256(raw).hexdigest() != document['manifest']['payload_sha256']:
        _fail('MANIFEST_DRIFT')
    envelope = document['ipi']
    ipi, pins = fresh_ipi_metadata._preflight(envelope, pe_path)
    base = envelope['metadata']
    functions = {r['id']:r for r in base['functions']}
    types = {r['id']:r for r in base['types']}
    opaque_ids = {r['id'] for r in base['enums'] if 'opaque_underlying_evidence' in r}
    result = {'functions':{}, 'types':{}}
    for family, rows, key, values, evidence_key in (
        ('types', types, 'udt_properties', (0,2), 'property_evidence'),
        ('functions', functions, 'function_options', (0,1,2), 'option_evidence')):
        for assertion in fm._rows(document[family], limit=len(rows)):
            fm._keys(assertion, ('id','row_sha256',key,'observations'))
            ident = fm._string(assertion['id'])
            if ident not in rows or ident in result[family]:
                _fail('IDENTITY')
            row = rows[ident]
            if assertion['row_sha256'] != digest(row):
                _fail('ROW_PIN_DRIFT')
            value = assertion[key]
            if type(value) is not int or value not in values:
                _fail('UNSUPPORTED_BITS')
            obs = fm._rows(assertion['observations'], limit=32)
            if not obs:
                _fail('MISSING_EVIDENCE')
            refs = []
            for o in obs:
                fm._keys(o, ('reference','observed_value','row_sha256'))
                ref = fm._string(o['reference'])
                if type(o['observed_value']) is not int or o['observed_value'] != value or o['row_sha256'] != assertion['row_sha256']:
                    _fail('CONTRADICTORY_EVIDENCE')
                if ref in refs:
                    _fail('DUPLICATE_EVIDENCE')
                refs.append(ref)
            if family == 'types':
                if row['decision'] != 'RETAIN_COMPLETE' or row['kind'] not in ('struct','class'):
                    _fail('UDT_KIND_OR_STATE')
            else:
                if ident not in ipi['items']:
                    _fail('IPI_IDENTITY_REQUIRED')
                if value and opaque_ids and any(
                        type(ref) is dict and set(ref) == {'identity'} and ref['identity'] in opaque_ids
                        for ref in (row['return_type'], *row['parameters'])):
                    _fail('OPAQUE_NONZERO_OPTIONS_UNSUPPORTED')
                method = row.get('method')
                item = ipi['items'][ident]
                if value and method:
                    owner = types[method['owner_identity']]
                    forward_owner = (owner['decision'] == 'EMIT_TRUE_EMPTY_FORWARD'
                        and owner['kind'] in ('class','struct') and 'declaration' not in method)
                    forward_constructor = (value == 2 and forward_owner and not method['is_static']
                        and bool(method.get('receiver_only_evidence')))
                    forward_aggregate = (value == 1 and forward_owner and bool(method.get(
                        'forward_static_evidence' if method['is_static'] else 'receiver_only_evidence')))
                    if (method['is_static'] and value != 1) or (owner['decision'] != 'RETAIN_COMPLETE'
                            and not (forward_constructor or forward_aggregate)):
                        _fail('UNSUPPORTED_OWNER')
                    if forward_constructor and any(c in owner['name'] for c in '<>'):
                        _fail('FORWARD_CONSTRUCTOR_TEMPLATE_OWNER')
                    if forward_aggregate and any(c in owner['name'] for c in '<>'):
                        _fail('FORWARD_AGGREGATE_TEMPLATE_OWNER')
                    if method.get('declaration',{}).get('method_kind','vanilla') != 'vanilla':
                        _fail('UNSUPPORTED_METHOD_KIND')
                if value == 2:
                    if not method or method['this_const'] or row['return_type'] != {'builtin':'void'}:
                        _fail('CONSTRUCTOR_SIGNATURE')
                    if item['name'] != owner['name'].split('::')[-1]:
                        _fail('CONSTRUCTOR_NAME')
                if value == 1:
                    ret = row['return_type']
                    if set(ret) != {'identity'} or ret['identity'] not in types:
                        _fail('UDT_RETURN')
                    target = types[ret['identity']]
                    if target['decision'] != 'RETAIN_COMPLETE' or target['kind'] not in ('struct','class'):
                        _fail('UDT_RETURN')
            result[family][ident] = {key:value,evidence_key:sorted(refs)}
    for fid, options in result['functions'].items():
        if options['function_options'] == 2:
            owner = functions[fid]['method']['owner_identity']
            if result['types'].get(owner,{}).get('udt_properties') == 0:
                _fail('CONSTRUCTOR_PROPERTY_CONTRADICTION')
    return result, ipi, pins


def build(document, pe_path, *, compiler=None):
    """Produce experimental linked indexed candidate using exact admitted rows."""
    # Snapshot caller data before validation. Keep private plan same-call only.
    document = copy.deepcopy(document)
    abi, admission, pins = _preflight(document, pe_path)
    envelope = document['ipi']; base = envelope['metadata']
    plan = fresh_ipi_plan._build_admitted(envelope,pe_path,admission,pins,
        hash_stream_index=12+len(base['modules']),static_members=True,_abi_plan=abi)
    candidate = fresh_pdb_g3._assemble(base,pe_path,pins,plan.graph,ipi_plan=plan,compiler=compiler,_abi_plan=abi)
    _annotate(candidate,document,abi,plan.graph.report)
    return candidate


def _annotate(candidate,document,abi,graph_report):
    candidate.report.update(abi_schema=SCHEMA, abi_profile=PROFILE,
        abi_metadata_sha256=document['manifest']['payload_sha256'],
        abi_function_options={k:{**v,'type_index':graph_report['signatures'][k]['type_index']} for k,v in sorted(abi['functions'].items())},
        abi_udt_properties={k:{**v,'type_index':graph_report['identity_crosswalk'][k]['type_index']} for k,v in sorted(abi['types'].items())},
        abi_evidence_certified=False)
