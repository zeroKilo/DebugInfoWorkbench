"""Canonical ARM32 type admission; no profile switches or native emission."""
from collections import defaultdict, deque
from dataclasses import dataclass
from math import prod
from hashlib import sha256

from workbench.metadata_primitives import canonical_utf8

from .admission import _admit
from .contract import fail, reference_key
from .projection import check_snapshot, partition_row
from .refinement import COMPLETE, FORWARD, HOLD

AGGREGATES = frozenset(('struct', 'class', 'union'))
NOMINAL = AGGREGATES | {'enum'}
WRAPPERS = frozenset(('typedef', 'const', 'volatile', 'restrict'))
INDIRECT = frozenset(('pointer', 'reference', 'rvalue_reference'))
INTEGRAL = frozenset(('signed', 'unsigned', 'signed_char', 'unsigned_char'))
ENCODINGS = {'signed': (1, 2, 4, 8), 'unsigned': (1, 2, 4, 8),
             'float': (4, 8), 'boolean': (1,), 'char': (1,),
             'signed_char': (1,), 'unsigned_char': (1,), 'utf': (2, 4),
             'complex_float': (8, 16)}
ACCESS = frozenset(('public', 'protected', 'private'))
LIMIT = 0x7fffffff
COMMON = frozenset(('id', 'state', 'kind', 'name', 'evidence'))
SHAPES = {**{k: {'size', 'fields', 'layout_evidence', 'bases', 'vfptr', 'anonymous', 'anonymous_evidence', 'template'} for k in AGGREGATES},
          **{k: {'target', 'size'} for k in INDIRECT | WRAPPERS},
          'base': {'size', 'encoding'}, 'enum': {'size', 'underlying', 'enumerators', 'enum_class'},
          'array': {'size', 'element', 'count', 'dimensions', 'index_type'},
          'subroutine': {'return_type', 'parameters', 'variadic'}}

@dataclass(frozen=True)
class TypePlan:
    revision: str
    order: tuple
    sizes: tuple
    forwards: tuple
    held: tuple

@dataclass(frozen=True)
class DeclarationPlan:
    """Source and type contracts only; not yet an emission authorization."""
    symbols: object
    types: TypePlan

def _require(ok, code, ident):
    if not ok:
        fail('TYPE_ADMISSION_' + code + ':' + ident)

def _number(value, minimum=0, maximum=LIMIT):
    return type(value) is int and minimum <= value <= maximum

def _evidence(value):
    return (type(value) is list and bool(value) and all(type(v) is str and
            bool(v.strip()) and len(v) <= 512 for v in value))

def _name(value):
    return (type(value) is str and bool(value.strip()) and
            len(value.encode('utf-8')) <= 4096 and not any(ord(c) < 32 or ord(c) == 127 for c in value))

def _target(ref):
    return reference_key(ref, allowed=frozenset(('types',)))[1]

def _shape(row):
    ident, kind, state = row['id'], row.get('kind'), row.get('state')
    _require(type(kind) is str and kind in SHAPES, 'KIND', ident)
    _require(state in (COMPLETE, FORWARD, HOLD), 'STATE', ident)
    _require(_evidence(row.get('evidence')), 'EVIDENCE', ident)
    if state == HOLD:
        _require(set(row) <= COMMON | {'hold_reason'}, 'HELD_PAYLOAD', ident)
        return
    if state == FORWARD:
        _require(kind in NOMINAL and _name(row.get('name')), 'FORWARD_KIND', ident)
        _require(set(row) <= COMMON | {'forward_kind_evidence', 'template'}, 'FORWARD_PAYLOAD', ident)
        if 'forward_kind_evidence' in row:
            _require(_evidence(row['forward_kind_evidence']), 'EVIDENCE', ident)
        return
    _require(set(row) <= COMMON | SHAPES[kind], 'FIELDS', ident)
    if 'name' in row:
        _require(_name(row['name']), 'NAME', ident)
    if 'size' in row or kind not in WRAPPERS | {'subroutine'}:
        _require(_number(row.get('size'), 1), 'SIZE', ident)
    if kind in NOMINAL | {'base', 'typedef'}:
        if row.get('anonymous') is True:
            _require(kind in AGGREGATES and 'name' not in row and _evidence(row.get('anonymous_evidence')), 'ANONYMOUS', ident)
        else:
            _require(_name(row.get('name')) and 'anonymous' not in row and 'anonymous_evidence' not in row, 'NAME', ident)

def _graph(rows):
    """Storage edges exclude indirection; wrapper-only cycles remain invalid."""
    edges = {k: set() for k in rows}
    wrappers = {}
    def add(owner, ref, *, storage=False, nullable=False):
        if ref is None and nullable:
            return None
        _require(ref is not None, 'REFERENCE_REQUIRED', owner)
        target = _target(ref)
        _require(target in rows and rows[target]['state'] != HOLD, 'TARGET_UNAVAILABLE', owner)
        if storage:
            edges[owner].add(target)
        return target
    for k, row in rows.items():
        if row['state'] != COMPLETE:
            continue
        kind = row['kind']
        if kind in WRAPPERS | INDIRECT:
            _require('target' in row, 'REFERENCE_REQUIRED', k)
            target = add(k, row['target'], storage=kind in WRAPPERS,
                         nullable=kind in {'pointer', 'typedef', 'const', 'volatile'})
            if target is not None:
                wrappers[k] = target
        elif kind == 'array':
            add(k, row.get('element'), storage=True)
            if 'index_type' in row:
                add(k, row['index_type'], storage=True)
        elif kind == 'enum':
            add(k, row.get('underlying'), storage=True)
        elif kind in AGGREGATES:
            _require(type(row.get('fields')) is list and type(row.get('bases', [])) is list, 'AGGREGATE_FIELDS', k)
            for field in row['fields'] + row.get('bases', []):
                _require(type(field) is dict, 'MEMBER', k)
                add(k, field.get('type'), storage=True)
        elif kind == 'subroutine':
            _require('return_type' in row and type(row.get('parameters')) is list, 'CALLABLE', k)
            add(k, row['return_type'], nullable=True)
            for ref in row['parameters']:
                add(k, ref)
    # Pointer/typedef cycles with no nominal or callable anchor are not C/C++ types.
    done = set()
    for k in wrappers:
        chain = set()
        while k in wrappers and k not in done:
            _require(k not in chain, 'UNANCHORED_CYCLE', k)
            chain.add(k)
            k = wrappers[k]
        done.update(chain)
    pending = {k: len(v) for k, v in edges.items()}
    dependents = defaultdict(list)
    for k in sorted(edges):
        for dep in sorted(edges[k]):
            dependents[dep].append(k)
    ready = deque(k for k in sorted(rows) if not pending[k])
    order = []
    while ready:
        k = ready.popleft()
        order.append(k)
        for child in dependents[k]:
            pending[child] -= 1
            if not pending[child]:
                ready.append(child)
    _require(len(order) == len(rows), 'BY_VALUE_CYCLE', ','.join(k for k in sorted(rows) if pending[k])[:160])
    return order

def _leaves(rows, order):
    """Resolve transparent wrappers once in dependency order, not per use."""
    leaves = {}
    for k in order:
        row = rows[k]
        if row['state'] == COMPLETE and row['kind'] in WRAPPERS:
            ref = row['target']
            leaves[k] = leaves[_target(ref)] if ref is not None else None
        else:
            leaves[k] = row
    return leaves

def _leaf(row, leaves):
    return leaves[row['id']] if row is not None else None

def _storage(ref, rows, ident):
    row = rows[_target(ref)]
    _require(row['state'] == COMPLETE and _number(row.get('size'), 1), 'INCOMPLETE_STORAGE', ident)
    return row

def _scalar_bounds(row):
    bits = row['size'] * 8
    signed = row['encoding'] in ('signed', 'signed_char')
    return (-(1 << (bits - 1)) if signed else 0, (1 << (bits - signed)) - 1)

def _enum(row, rows):
    k = row['id']
    base = _storage(row['underlying'], rows, k)
    _require(base['kind'] == 'base' and base['encoding'] in INTEGRAL | {'utf'} and base['size'] == row['size'], 'ENUM_UNDERLYING', k)
    _require('enum_class' not in row or type(row['enum_class']) is bool, 'ENUM_SCOPED', k)
    values = row.get('enumerators')
    _require(type(values) is list and bool(values), 'ENUM_VALUES', k)
    lo, hi = _scalar_bounds(base)
    names = set()
    for v in values:
        _require(type(v) is dict and set(v) == {'name', 'value'} and _name(v['name']) and v['name'] not in names and type(v['value']) is int and lo <= v['value'] <= hi, 'ENUM_VALUE', k)
        names.add(v['name'])

def _array(row, rows, leaves):
    k = row['id']
    item = _storage(row['element'], rows, k)
    dims = row.get('dimensions', [row.get('count')])
    _require(('count' in row) != ('dimensions' in row) and type(dims) is list and 1 <= len(dims) <= 16 and all(_number(n, 1) for n in dims), 'ARRAY_DIMENSIONS', k)
    leaf = _leaf(item, leaves)
    _require(leaf is not None and leaf['kind'] not in {'reference', 'rvalue_reference', 'subroutine'}, 'ARRAY_ELEMENT', k)
    _require(row['size'] == item['size'] * prod(dims), 'ARRAY_SIZE', k)
    if 'index_type' in row:
        index = _storage(row['index_type'], rows, k)
        _require(index['kind'] == 'base' and index['encoding'] in ('signed', 'unsigned'), 'ARRAY_INDEX', k)
        _require(all(n-1 <= _scalar_bounds(index)[1] for n in dims), 'ARRAY_INDEX_RANGE', k)

def _wrapper(row, rows, leaves):
    k, kind = row['id'], row['kind']
    ref = row['target']
    target = rows[_target(ref)] if ref is not None else None
    leaf = _leaf(target, leaves)
    if kind in INDIRECT:
        _require(row['size'] == 4, 'INDIRECT_SIZE', k)
        _require((kind == 'pointer' or leaf is not None) and (leaf is None or leaf['kind'] not in {'reference', 'rvalue_reference'}), 'INDIRECT_TARGET', k)
    else:
        size = target.get('size') if target else None
        _require(row.get('size') == size, 'WRAPPER_SIZE', k)
        if kind in ('const', 'volatile'):
            _require(leaf is None or leaf['kind'] not in {'subroutine', 'reference', 'rvalue_reference'}, 'QUALIFIER_TARGET', k)
        if kind == 'restrict':
            _require(leaf is not None and leaf['kind'] == 'pointer', 'RESTRICT_TARGET', k)
            p = _leaf(rows[_target(leaf['target'])], leaves) if leaf['target'] is not None else None
            _require(p is None or p['kind'] not in {'subroutine', 'reference', 'rvalue_reference'}, 'RESTRICT_TARGET', k)

def _signature(ref, rows, leaves, k, *, nullable=False):
    if ref is None and nullable:
        return
    row = _storage(ref, rows, k)
    leaf = _leaf(row, leaves)
    _require(leaf is not None and leaf['kind'] not in {'array', 'subroutine'}, 'SIGNATURE_TYPE', k)

def _callable(row, rows, leaves):
    k = row['id']
    _require('size' not in row and 'name' not in row and type(row.get('variadic')) is bool and len(row['parameters']) <= 1024 and (not row['variadic'] or bool(row['parameters'])), 'CALLABLE', k)
    _signature(row['return_type'], rows, leaves, k, nullable=True)
    for ref in row['parameters']:
        _signature(ref, rows, leaves, k)

def _member_common(row, ident):
    _require(_number(row.get('offset')) and _evidence(row.get('evidence')) and ('access' not in row or (type(row['access']) is str and row['access'] in ACCESS)), 'MEMBER_CONTRACT', ident)

def _scalar_member_ends(fields, rows, leaves, ident, code):
    ends = []
    for f in fields:
        leaf = _leaf(_storage(f['type'], rows, ident), leaves)
        _require('bit_size' not in f and 'data_bit_offset' not in f and leaf is not None and
                 leaf['kind'] in ('base', 'enum', 'pointer'), code, ident)
        _require(_number(f.get('offset')), 'MEMBER_CONTRACT', ident)
        ends.append(f['offset'] + leaf['size'])
    return ends

def _base_occupancy(base, target, leaf_ends, ident):
    if 'overlap_layout' not in base:
        return target['size']
    overlap = base['overlap_layout']
    _require(type(overlap) is dict and set(overlap) == {'kind', 'occupied_size', 'evidence'} and _evidence(overlap['evidence']) and _number(overlap['occupied_size']), 'BASE_OVERLAP_CONTRACT', ident)
    n = overlap['occupied_size']
    _require((overlap['kind'] == 'empty_base' and target['size'] == 1 and not leaf_ends and n == 0) or (overlap['kind'] == 'tail_padding' and bool(leaf_ends) and n == max(leaf_ends) and 0 < n < target['size']), 'BASE_OVERLAP_GEOMETRY', ident)
    return n

def _aggregate(row, rows, leaves):
    k, size = row['id'], row['size']
    union = row['kind'] == 'union'
    _require(row.get('layout_evidence') == 'SOURCE_VERIFIED', 'LAYOUT_EVIDENCE', k)
    _require(not union or (not row.get('bases') and 'vfptr' not in row), 'UNION_LAYOUT', k)
    spans, bases, names = [], set(), set()
    reuse = any('overlap_layout' in base for base in row.get('bases', []))
    if reuse:
        # Only the compiler-qualified direct leaf-base case is admitted here.
        _require('vfptr' not in row, 'BASE_OVERLAP_OWNER', k)
        _scalar_member_ends(row['fields'], rows, leaves, k, 'BASE_OVERLAP_OWNER')
    for base in row.get('bases', []):
        _member_common(base, k)
        _require(set(base) <= {'type', 'offset', 'access', 'virtual', 'evidence', 'overlap_layout'} and 'access' in base and base.get('virtual') is False, 'BASE_CONTRACT', k)
        target = _storage(base['type'], rows, k)
        _require(target['kind'] in ('struct', 'class') and target['id'] not in bases and base['offset'] + target['size'] <= size, 'BASE_GEOMETRY', k)
        bases.add(target['id'])
        leaf_ends = []
        if reuse:
            _require(not target.get('bases') and 'vfptr' not in target, 'BASE_OVERLAP_LEAF', k)
            leaf_ends = _scalar_member_ends(target['fields'], rows, leaves, k, 'BASE_OVERLAP_LEAF')
        n = _base_occupancy(base, target, leaf_ends, k)
        if n:
            spans.append((8*base['offset'], 8*(base['offset']+n)))
    if 'vfptr' in row:
        v = row['vfptr']
        _require(type(v) is dict and set(v) == {'offset', 'size', 'evidence'} and _number(v['offset']) and v['offset'] % 4 == 0 and v['size'] == 4 and type(v['size']) is int and v['offset']+4 <= size and _evidence(v['evidence']), 'VFPTR_GEOMETRY', k)
        spans.append((8*v['offset'], 8*(v['offset']+4)))
    for f in row['fields']:
        _member_common(f, k)
        _require(set(f) <= {'name', 'type', 'offset', 'evidence', 'access', 'anonymous_member', 'bit_size', 'data_bit_offset', 'packed_bitfield'}, 'MEMBER_FIELDS', k)
        t = _storage(f['type'], rows, k)
        bit = 'bit_size' in f or 'data_bit_offset' in f
        if f.get('anonymous_member') is True:
            _require('name' not in f and t.get('anonymous') is True and not bit, 'ANONYMOUS_MEMBER', k)
        else:
            _require('anonymous_member' not in f and _name(f.get('name')) and f['name'] not in names, 'MEMBER_NAME', k)
            names.add(f['name'])
        if 'packed_bitfield' in f:
            _require(f['packed_bitfield'] is True and bit, 'PACKED_MARKER', k)
        a, b = 8*f['offset'], 8*(f['offset']+t['size'])
        if bit:
            leaf = t
            while leaf['kind'] == 'typedef':
                leaf = rows[_target(leaf['target'])]
            _require(leaf is not None and leaf['kind'] == 'base' and leaf['encoding'] in INTEGRAL and _number(f.get('bit_size'), 1, 8*t['size']) and _number(f.get('data_bit_offset'), 0, LIMIT*8), 'BITFIELD_CONTRACT', k)
            start, end = f['data_bit_offset'], f['data_bit_offset']+f['bit_size']
            _require(t['size'] in ((1, 2, 4, 8) if f.get('packed_bitfield') is True else (1, 2, 4)), 'BITFIELD_STORAGE_WIDTH', k)
            if f.get('packed_bitfield') is True:
                _require(f['offset'] == start//8, 'BITFIELD_PACKED_OFFSET', k)
            else:
                _require(f['offset'] % t['size'] == 0 and a <= start < end <= b <= size*8, 'BITFIELD_STORAGE', k)
            a, b = start, end
        _require(b <= size*8 and (not union or a == 0), 'MEMBER_BOUNDS', k)
        spans.append((a, b))
    if not union:
        high = 0
        for a,b in sorted(spans):
            _require(a >= high, 'LAYOUT_OVERLAP', k)
            high = b

def _template(row, rows):
    k = row['id']
    template = row['template']
    _require(row['kind'] in ('struct', 'class') and row['state'] != HOLD and not row.get('anonymous') and
             _name(row.get('name')) and row['name'].isidentifier(), 'TEMPLATE_OWNER', k)
    _require(type(template) is dict and set(template) == {'arguments', 'evidence'} and _evidence(template['evidence']), 'TEMPLATE_CONTRACT', k)
    args = template['arguments']
    _require(type(args) is list and 1 <= len(args) <= 16, 'TEMPLATE_ARGUMENTS', k)
    names = set()
    for arg in args:
        _require(type(arg) is dict and arg.get('kind') in ('type', 'value'), 'TEMPLATE_ARGUMENT', k)
        value = arg['kind'] == 'value'
        _require(set(arg) == ({'kind', 'name', 'type', 'evidence', 'value'} if value else {'kind', 'name', 'type', 'evidence'}) and
                 _name(arg['name']) and arg['name'].isidentifier() and arg['name'] not in names and _evidence(arg['evidence']), 'TEMPLATE_ARGUMENT', k)
        names.add(arg['name'])
        target = rows[_target(arg['type'])]
        _require(target['state'] != HOLD, 'TEMPLATE_TARGET', k)
        if value:
            if target['kind'] == 'enum' and target['state'] == COMPLETE:
                target = rows[_target(target['underlying'])]
            _require(target['state'] == COMPLETE and target['kind'] == 'base' and target['encoding'] in INTEGRAL, 'TEMPLATE_VALUE_TYPE', k)
            lo, hi = _scalar_bounds(target)
            _require(type(arg['value']) is int and lo <= arg['value'] <= hi, 'TEMPLATE_VALUE_RANGE', k)

def validate_types(snapshot):
    """Validate complete type storage/identity contracts independently of emission.

    Function/object/scope ABI and virtual relocation checks are subsequent passes.
    """
    revision = sha256(canonical_utf8({k: v for k, v in snapshot.items() if k != 'manifest'})).hexdigest()
    _require(snapshot.get('manifest', {}).get('payload_sha256') == revision, 'SNAPSHOT_DIGEST', 'snapshot')
    check_snapshot(snapshot, require_resolved=True)
    return _validate_types(snapshot, revision)

def _validate_types(snapshot, revision):
    rows = {r['id']: partition_row('types', r)[0] for r in snapshot.get('types', [])}
    _require(len(rows) == len(snapshot.get('types', [])), 'DUPLICATE_ID', 'types')
    for row in rows.values():
        _shape(row)
    order = _graph(rows)
    leaves = _leaves(rows, order)
    for k in order:
        row = rows[k]
        if row['state'] != COMPLETE:
            continue
        kind = row['kind']
        if kind == 'base':
            encoding = row.get('encoding')
            _require(type(encoding) is str and encoding in ENCODINGS and row['size'] in ENCODINGS[encoding], 'BASE_ENCODING_SIZE', k)
        elif kind == 'enum':
            _enum(row, rows)
        elif kind == 'array':
            _array(row, rows, leaves)
        elif kind in WRAPPERS | INDIRECT:
            _wrapper(row, rows, leaves)
        elif kind == 'subroutine':
            _callable(row, rows, leaves)
        elif kind in AGGREGATES:
            _aggregate(row, rows, leaves)
    for row in rows.values():
        if 'template' in row:
            _template(row, rows)
    return TypePlan(revision, tuple(k for k in order if rows[k]['state'] == COMPLETE),
                    tuple((k, rows[k].get('size')) for k in sorted(rows) if rows[k]['state'] == COMPLETE),
                    tuple(k for k in sorted(rows) if rows[k]['state'] == FORWARD),
                    tuple(k for k in sorted(rows) if rows[k]['state'] == HOLD))

def admit_declarations(model):
    return _admit_declarations(model, model.snapshot())

def _admit_declarations(model, snapshot):
    # Source admission already checks the sealed model snapshot and reference closure.
    symbols = _admit(model, snapshot)
    types = _validate_types(snapshot, symbols.revision)
    _require(symbols.revision == types.revision == model.revision(), 'REVISION_DRIFT', 'model')
    return DeclarationPlan(symbols, types)
