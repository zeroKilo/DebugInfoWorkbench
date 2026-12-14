"""Bounded ABI assertions on exact admitted semantic rows, not ABI inference."""
import hashlib

from workbench.errors import PdbError
from .model import _encode
from .validate_types import COMPLETE, FORWARD, keys, text, rows, number

def reject(code, path):
    raise PdbError(f'PDB_ABI_VALIDATION_{code}: {path}')

def check_abi(doc, report, ipi):
    functions = {r['id']: r for r in doc.get('functions', [])}
    types = {r['id']: r for r in doc.get('types', [])}
    opaque = {r['id'] for r in doc.get('enums', []) if 'opaque_underlying_evidence' in r}
    result = {'functions': {}, 'types': {}}
    if report['pointer_size'] != 8 and (doc.get('abi_functions') or doc.get('abi_types')):
        reject('X86_ABI_UNQUALIFIED', 'abi')
    for family, source, value_key, values, evidence_key in (
            ('types', types, 'udt_properties', (0, 2), 'property_evidence'),
            ('functions', functions, 'function_options', (0, 1, 2), 'option_evidence')):
        for assertion in doc.get('abi_'+family, []):
            ident = assertion['id']; path = 'abi_'+family+'.'+ident
            keys(assertion, ('id','row_sha256',value_key,'observations'), (), path)
            if ident not in source:
                reject('IDENTITY', path)
            row = source[ident]
            pin = hashlib.sha256(_encode(row)).hexdigest()
            if assertion['row_sha256'] != pin:
                reject('ROW_PIN_DRIFT', path)
            value = assertion[value_key]
            if type(value) is not int or value not in values:
                reject('UNSUPPORTED_BITS', path)
            observations = rows(assertion['observations'], path)
            if not 1 <= len(observations) <= 32:
                reject('OBSERVATION_COUNT', path)
            refs = set()
            for obs in observations:
                keys(obs, ('reference','observed_value','row_sha256'), (), path)
                reference = text(obs['reference'], path)
                if type(obs['observed_value']) is not int or obs['observed_value'] != value or obs['row_sha256'] != pin:
                    reject('CONTRADICTORY_EVIDENCE', path)
                if reference in refs:
                    reject('DUPLICATE_EVIDENCE', path)
                refs.add(reference)
            if family == 'types':
                if row['decision'] != COMPLETE or row['kind'] not in ('struct','class'):
                    reject('UDT_KIND_OR_STATE', path)
            else:
                if ident not in ipi['items']:
                    reject('IPI_IDENTITY_REQUIRED', path)
                if value and any(set(expr) == {'identity'} and expr['identity'] in opaque for expr in (row['return_type'], *row['parameters'])):
                    reject('OPAQUE_NONZERO_OPTIONS_UNSUPPORTED', path)
                method = row.get('method')
                if value and method:
                    owner = types[method['owner_identity']]
                    forward = owner['decision'] == FORWARD and owner['kind'] in ('class','struct') and 'declaration' not in method
                    static = method['is_static']
                    constructor = value == 2 and forward and not static and bool(method.get('receiver_only_evidence'))
                    aggregate = value == 1 and forward and bool(method.get('forward_static_evidence' if static else 'receiver_only_evidence'))
                    if (static and value != 1) or (owner['decision'] != COMPLETE and not (constructor or aggregate)):
                        reject('UNSUPPORTED_OWNER', path)
                    if (constructor or aggregate) and any(c in owner['name'] for c in '<>'):
                        reject('FORWARD_TEMPLATE_OWNER', path)
                    if method.get('declaration', {}).get('method_kind', 'vanilla') != 'vanilla':
                        reject('UNSUPPORTED_METHOD_KIND', path)
                if value == 2:
                    if not method or method['this_const'] or row['return_type'] != {'builtin':'void'}:
                        reject('CONSTRUCTOR_SIGNATURE', path)
                    if ipi['items'][ident]['name'] != owner['name'].split('::')[-1]:
                        reject('CONSTRUCTOR_NAME', path)
                if value == 1:
                    ret = row['return_type']
                    target = types.get(ret['identity']) if set(ret) == {'identity'} else None
                    if target is None or target['decision'] != COMPLETE or target['kind'] not in ('struct','class'):
                        reject('UDT_RETURN', path)
            result[family][ident] = {value_key:value, evidence_key:sorted(refs)}
    for fid, options in result['functions'].items():
        if options['function_options'] == 2:
            owner = functions[fid]['method']['owner_identity']
            if result['types'].get(owner, {}).get('udt_properties') == 0:
                reject('CONSTRUCTOR_PROPERTY_CONTRADICTION', fid)
    return {**result, 'evidence_certified': False}
