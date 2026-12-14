"""Non-emitting canonical scope, function, object and CU admission.

This extends source/type admission. Virtual table relocation/overlay admission
and native DIE allocation are intentionally separate.
"""
from bisect import bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass

from .contract import fail, reference_key
from .projection import partition_row
from .refinement import COMPLETE, FORWARD, HOLD
from .type_admission import (ACCESS, AGGREGATES, NOMINAL, WRAPPERS, _evidence,
                             _leaves, _name, _signature, _storage, _target,
                             _admit_declarations)

TYPE_SCOPE = NOMINAL | {'typedef'}

@dataclass(frozen=True)
class SemanticPlan:
    declarations: object
    scopes: tuple
    functions: tuple
    objects: tuple
    unit: tuple | None

    @property
    def revision(self):
        return self.declarations.types.revision

def _need(ok, code, ident):
    if not ok:
        fail('SEMANTIC_ADMISSION_' + code + ':' + ident)

def _parent(ref):
    return None if ref is None else reference_key(ref, allowed={'types', 'namespaces'})

class _Signatures:
    """Intern structural signatures as compact keys, without recursive tuples.

    Nominal identities are anchors. Typedefs and top-level CV on parameters
    do not create overloads. Cyclic non-nominal callable signatures are held
    until a native representation for them is qualified.
    """
    def __init__(self, rows):
        self.rows = rows
        self.cache = {}
        self.intern = {}
        self.shapes = []

    def _parts(self, key):
        tid, top = key
        if tid is None:
            return ('void',), (), False
        t = self.rows[tid]
        k = t['kind']
        if k == 'typedef' or (top and k in WRAPPERS):
            target = t['target']
            return (), ((_target(target) if target is not None else None, top),), True
        if k in WRAPPERS | {'pointer', 'reference', 'rvalue_reference'}:
            target = t['target']
            return (k,), ((_target(target) if target is not None else None, False),), False
        if k == 'base':
            return (k, t['name'], t['encoding'], t['size']), (), False
        if k == 'array':
            return (k, tuple(t.get('dimensions', [t.get('count')]))), ((_target(t['element']), False),), False
        if k == 'subroutine':
            ret = t['return_type']
            deps = ((_target(ret) if ret is not None else None, True),) + tuple((_target(x), True) for x in t['parameters'])
            return (k, t['variadic']), deps, False
        return (k, tid), (), False

    def key(self, ref, top=False):
        root = (_target(ref) if ref is not None else None, top)
        active = set()
        stack = [(root, False)]
        while stack:
            key, finish = stack.pop()
            if key in self.cache:
                continue
            label, deps, transparent = self._parts(key)
            if finish:
                values = tuple(self.cache[d] for d in deps)
                if transparent:
                    self.cache[key] = values[0]
                else:
                    if label[0] in ('const', 'volatile', 'restrict'):
                        qualifiers = {label[0]}
                        child_label, child_values = self.shapes[values[0]]
                        if child_label[0] == 'qualifiers':
                            qualifiers.update(child_label[1])
                            values = child_values
                        label = ('qualifiers', tuple(sorted(qualifiers)))
                    shape = label, values
                    if shape not in self.intern:
                        self.intern[shape] = len(self.shapes)
                        self.shapes.append(shape)
                    self.cache[key] = self.intern[shape]
                active.remove(key)
            else:
                _need(key not in active, 'RECURSIVE_SIGNATURE', str(key[0]))
                active.add(key)
                stack.append((key, True))
                stack.extend((d, False) for d in reversed(deps) if d not in self.cache)
        return self.cache[root]

def _scope_plan(s, rows, order, signatures):
    cpp = s['policy']['language'] == 'c++'
    parents, access, names = {}, {}, {}
    for r in s.get('namespaces', ()):
        k = 'namespaces', r['id']
        _need(cpp and set(r) == {'id', 'name', 'parent', 'evidence'} and _name(r['name']) and '::' not in r['name'] and _evidence(r['evidence']), 'NAMESPACE', k[1])
        parents[k] = _parent(r['parent'])
        names[k] = r['name']
    for tid, t in rows.items():
        if t['state'] != HOLD and t['kind'] in TYPE_SCOPE:
            _need(cpp or (t['kind'] != 'class' and not t.get('enum_class') and 'template' not in t), 'C_TYPE_SCOPE', tid)
            k = 'types', tid
            parents[k] = None
            if 'name' in t:
                names[k] = t['name']
    for r in s.get('type_placements', ()):
        k = 'types', r['id']
        _need(k in parents and set(r) == {'id', 'parent', 'access', 'evidence'} and _evidence(r['evidence']), 'PLACEMENT', k[1])
        p = _parent(r['parent'])
        _need(cpp or p is None, 'C_SCOPE', k[1])
        if p is not None and p[0] == 'types':
            owner = rows[p[1]]
            _need(owner['kind'] in AGGREGATES and owner['state'] == COMPLETE and isinstance(r['access'], str) and r['access'] in ACCESS, 'NESTED_OWNER', k[1])
        else:
            _need(r['access'] is None, 'PLACEMENT_ACCESS', k[1])
        parents[k], access[k] = p, r['access']
    children = defaultdict(list)
    for k, p in parents.items():
        _need(p is None or p in parents, 'SCOPE_PARENT', k[1])
        children[p].append(k)
    queue = deque(sorted(children[None]))
    ordered = []
    while queue:
        k = queue.popleft()
        ordered.append(k)
        queue.extend(sorted(children[k]))
    _need(len(ordered) == len(parents), 'SCOPE_CYCLE', 'scopes')
    occupied = set()
    templates, template_names = set(), set()
    def reserve(parent, name, ident):
        _need((parent, name) not in occupied and (parent, name) not in template_names, 'NAME_COLLISION', ident)
        occupied.add((parent, name))
    for k in ordered:
        if k not in names:
            continue
        t = rows[k[1]] if k[0] == 'types' else {}
        if 'template' in t:
            args = tuple((a['kind'], signatures.key(a['type']), a.get('value')) for a in t['template']['arguments'])
            signature = parents[k], names[k], args
            _need(signature not in templates, 'TEMPLATE_COLLISION', k[1])
            _need((parents[k], names[k]) not in occupied, 'NAME_COLLISION', k[1])
            templates.add(signature)
            template_names.add((parents[k], names[k]))
        elif not cpp and t.get('kind') in NOMINAL:
            # C tags and ordinary identifiers have separate name spaces.
            reserve(('tag', parents[k]), names[k], k[1])
        else:
            reserve(parents[k], names[k], k[1])
    # By-value dependency order ensures anonymous aggregate descendants are
    # processed before the containing type. Bound work by rejecting duplicate
    # injected names immediately rather than expanding flattened DIE lists.
    injected = {}
    for tid in order:
        t = rows[tid]
        k = 'types', tid
        if t['kind'] in AGGREGATES:
            visible = set()
            for field in t['fields']:
                member_names = (field['name'],) if 'name' in field else injected[_target(field['type'])]
                for name in member_names:
                    reserve(k, name, tid)
                    visible.add(name)
            injected[tid] = visible
        if t['kind'] == 'enum':
            for e in t['enumerators']:
                reserve(k if t.get('enum_class') else parents[k], e['name'], tid)
    # Store only parent relations, not quadratic fully-qualified path strings.
    occupied.update(template_names)
    return tuple((k, parents[k], names.get(k), access.get(k)) for k in ordered), parents, occupied

def _method(f, rows, parents, slots, cpp, namespace, prototype):
    ident = f['id']
    owner = f.get('owner')
    method = f.get('method')
    if owner is None:
        _need(method is None, 'METHOD_OWNER', ident)
        return None, None
    key = reference_key(owner, allowed={'types'})
    t = rows[key[1]]
    _need(cpp and namespace is None and key in parents and t['kind'] in {'class', 'struct'} and not t.get('anonymous') and t['state'] in (COMPLETE, FORWARD), 'METHOD_OWNER', ident)
    required = {'kind', 'const', 'access', 'evidence'}
    allowed = required | {'this_type', 'virtuality', 'vtable_slot', 'slot_evidence'}
    _need(type(method) is dict and required <= set(method) <= allowed and method['kind'] in ('static', 'instance') and type(method['const']) is bool and isinstance(method['access'], str) and method['access'] in ACCESS and _evidence(method['evidence']), 'METHOD_CONTRACT', ident)
    _need(prototype != 'unprototyped' and not any(p.get('name') == 'this' for p in f['parameters']), 'METHOD_PROTOTYPE', ident)
    if method['kind'] == 'static':
        _need(not method['const'] and 'this_type' not in method, 'STATIC_RECEIVER', ident)
    else:
        _need('this_type' in method, 'THIS_POINTER', ident)
        pointer = rows[_target(method['this_type'])]
        _need(pointer['state'] == COMPLETE and pointer['kind'] == 'pointer' and pointer['target'] is not None, 'THIS_POINTER', ident)
        target = rows[_target(pointer['target'])]
        if method['const']:
            _need(target['kind'] == 'const' and target['target'] is not None, 'THIS_CONST', ident)
            target = rows[_target(target['target'])]
        _need(target['id'] == key[1], 'THIS_OWNER', ident)
    if t['state'] == FORWARD:
        _need(not f.get('declaration_only', False), 'FORWARD_METHOD_DEFINITION', ident)
    virtual_fields = {'virtuality', 'vtable_slot', 'slot_evidence'}
    if virtual_fields & set(method):
        slot = method.get('vtable_slot')
        _need(method.get('virtuality') == 'virtual' and method['kind'] == 'instance' and type(slot) is int and 0 <= slot <= 1024 and _evidence(method.get('slot_evidence')) and t.get('vfptr') is not None and not t.get('bases'), 'VIRTUAL_SLOT', ident)
        _need((key, slot) not in slots, 'DUPLICATE_VIRTUAL_SLOT', ident)
        slots.add((key, slot))
    return key, method

def _functions(s, rows, leaves, parents, occupied, signatures, symbols, bindings):
    cpp = s['policy']['language'] == 'c++'
    units = {r['id'] for r in s.get('units', ())}
    contracts = {r['id']: r for r in s.get('function_contracts', ())}
    overloads, static_groups, slots, linkages, out = set(), {}, set(), set(), []
    fn_names = set()
    for raw in s.get('functions', ()):
        f = partition_row('functions', raw)[0]
        ident = f['id']
        _need(_evidence(f.get('evidence')), 'FUNCTION_EVIDENCE', ident)
        if f['state'] == HOLD:
            _need(ident not in contracts, 'HELD_FUNCTION_CONTRACT', ident)
            continue
        required = {'id', 'state', 'unit', 'name', 'parameters', 'return_type', 'evidence'}
        _need(f['state'] == COMPLETE and required <= set(f) <= required | {'symbol', 'owner', 'method', 'declaration_only'} and _name(f['name']) and type(f.get('declaration_only', False)) is bool, 'FUNCTION_FIELDS', ident)
        _need(reference_key(f['unit'], allowed={'units'})[1] in units, 'FUNCTION_UNIT', ident)
        _need(type(f['parameters']) is list and len(f['parameters']) <= 1024, 'PARAMETERS', ident)
        _signature(f['return_type'], rows, leaves, ident, nullable=True)
        param_names = set()
        for p in f['parameters']:
            _need(type(p) is dict and 'type' in p and set(p) <= {'type', 'name'}, 'PARAMETER_FIELDS', ident)
            if 'name' in p:
                _need(_name(p['name']) and p['name'] not in param_names, 'PARAMETER_NAME', ident)
                param_names.add(p['name'])
            _signature(p['type'], rows, leaves, ident)
        c = contracts.pop(ident, None)
        if c is None:
            namespace, prototype = None, 'fixed'
        else:
            _need(set(c) == {'id', 'namespace', 'prototype', 'evidence'} and _evidence(c['evidence']), 'FUNCTION_CONTRACT', ident)
            namespace, prototype = _parent(c['namespace']), c['prototype']
            _need(namespace is None or (cpp and namespace[0] == 'namespaces' and namespace in parents), 'FUNCTION_NAMESPACE', ident)
        _need(prototype in ('fixed', 'variadic', 'unprototyped'), 'PROTOTYPE', ident)
        _need(prototype != 'unprototyped' or (not cpp and not f['parameters']), 'UNPROTOTYPED', ident)
        _need(prototype != 'variadic' or cpp or bool(f['parameters']), 'VARIADIC', ident)
        owner, method = _method(f, rows, parents, slots, cpp, namespace, prototype)
        scope = owner if owner is not None else namespace
        name = scope, f['name']
        _need(name not in occupied, 'FUNCTION_NAME_COLLISION', ident)
        sig = name + (tuple(signatures.key(p['type'], True) for p in f['parameters']), prototype == 'variadic') if cpp else name
        if method is not None:
            static = method['kind'] == 'static'
            _need(sig not in static_groups or (not static and not static_groups[sig]), 'STATIC_OVERLOAD_COLLISION', ident)
            static_groups[sig] = static
            sig += (method['const'],)
        _need(sig not in overloads, 'DUPLICATE_SIGNATURE', ident)
        overloads.add(sig)
        fn_names.add(name)
        binding = bindings.get(('functions', ident))
        _need((binding is None) == f.get('declaration_only', False), 'FUNCTION_BINDING', ident)
        if binding is not None:
            linkage = symbols[binding]['name']
            # Local symbols may share spelling at different addresses. Only
            # externally visible linkage must identify a unique definition.
            if symbols[binding]['binding'] != 0:
                _need(linkage not in linkages, 'LINKAGE_COLLISION', ident)
                linkages.add(linkage)
        out.append((ident, scope, prototype, binding))
    _need(not contracts, 'ORPHAN_FUNCTION_CONTRACT', 'functions')
    occupied.update(fn_names)
    return tuple(out), linkages

def _objects(s, rows, leaves, parents, occupied, linkages, symbols, bindings):
    out = []
    for r in s.get('objects', ()):
        ident = r['id']
        _need(set(r) == {'id', 'name', 'type', 'namespace', 'symbol', 'evidence'} and _name(r['name']) and _evidence(r['evidence']), 'OBJECT_FIELDS', ident)
        scope = _parent(r['namespace'])
        _need(scope is None or (s['policy']['language'] == 'c++' and scope[0] == 'namespaces' and scope in parents), 'OBJECT_NAMESPACE', ident)
        name = scope, r['name']
        _need(name not in occupied, 'OBJECT_NAME_COLLISION', ident)
        occupied.add(name)
        t = _storage(r['type'], rows, ident)
        leaf = leaves[t['id']]
        _need(leaf is not None and leaf['kind'] not in {'reference', 'rvalue_reference', 'subroutine'}, 'OBJECT_STORAGE_KIND', ident)
        binding = bindings[('objects', ident)]
        sym = symbols[binding]
        _need(t['size'] == sym['size'], 'OBJECT_SIZE', ident)
        if sym['binding'] != 0:
            _need(sym['name'] not in linkages, 'LINKAGE_COLLISION', ident)
            linkages.add(sym['name'])
        out.append((ident, scope, binding, t['size']))
    return tuple(out)

def _unit(s, symbols, plan):
    units = s.get('units', ())
    for u in units:
        _need(set(u) == {'id', 'name'} and _name(u['name']), 'UNIT_FIELDS', u['id'])
    for r in s.get('options', ()):
        _need(set(r) == {'id', 'value'}, 'OPTION_FIELDS', r['id'])
    option = next((r['value'] for r in s.get('options', ()) if r['id'] == 'cu_metadata'), None)
    if option is None:
        return (units[0]['id'], units[0]['name'], ()) if units else None
    _need(type(option) is dict and set(option) == {'synthetic_name', 'ranges'} and (option['synthetic_name'] is None or _name(option['synthetic_name'])) and type(option['ranges']) is list and len(option['ranges']) <= 65536, 'CU_METADATA', 'unit')
    typed = {key for _, key in plan.function_bindings}
    ranges, seen = [], set()
    for r in option['ranges']:
        _need(type(r) is dict and set(r) == {'symbol_id', 'start', 'end'}, 'CU_RANGE_FIELDS', 'unit')
        key = reference_key(r['symbol_id'], allowed={'original_symbols', 'recovered_symbols'})
        sym = symbols.get(key)
        _need(key in typed and key not in seen and sym is not None and sym['effective_size'] is not None and type(r['start']) is int and type(r['end']) is int and (r['start'], r['end']) == (sym['address'], sym['address'] + sym['effective_size']), 'CU_RANGE_BINDING', 'unit')
        seen.add(key)
        ranges.append((r['start'], r['end']))
    ranges.sort()
    if ranges:
        _need(bool(units) and seen == typed, 'CU_RANGE_COVERAGE', 'unit')
        _need(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), 'CU_RANGE_OVERLAP', 'unit')
        starts = [a for a, _ in ranges]
        for key, attribute in plan.entries:
            if attribute == 'low_pc':
                a = symbols[key]['address']
                i = bisect_right(starts, a) - 1
                _need(i >= 0 and a < ranges[i][1], 'CU_ENTRY_COVERAGE', 'unit')
    return (units[0]['id'] if units else None, option['synthetic_name'] or (units[0]['name'] if units else None), tuple(ranges))

def admit_semantics(model):
    """Return immutable combined plan, not yet full generation authorization."""
    return _admit_semantics(model, model.snapshot())

def _admit_semantics(model, s):
    plan = _admit_declarations(model, s)
    _need(s['manifest']['payload_sha256'] == plan.types.revision, 'REVISION_DRIFT', 'model')
    rows = {r['id']: partition_row('types', r)[0] for r in s.get('types', ())}
    leaves = _leaves(rows, plan.types.forwards + plan.types.held + plan.types.order)
    signatures = _Signatures(rows)
    scopes, parents, occupied = _scope_plan(s, rows, plan.types.order, signatures)
    # Symbol-only catalogs need no decoded native symbol dictionary at this stage.
    needs_symbols = (plan.symbols.function_bindings or plan.symbols.object_bindings or
                     any(r['id'] == 'cu_metadata' for r in s.get('options', ())))
    symbols = plan.symbols.symbol_rows() if needs_symbols else {}
    functions, linkages = _functions(s, rows, leaves, parents, occupied, signatures, symbols, dict(plan.symbols.function_bindings))
    objects = _objects(s, rows, leaves, parents, occupied, linkages, symbols, dict(plan.symbols.object_bindings))
    for r in s.get('publics', ()):
        _need(set(r) == {'id', 'symbol', 'evidence'} and _evidence(r['evidence']), 'PUBLIC_CONTRACT', r['id'])
    unit = _unit(s, symbols, plan.symbols)
    # revision() also verifies the pinned source bytes.
    _need(model.revision() == plan.types.revision, 'REVISION_DRIFT', 'model')
    return SemanticPlan(plan, scopes, functions, objects, unit)
