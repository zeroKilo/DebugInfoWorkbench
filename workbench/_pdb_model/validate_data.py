"""Flat scoped objects and neutral typed-address assertions; no native output."""
from bisect import bisect_right
import hashlib

from workbench.errors import PdbError
from workbench.pe import PE
from .source_geometry import mapped_object
from .model import _encode
from .validate_types import TypeResolver, COMPLETE, WIDTHS, ACCESS, keys, text, rows, number, evidence

def reject(code, path):
    raise PdbError(f'PDB_DATA_VALIDATION_{code}: {path}')

def resolver_for(doc, *, companion=False):
    identities = {r['id']: (r['decision'], r['size'] if r['decision'] == COMPLETE else None)
                  for r in doc.get('types', [])}
    identities.update({r['id']: (r['decision'], WIDTHS[r['underlying']] if r['decision'] == COMPLETE else None)
                       for r in doc.get('enums', [])})
    return TypeResolver(8, identities, {} if companion else {r['id']: r for r in doc.get('callable_types', [])}, {})

def object_width(resolver, expr, path):
    pending = [expr]
    while pending:
        item = pending.pop()
        if type(item) is not dict:
            reject('TYPE_EXPRESSION', path)
        if 'reference' in item:
            reject('REFERENCE_OBJECT_HELD', path)
        pending.extend(item[k] for k in ('pointer', 'modifier', 'array') if k in item)
    shape = resolver.resolve(expr, path)
    if not shape.width:
        reject('TYPE_NOT_STORABLE', path)
    return shape.width, shape.references

def namespace(name):
    return all(p.isidentifier() or p == "`anonymous namespace'" for p in name.split('::'))

def check_scope(row, path, modules):
    linkage, module, label = row['linkage'], row['module_id'], text(row['name'], path)
    if len(label.encode('utf8')) > 512:
        reject('NAME_BUDGET', path)
    if linkage == 'unknown':
        if row['type'] is not None or module is not None or row.get('static_member_id') is not None:
            reject('UNKNOWN_LINKAGE_HELD', path)
    elif linkage not in ('external', 'internal') or type(module) is not str or module not in modules:
        reject('LINKAGE_OR_MODULE', path)
    scope = row['scope']
    keys(scope, ('kind', 'name'), (), path)
    kind, scope_name = scope['kind'], scope['name']
    if kind == 'global':
        if scope_name is not None or '::' in label:
            reject('SCOPE_NAME', path)
    elif kind == 'file':
        if scope_name != module or linkage != 'internal' or '::' in label:
            reject('SCOPE_NAME', path)
    elif kind in ('namespace', 'class'):
        prefix = text(scope_name, path) + '::'
        if not label.startswith(prefix) or not label[len(prefix):] or '::' in label[len(prefix):]:
            reject('SCOPE_NAME', path)
        if kind == 'namespace':
            if not namespace(scope_name):
                reject('NAMESPACE_SPELLING_HELD', path)
            if "`anonymous namespace'" in scope_name.split('::') and linkage == 'external':
                reject('ANONYMOUS_NAMESPACE_EXTERNAL', path)
    else:
        reject('SCOPE_HELD', path)
    if linkage == 'internal' and kind not in ('file', 'namespace'):
        reject('INTERNAL_SCOPE_HELD', path)
    return (module if linkage == 'internal' else None, label, row['type'] is None)

def check_data(doc, report, pe):
    sections, objects, declarations = (doc.get(k, []) for k in ('data_sections', 'data_symbols', 'static_members'))
    if (sections or objects or declarations or doc.get('typed_addresses')) and report['pointer_size'] != 8:
        reject('X86_DATA_UNQUALIFIED', 'data')
    if len(sections) > 128 or len(objects) > 16384 or len(declarations) > 16384:
        reject('DATA_COUNT', 'data')
    allowed = set()
    for sec in sections:
        keys(sec, ('segment', 'evidence'), (), 'data_sections')
        evidence(sec['evidence'], 'data_sections')
        allowed.add(number(sec['segment'], 1, len(pe.sections), 'data_sections'))
    resolver = resolver_for(doc)
    owners = {r['id']: r for r in doc.get('types', [])}
    statics, symbols, roots, names, spelling_roots, storage, ranges = {}, {}, set(), set(), {}, {}, []
    declaration_names, static_defs = set(), set()
    callable_users = {k: list(v) for k, v in report['callable_users'].items()}
    member_names = {r['id']: {f['name'] for f in r['fields']} for r in owners.values()}
    for f in doc.get('functions', []):
        method = f.get('method', {})
        if 'declaration' in method:
            member_names[method['owner_identity']].add(method['declaration']['name'])
    def width(expr, path, ident):
        size, refs = object_width(resolver, expr, path)
        for ref in sorted(refs & callable_users.keys()):
            callable_users[ref].append(ident)
        return size
    for row in declarations:
        path = 'static_members.' + row['id']
        keys(row, ('id','owner_id','name','type','extent','access','evidence'), (), path)
        evidence(row['evidence'], path)
        owner = owners.get(text(row['owner_id'], path))
        if owner is None or owner['kind'] not in ('class','struct') or owner['decision'] != COMPLETE:
            reject('STATIC_OWNER_INCOMPLETE', path)
        label = text(row['name'], path)
        identity = (row['owner_id'], label)
        if '::' in label or identity in names or label in member_names[row['owner_id']]:
            reject('STATIC_NAME_COLLISION', path)
        if row['access'] not in ACCESS:
            reject('STATIC_ACCESS', path)
        names.add(identity)
        if number(row['extent'], 1, 0xffffffff, path) != width(row['type'], path, row['id']):
            reject('STATIC_EXTENT_MISMATCH', path)
        statics[row['id']] = row
        declaration_names.add(owner['name'] + '::' + label)
    names.clear()
    for row in objects:
        ident = row['id']; path = 'data_symbols.' + ident
        keys(row, ('id','storage_id','name','rva','extent','type','linkage','scope','module_id','evidence','alias_of'), ('static_member_id',), path)
        evidence(row['evidence'], path)
        sid = text(row['storage_id'], path)
        key = check_scope(row, path, report['modules'])
        if key in names:
            reject('DUPLICATE_NAME_SCOPE', path)
        names.add(key)
        alias = row['alias_of']
        root = ident if alias is None else text(alias, path)
        if spelling_roots.setdefault(key[:2], root) != root:
            reject('AMBIGUOUS_SAME_NAME_STORAGE', path)
        rva = number(row['rva'], 1, 0xffffffff, path)
        extent = row['extent']
        if extent is not None:
            number(extent, 1, 0xffffffff, path)
        if row['type'] is not None and (extent is None or extent != width(row['type'], path, ident)):
            reject('EXTENT_MISMATCH', path)
        static_id = row.get('static_member_id')
        if alias is not None:
            if row['type'] is not None or static_id is not None:
                reject('ALIAS_MUST_BE_NAMED_ONLY', path)
        else:
            if sid in storage:
                reject('DUPLICATE_STORAGE_ID', path)
            storage[sid] = ident; roots.add(ident); ranges.append((rva, rva + (extent or 1), ident))
        if static_id is not None:
            decl = statics.get(text(static_id, path))
            if decl is None or static_id in static_defs:
                reject('STATIC_DEFINITION_ID', path)
            owner_name = owners[decl['owner_id']]['name']
            if row['scope'] != {'kind':'class','name':owner_name} or row['name'] != owner_name+'::'+decl['name'] or row['type'] != decl['type'] or extent != decl['extent'] or row['linkage'] != 'external':
                reject('STATIC_DEFINITION_MISMATCH', path)
            static_defs.add(static_id)
        elif row['scope']['kind'] == 'class' and row['name'] in declaration_names:
            reject('STATIC_DEFINITION_LINK_REQUIRED', path)
        symbols[ident] = {**row, 'address': mapped_object(pe, rva, extent, allowed)}
    spellings, public_names = {}, set()
    for ident, row in symbols.items():
        alias = row['alias_of']
        if alias is not None:
            root = symbols.get(alias)
            if alias not in roots or any(root[k] != row[k] for k in ('storage_id','rva','extent')):
                reject('ALIAS_RELATIONSHIP', ident)
            if row['linkage'] != 'unknown' and any(root[k] != row[k] for k in ('module_id','linkage')):
                reject('ALIAS_LINKAGE_MISMATCH', ident)
        label = row['name']
        spellings.setdefault(label, set()).add(row['storage_id'])
        if row['type'] is None:
            if label in public_names:
                reject('AMBIGUOUS_PUBLIC_NAME', ident)
            public_names.add(label)
    if any(len(spellings[n]) != 1 for n in public_names):
        reject('AMBIGUOUS_PUBLIC_NAME', 'data')
    ordered = sorted(ranges)
    for a, b in zip(ordered, ordered[1:]):
        if a[1] > b[0]:
            reject('OVERLAPPING_OBJECTS', b[2])
    starts = [r[0] for r in ordered]
    for public in doc.get('publics', []):
        if public['name'] in spellings:
            reject('LEGACY_PUBLIC_NAME_COLLISION', public['id'])
        i = bisect_right(starts, public['rva']) - 1
        if i >= 0 and public['rva'] < ordered[i][1]:
            reject('LEGACY_PUBLIC_STORAGE_COLLISION', public['id'])
    return {'rows': symbols, 'statics': statics, 'callable_users': {k:sorted(set(v)) for k,v in callable_users.items()},
            'root_count': len(roots), 'alias_count': len(symbols)-len(roots), 'static_definition_count': len(static_defs)}

def check_typed_addresses(doc, data):
    resolver = resolver_for(doc, companion=True)
    source_rows = {r['id']: r for r in doc.get('data_symbols', [])}
    result = {}
    for assertion in doc.get('typed_addresses', []):
        ident = assertion['id']; path = 'typed_addresses.' + ident
        keys(assertion, ('id','row_sha256','identity_kind','type','evidence'), (), path)
        evidence(assertion['evidence'], path)
        if len(set(assertion['evidence'])) != len(assertion['evidence']):
            reject('DUPLICATE_EVIDENCE', path)
        if ident not in source_rows:
            reject('IDENTITY', path)
        if hashlib.sha256(_encode(source_rows[ident])).hexdigest() != assertion['row_sha256']:
            reject('ROW_PIN_DRIFT', path)
        row = data['rows'][ident]
        if assertion['identity_kind'] != 'reconstructed' or row['linkage'] != 'unknown' or any(row.get(k) is not None for k in ('module_id','type','alias_of','static_member_id')):
            reject('NEUTRAL_ROOT_REQUIRED', path)
        width, _ = object_width(resolver, assertion['type'], path)
        if row['extent'] != width:
            reject('EXTENT_MISMATCH', path)
        result[ident] = {**assertion, 'native_typed_hold':'UNKNOWN_LINKAGE_NO_QUALIFIED_NATIVE_CARRIER', 'address':row['address']}
    return result
