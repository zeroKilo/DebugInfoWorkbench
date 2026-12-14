"""Domain-separated native DIE identities and deterministic emission preparation.

Keys identify DIEs, not byte offsets. The DWARF encoder resolves them only
when it knows the actual encoded offsets. Historical schema labels and
metadata arrival order do not participate in this allocation.
"""
from collections import defaultdict
from dataclasses import dataclass

from .contract import fail
from .refinement import FORWARD, HOLD

DOMAINS = frozenset(('cu', 'type', 'namespace', 'function', 'method_decl',
                     'method_def', 'this', 'object', 'entry_original',
                     'entry_recovered'))

def die_key(domain, ident):
    if type(domain) is not str or domain not in DOMAINS or type(ident) is not str or not ident:
        fail('NATIVE_DIE_IDENTITY')
    return domain, ident

def require_key(key):
    if type(key) is not tuple or len(key) != 2:
        fail('NATIVE_DIE_IDENTITY')
    return die_key(*key)

@dataclass(frozen=True)
class NativeNode:
    key: tuple
    parent: tuple | None
    tag: str
    references: tuple = ()

@dataclass(frozen=True)
class EmissionPlan:
    """Identity-bearing DIEs in deterministic preorder, not native offsets.

    Anonymous leaf DIEs (fields, ordinary parameters, subranges, etc.) are
    emitted by the lowering stage, which must respect this parent traversal.
    """
    admission: object
    nodes: tuple

    @property
    def revision(self):
        return self.admission.revision

def _scope_key(key, root):
    if key is None:
        return root
    return die_key({'types': 'type', 'namespaces': 'namespace'}[key[0]], key[1])

def _ordered_nodes(nodes, root):
    registry, children = {}, defaultdict(list)
    for node in nodes:
        require_key(node.key)
        if node.parent is not None:
            require_key(node.parent)
        if node.key in registry:
            fail('NATIVE_DUPLICATE_DIE_ID')
        registry[node.key] = node
        children[node.parent].append(node.key)
    if children[None] != [root]:
        fail('NATIVE_DIE_ROOT')
    for node in nodes:
        if node.parent is not None and node.parent not in registry:
            fail('NATIVE_DIE_PARENT')
        for attribute, target in node.references:
            require_key(target)
            expected = {'specification': ('method_decl', 'function'), 'object_pointer': ('this',)}.get(attribute, ())
            if target not in registry or target[0] not in expected:
                fail('NATIVE_DIE_REFERENCE')
    for group in children.values():
        group.sort()
    result, stack = [], [root]
    while stack:
        node = registry[stack.pop()]
        result.append(node)
        stack.extend(reversed(children[node.key]))
    if len(result) != len(registry):
        fail('NATIVE_DIE_PARENT_CYCLE')
    return tuple(result)

def prepare_emission(model):
    """Prepare native identities from the admitted model, without encoding.

    Re-admission here keeps a caller-supplied stale/forged plan out of the
    pipeline. The final source/revision check also detects drift while
    preparing the traversal. No legacy writer or schema resolver is used.
    """
    return _prepare_emission(model, model.snapshot())

def _prepare_emission(model, snapshot):
    from .virtual_admission import _admit_model
    admission = _admit_model(model, snapshot)
    semantic = admission.semantics
    if snapshot['manifest']['payload_sha256'] != admission.revision:
        fail('NATIVE_REVISION_DRIFT')
    # A pure symbol catalog needs no fabricated compilation unit. Entry
    # identities do require a physical CU, but not a synthetic filename.
    entries = semantic.declarations.symbols.entries
    if semantic.unit is None and not entries:
        if model.revision() != admission.revision:
            fail('NATIVE_REVISION_DRIFT')
        return EmissionPlan(admission, ())
    root = die_key('cu', 'root')
    nodes = [NativeNode(root, None, 'cu')]
    scopes = {key: parent for key, parent, _, _ in semantic.scopes}
    types = {row['id']: row for row in snapshot.get('types', ())}
    for ident, row in types.items():
        if row['state'] != HOLD:
            nodes.append(NativeNode(die_key('type', ident),
                         _scope_key(scopes.get(('types', ident)), root), row['kind']))
    for key, parent, _, _ in semantic.scopes:
        if key[0] == 'namespaces':
            nodes.append(NativeNode(die_key('namespace', key[1]), _scope_key(parent, root), 'namespace'))
    functions = {row['id']: row for row in snapshot.get('functions', ())}
    for ident, scope, _, binding in semantic.functions:
        row = functions[ident]
        parent = _scope_key(scope, root)
        if row.get('owner') is None:
            nodes.append(NativeNode(die_key('function', ident), parent, 'function'))
            continue
        # Complete owners have class-scoped declarations and separately
        # located definitions. Forward owners have no invented child DIE.
        declaration = die_key('method_decl', ident)
        has_declaration = types[scope[1]]['state'] != FORWARD
        if has_declaration:
            nodes.append(NativeNode(declaration, parent, 'function'))
        if binding is not None:
            definition = die_key('method_def', ident)
            refs = [('specification', declaration)] if has_declaration else []
            if row['method']['kind'] == 'instance':
                receiver = die_key('this', ident)
                refs.append(('object_pointer', receiver))
                nodes.append(NativeNode(receiver, definition, 'param'))
            nodes.append(NativeNode(definition, root, 'function', tuple(refs)))
    for ident, scope, _, _ in semantic.objects:
        nodes.append(NativeNode(die_key('object', ident), _scope_key(scope, root), 'variable'))
    for (family, ident), _ in entries:
        domain = 'entry_original' if family == 'original_symbols' else 'entry_recovered'
        nodes.append(NativeNode(die_key(domain, ident), root, 'function'))
    result = EmissionPlan(admission, _ordered_nodes(nodes, root))
    if model.revision() != result.revision:
        fail('NATIVE_REVISION_DRIFT')
    return result
