"""Lower admitted canonical ARM32 declarations directly into DWARF4 sections.

No profile resolver, legacy compiler, metadata migration or ELF packaging is
used here. Native identity keys are resolved by the shared binary encoder.
"""
from collections import defaultdict
from dataclasses import dataclass
from struct import pack

from workbench.compiler_identity import checked_producer
from workbench.dwarf_encoding import _Dwarf, ATE, DW_ACCESS, uleb
from .contract import fail
from .native_identity import die_key, _prepare_emission
from .type_admission import AGGREGATES, INDIRECT, WRAPPERS, _target
from .refinement import FORWARD

@dataclass(frozen=True)
class LoweredDwarf:
    plan: object
    sections: tuple
    offsets: tuple

    @property
    def revision(self):
        return self.plan.revision

def _type_attr(ref, name='type'):
    return [] if ref is None else [(name, 'ref4', die_key('type', _target(ref)))]

def _name_attrs(row):
    return [('name', 'strp', row['name'])] if 'name' in row else []

def _access(row):
    return [('accessibility', 'data1', DW_ACCESS[row['access']])] if row.get('access') is not None else []

def _flag(name):
    return [(name, 'flag_present', True)]

def _param(row):
    return 'param', _name_attrs(row) + _type_attr(row['type'])

def _signed(row, types):
    if row['kind'] == 'enum':
        row = types[_target(row['underlying'])]
    return 'sdata' if row['encoding'] in ('signed', 'signed_char') else 'udata'

class _Lowering:
    def __init__(self, snapshot, plan, producer):
        self.snapshot = snapshot
        self.plan = plan
        semantic = plan.admission.semantics
        self.types = {r['id']: r for r in snapshot.get('types', ())}
        self.funcs = {r['id']: r for r in snapshot.get('functions', ())}
        self.objects = {r['id']: r for r in snapshot.get('objects', ())}
        self.namespaces = {r['id']: r for r in snapshot.get('namespaces', ())}
        self.placements = {r['id']: r for r in snapshot.get('type_placements', ())}
        self.scopes = {key: parent for key, parent, _, _ in semantic.scopes}
        self.functions = {ident: (prototype, binding) for ident, _, prototype, binding in semantic.functions}
        self.object_bindings = {ident: binding for ident, _, binding, _ in semantic.objects}
        self.symbols = semantic.declarations.symbols.symbol_rows()
        self.entries = dict(semantic.declarations.symbols.entries)
        self.tables = {r['owner']: r for r in plan.admission.table_rows()}
        self.producer = checked_producer(producer)
        self.encoder = _Dwarf()
        self.children = defaultdict(list)
        for node in plan.nodes:
            self.children[node.parent].append(node)

    def spelling(self, ident, trail=()):
        # Display spelling is separate from semantic reference identity.
        # Bound recursive spelling, including cycles through template arguments.
        if ident in trail or len(trail) >= 64:
            fail('NATIVE_TEMPLATE_SPELLING_DEPTH')
        row = self.types[ident]
        path = trail + (ident,)
        kind = row['kind']
        if kind in INDIRECT or kind in {'const', 'volatile', 'restrict'}:
            target = row['target']
            value = 'void' if target is None else self.spelling(_target(target), path)
            if kind in INDIRECT:
                value += {'pointer': '*', 'reference': '&', 'rvalue_reference': '&&'}[kind]
            else:
                leaf = self.types[_target(target)] if target is not None else None
                while leaf is not None and leaf['kind'] in {'const', 'volatile', 'restrict'}:
                    leaf = self.types[_target(leaf['target'])] if leaf['target'] is not None else None
                value = value + ' ' + kind if leaf and leaf['kind'] == 'pointer' else kind + ' ' + value
        else:
            if 'name' not in row:
                fail('NATIVE_TEMPLATE_SPELLING_UNAVAILABLE')
            value = self.local_name(row, path)
            parent = self.scopes.get(('types', ident))
            parts = [value]
            while parent is not None:
                if parent[0] == 'types':
                    parts.append(self.spelling(parent[1], path))
                    break
                parts.append(self.namespaces[parent[1]]['name'])
                parent = self.scopes[parent]
            value = '::'.join(reversed(parts))
        if len(value.encode('utf-8')) > 65536:
            fail('NATIVE_TEMPLATE_SPELLING_SIZE')
        return value

    def local_name(self, row, trail=()):
        if 'template' not in row:
            return row['name']
        parts = [self.spelling(_target(a['type']), trail) if a['kind'] == 'type' else str(a['value'])
                 for a in row['template']['arguments']]
        value = row['name'] + '<' + ', '.join(parts) + '>'
        if len(value.encode('utf-8')) > 65536:
            fail('NATIVE_TEMPLATE_SPELLING_SIZE')
        return value

    def type_die(self, ident):
        row = self.types[ident]
        kind = row['kind']
        attrs = [('name', 'strp', self.local_name(row, (ident,)))] if 'name' in row else []
        children = []
        attrs += _access(self.placements.get(ident, {}))
        for arg in row.get('template', {}).get('arguments', ()):
            a = _name_attrs(arg) + _type_attr(arg['type'])
            if arg['kind'] == 'value':
                a.append(('const_value', _signed(self.types[_target(arg['type'])], self.types), arg['value']))
            children.append(('template_' + arg['kind'] + '_parameter', a))
        if row['state'] == FORWARD:
            return attrs + _flag('declaration'), children
        if kind in AGGREGATES | INDIRECT | {'base', 'enum', 'array'}:
            attrs.append(('byte_size', 'data4', row['size']))
        if kind == 'base':
            attrs.append(('encoding', 'data1', ATE[row['encoding']]))
        elif kind == 'enum':
            attrs += _type_attr(row['underlying'])
            if row.get('enum_class'):
                attrs += _flag('enum_class')
            form = _signed(row, self.types)
            children.extend(('enumerator', _name_attrs(e) + [('const_value', form, e['value'])]) for e in row['enumerators'])
        elif kind in AGGREGATES:
            if ident in self.tables:
                table = self.tables[ident]
                attrs += _type_attr({'family': 'types', 'id': ident}, 'containing_type')
                children.append(('member', _name_attrs(table) + _type_attr(table['pointer_type']) +
                                 [('data_member_location', 'data4', row['vfptr']['offset'])] + _flag('artificial')))
            for base in row.get('bases', ()):
                children.append(('inheritance', _type_attr(base['type']) + [('data_member_location', 'data4', base['offset'])] + _access(base)))
            for field in row['fields']:
                location = [('bit_size', 'data4', field['bit_size']), ('data_bit_offset', 'data4' if field['data_bit_offset'] <= 0xffffffff else 'udata', field['data_bit_offset'])] if 'bit_size' in field else [('data_member_location', 'data4', field['offset'])]
                children.append(('member', _name_attrs(field) + _type_attr(field['type']) + location + _access(field)))
        elif kind in INDIRECT | WRAPPERS:
            attrs += _type_attr(row['target'])
        elif kind == 'array':
            attrs += _type_attr(row['element'])
            for n in row['dimensions'] if 'dimensions' in row else [row['count']]:
                children.append(('subrange', [('count', 'udata', n)] + _type_attr(row.get('index_type'))))
        elif kind == 'subroutine':
            attrs += _flag('prototyped') + _type_attr(row['return_type'])
            children.extend(('param', _type_attr(p)) for p in row['parameters'])
            if row['variadic']:
                children.append(('unspecified_parameters', []))
        else:
            fail('NATIVE_TYPE_KIND:' + kind)
        return attrs, children

    def code_attrs(self, sym):
        if sym['effective_size'] is None:
            return [('entry_pc', 'addr', sym['address'])]
        return [('low_pc', 'addr', sym['address']), ('high_pc', 'data4', sym['effective_size'])]

    def linkage(self, row, sym):
        attrs = [('linkage_name', 'strp', sym['name'])] if row['name'] != sym['name'] else []
        return attrs + (_flag('external') if sym['binding'] in (1, 2) else [])

    def function_die(self, node):
        domain, ident = node.key
        row = self.funcs[ident]
        proto, binding = self.functions[ident]
        sym = self.symbols[binding] if binding is not None else None
        method = row.get('method')
        attrs = _name_attrs(row) + _type_attr(row['return_type'])
        if proto != 'unprototyped':
            attrs += _flag('prototyped')
        children = [_param(p) for p in row['parameters']]
        if proto == 'variadic':
            children.append(('unspecified_parameters', []))
        if domain == 'method_decl':
            attrs += _flag('declaration') + _access(method)
            if sym is not None:
                attrs += self.linkage(row, sym)
            if method.get('virtuality') == 'virtual':
                attrs += [('virtuality', 'data1', 1), ('vtable_elem_location', 'exprloc', b'\x10' + uleb(method['vtable_slot']))] + _type_attr(row['owner'], 'containing_type')
            if method['kind'] == 'instance':
                children.insert(0, ('param', _type_attr(method['this_type']) + _flag('artificial')))
        elif domain == 'method_def':
            refs = dict(node.references)
            if 'specification' in refs:
                attrs = [('specification', 'ref4', refs['specification'])]
            else:
                attrs = [('name', 'strp', self.spelling(_target(row['owner'])) + '::' + row['name'])] + _type_attr(row['return_type']) + _flag('prototyped') + self.linkage(row, sym)
            attrs += self.code_attrs(sym)
            if 'object_pointer' in refs:
                attrs.append(('object_pointer', 'ref4', refs['object_pointer']))
        elif sym is None:
            attrs += _flag('declaration')
        else:
            attrs += self.code_attrs(sym) + self.linkage(row, sym)
        return attrs, children

    def attributes(self, node):
        domain, ident = node.key
        if domain == 'cu':
            attrs = [('language', 'data2', {'c11': 0x001d, 'c++': 4}[self.snapshot['policy']['language']])]
            if self.producer is not None:
                attrs += [('producer', 'strp', self.producer)]
            option = next((r['value'] for r in self.snapshot.get('options', ()) if r['id'] == 'cu_metadata'), None)
            if option is not None and option['synthetic_name'] is not None:
                attrs += [('name', 'strp', option['synthetic_name'])]
            unit = self.plan.admission.semantics.unit
            if unit and unit[2]:
                attrs.append(('ranges', 'sec_offset', self.encoder.range_list(unit[2])))
            return attrs, []
        if domain == 'type':
            return self.type_die(ident)
        if domain == 'namespace':
            return _name_attrs(self.namespaces[ident]), []
        if domain in ('function', 'method_decl', 'method_def'):
            return self.function_die(node)
        if domain == 'this':
            return [('name', 'strp', 'this')] + _type_attr(self.funcs[ident]['method']['this_type']) + _flag('artificial'), []
        if domain == 'object':
            row, sym = self.objects[ident], self.symbols[self.object_bindings[ident]]
            return _name_attrs(row) + _type_attr(row['type']) + [('location', 'exprloc', b'\x03' + pack('<I', sym['address']))] + self.linkage(row, sym), []
        if domain in ('entry_original', 'entry_recovered'):
            key = ('original_symbols' if domain == 'entry_original' else 'recovered_symbols', ident)
            sym = self.symbols[key]
            return _name_attrs(sym) + [(self.entries[key], 'addr', sym['address'])] + (_flag('external') if sym['binding'] in (1, 2) else []), []
        fail('NATIVE_LOWERING_DOMAIN:' + domain)

    def encode(self):
        if not self.plan.nodes:
            return (), ()
        # Iterative enter/leave traversal. Ordinary children precede scoped
        # children except the generated receiver, which precedes parameters.
        stack = [('node', self.plan.nodes[0])]
        while stack:
            event, value = stack.pop()
            if event == 'end':
                self.encoder.end()
                continue
            if event == 'leaf':
                tag, attrs = value
                self.encoder.die(tag, attrs)
                continue
            node = value
            attrs, leaves = self.attributes(node)
            children = [('leaf', leaf) for leaf in leaves]
            scoped = [('node', child) for child in self.children[node.key]]
            children = scoped + children if node.key[0] == 'method_def' else children + scoped
            self.encoder.die(node.tag, attrs, children=bool(children), ident=node.key)
            if children:
                stack.append(('end', None))
                stack.extend(reversed(children))
        if set(self.encoder.offsets) != {n.key for n in self.plan.nodes}:
            fail('NATIVE_LOWERING_IDENTITY_COVERAGE')
        sections = self.encoder.finish()
        return sections, tuple(sorted(self.encoder.offsets.items()))

def lower_dwarf(model, *, producer=None):
    """Return immutable native section bytes, without writing or packing ELF."""
    snapshot = model.snapshot()
    plan = _prepare_emission(model, snapshot)
    if snapshot['manifest']['payload_sha256'] != plan.revision:
        fail('NATIVE_LOWERING_REVISION_DRIFT')
    if plan.nodes:
        sections, offsets = _Lowering(snapshot, plan, producer).encode()
    else:
        checked_producer(producer)
        sections, offsets = (), ()
    if model.revision() != plan.revision:
        fail('NATIVE_LOWERING_REVISION_DRIFT')
    return LoweredDwarf(plan, sections, offsets)
