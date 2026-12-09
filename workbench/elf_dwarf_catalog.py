"""Independent, read-only DWARF v4 native type projection.

Projects physical facts, not an ABI reconstruction or writer metadata. DIE identity
is authoritative; names are display labels and are never used to merge records.
"""
from collections import Counter, defaultdict
from .elf_dwarf_reader import read

NOMINAL = {'structure_type', 'class_type', 'union_type', 'enumeration_type'}
AGGREGATES = NOMINAL - {'enumeration_type'}
WRAPPERS = {'pointer_type', 'reference_type', 'rvalue_reference_type', 'typedef',
            'const_type', 'volatile_type', 'restrict_type'}
TYPES = NOMINAL | WRAPPERS | {'base_type', 'array_type', 'subroutine_type', 'unspecified_type'}
VOID_ABSENT = {'pointer_type', 'typedef', 'const_type', 'volatile_type', 'restrict_type', 'subroutine_type'}
POINTERS = {'pointer_type', 'reference_type', 'rvalue_reference_type'}
SCOPE_TAGS = NOMINAL | {'namespace'}


def _graph_index(graph):
    """Shared per-call indexes; never retained across independent reads."""
    ds = graph['dies']
    by = {d['offset']: d for d in ds}
    children = defaultdict(list)
    attrs = {}
    for d in ds:
        children[d['parent_offset']].append(d)
        attrs[d['offset']] = {a['name']: a for a in d['attributes']}
    return by, children, attrs


def project(graph):
    """Project a graph returned by the independent physical reader.

    The input is a decoded graph, not arbitrary writer metadata. No mutation,
    merging, expression evaluation, recursive size guessing or code association.
    """
    return _project(graph, _graph_index(graph))


def _project(graph, index):
    ds = graph['dies']
    by, children, attrs = index
    units = {u['offset']: u for u in graph['units']}

    def scope(d):
        offsets, names = [], []
        cur = d['parent_offset']
        nameable = True
        while cur is not None:
            p = by[cur]
            if p['tag'] == 'compile_unit':
                break
            offsets.append(cur)
            a = attrs[cur].get('name')
            if p['tag'] not in SCOPE_TAGS or not a or a['kind'] != 'string' or not a['value']:
                nameable = False
            else:
                names.append(a['value'])
            cur = p['parent_offset']
        return list(reversed(offsets)), list(reversed(names)) if nameable else None

    def row(d):
        off = d['offset']; aa = attrs[off]; used = set(); issues = []
        out = {'die_offset': off, 'unit_offset': d['unit_offset'], 'parent_offset': d['parent_offset'],
               'tag': d['tag'], 'issues': issues}

        def fact(key, kind, *, nonnegative=False):
            a = aa.get(key)
            if a is None:
                return None
            used.add(key)
            if a['kind'] != kind or (nonnegative and a['value'] < 0):
                issues.append({'field': key, 'reason': 'UNSUPPORTED_ATTRIBUTE_VALUE', 'attribute': dict(a)})
                return None
            return a['value']

        def ref(key='type'):
            value = fact(key, 'reference')
            if value is None:
                return None, 'UNSUPPORTED' if key in aa else 'ABSENT'
            if by[value]['tag'] not in TYPES:
                issues.append({'field': key, 'reason': 'NONPROJECTED_TYPE_TARGET', 'target_offset': value,
                               'target_tag': by[value]['tag']})
                return value, 'HELD_TARGET'
            return value, 'RESOLVED'

        def type_link(allow_void=False):
            value, state = ref()
            if state == 'ABSENT':
                implicit = allow_void and not any(k in aa for k in ('specification', 'abstract_origin'))
                state = 'IMPLICIT_VOID' if implicit else 'UNKNOWN'
                if not implicit:
                    issues.append({'field': 'type', 'reason': 'MISSING_TYPE'})
            out.update(type_ref=value, type_state=state)

        def fixed(key):
            return fact(key, 'constant', nonnegative=True)

        def flag(key):
            return fact(key, 'flag')

        tag = d['tag']
        out['name'] = fact('name', 'string')
        out['declaration'] = flag('declaration')
        out['artificial'] = flag('artificial')
        out['accessibility'] = fixed('accessibility')
        if tag in TYPES or tag == 'namespace':
            path, labels = scope(d)
            out['scope_offsets'] = path
            out['qualified_name'] = ('::'.join(labels + [out['name']])
                                     if labels is not None and out['name'] else None)
        if tag in TYPES:
            size = fixed('byte_size')
            source = 'EXPLICIT' if size is not None else 'UNKNOWN'
            if tag in POINTERS and 'byte_size' not in aa and 'address_class' not in aa:
                size = units[d['unit_offset']]['address_size']; source = 'CU_ADDRESS_SIZE_DEFAULT'
            out.update(byte_size=size, byte_size_source=source)
        if tag in NOMINAL:
            # DWARF describes a definition, not proof of complete original source layout.
            out['layout_state'] = ('FORWARD_DECLARATION' if out['declaration'] is True
                                   else 'DECLARATION_STATE_HELD' if 'declaration' in aa and out['declaration'] is None
                                   else 'SIZE_DESCRIBED' if out['byte_size'] is not None
                                   else 'SIZE_UNKNOWN')
            if out['declaration'] is True and out['byte_size'] is not None:
                issues.append({'field': 'byte_size', 'reason': 'DECLARATION_WITH_SIZE'})
        if tag == 'base_type':
            out['encoding'] = fixed('encoding')
        if tag in WRAPPERS | {'array_type', 'subroutine_type', 'enumeration_type', 'member', 'inheritance', 'formal_parameter', 'subrange_type'}:
            # Subrange index type may be omitted; it is unknown, not void.
            type_link(tag in VOID_ABSENT)
        if tag == 'enumeration_type':
            out['enum_class'] = flag('enum_class')
        if tag == 'enumerator':
            a = aa.get('const_value'); out['value'] = None; out['raw_value'] = None; out['value_form'] = None
            if a:
                used.add('const_value'); out['raw_value'] = a['value']; out['value_form'] = a['form']
                if a['kind'] == 'constant' and a['form'] in ('sdata', 'udata'):
                    out['value'] = a['value']
                else:
                    issues.append({'field': 'const_value', 'reason': 'CONSTANT_INTERPRETATION_HELD', 'attribute': dict(a)})
            else:
                issues.append({'field': 'const_value', 'reason': 'MISSING_CONSTANT'})
        if tag in ('member', 'inheritance'):
            loc = fixed('data_member_location')
            out['byte_offset'] = loc
            out['offset_source'] = 'EXPLICIT' if loc is not None else 'UNKNOWN'
            out['virtuality'] = fixed('virtuality')
            if tag == 'member':
                out['storage_byte_size'] = fixed('byte_size')
                out['bit_size'] = fixed('bit_size')
                out['data_bit_offset'] = fixed('data_bit_offset')
                out['legacy_bit_offset'] = fixed('bit_offset')
                # No converting legacy storage-relative bit offsets; its semantics
                # require allocation unit and endian/type evidence.
                if 'bit_offset' in aa:
                    issues.append({'field': 'bit_offset', 'reason': 'LEGACY_BIT_OFFSET_NOT_NORMALIZED'})
                if loc is None and 'data_member_location' not in aa and out['data_bit_offset'] is not None:
                    out['offset_source'] = 'DATA_BIT_OFFSET_ONLY'
                elif (loc is None and 'data_member_location' not in aa and 'bit_size' not in aa
                      and 'declaration' not in aa and 'external' not in aa
                      and by[d['parent_offset']]['tag'] == 'union_type'):
                    out['byte_offset'] = 0; out['offset_source'] = 'UNION_MEMBER_DEFAULT'
        if tag == 'subrange_type':
            # Bounds may be references or expressions; only literal constants are read.
            out['count'] = fixed('count')
            out['lower_bound'] = fact('lower_bound', 'constant')
            out['upper_bound'] = fact('upper_bound', 'constant')
            lo, hi = out['lower_bound'], out['upper_bound']
            out['element_count'] = out['count']
            out['count_source'] = 'EXPLICIT' if out['count'] is not None else 'UNKNOWN'
            # Fixed-width operands are unsigned raw values in the physical reader.
            # A high sign bit is ambiguous without index signedness; do not derive
            # a count from those bounds.
            widths = {'data1': 8, 'data2': 16, 'data4': 32, 'data8': 64}
            def unambiguous_bound(k, v):
                a = aa.get(k)
                if v is None or a is None:
                    return False
                bits = widths.get(a['form'])
                return bits is None or v < (1 << (bits - 1))
            if ('count' not in aa and unambiguous_bound('lower_bound', lo)
                    and unambiguous_bound('upper_bound', hi) and hi >= lo - 1):
                out['element_count'] = hi - lo + 1
                out['count_source'] = 'EXPLICIT_BOUNDS'
        if tag == 'subroutine_type':
            out['prototyped'] = flag('prototyped')
            out['calling_convention'] = fixed('calling_convention')
        out['unprojected_attribute_codes'] = [a['code'] for a in d['attributes'] if a['name'] not in used]
        return out

    records = []; namespaces = []
    child_fields = {'member':'members', 'inheritance':'bases', 'enumerator':'enumerators',
                    'subrange_type':'subranges', 'formal_parameter':'parameters'}
    allowed = {**{k: {'member', 'inheritance'} for k in AGGREGATES},
               'enumeration_type': {'enumerator'}, 'array_type': {'subrange_type'},
               'subroutine_type': {'formal_parameter', 'unspecified_parameters'}}
    for d in ds:
        tag = d['tag']
        if tag not in TYPES | {'namespace'}:
            continue
        r = row(d); direct = children[d['offset']]
        r['child_offsets'] = [ch['offset'] for ch in direct]
        r['nested_type_offsets'] = [ch['offset'] for ch in direct if ch['tag'] in TYPES]
        r['namespace_offsets'] = [ch['offset'] for ch in direct if ch['tag'] == 'namespace']
        r['unprojected_child_offsets'] = []
        for k in sorted(allowed.get(tag, ())):
            if k in child_fields:
                r[child_fields[k]] = []
        if tag == 'subroutine_type':
            r['variadic_marker_offsets'] = []
            r['parameter_order'] = []
        for ch in direct:
            ct = ch['tag']
            if ct in allowed.get(tag, ()):
                if ct == 'unspecified_parameters':
                    r['variadic_marker_offsets'].append(ch['offset'])
                else:
                    r[child_fields[ct]].append(row(ch))
                if tag == 'subroutine_type':
                    r['parameter_order'].append(ch['offset'])
            elif ct not in TYPES | {'namespace'}:
                r['unprojected_child_offsets'].append(ch['offset'])
        (namespaces if tag == 'namespace' else records).append(r)
    counts = Counter(r['tag'] for r in records)
    counts.update({'namespaces': len(namespaces), 'types': len(records)})
    for rec in records:
        for field in child_fields.values():
            counts[field] += len(rec.get(field, []))
    return {'schema': 'workbench.elf_dwarf.native_catalog.v1', 'status':'PROJECTED_NATIVE_TYPE_FACTS',
            'file': graph.get('file'), 'units': [dict(u) for u in graph['units']],
            'types': records, 'namespaces': namespaces, 'counts': dict(sorted(counts.items())),
            'held': {'source_association':'NOT_VERIFIED','layout_completeness':'NOT_VERIFIED',
                     'canonical_type_merging':'NOT_PERFORMED','specification_origin_resolution':'NOT_PERFORMED',
                     'function_and_global_catalog':'NOT_PROJECTED', 'expression_semantics':'NOT_EVALUATED',
                     'unknown_tag_codes': list(graph['held']['unknown_tag_codes']),
                     'unknown_attribute_codes': list(graph['held']['unknown_attribute_codes'])}}


def read_catalog(path, *, expected_sha256=None, max_dies=1_000_000):
    return project(read(path, expected_sha256=expected_sha256, max_dies=max_dies))
