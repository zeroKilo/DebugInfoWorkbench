"""Flat IPI and source-qualified parameter admission, without legacy preflight."""
import hashlib
import re

from workbench.errors import PdbError
from workbench.pe import PE
from .validate_data import check_data, check_typed_addresses
from .validate_abi import check_abi
from .parameter_source import _parts, _KEYWORDS
from .validate_types import keys, text, rows, evidence, number
from .validate_symbols import validate_symbols, type_key
from .model import _encode

_SCOPE = re.compile(r'[A-Za-z_][A-Za-z_0-9]*(?:::[A-Za-z_][A-Za-z_0-9]*)*\Z')
_REASON = re.compile(r'[A-Z][A-Z0-9_]{3,63}\Z')
_IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z_0-9]*\Z')

def reject(code, path):
    raise PdbError(f'PDB_EXTENSION_VALIDATION_{code}: {path}')

def proof(value, path, *, bound=None):
    evidence(value, path)
    if bound is not None and (len(set(value)) != len(value) or not set(value).intersection(bound)):
        reject('EVIDENCE_NOT_BOUND', path)

def check_ipi(doc, report):
    ptr = report['pointer_size']
    functions = {r['id']: r for r in doc.get('functions', [])}
    owners = {r['id']: r for r in doc.get('types', [])}
    policies = doc.get('policies', [])
    items, holds = doc.get('ipi_items', []), doc.get('ipi_holds', [])
    if not policies and not items and not holds:
        if any(m['forward_owner'] and m['is_static'] for m in report['methods'].values()) and ptr == 8:
            reject('FORWARD_STATIC_POLICY', 'ipi')
        return {'policy': None, 'items': {}, 'holds': {}}
    if len(policies) != 1 or policies[0]['id'] != 'ipi':
        reject('IPI_POLICY', 'policies')
    policy = policies[0]
    keys(policy, ('id', 'coverage', 'forward_static'), (), 'policies.ipi')
    coverage, forward = policy['coverage'], policy['forward_static']
    if coverage not in ('strict_full', 'explicit_partial') or type(forward) is not bool:
        reject('IPI_POLICY', 'ipi')
    if (forward and (ptr == 4 or coverage != 'explicit_partial')) or (ptr == 4 and coverage != 'explicit_partial'):
        reject('IPI_POLICY', 'ipi')
    limit = 256 if ptr == 4 else 262144
    if not 1 <= len(items) <= limit or len(holds) > limit or (holds and coverage == 'strict_full'):
        reject('IPI_COUNT', 'ipi')
    links = {fid: [] for fid in functions}
    for p in doc.get('publics', []):
        if p.get('function_id') is not None:
            links[p['function_id']].append(p['id'])
    def linked(row, path):
        fid = text(row['function_id'], path)
        if fid not in functions:
            reject('IPI_FUNCTION', path)
        if any(type(x) is not str for x in rows(row['public_ids'], path)) or sorted(row['public_ids']) != sorted(links[fid]):
            reject('IPI_PUBLIC_LINK', path)
        proof(row['evidence'], path, bound=functions[fid]['evidence'] if ptr == 4 else None)
        return fid, functions[fid]
    selected, held, identities = {}, {}, set()
    for row in items:
        path = 'ipi_items.' + row['function_id']
        keys(row, ('function_id', 'kind', 'name', 'scope', 'owner_identity', 'public_ids', 'evidence'), (), path)
        fid, f = linked(row, path)
        name = text(row['name'], path)
        if name != name.strip() or '::' in name or len(name.encode('utf8')) > 512:
            reject('IPI_NAME', path)
        scope, owner = row['scope'], row['owner_identity']
        method = report['methods'].get(fid)
        args = tuple(type_key(p) for p in f['parameters'])
        if method is None:
            if row['kind'] != 'free' or owner is not None or (scope is not None and (ptr == 4 or type(scope) is not str or len(scope) > 512 or not _SCOPE.fullmatch(scope))):
                reject('IPI_FREE_IDENTITY', path)
            qualified = name if scope is None else scope + '::' + name
            identity = ('free', scope, name, args, bool(f.get('variadic')))
            leaf, signature = 'LF_FUNC_ID', 'LF_PROCEDURE'
        else:
            if row['kind'] != ('static' if method['is_static'] else 'instance') or owner != method['owner_identity'] or scope is not None:
                reject('IPI_METHOD_IDENTITY', path)
            if method['forward_owner'] and (ptr == 4 or method['is_static'] and not forward):
                reject('IPI_FORWARD_OWNER', path)
            if 'declaration' in f['method'] and f['method']['declaration']['name'] != name:
                reject('IPI_METHOD_NAME', path)
            qualified = owners[owner]['name'] + '::' + name
            identity = ('member', owner, name, method['this_const'], args, bool(f.get('variadic')))
            leaf, signature = 'LF_MFUNC_ID', 'LF_MFUNCTION'
        if (ptr == 4 and f['name'] != qualified) or (ptr == 8 and not f['name'].startswith('?') and f['name'] not in (name, qualified)):
            reject('IPI_FUNCTION_NAME', path)
        if identity in identities:
            reject('IPI_DUPLICATE_IDENTITY', path)
        identities.add(identity)
        selected[fid] = {**row, 'qualified_name': qualified, 'item_leaf': leaf, 'required_tpi_leaf': signature,
                         'owner_forward': bool(method and method['forward_owner'])}
    for row in holds:
        path = 'ipi_holds.' + row['function_id']
        keys(row, ('function_id', 'reason_code', 'reason', 'public_ids', 'evidence'), (), path)
        fid, _ = linked(row, path)
        reason = text(row['reason'], path)
        if not _REASON.fullmatch(text(row['reason_code'], path)) or (ptr == 8 and (not 12 <= len(reason) <= 1024 or reason != reason.strip())):
            reject('IPI_HOLD_REASON', path)
        held[fid] = row
    if selected.keys() & held.keys() or selected.keys() | held.keys() != functions.keys():
        reject('IPI_COVERAGE', 'ipi')
    if forward and not any(r['kind'] == 'static' and r['owner_forward'] for r in selected.values()):
        reject('FORWARD_STATIC_POLICY', 'ipi')
    if ptr == 8 and not forward and any(m['is_static'] and m['forward_owner'] for m in report['methods'].values()):
        reject('FORWARD_STATIC_POLICY', 'ipi')
    return {'policy': policy, 'items': selected, 'holds': held}

def check_parameters(doc, report):
    sources, accepted = {}, {}
    ptr = report['pointer_size']
    functions = {r['id']: r for r in doc.get('functions', [])}
    source_rows, name_rows = doc.get('parameter_sources', []), doc.get('parameter_names', [])
    if not source_rows and not name_rows:
        return {'sources': {}, 'functions': {}, 'count': 0}
    if not 1 <= len(source_rows) <= (256 if ptr == 4 else 1024) or not 1 <= len(name_rows) <= len(functions):
        reject('PARAMETER_COUNT', 'parameters')
    for row in source_rows:
        path = 'parameter_sources.' + row['id']
        keys(row, ('id', 'text', 'sha256'), (), path)
        body = row['text']
        if type(body) is not str:
            reject('SOURCE_TEXT', path)
        raw = body.encode('utf8')
        if not 0 < len(raw) <= 256 * 1024 or hashlib.sha256(raw).hexdigest() != row['sha256']:
            reject('SOURCE_PIN', path)
        sources[row['id']] = body
    for row in name_rows:
        path = 'parameter_names.' + row['function_id']
        keys(row, ('function_id', 'rva', 'source_id', 'declaration', 'source_argument_count', 'names', 'evidence'), (), path)
        fid = row['function_id']
        if fid not in functions:
            reject('PARAMETER_FUNCTION', path)
        f = functions[fid]
        if type(row['rva']) is not int or row['rva'] != f['rva']:
            reject('PARAMETER_RVA', path)
        evidence(row['evidence'], path)
        sid, declaration = text(row['source_id'], path), text(row['declaration'], path)
        if sid not in sources or declaration not in sources[sid]:
            reject('SOURCE_DECLARATION', path)
        # Shared bounded declaration parser; no legacy envelope or preflight.
        names = _parts(declaration, f['name'], variadic=f.get('variadic', False))
        args = f['parameters']
        if number(row['source_argument_count'], 0, 65535, path) != len(args) or len(names) != len(args):
            reject('ARGUMENT_COUNT', path)
        if not 1 <= len(rows(row['names'], path)) <= len(args):
            reject('PARAMETER_COUNT', path)
        indices, spellings, qualified = set(), set(), []
        for item in row['names']:
            keys(item, ('index', 'name', 'parameter_type', 'location', 'evidence'), (), path)
            idx = number(item['index'], 0, len(args) - 1, path)
            name = text(item['name'], path)
            if idx in indices or name in spellings or name != names[idx] or not _IDENTIFIER.fullmatch(name) or name in _KEYWORDS or len(name.encode('utf8')) > 256:
                reject('PARAMETER_NAME_INDEX', path)
            if _encode(item['parameter_type']) != _encode(args[idx]):
                reject('PARAMETER_TYPE', path)
            if item['location'] is not None:
                reject('PARAMETER_LOCATION', path)
            evidence(item['evidence'], path)
            indices.add(idx); spellings.add(name)
            qualified.append({**{k: v for k, v in item.items() if k != 'location'},
                              'source_id': sid, 'location_status': 'NOT_PROVEN_NAME_ONLY'})
        accepted[fid] = sorted(qualified, key=lambda r: r['index'])
    return {'sources': {r['id']: r['sha256'] for r in source_rows}, 'functions': accepted,
            'count': sum(map(len, accepted.values()))}

def validate_extensions(model):
    """Partial semantic report: no native admission or output."""
    doc = model.snapshot()
    report = validate_symbols(model)
    if report['revision'] != doc['manifest']['payload_sha256']:
        reject('REVISION_DRIFT', 'model')
    ipi = check_ipi(doc, report)
    parameters = check_parameters(doc, report)
    data = check_data(doc, report, PE(model._source))
    typed = check_typed_addresses(doc, data)
    abi = check_abi(doc, report, ipi)
    model._check_source()
    if model.revision() != report['revision']:
        reject('REVISION_DRIFT', 'model')
    return {**report, 'status': 'TYPE_SYMBOL_EXTENSION_CHECKED_ONLY', 'ipi': ipi, 'parameters': parameters, 'data': data, 'typed_addresses': typed, 'abi': abi,
            'pending': ['complete native expression role restrictions', 'native callable allocation',
                        'x64 overlapping extent policy', 'consolidated admission gates', 'unused callable and native data expression restrictions', 'native allocation and serialization',
                        'final capacity and evidence budgets']}
