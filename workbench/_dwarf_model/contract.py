"""Canonical envelope, identity domains and transport limits.

Transport validation is distinct from semantic and ABI admission.
"""
from types import MappingProxyType

from workbench.errors import WorkbenchError

SCHEMA = 'workbench.dwarf.metadata.v1'
# Keep overlay identities distinct from the entities they describe.
KEYS = MappingProxyType({
    'units': 'id', 'types': 'id', 'functions': 'id', 'publics': 'id',
    'original_symbols': 'id', 'recovered_symbols': 'id', 'aliases': 'id',
    'extent_supplements': 'symbol_id', 'namespaces': 'id',
    'type_placements': 'id', 'function_contracts': 'id', 'objects': 'id',
    'vtables': 'owner', 'full_vtables': 'owner', 'entry_identities': 'symbol_id',
    'typed_entry_only': 'function_id', 'options': 'id',
})
LIMITS = MappingProxyType({
    'units': 1, 'types': 100_000, 'functions': 262_144, 'publics': 262_144,
    'original_symbols': 262_144, 'recovered_symbols': 32_768, 'aliases': 4096,
    'extent_supplements': 4096, 'namespaces': 10_000,
    'type_placements': 100_000, 'function_contracts': 262_144,
    'objects': 262_144, 'vtables': 1024, 'full_vtables': 1024,
    'entry_identities': 65_536, 'typed_entry_only': 65_536, 'options': 2,
})
MAX_BYTES = 32 * 1024 * 1024
LARGE_BYTES = 256 * 1024 * 1024
MAX_RECOVERED_LARGE = 262_144
SOURCE_KEYS = ('sha256', 'file_size', 'elf_class', 'endianness', 'elf_type',
               'machine', 'abi_flags', 'section_header_sha256',
               'program_header_sha256')
OPTION_IDS = frozenset(('gnu_build_id', 'cu_metadata'))

class DwarfModelError(WorkbenchError):
    """Expected staging or transport failure; not a native validation result."""

def fail(code):
    raise DwarfModelError('DWARF_MODEL_' + code)

def identifier(value):
    return (type(value) is str and 0 < len(value) <= 160
            and not any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value))

def identity(family, ident):
    """Typed registry key. Never concatenate untrusted IDs with prefixes."""
    if type(family) is not str or family not in KEYS or not identifier(ident):
        fail('ROW_IDENTITY')
    return family, ident

def policy(language, capacity):
    if type(language) is not str or language not in ('c11', 'c++'):
        fail('LANGUAGE')
    if type(capacity) is not str or capacity not in ('standard', 'large'):
        fail('CAPACITY')
    return {'language': language, 'capacity': capacity}

# Proposed wire-neutral reference vocabulary. The domain is explicit even
# when identical text IDs occur in distinct collections. Existence, source
# binding and the required kind at each reference site are E04 admission.
REFERENCE_FAMILIES = frozenset(('units', 'types', 'functions', 'publics',
    'original_symbols', 'recovered_symbols', 'aliases', 'namespaces', 'objects'))

def reference(family, ident):
    family, ident = identity(family, ident)
    if family not in REFERENCE_FAMILIES:
        fail('REFERENCE_DOMAIN')
    return {'family': family, 'id': ident}

def reference_key(value, *, allowed=None):
    if type(value) is not dict or set(value) != {'family', 'id'}:
        fail('REFERENCE_SHAPE')
    ref = reference(value['family'], value['id'])
    if allowed is not None and ref['family'] not in allowed:
        fail('REFERENCE_DOMAIN')
    return ref['family'], ref['id']

def original_symbol_reference(table_section_index, symbol_index):
    """Physical ELF32 row identity within the pinned source, not a name/VA."""
    if (type(table_section_index) is not int or not 1 <= table_section_index < 2**32 or
            type(symbol_index) is not int or not 0 <= symbol_index < 2**32):
        fail('PHYSICAL_SYMBOL_IDENTITY')
    return reference('original_symbols', f'original:{table_section_index}:{symbol_index}')
