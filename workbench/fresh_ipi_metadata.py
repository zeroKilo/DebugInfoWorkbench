"""R01: opt-in, manifest-pinned IPI identity admission over fresh metadata v16.

No PDB bytes are produced here. Index namespaces are assigned only by a later
writer. The nested v16 document is validated unchanged by its original reader.
"""
import hashlib
import re
from pathlib import Path
import json
from . import fresh_metadata as fm
from .errors import PdbError
from .metadata_primitives import unique_object

SCHEMA = 'pe_pdb_workbench.fresh_ipi_metadata.v1'
SCHEMA_EXPLICIT_PARTIAL = 'pe_pdb_workbench.fresh_ipi_metadata.v2'
SCHEMA_FORWARD_STATIC = 'pe_pdb_workbench.fresh_ipi_metadata.v3'
FORWARD_STATIC_POLICY = 'evidenced_empty_forward'
PARTIAL_POLICY = 'explicit_partial'
_REASON_CODE = re.compile(r'[A-Z][A-Z0-9_]{3,63}\Z')
PROFILE = 'msf7_codeview_pe_x64_linked_direct_tpi_ipi'
MAX_ITEMS = 262144  # admission bound, not a measured writer capacity
MAX_BYTES = fm.MAX_CAPACITY_BYTES
_SCOPE = re.compile(r'[A-Za-z_][A-Za-z_0-9]*(?:::[A-Za-z_][A-Za-z_0-9]*)*\Z')


def _fail(code):
    raise PdbError('FRESH_IPI_' + code)


def _keys(row, required):
    if type(row) is not dict or set(row) != set(required):
        _fail('SCHEMA_KEYS')


def stamp(payload):
    if type(payload) is not dict:
        _fail('SCHEMA_KEYS')
    if payload.get('schema') == SCHEMA_FORWARD_STATIC:
        _keys(payload, ('schema', 'profile', 'metadata', 'items', 'holds',
                        'coverage_policy', 'forward_static_policy'))
    elif payload.get('schema') == SCHEMA_EXPLICIT_PARTIAL:
        _keys(payload, ('schema', 'profile', 'metadata', 'items', 'holds', 'coverage_policy'))
    else:
        _keys(payload, ('schema', 'profile', 'metadata', 'items'))
    return {**payload, 'manifest': {'payload_sha256': hashlib.sha256(fm.canonical_bytes(payload)).hexdigest()}}


def load_document(path):
    """Separate bounded transport; never relax the legacy metadata reader."""
    p = Path(path)
    with p.open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        _fail('BYTE_BUDGET')
    def unique(pairs):
        return unique_object(pairs, lambda _: _fail('DUPLICATE_JSON_KEY'))
    def invalid(_):
        _fail('INVALID_JSON_CONSTANT')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=invalid)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PdbError('FRESH_IPI_INVALID_JSON') from exc


def preflight(document, pe_path):
    return _preflight(document, pe_path)[0]


def _preflight(document, pe_path):
    """Private same-call continuation: return the IPI and base admissions."""
    if type(document) is not dict:
        _fail('SCHEMA_KEYS')
    forward_static = document.get('schema') == SCHEMA_FORWARD_STATIC
    partial = document.get('schema') in (SCHEMA_EXPLICIT_PARTIAL, SCHEMA_FORWARD_STATIC)
    _keys(document, ('schema', 'profile', 'metadata', 'items', 'holds',
                     'coverage_policy', 'forward_static_policy', 'manifest') if forward_static
          else ('schema', 'profile', 'metadata', 'items', 'holds', 'coverage_policy', 'manifest')
          if partial else ('schema', 'profile', 'metadata', 'items', 'manifest'))
    if document['schema'] not in (SCHEMA, SCHEMA_EXPLICIT_PARTIAL, SCHEMA_FORWARD_STATIC) or document['profile'] != PROFILE:
        _fail('UNSUPPORTED_PROFILE')
    if forward_static and document['forward_static_policy'] != FORWARD_STATIC_POLICY:
        _fail('FORWARD_STATIC_POLICY_UNSUPPORTED')
    if partial and document['coverage_policy'] != PARTIAL_POLICY:
        _fail('COVERAGE_POLICY_UNSUPPORTED')
    _keys(document['manifest'], ('payload_sha256',))
    payload = {k:v for k,v in document.items() if k != 'manifest'}
    try:
        raw = fm.canonical_bytes(payload)
    except (ValueError, TypeError, RecursionError) as exc:
        raise PdbError('FRESH_IPI_INVALID_PAYLOAD') from exc
    if len(raw) > MAX_BYTES:
        _fail('BYTE_BUDGET')
    digest = hashlib.sha256(raw).hexdigest()
    if digest != document['manifest']['payload_sha256']:
        _fail('MANIFEST_HASH_DRIFT')
    base = document['metadata']
    if type(base) is not dict or base.get('schema') not in fm.schemas_since(fm.SCHEMA_CAPACITY):
        _fail('BASE_V16_REQUIRED')
    admitted = fm.preflight(base, pe_path, _forward_static_member=forward_static)
    items = document['items']
    if type(items) is not list or not 1 <= len(items) <= MAX_ITEMS:
        _fail('ITEM_COUNT')
    functions = {f['id']:f for f in base['functions']}
    owners = {t['id']:t for t in base['types']}
    public_links = {fid:[] for fid in functions}
    for p in base['publics']:
        if p.get('function_id') is not None:
            public_links[p['function_id']].append(p['id'])
    held = {}
    if partial:
        holds = document['holds']
        if type(holds) is not list or len(holds) > MAX_ITEMS:
            _fail('HELD_COUNT')
        for hold in holds:
            _keys(hold, ('function_id','reason_code','reason','public_ids','evidence'))
            fid = fm._string(hold['function_id'])
            if fid not in functions or fid in held:
                _fail('HELD_FUNCTION_INVALID_OR_DUPLICATE')
            code = hold['reason_code']
            reason = hold['reason']
            if type(code) is not str or not _REASON_CODE.fullmatch(code):
                _fail('HELD_REASON_CODE')
            if (type(reason) is not str or not 12 <= len(reason) <= 1024 or
                    reason != reason.strip()):
                _fail('HELD_REASON')
            fm._evidence(hold['evidence'])
            ids = hold['public_ids']
            if (type(ids) is not list or any(type(x) is not str for x in ids) or
                    sorted(ids) != sorted(public_links[fid])):
                _fail('HELD_PUBLIC_ASSOCIATION_MISMATCH')
            held[fid] = {**hold, 'public_ids':sorted(ids),
                         'name':functions[fid]['name'],
                         'address':admitted['function_addresses'][fid],
                         'module_id':functions[fid]['module_id']}
    planned = {}; identity_keys = set()
    for item in items:
        _keys(item, ('function_id','kind','name','scope','owner_identity','public_ids','evidence'))
        fid = fm._string(item['function_id'])
        if fid not in functions or fid in planned:
            _fail('FUNCTION_ID_INVALID_OR_DUPLICATE')
        f = functions[fid]
        name = fm._string(item['name'])
        if name != name.strip() or '::' in name or len(name.encode('utf-8')) > 512:
            _fail('ITEM_NAME_UNSUPPORTED')
        fm._evidence(item['evidence'])
        ids = item['public_ids']
        if type(ids) is not list or any(type(x) is not str for x in ids) or sorted(ids) != sorted(public_links[fid]):
            _fail('PUBLIC_ASSOCIATION_MISMATCH')
        method = admitted.get('member_functions',{}).get(fid)
        scope = item['scope']; owner = item['owner_identity']
        if method is None:
            if item['kind'] != 'free' or owner is not None:
                _fail('FREE_KIND_OR_OWNER')
            if scope is not None and (type(scope) is not str or len(scope)>512 or not _SCOPE.fullmatch(scope)):
                _fail('SCOPE_UNSUPPORTED')
            qualified = name if scope is None else scope + '::' + name
            leaf = 'LF_FUNC_ID'; signature_kind = 'LF_PROCEDURE'
            identity = ('free',scope,name,tuple(fm.canonical_bytes(p) for p in f['parameters']), bool(f.get('variadic')))
        else:
            expected = 'static' if method['is_static'] else 'instance'
            if item['kind'] != expected or owner != method['owner_identity'] or scope is not None:
                _fail('METHOD_KIND_OWNER_OR_SCOPE')
            if 'declaration' in method and method['declaration']['name'] != name:
                _fail('METHOD_DECLARATION_NAME_MISMATCH')
            qualified = owners[owner]['name']+'::'+name
            leaf = 'LF_MFUNC_ID'; signature_kind = 'LF_MFUNCTION'
            identity = ('member',owner,name,method['this_const'],tuple(fm.canonical_bytes(p) for p in f['parameters']), bool(f.get('variadic')))
        # A decorated module name is independent caller evidence. For plain
        # names require exact qualified spelling or the explicit short name.
        if not f['name'].startswith('?') and f['name'] not in (name, qualified):
            _fail('FUNCTION_NAME_MISMATCH')
        if identity in identity_keys:
            _fail('DUPLICATE_ITEM_IDENTITY')
        identity_keys.add(identity)
        planned[fid] = {**item, 'public_ids':sorted(ids), 'qualified_name':qualified,
                        'item_leaf':leaf, 'required_tpi_leaf':signature_kind,
                        'owner_forward':bool(method and method['forward_owner']),
                        'requires_static_signature_extension':item['kind']=='static',
                        'address':admitted['function_addresses'][fid], 'module_id':f['module_id']}
    if partial:
        if planned.keys() & held.keys():
            _fail('ITEM_HELD_CONFLICT')
        if planned.keys() | held.keys() != functions.keys():
            _fail('ITEM_COVERAGE_MISMATCH')
    elif planned.keys() != functions.keys():
        _fail('ITEM_COVERAGE_MISMATCH')
    if forward_static and not any(p['kind']=='static' and p['owner_forward'] for p in planned.values()):
        _fail('FORWARD_STATIC_ITEM_REQUIRED')
    counts = {}
    for row in held.values():
        code = row['reason_code']
        counts[code] = counts.get(code, 0) + 1
    return {'schema':document['schema'], 'profile':PROFILE, 'metadata_sha256':digest,
            'base_metadata_sha256':admitted['metadata_sha256'], 'pe_sha256':admitted['pe_sha256'],
            'items':dict(sorted(planned.items())), 'item_count':len(planned),
            'coverage_policy':PARTIAL_POLICY if partial else 'strict_full',
            'forward_static_profile':forward_static,
            'total_function_count':len(functions), 'qualified_count':len(planned),
            'held_count':len(held), 'holds':dict(sorted(held.items())),
            'held_reason_counts':dict(sorted(counts.items())),
            'namespace_scope_count':len({p['scope'] for p in planned.values() if p['scope'] is not None}),
            'static_signature_extension_count':sum(p['requires_static_signature_extension'] for p in planned.values()),
            'status':'R01_PREFLIGHT_ONLY', 'authorizes_pdb_writing':False}, admitted
