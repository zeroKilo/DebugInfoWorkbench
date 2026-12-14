"""E02C canonical reference sites and symbol shape contracts.

This is not native admission: source geometry, type states/layouts, name and
extent overlaps, relocation semantics and actual evidence remain E04 work.
"""
import hashlib

from workbench.metadata_primitives import canonical_utf8
from .contract import fail, identity, reference, reference_key, original_symbol_reference

TYPE = frozenset(('types',))
FUNCTION = frozenset(('functions',))
NAMESPACE = frozenset(('namespaces',))
PHYSICAL = frozenset(('original_symbols',))
SYMBOL = PHYSICAL | {'recovered_symbols', 'aliases'}
CONCRETE = SYMBOL - {'aliases'}

def overlay_id(ref):
    """Fixed-width domain-safe key for overlays targeting mixed symbol families."""
    family, ident = reference_key(ref, allowed=CONCRETE)
    return 'symbol-ref:' + hashlib.sha256(canonical_utf8([family, ident])).hexdigest()

def _u32(value, *, minimum=0):
    return type(value) is int and minimum <= value < 2**32

def check_symbol(family, row):
    if family == 'original_symbols':
        physical = original_symbol_reference(row.get('table_section_index'), row.get('symbol_index'))
        if row.get('id') != physical['id']:
            fail('PHYSICAL_SYMBOL_IDENTITY')
    if family == 'aliases':
        if not _u32(row.get('raw_value')) or not _u32(row.get('size'), minimum=1):
            fail('ALIAS_GEOMETRY')
        return
    kind, isa = row.get('kind'), row.get('isa')
    raw, address, size = row.get('raw_value'), row.get('address'), row.get('size')
    if not _u32(raw) or not _u32(address) or not _u32(row.get('section_index'), minimum=1):
        fail('SYMBOL_GEOMETRY')
    # Original zero size is a physical observation, recovered null is unknown.
    if family == 'original_symbols':
        if not _u32(size):
            fail('SYMBOL_EXTENT')
    elif size is not None and not _u32(size, minimum=1):
        fail('SYMBOL_EXTENT')
    if 'size' not in row or address + (size or 1) > 2**32:
        fail('SYMBOL_EXTENT')
    if kind == 'function' and isa in ('arm', 'thumb'):
        alignment = 2 if isa == 'thumb' else 4
        if raw != (address | int(isa == 'thumb')) or address % alignment or (size and size % alignment):
            fail('SYMBOL_ISA_GEOMETRY')
    elif kind != 'object' or isa != 'data' or raw != address:
        fail('SYMBOL_ISA_GEOMETRY')

def row_references(family, row):
    """Yield (site, typed key) for known reference fields, even on held rows.

    Missing mandatory fields and state-dependent nullability are E04 checks.
    Present reference-bearing fields must have canonical shapes. A held row
    may refer to a type that has not been staged yet.
    """
    def field(obj, name, domains, *, path='', nullable=False):
        if name in obj and not (nullable and obj[name] is None):
            yield path + name, reference_key(obj[name], allowed=domains)

    def nested(obj, name):
        if name not in obj:
            return {}
        if type(obj[name]) is not dict:
            fail('REFERENCE_CONTAINER:' + name)
        return obj[name]

    def rows(obj, name):
        value = obj.get(name, [])
        if type(value) is not list or any(type(v) is not dict for v in value):
            fail('REFERENCE_CONTAINER:' + name)
        return enumerate(value)

    if family == 'types':
        for name in ('target', 'return_type', 'underlying', 'element', 'index_type'):
            yield from field(row, name, TYPE, nullable=name in ('target', 'return_type'))
        for name in ('fields', 'bases'):
            for i, sub in rows(row, name):
                yield from field(sub, 'type', TYPE, path=f'{name}[{i}].')
        if 'parameters' in row:
            if type(row['parameters']) is not list:
                fail('REFERENCE_CONTAINER:parameters')
            for i, ref in enumerate(row['parameters']):
                yield f'parameters[{i}]', reference_key(ref, allowed=TYPE)
        for i, arg in rows(nested(row, 'template'), 'arguments'):
            yield from field(arg, 'type', TYPE, path=f'template.arguments[{i}].')
    elif family == 'functions':
        yield from field(row, 'unit', frozenset(('units',)))
        yield from field(row, 'owner', TYPE, nullable=True)
        yield from field(row, 'return_type', TYPE, nullable=True)
        yield from field(row, 'symbol', SYMBOL, nullable=True)
        for i, param in rows(row, 'parameters'):
            yield from field(param, 'type', TYPE, path=f'parameters[{i}].')
        if row.get('method') is not None:
            yield from field(nested(row, 'method'), 'this_type', TYPE, path='method.')
    elif family == 'publics':
        yield from field(row, 'symbol', SYMBOL)
    elif family == 'aliases':
        if 'target_id' not in row:
            fail('ALIAS_TARGET_REQUIRED')
        yield from field(row, 'target_id', SYMBOL)
    elif family == 'extent_supplements':
        yield 'symbol_id', reference_key(reference('original_symbols', row['symbol_id']), allowed=PHYSICAL)
    elif family == 'namespaces':
        yield from field(row, 'parent', NAMESPACE, nullable=True)
    elif family == 'type_placements':
        yield 'id', identity('types', row['id'])
        yield from field(row, 'parent', TYPE | NAMESPACE, nullable=True)
    elif family == 'function_contracts':
        yield 'id', identity('functions', row['id'])
        yield from field(row, 'namespace', NAMESPACE, nullable=True)
    elif family == 'objects':
        yield from field(row, 'type', TYPE)
        yield from field(row, 'namespace', NAMESPACE, nullable=True)
        yield from field(row, 'symbol', SYMBOL)
    elif family == 'vtables':
        yield 'owner', identity('types', row['owner'])
        for name in ('table_type', 'pointer_type'):
            yield from field(row, name, TYPE)
        yield from field(row, 'symbol_id', PHYSICAL)
        for i, slot in rows(row, 'slots'):
            yield from field(slot, 'method', FUNCTION, path=f'slots[{i}].')
    elif family == 'full_vtables':
        yield 'owner', identity('types', row['owner'])
        yield from field(row, 'full_type', TYPE)
        yield from field(row, 'object_id', frozenset(('objects',)))
    elif family == 'entry_identities':
        if 'symbol_ref' not in row or row['symbol_id'] != overlay_id(row['symbol_ref']):
            fail('ENTRY_OVERLAY_IDENTITY')
        yield from field(row, 'symbol_ref', CONCRETE)
    elif family == 'typed_entry_only':
        yield 'function_id', identity('functions', row['function_id'])
        yield from field(row, 'symbol_id', frozenset(('recovered_symbols',)))
