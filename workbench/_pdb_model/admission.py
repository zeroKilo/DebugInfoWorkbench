"""Consolidated, revision-pinned admission for allocation research, not a PDB writer.

Checks semantic contracts and bounded native record geometry. Allocation,
serialized streams, and independent readback remain separate acceptance gates.
"""
from collections import defaultdict
from dataclasses import dataclass
import json

from workbench.editing import numeric
from workbench.errors import PdbError
from .model import KEYS, _encode
from .validate_extensions import validate_extensions
from .validate_types import COMPLETE

MAX_NESTED_ROWS = 1_250_000
MAX_RECORD_BYTES = 65536  # including the 16-bit record length and padding
MAX_CALLABLES = 4096
MAX_EVIDENCE = 32


def reject(code, path):
    raise PdbError(f'PDB_ADMISSION_{code}: {path}')

def _collection_limits():
    return {'types': 100000, 'enums': 100000, 'functions': 262144,
            'publics': 262144, 'modules': 256, 'callable_types': MAX_CALLABLES}

def check_budget(doc, section_count):
    """One combined budget for all flat collections, including extension rows."""
    if section_count > 128:
        reject('SECTION_BUDGET', 'source')
    counts = {k: len(doc.get(k, [])) for k in KEYS}
    for key, limit in _collection_limits().items():
        if counts[key] > limit:
            reject('COLLECTION_BUDGET', f'{key} used={counts[key]} limit={limit}')
    nested = 0
    evidence_count = 0
    stack = [(r, k, None) for k in KEYS for r in doc.get(k, [])]
    while stack:
        value, path, key = stack.pop()
        if type(value) is dict:
            stack.extend((v, path + '.' + k, k) for k, v in value.items())
        elif type(value) is list:
            nested += len(value)
            if nested > MAX_NESTED_ROWS:
                reject('NESTED_ROW_BUDGET', path)
            if key == 'evidence' or key == 'references' or (key and key.endswith('_evidence')):
                if len(value) > MAX_EVIDENCE or any(type(v) is not str or len(v) > 2048 for v in value):
                    reject('EVIDENCE_BUDGET', path)
                evidence_count += len(value)
            stack.extend((v, path, None) for v in value)
    return {'top_rows': sum(counts.values()), 'nested_rows': nested, 'evidence_references': evidence_count, 'collections': counts}

def native_name(value, path, *, limit=4096):
    """Native UTF-8 bytes including NUL, not a character-count estimate."""
    if len(value.encode('utf-8')) > limit:
        reject('NATIVE_NAME_BUDGET', path)
    return len(value.encode('utf-8')) + 1

def expression_roles(expr, ptr, role, path, *, callable_signature=False, depth=0, parent=None):
    """Narrow exact primitive identities and roles after general type checking."""
    op = next((k for k in ('pointer', 'reference', 'modifier', 'array') if k in expr), None)
    if op:
        # Qualified void has only the established x64 signature pointer role.
        if op == 'modifier' and expr[op] == {'builtin': 'void'} and not (
                ptr == 8 and role in ('return', 'parameter') and parent == 'pointer'):
            reject('QUALIFIED_VOID_ROLE', path)
        expression_roles(expr[op], ptr, role, path, callable_signature=callable_signature,
                         depth=depth+1, parent=op)
        return
    name = expr.get('builtin', '')
    if name.startswith('cv_64p'):
        direct_field = role == 'field' and depth == 0 and expr.get('indirection', 'value') == 'value' and 'array_count' not in expr
        callable_return = callable_signature and role == 'return' and name == 'cv_64pvoid' and set(expr) == {'builtin'} and depth == 0
        if ptr != 8 or not (direct_field or callable_return):
            reject('EXACT_POINTER_ROLE', path)
    if name.startswith('cv_32p') and (ptr != 4 or depth or set(expr) != {'builtin'}):
        reject('EXACT_POINTER_ROLE', path)
    if name == 'void' and expr.get('indirection') == 'pointer':
        reject('VOID_LEAF_POINTER_ROLE', path)

def align4(n):
    return (n + 3) & ~3

def check_record_geometry(doc, ptr):
    """Calculate current unchained fieldlist/arglist sizes without allocating indices."""
    fieldlist_sizes = {}
    arglist_sizes = {}
    owners = {r['id']: r for r in doc.get('types', [])}
    methods, statics = defaultdict(lambda: defaultdict(list)), defaultdict(list)
    abi_options = {r['id']: r['function_options'] for r in doc.get('abi_functions', [])}
    for r in doc.get('functions', []):
        m = r.get('method', {})
        if r.get('variadic') and abi_options.get(r['id'], 0):
            reject('VARIADIC_ABI_OPTIONS_UNQUALIFIED', r['id'])
        if 'declaration' in m:
            d = m['declaration']
            if d.get('method_kind', 'vanilla') != 'vanilla' and r.get('variadic'):
                reject('VIRTUAL_VARIADIC_UNQUALIFIED', r['id'])
            methods[m['owner_identity']][d['name']].append(d)
        native_name(r['name'], r['id'])
    for r in doc.get('static_members', []):
        statics[r['owner_id']].append(r)
    for r in doc.get('types', []):
        path = r['id']
        native_name(r['name'], path)
        if r['decision'] != COMPLETE:
            continue
        size = 4  # LF_FIELDLIST record prefix
        for base in r.get('bases', []):
            if owners[base['identity']]['kind'] == 'union':
                reject('UNION_BASE', path)
            size += align4(8 + len(numeric(base['offset'])))
        for f in r['fields']:
            expression_roles(f['type'], ptr, 'field', path+'.'+f['name'])
            size += align4(8 + len(numeric(f['offset'])) + native_name(f['name'], path))
        groups = methods[path]
        if sum(map(len, groups.values())) > 1024:
            reject('METHOD_COUNT', path)
        for name, entries in groups.items():
            if len(entries) > 128:
                reject('OVERLOAD_COUNT', path)
            # LF_METHOD for an overload group; LF_ONEMETHOD for a singleton.
            size += align4(8 + native_name(name, path) + (4 if len(entries) == 1 and entries[0].get('method_kind', 'vanilla') != 'vanilla' else 0))
        for s in statics[path]:
            size += align4(8 + native_name(s['name'], path))
        if size > MAX_RECORD_BYTES:
            reject('FIELDLIST_RECORD_BUDGET', path)
        fieldlist_sizes[path] = size
    for r in doc.get('enums', []):
        path = r['id']
        native_name(r['name'], path)
        if 'unique_name' in r:
            native_name(r['unique_name'], path)
        if r['decision'] == COMPLETE:
            size = 4 + sum(align4(4 + len(numeric(v['value'])) + native_name(v['name'], path)) for v in r['values'])
            if size > MAX_RECORD_BYTES:
                reject('ENUM_FIELDLIST_RECORD_BUDGET', path)
            fieldlist_sizes[path] = size
    for family in ('functions', 'callable_types'):
        for r in doc.get(family, []):
            path = r['id']
            callable_signature = family == 'callable_types'
            if callable_signature and len(r['parameters']) > 64:
                reject('CALLABLE_ARGUMENT_BUDGET', path)
            size = 8 + 4*(len(r['parameters']) + int(bool(r.get('variadic'))))
            if size > MAX_RECORD_BYTES:
                reject('ARGLIST_RECORD_BUDGET', path)
            arglist_sizes[path] = size
            expression_roles(r['return_type'], ptr, 'return', path, callable_signature=callable_signature)
            for arg in r['parameters']:
                expression_roles(arg, ptr, 'parameter', path, callable_signature=callable_signature)
    for family in ('data_symbols', 'static_members', 'typed_addresses'):
        for r in doc.get(family, []):
            if r.get('type') is not None:
                expression_roles(r['type'], ptr, 'object', r['id'])
    for m in doc.get('modules', []):
        native_name(m['name'], m['id'])
    return {'fieldlist_bytes': fieldlist_sizes, 'arglist_bytes': arglist_sizes}


@dataclass(frozen=True)
class Admission:
    """Immutable canonical snapshot and semantic report; not a native certificate."""
    _snapshot: bytes
    _report: bytes
    _source: bytes

    @property
    def snapshot(self):
        return json.loads(self._snapshot)

    @property
    def report(self):
        return json.loads(self._report)

    def require_current(self, model):
        """Detect stale declarations/source before a future allocation stage."""
        if _encode(model.source) != self._source or model._snapshot_bytes() != self._snapshot:
            reject('STALE_ADMISSION', 'model')
        if not self.report['ready_for_allocation_research']:
            reject('ALLOCATION_HELD', 'model')


def prepare_admission(model):
    """One admission entrypoint; no legacy preflight, indices or physical output."""
    snapshot = model._snapshot_bytes()
    doc = json.loads(snapshot)
    pin = model.source
    budget = check_budget(doc, pin['section_count'])
    report = validate_extensions(model)
    if report['revision'] != doc['manifest']['payload_sha256']:
        reject('REVISION_DRIFT', 'model')
    geometry = check_record_geometry(doc, report['pointer_size'])
    unused = [cid for cid, users in report['data']['callable_users'].items() if not users]
    if unused:
        reject('UNUSED_CALLABLE', ','.join(unused))
    holds = []
    if report['overlapping_function_starts']:
        holds.append({'code': 'OVERLAPPING_FUNCTION_EXTENTS_UNQUALIFIED', 'identities': report['overlapping_function_starts']})
    if report['pointer_size'] == 4 and not report['modules'] and not report['publics']:
        holds.append({'code': 'EMPTY_X86_MODULE_UNQUALIFIED', 'identities': []})
    # Recheck exact content and source after all semantic/budget processing.
    if model._snapshot_bytes() != snapshot or model.source != pin:
        reject('REVISION_DRIFT', 'model')
    report.update(status='SEMANTIC_ADMISSION_HELD' if holds else 'SEMANTIC_ADMISSION_CHECKED',
                  ready_for_allocation_research=not holds, authorizes_native_output=False,
                  budget=budget, native_record_geometry=geometry, allocation_holds=holds,
                  held_rows={**{family: [r['id'] for r in doc.get(family, ()) if r['decision'] == 'HOLD']
                                for family in ('types', 'enums')},
                             'ipi_holds': sorted(report['ipi']['holds'])},
                  pending=['native type and item allocation', 'native stream serialization and capacity', 'independent saved-file verification'])
    return Admission(snapshot, _encode(report), _encode(pin))
