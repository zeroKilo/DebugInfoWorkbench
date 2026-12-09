"""G1 preflight for *new* MSF7/x64 PDB creation (no PDB writer here).

Input facts are caller-approved and manifest-pinned. No original PDB stream or
legacy producer index is imported; allocating CodeView indices belongs to G2.
"""
import hashlib
import json
import re
import struct
from pathlib import Path

from .errors import PdbError, WorkbenchError
from .pe import PE
from .util import file_sha256
from .metadata_primitives import canonical_utf8, unique_object

SCHEMA = 'pe_pdb_workbench.fresh_metadata.v1'
PROFILE = 'msf7_codeview_pe_x64'
# Opt-in identity contract for an unchanged x64 PE with no embedded RSDS.
SCHEMA_DETACHED = 'pe_pdb_workbench.fresh_metadata.v2'
PROFILE_DETACHED = 'msf7_codeview_pe_x64_detached'
# C3: explicit opt-in public-only/alias CodeView S_PUB32 inventory.
SCHEMA_PUBLICS = 'pe_pdb_workbench.fresh_metadata.v3'
PROFILE_PUBLICS = 'msf7_codeview_pe_x64_publics'
PROFILE_PUBLICS_DETACHED = 'msf7_codeview_pe_x64_detached_publics'
# C4: large inputs are explicitly opt-in. The limits bound the *entire*
# submitted JSON and the canonical, manifest-pinned semantic payload.
SCHEMA_LARGE = 'pe_pdb_workbench.fresh_metadata.v4'
PROFILE_LARGE = 'msf7_codeview_pe_x64_large_publics'
PROFILE_LARGE_DETACHED = 'msf7_codeview_pe_x64_detached_large_publics'
# C5: generic x64 member signatures, opt-in and backwards-compatible.
SCHEMA_METHODS = 'pe_pdb_workbench.fresh_metadata.v5'
PROFILE_METHODS = 'msf7_codeview_pe_x64_member_functions'
PROFILE_METHODS_DETACHED = 'msf7_codeview_pe_x64_detached_member_functions'
# Post-v7 C2: isolated receiver-only forward owner support, new schema only.
SCHEMA_FORWARD_METHODS = 'pe_pdb_workbench.fresh_metadata.v6'
PROFILE_FORWARD_METHODS = 'msf7_codeview_pe_x64_forward_method_owners'
PROFILE_FORWARD_METHODS_DETACHED = 'msf7_codeview_pe_x64_detached_forward_method_owners'
# G2-1: opt-in recursive, semantically distinguished CV type expressions.
SCHEMA_EXPRESSIONS = 'pe_pdb_workbench.fresh_metadata.v7'
PROFILE_EXPRESSIONS = 'msf7_codeview_pe_x64_recursive_type_expressions'
PROFILE_EXPRESSIONS_DETACHED = 'msf7_codeview_pe_x64_detached_recursive_type_expressions'
# G2-2: opt-in array nodes and genuine forward enum records.
SCHEMA_ARRAYS = 'pe_pdb_workbench.fresh_metadata.v8'
PROFILE_ARRAYS = 'msf7_codeview_pe_x64_arrays_enum_forwards'
PROFILE_ARRAYS_DETACHED = 'msf7_codeview_pe_x64_detached_arrays_enum_forwards'
# G2-3: nonvirtual multiple-base classes and source-witnessed unions.
SCHEMA_NATIVE_LAYOUTS = 'pe_pdb_workbench.fresh_metadata.v9'
PROFILE_NATIVE_LAYOUTS = 'msf7_codeview_pe_x64_native_layouts'
PROFILE_NATIVE_LAYOUTS_DETACHED = 'msf7_codeview_pe_x64_detached_native_layouts'
# G2.4: opt-in exact named overload groups and source-confirmed introducing virtuals.
SCHEMA_RICH_METHODS = 'pe_pdb_workbench.fresh_metadata.v10'
PROFILE_RICH_METHODS = 'msf7_codeview_pe_x64_rich_member_declarations'
PROFILE_RICH_METHODS_DETACHED = 'msf7_codeview_pe_x64_detached_rich_member_declarations'

# G3D: opt-in, standards-framed module symbols and DBI EC names.
SCHEMA_MODULE_STREAMS = 'pe_pdb_workbench.fresh_metadata.v11'
PROFILE_MODULE_STREAMS = 'msf7_codeview_pe_x64_module_streams'
PROFILE_MODULE_STREAMS_DETACHED = 'msf7_codeview_pe_x64_detached_module_streams'
# G4E: explicit opt-in exact CodeView fundamental primitive aliases; no implicit remapping.
SCHEMA_PRIMITIVE_ALIASES = 'pe_pdb_workbench.fresh_metadata.v12'
PROFILE_PRIMITIVE_ALIASES = 'msf7_codeview_pe_x64_primitive_aliases'
PROFILE_PRIMITIVE_ALIASES_DETACHED = 'msf7_codeview_pe_x64_detached_primitive_aliases'
# G6.1: strictly opt-in exact primitive roles; G6.2 will extend the same v13.
SCHEMA_EXACT_CV_ROLES = 'pe_pdb_workbench.fresh_metadata.v13'
PROFILE_EXACT_CV_ROLES = 'msf7_codeview_pe_x64_exact_cv_roles'
PROFILE_EXACT_CV_ROLES_DETACHED = 'msf7_codeview_pe_x64_detached_exact_cv_roles'
# G7.1: explicitly witnessed direct-field overlays; prior profiles unchanged.
SCHEMA_OVERLAPS = 'pe_pdb_workbench.fresh_metadata.v14'
PROFILE_OVERLAPS = 'msf7_codeview_pe_x64_verified_overlays'
PROFILE_OVERLAPS_DETACHED = 'msf7_codeview_pe_x64_detached_verified_overlays'
# G7.4: exact x64 simple-pointer type identities in direct native fields only.
SCHEMA_SIMPLE_POINTERS = 'pe_pdb_workbench.fresh_metadata.v15'
PROFILE_SIMPLE_POINTERS = 'msf7_codeview_pe_x64_exact_simple_pointer_fields'
PROFILE_SIMPLE_POINTERS_DETACHED = 'msf7_codeview_pe_x64_detached_exact_simple_pointer_fields'
# P0 large-catalog writer: opt-in v16, legacy schemas retain exact old budgets.
SCHEMA_CAPACITY = 'pe_pdb_workbench.fresh_metadata.v16'
PROFILE_CAPACITY = 'msf7_codeview_pe_x64_250k_functions'
PROFILE_CAPACITY_DETACHED = 'msf7_codeview_pe_x64_detached_250k_functions'
SCHEMA_SIGNATURES = 'pe_pdb_workbench.fresh_metadata.v17'
PROFILE_SIGNATURES = 'msf7_codeview_pe_x64_bounded_signature_parameters'
PROFILE_SIGNATURES_DETACHED = 'msf7_codeview_pe_x64_detached_bounded_signature_parameters'
# Explicit opt-in schema ladder shared by validation, type allocation and
# assembly. A new schema is not supported until deliberately registered here
# AND admitted by the profile validator below. No string/version inference.
_SCHEMA_ORDER = (
    SCHEMA, SCHEMA_DETACHED, SCHEMA_PUBLICS, SCHEMA_LARGE,
    SCHEMA_METHODS, SCHEMA_FORWARD_METHODS, SCHEMA_EXPRESSIONS, SCHEMA_ARRAYS,
    SCHEMA_NATIVE_LAYOUTS, SCHEMA_RICH_METHODS, SCHEMA_MODULE_STREAMS, SCHEMA_PRIMITIVE_ALIASES,
    SCHEMA_EXACT_CV_ROLES, SCHEMA_OVERLAPS, SCHEMA_SIMPLE_POINTERS, SCHEMA_CAPACITY, SCHEMA_SIGNATURES,
)
_SCHEMAS_SINCE = {schema: _SCHEMA_ORDER[i:]
                  for i, schema in enumerate(_SCHEMA_ORDER)}


def schemas_since(schema):
    """Return an immutable, explicitly registered cumulative feature set."""
    return _SCHEMAS_SINCE[schema]


MAX_CAPACITY_FUNCTIONS = 262144
MAX_CAPACITY_PUBLICS = 262144
MAX_CAPACITY_BYTES = 512 * 1024 * 1024
MAX_CAPACITY_TOTAL_ROWS = 650000
MAX_CAPACITY_NESTED_ROWS = 1250000
MAX_BYTES = 4 * 1024 * 1024
MAX_LARGE_BYTES = 64 * 1024 * 1024
MAX_LARGE_TOTAL_ROWS = 150000
MAX_LARGE_NESTED_ROWS = 250000
# C1.2: public S_PUB32 names only; all other strings keep legacy limits.
PUBLIC_NAME_MAX_UTF8_BYTES = 4096
MAX_ROWS = 100000
_BUILTIN = {'int8': 1, 'uint8': 1, 'int16': 2, 'uint16': 2,
            'int32': 4, 'uint32': 4, 'int64': 8, 'uint64': 8,
            'float32': 4, 'float64': 8, 'bool': 1, 'char': 1, 'void': 0}
_UNDERLYING = set(_BUILTIN) - {'void', 'float32', 'float64', 'bool', 'char'}
# Sizes and indices already exist in editing.BUILTINS. Only v12 admits these names.
_CV_ALIAS = {'cv_schar': 1, 'cv_short': 2, 'cv_long': 4, 'cv_quad': 8,
             'cv_uchar': 1, 'cv_ushort': 2, 'cv_ulong': 4, 'cv_uquad': 8}
# wchar is separate from uint16 / ushort and is legal only in v13.
_CV_WCHAR = {'cv_wchar': 2}
# G7.2: exact original near64 void-pointer return primitive, callable-only.
_CV_CALLABLE_RETURN = {'cv_64pvoid': 8}
# Physical CodeView simple TypeIndices; never normalize to new LF_POINTER rows.
_CV_SIMPLE_POINTER_FIELD = {
    'cv_64pvoid': 8, 'cv_64puchar': 8, 'cv_64pushort': 8,
    'cv_64pfloat32': 8, 'cv_64pint32': 8,
}
# Exact array-index codes are primitive integrals only, not inferred pointer sizes.
_EXACT_ARRAY_INDEX_TYPES = frozenset({'uint32', 'uint64'} | set(_CV_ALIAS))
# G6.2: exact fundamental integer aliases, excluding native wchar_t.
_EXACT_ENUM_UNDERLYING_TYPES = frozenset(_UNDERLYING | set(_CV_ALIAS))
_SIGNED_ENUM_UNDERLYING = frozenset({'int8','int16','int32','int64',
                                      'cv_schar','cv_short','cv_long','cv_quad'})

_SHA = re.compile(r'^[0-9a-f]{64}$')
_GUID = re.compile(r'^[0-9a-f]{32}$')


def _fail(code):
    raise PdbError('FRESH_METADATA_' + code)


def canonical_bytes(value):
    try:
        return canonical_utf8(value)
    except UnicodeEncodeError:
        _fail('INVALID_UTF8')


def stamp(payload):
    """Return a manifest-pinned copy without modifying the caller's mapping."""
    _keys(payload, ('schema', 'profile', 'pe', 'modules', 'types', 'enums',
                    'functions', 'publics'), ('callable_types',) if payload.get('schema') in schemas_since(SCHEMA_OVERLAPS) else ())
    result = dict(payload)
    result['manifest'] = {'payload_sha256': hashlib.sha256(canonical_bytes(payload)).hexdigest()}
    return result


def _keys(value, required, optional=()):
    if type(value) is not dict or not set(required) <= set(value) or not set(value) <= set(required) | set(optional):
        _fail('SCHEMA_KEYS')


def _string(s):
    if type(s) is not str or not s.strip() or '\x00' in s or len(s) > 2048:
        _fail('INVALID_STRING')
    return s


def _public_string(s):
    # Safe name relaxation applies solely to explicitly enabled large/public
    # fresh profiles. Check encoded bytes, not Unicode scalar count.
    if type(s) is not str or not s.strip() or '\x00' in s:
        _fail('INVALID_PUBLIC_NAME')
    try:
        raw = s.encode('utf-8', 'strict')
    except UnicodeEncodeError:
        _fail('INVALID_PUBLIC_UTF8')
    if not 1 <= len(raw) <= PUBLIC_NAME_MAX_UTF8_BYTES:
        _fail('PUBLIC_NAME_BYTE_BUDGET')
    # S_PUB32 body: flags(4), offset(4), segment(2), name, NUL.
    # Include record kind, length, and 4-byte CodeView alignment.
    physical_size = 4 + 10 + len(raw) + 1
    physical_size += -physical_size % 4
    if physical_size - 2 > 0xffff:
        _fail('PUBLIC_NAME_RECORD_OVERFLOW')
    return s


def _rows(rows, *, limit=MAX_ROWS):
    if type(rows) is not list or len(rows) > limit:
        _fail('ROW_BUDGET')
    return rows


def _number(x, *, low=0, high=0xffffffff):
    if type(x) is not int or not low <= x <= high:
        _fail('INVALID_INTEGER')
    return x


def _evidence(e):
    if not 1 <= len(_rows(e)) <= 32:
        _fail('MISSING_EVIDENCE')
    for item in e:
        _string(item)


def _identity(row, seen):
    identifier = _string(row['id'])
    if identifier in seen:
        _fail('DUPLICATE_ID')
    seen.add(identifier)
    _evidence(row['evidence'])
    return identifier


def pe_identity(path, *, allow_no_rsds=False, allow_x86=False):
    """Read the PE identity and section map, without changing the source.

    Legacy callers require embedded RSDS. Only explicit detached-profile
    callers can admit a missing debug directory or missing RSDS record.
    Malformed CodeView records, ambiguous RSDS and invalid directory bounds
    remain errors in either mode. V12 read-only PE32 identity is explicitly
    opt-in: it does not enable the x64-only metadata preflight or PDB writer.
    """
    from .pe_target_profile import for_pe
    source = Path(path)
    pe = PE(source)
    try:
        for_pe(pe, allow_x86=allow_x86)
    except PdbError:
        _fail('UNSUPPORTED_PE_PROFILE')
    dirs = pe.data_directories
    if len(dirs) <= 6 or not dirs[6]['rva'] or not dirs[6]['size']:
        if len(dirs) > 6 and bool(dirs[6]['rva']) != bool(dirs[6]['size']):
            _fail('PE_DEBUG_DIRECTORY_SIZE')
        if not allow_no_rsds:
            _fail('PE_NO_DEBUG_DIRECTORY')
        return {'sha256': file_sha256(source), 'machine': pe.machine,
                'rsds': None, 'sections': tuple(pe.sections)}
    d = dirs[6]
    if d['size'] % 28 or d['size'] > 28*64:
        _fail('PE_DEBUG_DIRECTORY_SIZE')
    try:
        debug_off = pe.rva_to_offset(d['rva'])
    except WorkbenchError:
        _fail('PE_DEBUG_DIRECTORY_UNMAPPED')
    size = source.stat().st_size
    if debug_off + d['size'] > size:
        _fail('PE_DEBUG_DIRECTORY_TRUNCATED')
    rsds = []
    with source.open('rb') as f:
        f.seek(debug_off)
        entries = f.read(d['size'])
        for pos in range(0, len(entries), 28):
            _, _, _, _, typ, length, rva, ptr = struct.unpack_from('<IIHHIIII', entries, pos)
            if typ != 2:
                continue
            if length < 25 or length > 8192 or not ptr or ptr + length > size:
                _fail('PE_INVALID_CODEVIEW_DATA')
            try:
                mapped = pe.rva_to_offset(rva)
            except WorkbenchError:
                _fail('PE_CODEVIEW_RVA_UNMAPPED')
            if mapped != ptr:
                _fail('PE_CODEVIEW_POINTER_RVA_MISMATCH')
            f.seek(ptr)
            raw = f.read(length)
            if raw[:4] != b'RSDS':
                _fail('PE_UNSUPPORTED_CODEVIEW_IDENTITY')
            if not raw[24:].endswith(b'\0') or raw[24:].count(b'\0') != 1:
                _fail('PE_RSDS_PATH_TERMINATION')
            try:
                embedded_path = raw[24:-1].decode('utf-8', 'strict')
            except UnicodeDecodeError:
                _fail('PE_RSDS_PATH_ENCODING')
            _string(embedded_path)
            rsds.append({'guid_bytes': raw[4:20].hex(),
                         'age': struct.unpack_from('<I', raw, 20)[0],
                         'embedded_path': embedded_path})
    if not rsds:
        if not allow_no_rsds:
            _fail('PE_RSDS_MISSING_OR_CONFLICTING')
        return {'sha256': file_sha256(source), 'machine': pe.machine,
                'rsds': None, 'sections': tuple(pe.sections)}
    if any(item != rsds[0] for item in rsds[1:]):
        _fail('PE_RSDS_MISSING_OR_CONFLICTING')
    if rsds[0]['age'] < 1:
        _fail('PE_RSDS_INVALID_AGE')
    return {'sha256': file_sha256(source), 'machine': pe.machine,
            'rsds': rsds[0], 'sections': tuple(pe.sections)}


def _ref(value, identities, *, context):
    _keys(value, (), ('builtin', 'identity', 'indirection', 'array_count'))
    count = value.get('array_count')
    if 'array_count' in value:
        if context != 'field':
            _fail('ARRAY_ONLY_SUPPORTED_FOR_FIELDS')
        _number(count, low=1, high=65535)
    if ('builtin' in value) == ('identity' in value):
        _fail('TYPE_REFERENCE_SHAPE')
    indirection = value.get('indirection', 'value')
    if indirection not in ('value', 'pointer'):
        _fail('TYPE_INDIRECTION_UNSUPPORTED')
    if 'builtin' in value:
        key = value['builtin']
        if type(key) is not str or key not in _BUILTIN:
            _fail('UNKNOWN_BUILTIN')
        if key == 'void' and (context != 'return' or indirection != 'value'):
            _fail('VOID_NOT_STORABLE')
        width = (8 if indirection == 'pointer' else _BUILTIN[key])
        return (width * count if count is not None else width), None
    key = _string(value['identity'])
    if key not in identities:
        _fail('UNKNOWN_TYPE_IDENTITY')
    info = identities[key]
    if info['decision'] == 'HOLD':
        _fail('REFERENCE_TO_HELD_TYPE')
    if indirection == 'value' and info['decision'] != 'RETAIN_COMPLETE':
        _fail('BY_VALUE_INCOMPLETE_TYPE')
    width = (8 if indirection == 'pointer' else info['size'])
    return (width * count if count is not None else width), (key if indirection == 'value' else None)



def _expr_ref(value, identities, *, context, depth=0, indirect=False, allow_void=False, allow_arrays=False, alias_mode=False, v13_mode=False, callable_ids=None, exact_simple_pointer_mode=False, signature_mode=False):
    """Bounded v7 recursive CodeView type expression (size, by-value UDT edge).

    Distinguishes `const T *` (modifier inside pointer) from `T * const`
    (modifier outside pointer); incomplete types may appear only indirectly.
    Legacy leaf references retain their original encoding and size rules.
    No speculative native widths or reference-to-reference legalization.
    """
    if depth > 16:
        _fail('TYPE_EXPRESSION_DEPTH')
    if type(value) is not dict:
        _fail('TYPE_EXPRESSION_SHAPE')
    if 'callable' in value:
        _keys(value, ('callable',))
        if callable_ids is None or not indirect or depth != 1 or not (context == 'field' or (signature_mode and context == 'parameter')):
            _fail('CALLABLE_POINTER_ONLY')
        if _string(value['callable']) not in callable_ids:
            _fail('UNKNOWN_CALLABLE_IDENTITY')
        return 0, None
    operators = set(value) & {'pointer', 'reference', 'modifier', 'array'}
    if operators:
        if len(operators) != 1:
            _fail('TYPE_EXPRESSION_SHAPE')
        op = next(iter(operators))
        nested = value[op]
        if type(nested) is not dict:
            _fail('TYPE_EXPRESSION_SHAPE')
        if op == 'array':
            if not allow_arrays:
                _fail('ARRAY_EXPRESSION_UNSUPPORTED')
            _keys(value, ('array','count'), ('stride','index_type'))
            count = _number(value['count'], low=1, high=65535)
            index_type = value.get('index_type','uint32')
            if type(index_type) is not str or index_type not in (_EXACT_ARRAY_INDEX_TYPES if v13_mode else ('uint32','uint64')):
                _fail('ARRAY_INDEX_UNSUPPORTED')
            if 'reference' in nested:
                _fail('ARRAY_OF_REFERENCE_UNSUPPORTED')
            # Array elements require complete by-value storage even when the
            # *array itself* occurs under an outer pointer/reference.
            element_size, dependency = _expr_ref(nested, identities,
                context='array_element', depth=depth+1, indirect=False,
                allow_void=False, allow_arrays=True, alias_mode=alias_mode, v13_mode=v13_mode)
            if element_size <= 0:
                _fail('ARRAY_ELEMENT_SIZE_UNSUPPORTED')
            if 'stride' in value and _number(value['stride'], low=1, high=1<<24) != element_size:
                _fail('ARRAY_STRIDE_MISMATCH')
            total = element_size * count
            if total > 1 << 24:
                _fail('ARRAY_BYTE_BUDGET')
            return total, dependency
        if op == 'pointer':
            _keys(value, ('pointer',))
            if 'reference' in nested:
                _fail('POINTER_TO_REFERENCE_UNSUPPORTED')
            if 'callable' in nested and (callable_ids is None or depth != 0 or not (context == 'field' or (signature_mode and context == 'parameter'))):
                _fail('CALLABLE_POINTER_ONLY')
            _expr_ref(nested, identities, context=context, depth=depth+1,
                      indirect=True, allow_void=True, allow_arrays=allow_arrays, alias_mode=alias_mode, v13_mode=v13_mode, callable_ids=callable_ids, signature_mode=signature_mode)
            return 8, None
        if op == 'reference':
            _keys(value, ('reference',), ('rvalue',))
            if type(value.get('rvalue', False)) is not bool:
                _fail('REFERENCE_CATEGORY_INVALID')
            if 'callable' in nested:
                _fail('CALLABLE_POINTER_ONLY')
            if 'reference' in nested:
                _fail('REFERENCE_TO_REFERENCE_UNSUPPORTED')
            _expr_ref(nested, identities, context=context, depth=depth+1,
                      indirect=True, allow_void=False, allow_arrays=allow_arrays, alias_mode=alias_mode, v13_mode=v13_mode, callable_ids=callable_ids, signature_mode=signature_mode)
            return 8, None
        _keys(value, ('modifier',), ('const', 'volatile'))
        if (type(value.get('const', False)) is not bool or
                type(value.get('volatile', False)) is not bool or
                not (value.get('const', False) or value.get('volatile', False))):
            _fail('MODIFIER_QUALIFIERS_INVALID')
        if 'callable' in nested:
            _fail('CALLABLE_POINTER_ONLY')
        if 'reference' in nested:
            _fail('QUALIFIED_REFERENCE_UNSUPPORTED')
        # Modifying a direct incomplete value is not an indirection.
        # The low-level LF_MODIFIER also refuses a void referent.
        if nested == {'builtin': 'void'}:
            if signature_mode and context in ('parameter','return') and indirect and allow_void:
                return 0, None
            _fail('QUALIFIED_VOID_UNSUPPORTED')
        return _expr_ref(nested, identities, context=context,
                         depth=depth+1, indirect=indirect, allow_void=False, allow_arrays=allow_arrays, alias_mode=alias_mode, v13_mode=v13_mode, callable_ids=callable_ids, signature_mode=signature_mode)
    _keys(value, (), ('builtin', 'identity', 'indirection', 'array_count'))
    if ('builtin' in value) == ('identity' in value):
        _fail('TYPE_REFERENCE_SHAPE')
    indirection = value.get('indirection', 'value')
    if indirection not in ('value','pointer'):
        _fail('TYPE_INDIRECTION_UNSUPPORTED')
    if 'array_count' in value:
        if context != 'field' or depth != 0:
            _fail('ARRAY_ONLY_SUPPORTED_FOR_FIELDS')
        count = _number(value['array_count'],low=1,high=65535)
    else:
        count = 1
    under_pointer = indirect or indirection == 'pointer'
    if 'builtin' in value:
        key = value['builtin']
        simple_field_alias = (exact_simple_pointer_mode and context == 'field'
            and depth == 0 and not indirect and indirection == 'value'
            and 'array_count' not in value and key in _CV_SIMPLE_POINTER_FIELD)
        if type(key) is not str or (key not in _BUILTIN and
                not (alias_mode and key in _CV_ALIAS) and
                not (v13_mode and key in _CV_WCHAR) and
                not simple_field_alias and
                not (callable_ids is not None and context == 'return' and key in _CV_CALLABLE_RETURN)):
            _fail('UNKNOWN_BUILTIN')
        if key == 'void' and not (allow_void and indirect or
                                 context == 'return' and not under_pointer):
            _fail('VOID_NOT_STORABLE')
        width = 8 if indirection == 'pointer' else (_CV_SIMPLE_POINTER_FIELD[key] if simple_field_alias else _CV_CALLABLE_RETURN[key] if key in _CV_CALLABLE_RETURN else _CV_WCHAR[key] if key in _CV_WCHAR else _CV_ALIAS[key] if key in _CV_ALIAS else _BUILTIN[key])
        if indirect and key == 'void' and not allow_void:
            _fail('VOID_NOT_STORABLE')
        return width*count, None
    key = _string(value['identity'])
    if key not in identities:
        _fail('UNKNOWN_TYPE_IDENTITY')
    info = identities[key]
    if info['decision'] == 'HOLD':
        _fail('REFERENCE_TO_HELD_TYPE')
    if not under_pointer and info['decision'] != 'RETAIN_COMPLETE':
        # Only direct addressed signature positions in the opt-in v17 profile.
        # Do not expose this width as a complete storage layout to other consumers.
        if (signature_mode and context in ('parameter','return') and depth == 0
                and info.get('opaque_abi_width') and set(value) == {'identity'}):
            return info['opaque_abi_width'], None
        _fail('BY_VALUE_INCOMPLETE_TYPE')
    width = 8 if indirection == 'pointer' else (info['size'] or 0)
    # For a nested leaf under pointer/reference, no by-value layout is used
    # and width returned here is unused by the outer pointer node.
    return width*count, (key if not under_pointer else None)


def _check_verified_overlaps(groups, fields, bitfields, bases):
    """Admit only explicitly declared, measured direct-member overlay groups.

    Permits a full-width view over disjoint subfields (FName), or identical
    extents, but not unsupported partially intersecting storage. The caller's
    evidence is provenance, never an inferred class/union transformation.
    """
    from itertools import combinations
    allowed = set()
    grouped = set()
    for group in _rows(groups):
        _keys(group, ('members', 'offset', 'size', 'evidence'))
        _evidence(group['evidence'])
        names = _rows(group['members'])
        if not 2 <= len(names) <= 16:
            _fail('OVERLAP_GROUP_BUDGET')
        if any(type(n) is not str or not n.strip() for n in names):
            _fail('OVERLAP_MEMBER_UNKNOWN')
        if len(set(names)) != len(names) or any(n in grouped for n in names):
            _fail('OVERLAP_DUPLICATE_MEMBER')
        if any(n not in fields or n in bitfields for n in names):
            _fail('OVERLAP_MEMBER_UNKNOWN')
        start = _number(group['offset'])
        size = _number(group['size'], low=1)
        actual_start = min(fields[n][0] for n in names)
        actual_end = max(fields[n][1] for n in names)
        if (start, start+size) != (actual_start, actual_end):
            _fail('OVERLAP_ENVELOPE_MISMATCH')
        if any(start < bend and bstart < start+size for bstart,bend in bases):
            _fail('OVERLAP_BASE_COLLISION')
        # Every name must contribute to one connected graph of actual overlaps.
        touched = set()
        adjacency = {n:set() for n in names}
        for a,b in combinations(names, 2):
            sa,ea=fields[a]; sb,eb=fields[b]
            if sa < eb and sb < ea:
                if not ((sa <= sb and eb <= ea) or
                        (sb <= sa and ea <= eb)):
                    _fail('OVERLAP_PARTIAL_INTERSECTION')
                adjacency[a].add(b); adjacency[b].add(a)
                allowed.add(frozenset((a,b)))
                touched.update((a,b))
        if not touched or len(touched) != len(names):
            _fail('OVERLAP_GROUP_NOT_CONNECTED')
        frontier={names[0]}; visited=set()
        while frontier:
            current=frontier.pop()
            if current in visited:continue
            visited.add(current)
            frontier.update(adjacency[current]-visited)
        if len(visited)!=len(names):
            _fail('OVERLAP_GROUP_NOT_CONNECTED')
        grouped.update(names)
    for a,b in combinations(fields, 2):
        sa,ea=fields[a]; sb,eb=fields[b]
        if sa < eb and sb < ea and frozenset((a,b)) not in allowed:
            _fail('OVERLAPPING_FIELDS_UNSUPPORTED')
    # Bitfield unit ranges are independently compared with every ordinary
    # field, including those participating in a verified overlay.
    return allowed


def _mapped_rva(pe, rva, *, executable):
    _number(rva, low=1)
    for idx, sec in enumerate(pe['sections'], 1):
        if sec['rva'] <= rva < sec['rva'] + sec['raw_size']:
            if executable and not (sec['characteristics'] & 0x20000000):
                _fail('FUNCTION_RVA_NOT_EXECUTABLE')
            return {'segment': idx, 'offset': rva - sec['rva']}
    _fail('RVA_UNMAPPED')


def preflight(document, pe_path, *, _forward_static_member=False):
    """Validate exact pinned facts and produce a read-only G1 allocation plan.

    No PDB, executable, type-index or public-symbol output is written. Type
    indices and ID indices are deliberately NOT assigned at this stage.
    """
    if _forward_static_member and document.get('schema') not in schemas_since(SCHEMA_CAPACITY):
        _fail('FORWARD_STATIC_V16_REQUIRED')
    _keys(document, ('schema', 'profile', 'pe', 'modules', 'types', 'enums',
                     'functions', 'publics', 'manifest'),
          ('callable_types',) if document.get('schema') in schemas_since(SCHEMA_OVERLAPS) else ())
    pair = (document['schema'], document['profile'])
    supported = {
        (SCHEMA, PROFILE),
        (SCHEMA_DETACHED, PROFILE_DETACHED),
        (SCHEMA_PUBLICS, PROFILE_PUBLICS),
        (SCHEMA_PUBLICS, PROFILE_PUBLICS_DETACHED),
        (SCHEMA_LARGE, PROFILE_LARGE),
        (SCHEMA_LARGE, PROFILE_LARGE_DETACHED),
        (SCHEMA_METHODS, PROFILE_METHODS),
        (SCHEMA_METHODS, PROFILE_METHODS_DETACHED),
        (SCHEMA_FORWARD_METHODS, PROFILE_FORWARD_METHODS),
        (SCHEMA_FORWARD_METHODS, PROFILE_FORWARD_METHODS_DETACHED),
        (SCHEMA_EXPRESSIONS, PROFILE_EXPRESSIONS),
        (SCHEMA_EXPRESSIONS, PROFILE_EXPRESSIONS_DETACHED),
        (SCHEMA_ARRAYS, PROFILE_ARRAYS),
        (SCHEMA_ARRAYS, PROFILE_ARRAYS_DETACHED),
        (SCHEMA_NATIVE_LAYOUTS, PROFILE_NATIVE_LAYOUTS),
        (SCHEMA_NATIVE_LAYOUTS, PROFILE_NATIVE_LAYOUTS_DETACHED),
        (SCHEMA_RICH_METHODS, PROFILE_RICH_METHODS),
        (SCHEMA_RICH_METHODS, PROFILE_RICH_METHODS_DETACHED),
        (SCHEMA_MODULE_STREAMS, PROFILE_MODULE_STREAMS),
        (SCHEMA_MODULE_STREAMS, PROFILE_MODULE_STREAMS_DETACHED),
        (SCHEMA_PRIMITIVE_ALIASES, PROFILE_PRIMITIVE_ALIASES),
        (SCHEMA_PRIMITIVE_ALIASES, PROFILE_PRIMITIVE_ALIASES_DETACHED),
        (SCHEMA_EXACT_CV_ROLES, PROFILE_EXACT_CV_ROLES),
        (SCHEMA_EXACT_CV_ROLES, PROFILE_EXACT_CV_ROLES_DETACHED),
        (SCHEMA_OVERLAPS, PROFILE_OVERLAPS),
        (SCHEMA_OVERLAPS, PROFILE_OVERLAPS_DETACHED),
        (SCHEMA_SIMPLE_POINTERS, PROFILE_SIMPLE_POINTERS),
        (SCHEMA_SIMPLE_POINTERS, PROFILE_SIMPLE_POINTERS_DETACHED),
        (SCHEMA_CAPACITY, PROFILE_CAPACITY),
        (SCHEMA_CAPACITY, PROFILE_CAPACITY_DETACHED),
        (SCHEMA_SIGNATURES, PROFILE_SIGNATURES),
        (SCHEMA_SIGNATURES, PROFILE_SIGNATURES_DETACHED),
    }
    if pair not in supported:
        _fail('UNSUPPORTED_PROFILE')
    detached = pair in ((SCHEMA_DETACHED, PROFILE_DETACHED),
                        (SCHEMA_PUBLICS, PROFILE_PUBLICS_DETACHED),
                        (SCHEMA_LARGE, PROFILE_LARGE_DETACHED),
                        (SCHEMA_METHODS, PROFILE_METHODS_DETACHED),
                        (SCHEMA_FORWARD_METHODS, PROFILE_FORWARD_METHODS_DETACHED),
                        (SCHEMA_EXPRESSIONS, PROFILE_EXPRESSIONS_DETACHED),
                        (SCHEMA_ARRAYS, PROFILE_ARRAYS_DETACHED),
                        (SCHEMA_NATIVE_LAYOUTS, PROFILE_NATIVE_LAYOUTS_DETACHED),
                        (SCHEMA_RICH_METHODS, PROFILE_RICH_METHODS_DETACHED),
                        (SCHEMA_MODULE_STREAMS, PROFILE_MODULE_STREAMS_DETACHED),
                        (SCHEMA_PRIMITIVE_ALIASES, PROFILE_PRIMITIVE_ALIASES_DETACHED),
                        (SCHEMA_EXACT_CV_ROLES, PROFILE_EXACT_CV_ROLES_DETACHED),
                        (SCHEMA_OVERLAPS, PROFILE_OVERLAPS_DETACHED),
                        (SCHEMA_SIMPLE_POINTERS, PROFILE_SIMPLE_POINTERS_DETACHED),
                        (SCHEMA_CAPACITY, PROFILE_CAPACITY_DETACHED),
                        (SCHEMA_SIGNATURES, PROFILE_SIGNATURES_DETACHED))
    capacity_mode = document['schema'] in schemas_since(SCHEMA_CAPACITY)
    signature_mode = document['schema'] == SCHEMA_SIGNATURES
    large = document['schema'] in schemas_since(SCHEMA_LARGE)
    methods_v5 = document['schema'] in schemas_since(SCHEMA_METHODS)
    forward_receiver_mode = document['schema'] in schemas_since(SCHEMA_FORWARD_METHODS)
    type_expression_mode = document['schema'] in schemas_since(SCHEMA_EXPRESSIONS)
    array_mode = document['schema'] in schemas_since(SCHEMA_ARRAYS)
    native_layout_mode = document['schema'] in schemas_since(SCHEMA_NATIVE_LAYOUTS)
    rich_method_mode = document['schema'] in schemas_since(SCHEMA_RICH_METHODS)
    primitive_alias_mode = document['schema'] in schemas_since(SCHEMA_PRIMITIVE_ALIASES)
    v13_mode = document['schema'] in schemas_since(SCHEMA_EXACT_CV_ROLES)
    overlap_mode = document['schema'] in schemas_since(SCHEMA_OVERLAPS)
    callable_mode = overlap_mode
    native_field_access_v6 = forward_receiver_mode
    public_inventory_v3 = document['schema'] in schemas_since(SCHEMA_PUBLICS)
    _keys(document['manifest'], ('payload_sha256',))
    digest = document['manifest']['payload_sha256']
    if type(digest) is not str or not _SHA.fullmatch(digest):
        _fail('MANIFEST_DIGEST_FORMAT')
    payload = {k:v for k,v in document.items() if k != 'manifest'}
    # Reuse one canonical serialization for both byte-budget and digest tests.
    # The v4 budget is never inherited by older metadata schema versions.
    raw_payload = canonical_bytes(payload)
    input_budget = MAX_CAPACITY_BYTES if capacity_mode else MAX_LARGE_BYTES if large else MAX_BYTES
    if len(raw_payload) > input_budget:
        _fail('BYTE_BUDGET')
    if hashlib.sha256(raw_payload).hexdigest() != digest:
        _fail('MANIFEST_HASH_DRIFT')
    pe_ref = document['pe']
    if detached:
        # This profile never claims that a PDB GUID/age/path is embedded in
        # the PE. The supplied identity belongs only to the newly built PDB.
        _keys(pe_ref, ('sha256', 'machine', 'identity_mode',
                       'section_headers_sha256', 'section_count', 'pdb_identity'))
        if pe_ref['identity_mode'] != 'detached_no_rsds':
            _fail('IDENTITY_MODE_UNSUPPORTED')
        _keys(pe_ref['pdb_identity'], ('guid_bytes', 'age', 'path'))
        identity = pe_ref['pdb_identity']
        if (type(identity['guid_bytes']) is not str or
                not _GUID.fullmatch(identity['guid_bytes']) or
                identity['guid_bytes'] == '0'*32):
            _fail('DETACHED_GUID_INVALID')
        _number(identity['age'], low=1)
        _string(identity['path'])
        if len(identity['path'].encode('utf-8')) > 2048:
            _fail('DETACHED_PATH_BUDGET')
        if (type(pe_ref['section_headers_sha256']) is not str or
                not _SHA.fullmatch(pe_ref['section_headers_sha256'])):
            _fail('SECTION_PIN_FORMAT')
        _number(pe_ref['section_count'], low=1, high=128)
        if type(pe_ref['sha256']) is not str or not _SHA.fullmatch(pe_ref['sha256']):
            _fail('PE_PIN_FORMAT')
        actual = pe_identity(pe_path, allow_no_rsds=True)
        if actual['rsds'] is not None:
            _fail('DETACHED_REQUIRES_NO_RSDS')
        source_pe = PE(pe_path)
        section_digest = hashlib.sha256(b''.join(source_pe.raw_section_headers)).hexdigest()
        if (pe_ref['sha256'] != actual['sha256'] or
                pe_ref['machine'] != actual['machine'] or
                pe_ref['section_count'] != len(source_pe.raw_section_headers) or
                pe_ref['section_headers_sha256'] != section_digest):
            _fail('PE_PIN_MISMATCH')
    else:
        _keys(pe_ref, ('sha256', 'machine', 'rsds'))
        _keys(pe_ref['rsds'], ('guid_bytes', 'age', 'embedded_path'))
        if (type(pe_ref['sha256']) is not str or not _SHA.fullmatch(pe_ref['sha256']) or
                type(pe_ref['rsds']['guid_bytes']) is not str or
                not _GUID.fullmatch(pe_ref['rsds']['guid_bytes'])):
            _fail('PE_PIN_FORMAT')
        actual = pe_identity(pe_path)
        if (pe_ref['sha256'] != actual['sha256'] or
                pe_ref['machine'] != actual['machine'] or
                pe_ref['rsds'] != actual['rsds']):
            _fail('PE_PIN_MISMATCH')
    if large:
        # Bound aggregate row counts too, not merely each individual list.
        top_rows = 0
        nested_rows = 0
        for family in ('modules','types','enums','functions','publics'):
            rows = _rows(document[family], limit=(MAX_CAPACITY_FUNCTIONS if family == 'functions' else MAX_CAPACITY_PUBLICS if family == 'publics' else MAX_ROWS) if capacity_mode else MAX_ROWS)
            top_rows += len(rows)
            for row in rows:
                if type(row) is not dict:
                    _fail('SCHEMA_KEYS')
                evidence = row.get('evidence', [])
                if type(evidence) is not list:
                    _fail('ROW_BUDGET')
                nested_rows += len(evidence)
                for key in ('fields','bases','values','parameters','overlap_groups'):
                    if key in row:
                        nested_rows += len(_rows(row[key]))
            if top_rows > (MAX_CAPACITY_TOTAL_ROWS if capacity_mode else MAX_LARGE_TOTAL_ROWS) or nested_rows > (MAX_CAPACITY_NESTED_ROWS if capacity_mode else MAX_LARGE_NESTED_ROWS):
                _fail('LARGE_ROW_BUDGET')
    if capacity_mode and (len(document['modules']) > 256 or len(document['functions']) > MAX_CAPACITY_FUNCTIONS or len(document['publics']) > MAX_CAPACITY_PUBLICS):
        _fail('CAPACITY_BUDGET')
    seen = set()
    modules = {}
    for row in _rows(document['modules']):
        _keys(row, ('id', 'name', 'evidence'))
        identifier = _identity(row, seen)
        modules[identifier] = _string(row['name'])
    identities = {}
    names = set()
    enum_unique_names = set()
    for family in ('types', 'enums'):
        for row in _rows(document[family]):
            if family == 'types':
                _keys(row, ('id', 'name', 'kind', 'decision', 'size', 'fields', 'evidence'),
                      ('bases', 'overlap_groups') if overlap_mode else ('bases',))
                if 'bases' in row:
                    _rows(row['bases'])
                if overlap_mode and 'overlap_groups' in row:
                    if row['kind'] == 'union' or row['decision'] != 'RETAIN_COMPLETE':
                        _fail('OVERLAP_OWNER_UNSUPPORTED')
                    if len(_rows(row['overlap_groups'])) > 16:
                        _fail('OVERLAP_GROUP_BUDGET')
                if row['kind'] not in (('struct', 'class', 'union') if native_layout_mode else ('struct', 'class')):
                    _fail('UDT_KIND_UNSUPPORTED')
            else:
                _keys(row, ('id', 'name', 'decision', 'underlying', 'values', 'evidence'),
                      (('unique_name',) if v13_mode else ()) +
                      (('opaque_underlying_evidence',) if signature_mode else ()))
            identifier = _identity(row, seen)
            name = _string(row['name'])
            if name.casefold() in names:
                _fail('DUPLICATE_TYPE_NAME')
            names.add(name.casefold())
            if family == 'enums' and 'unique_name' in row:
                unique = _string(row['unique_name'])
                try:
                    length = len(unique.encode('utf-8','strict'))
                except UnicodeEncodeError:
                    _fail('ENUM_UNIQUE_NAME_UTF8')
                if length > 4096:
                    _fail('ENUM_UNIQUE_NAME_BUDGET')
                if unique.casefold() == name.casefold():
                    _fail('ENUM_UNIQUE_NAME_CONFLICT')
                if unique.casefold() in enum_unique_names:
                    _fail('DUPLICATE_ENUM_UNIQUE_NAME')
                enum_unique_names.add(unique.casefold())
            decision = row['decision']
            if decision not in ('RETAIN_COMPLETE', 'EMIT_TRUE_EMPTY_FORWARD', 'HOLD'):
                _fail('UNKNOWN_TYPE_DECISION')
            if family == 'enums' and decision == 'EMIT_TRUE_EMPTY_FORWARD' and not array_mode:
                _fail('ENUM_FORWARD_UNSUPPORTED')
            if family == 'types':
                if decision == 'RETAIN_COMPLETE':
                    _number(row['size'],low=1,high=1<<24)
                elif row['size'] is not None or row['fields'] or row.get('bases', []):
                    _fail('NONCOMPLETE_HAS_LAYOUT')
                _rows(row['fields'])
                size = row['size']
            else:
                if (type(row['underlying']) is not str or
                    row['underlying'] not in (_EXACT_ENUM_UNDERLYING_TYPES if v13_mode else _UNDERLYING)):
                    _fail('ENUM_UNDERLYING_UNSUPPORTED')
                size = (_CV_ALIAS.get(row['underlying'], _BUILTIN.get(row['underlying']))
                        if decision == 'RETAIN_COMPLETE' else None)
                if array_mode:
                    _rows(row['values'])  # v8 always requires a real array, even for a forward
                if decision in ('HOLD','EMIT_TRUE_EMPTY_FORWARD') and row['values']:
                    _fail('NONCOMPLETE_ENUM_VALUES')
            opaque_width = None
            if family == 'enums' and 'opaque_underlying_evidence' in row:
                if decision != 'EMIT_TRUE_EMPTY_FORWARD' or row['values']:
                    _fail('OPAQUE_ENUM_REQUIRES_EMPTY_FORWARD')
                assertion = row['opaque_underlying_evidence']
                _keys(assertion, ('underlying','width','references'))
                _evidence(assertion['references'])
                opaque_width = _CV_ALIAS.get(row['underlying'], _BUILTIN.get(row['underlying']))
                if (assertion['underlying'] != row['underlying'] or
                        _number(assertion['width'],low=1,high=8) != opaque_width):
                    _fail('OPAQUE_ENUM_UNDERLYING_MISMATCH')
            identities[identifier] = {'name': name, 'family': family,
                                      'decision': decision, 'size': size,
                                      'kind': row['kind'] if family == 'types' else 'enum',
                                      **({'opaque_abi_width': opaque_width} if opaque_width else {})}
    if enum_unique_names & names:
        _fail('ENUM_UNIQUE_NAME_CONFLICT')
    # G7.2: exact named, evidence-backed near-C free/static signatures.
    # A callable is admitted only as a near64 pointer field, never as a
    # method owner, a function symbol, a by-value field or a raw TypeIndex.
    callable_rows = {}
    if len(_rows(document.get('callable_types', []))) > 4096:
        _fail('CALLABLE_COUNT_BUDGET')
    for callable_row in _rows(document.get('callable_types', [])):
        if not callable_mode:
            _fail('CALLABLE_PROFILE_UNSUPPORTED')
        _keys(callable_row, ('id','return_type','parameters','calling_convention',
                             'pointer_width','evidence'))
        cid = _identity(callable_row, seen)
        if cid in callable_rows:
            _fail('DUPLICATE_ID')
        if callable_row['calling_convention'] != 'near_c':
            _fail('CALLABLE_CALL_CONVENTION_UNSUPPORTED')
        if type(callable_row['pointer_width']) is not int or callable_row['pointer_width'] != 8:
            _fail('CALLABLE_POINTER_WIDTH_UNSUPPORTED')
        args = _rows(callable_row['parameters'])
        if len(args) > 64:
            _fail('CALLABLE_ARGUMENT_BUDGET')
        result = _expr_ref(callable_row['return_type'], identities, context='return',
                           allow_arrays=False, alias_mode=True, v13_mode=True, callable_ids=set())
        argument_results = []
        for arg in args:
            if arg == {'builtin':'void'}:
                _fail('CALLABLE_VOID_PARAMETER')
            argument_results.append(_expr_ref(arg, identities, context='parameter',
                                    allow_arrays=False, alias_mode=True, v13_mode=True, callable_ids=set()))
        callable_rows[cid] = {'return_dependency':result[1],
                'argument_dependencies':[r[1] for r in argument_results]}
    dependencies = {i: set() for i, v in identities.items() if v['decision'] == 'RETAIN_COMPLETE'}
    used_callables=set()
    for row in document['types']:
        if row['decision'] != 'RETAIN_COMPLETE':
            continue
        occupied=[]; field_names=set(); bitfield_masks={}
        base_spans=[]; plain_spans={}; bitfield_names=set()
        # v9 permits only explicitly measured, nonvirtual base ranges, never
        # guessed vbase/vbptr locations or zero-width empty-base placement.
        is_union = row['kind'] == 'union'
        bases = _rows(row.get('bases', []))
        if is_union and bases:
            _fail('UNION_BASES_UNSUPPORTED')
        if len(bases) > (8 if native_layout_mode else 1):
            _fail('MULTIPLE_BASES_UNSUPPORTED')
        base_ids = set()
        union_max_arm = 0
        for base in bases:
            _keys(base, ('identity', 'offset', 'access'))
            base_identity = _string(base['identity'])
            if base_identity not in identities:
                _fail('UNKNOWN_BASE_IDENTITY')
            if base_identity == row['id']:
                _fail('BY_VALUE_DEPENDENCY_CYCLE')
            if native_layout_mode and base_identity in base_ids:
                _fail('DUPLICATE_DIRECT_BASE')
            base_ids.add(base_identity)
            parent = identities[base_identity]
            if parent['family'] != 'types':
                _fail('BASE_MUST_BE_UDT')
            if parent['decision'] != 'RETAIN_COMPLETE':
                _fail('BASE_MUST_BE_COMPLETE')
            if base['access'] not in ('public', 'protected', 'private'):
                _fail('BASE_ACCESS_UNSUPPORTED')
            offset = _number(base['offset'], high=row['size']-1)
            width = parent['size']
            if offset + width > row['size']:
                _fail('BASE_OUTSIDE_LAYOUT')
            if native_layout_mode:
                for start,stop in occupied:
                    if offset < stop and start < offset+width:
                        _fail('OVERLAPPING_BASES_UNSUPPORTED')
            occupied.append((offset, offset+width))
            base_spans.append((offset, offset+width))
            dependencies[row['id']].add(base_identity)
        for field in _rows(row['fields']):
            _keys(field, ('name', 'offset', 'type'),
                  ('bitfield', 'access', 'slot_evidence') if callable_mode else
                  ('bitfield', 'access') if native_field_access_v6 else ('bitfield',))
            if 'access' in field and (type(field['access']) is not str or
                                     field['access'] not in ('public','protected','private')):
                _fail('FIELD_ACCESS_UNSUPPORTED')
            field_name=_string(field['name'])
            if field_name in field_names:
                _fail('DUPLICATE_FIELD')
            field_names.add(field_name)
            offset = _number(field['offset'], high=row['size']-1)
            is_callable = (type(field['type']) is dict and
                           set(field['type']) == {'pointer'} and
                           type(field['type']['pointer']) is dict and
                           'callable' in field['type']['pointer'])
            if is_callable:
                if 'bitfield' in field or 'slot_evidence' not in field:
                    _fail('CALLABLE_SLOT_EVIDENCE_REQUIRED')
                _evidence(field['slot_evidence'])
                if offset % 8 or offset + 8 > row['size'] or is_union:
                    _fail('CALLABLE_SLOT_GEOMETRY_UNSUPPORTED')
                cid = field['type']['pointer']['callable']
                if type(cid) is str and cid in callable_rows:
                    used_callables.add(cid)
                    deps = callable_rows[cid]
                    dependencies[row['id']].update(x for x in
                        [deps['return_dependency'], *deps['argument_dependencies']] if x is not None)
            elif 'slot_evidence' in field:
                _fail('CALLABLE_SLOT_EVIDENCE_UNEXPECTED')
            width, dep = (_expr_ref(field['type'], identities, context='field', allow_arrays=array_mode, alias_mode=primitive_alias_mode, v13_mode=v13_mode,
                                    callable_ids=callable_rows if callable_mode else None,
                                    exact_simple_pointer_mode=(document['schema'] in schemas_since(SCHEMA_SIMPLE_POINTERS)))
                          if type_expression_mode else
                          _ref(field['type'], identities, context='field'))
            is_bitfield = 'bitfield' in field
            if overlap_mode and not is_union:
                if is_bitfield:
                    bitfield_names.add(field_name)
                else:
                    plain_spans[field_name] = (offset, offset+width)
            if is_union:
                if offset != 0:
                    _fail('UNION_ARM_NONZERO_OFFSET')
                if is_bitfield:
                    _fail('UNION_BITFIELD_UNSUPPORTED')
                union_max_arm = max(union_max_arm, width)
            if is_bitfield:
                # The bit offset is within the *underlying storage unit*, not
                # the containing UDT. Only integral primitives are admitted;
                # enum and inferred compiler packing are not supported.
                ref = field['type']
                if (set(ref) != {'builtin'} or ref['builtin'] not in _UNDERLYING):
                    _fail('BITFIELD_UNDERLYING_UNSUPPORTED')
                bits = field['bitfield']
                _keys(bits, ('length', 'position'))
                length = _number(bits['length'], low=1, high=width * 8)
                position = _number(bits['position'], low=0, high=width * 8 - 1)
                if position + length > width * 8:
                    _fail('BITFIELD_EXCEEDS_STORAGE')
            if offset + width > row['size']:
                _fail('FIELD_OUTSIDE_LAYOUT')
            if width == 0:
                _fail('ZERO_SIZE_FIELD')
            slot = (offset, width)
            # Multiple bitfields can share exactly one physical storage unit
            # if their bit masks do not overlap. Partial storage-unit overlap
            # and collisions with ordinary fields always fail closed.
            if not is_union and not (is_bitfield and slot in bitfield_masks):
                # G7.1 defers only ordinary field/field overlaps to the
                # explicitly witnessed group validator below. Base and bitfield
                # storage collisions remain unconditional errors.
                checks = (base_spans + [(o, o+w) for o,w in bitfield_masks]
                          if overlap_mode and not is_union and not is_bitfield else occupied)
                for start, stop in checks:
                    if offset < stop and start < offset + width:
                        _fail('OVERLAPPING_FIELDS_UNSUPPORTED')
                occupied.append((offset, offset+width))
            if is_bitfield:
                mask = ((1 << length) - 1) << position
                if bitfield_masks.get(slot, 0) & mask:
                    _fail('BITFIELD_MASK_OVERLAP')
                bitfield_masks[slot] = bitfield_masks.get(slot, 0) | mask
            if dep is not None:
                dependencies[row['id']].add(dep)
        if overlap_mode and not is_union:
            _check_verified_overlaps(row.get('overlap_groups', []), plain_spans,
                                     bitfield_names, base_spans)
        if is_union:
            if not row['fields']:
                _fail('UNION_EMPTY_UNSUPPORTED')
            if union_max_arm != row['size']:
                _fail('UNION_ENVELOPE_UNSUPPORTED')
    if signature_mode:
        for function in _rows(document['functions'], limit=MAX_CAPACITY_FUNCTIONS):
            for parameter in _rows(function.get('parameters', [])):
                if (type(parameter) is dict and set(parameter) == {'pointer'} and
                        type(parameter['pointer']) is dict and set(parameter['pointer']) == {'callable'}):
                    used_callables.add(_string(parameter['pointer']['callable']))
    if callable_rows.keys() - used_callables:
        _fail('CALLABLE_UNUSED_DECLARATION')
    for row in document['enums']:
        if row['decision'] != 'RETAIN_COMPLETE':
            continue
        width = 8 * (_CV_ALIAS.get(row['underlying'], _BUILTIN.get(row['underlying'])))
        signed = row['underlying'] in _SIGNED_ENUM_UNDERLYING
        minimum = -(1 << (width - 1)) if signed else 0
        maximum = (1 << (width-1))-1 if signed else (1 << width)-1
        values = set()
        for enumerator in _rows(row['values']):
            _keys(enumerator, ('name', 'value'))
            name = _string(enumerator['name'])
            if name in values:
                _fail('DUPLICATE_ENUMERATOR')
            values.add(name)
            _number(enumerator['value'], low=minimum, high=maximum)
    order=[]; state={}
    def visit(key):
        if state.get(key) == 1:
            _fail('BY_VALUE_DEPENDENCY_CYCLE')
        if state.get(key) == 2:
            return
        state[key] = 1
        for child in sorted(dependencies[key]):
            visit(child)
        state[key] = 2
        order.append(key)
    for key in sorted(dependencies):
        visit(key)
    functions = {}
    member_functions = {}
    for row in _rows(document['functions'], limit=MAX_CAPACITY_FUNCTIONS if capacity_mode else MAX_ROWS):
        _keys(row, ('id', 'name', 'rva', 'length', 'module_id', 'return_type', 'parameters', 'evidence'),
              (('method',) if methods_v5 else ()) + (('variadic','variadic_evidence') if signature_mode else ()))
        if 'variadic' in row or 'variadic_evidence' in row:
            if row.get('variadic') is not True or not _rows(row['parameters']) or len(row['parameters']) > 4096:
                _fail('VARIADIC_FIXED_PREFIX_REQUIRED')
            _evidence(row.get('variadic_evidence'))
        ident = _identity(row, seen)
        if _string(row['module_id']) not in modules:
            _fail('UNKNOWN_MODULE')
        _string(row['name'])
        location = _mapped_rva(actual, row['rva'], executable=True)
        length = _number(row['length'], low=1)
        section = actual['sections'][location['segment'] - 1]
        if location['offset'] + length > section['raw_size']:
            _fail('FUNCTION_SPANS_UNMAPPED_SECTION')
        # Native Clang member enum returns use CxxReturnUdt while free enum
        # returns do not. Keep opaque member returns held pending separate ABI qualification.
        if signature_mode and 'method' in row and type(row['return_type']) is dict:
            direct_return = row['return_type']
            if set(direct_return) == {'identity'} and identities.get(_string(direct_return['identity']), {}).get('opaque_abi_width'):
                _fail('OPAQUE_MEMBER_RETURN_UNSUPPORTED')
        if signature_mode and row.get('variadic') and any(
                type(ref) is dict and set(ref) == {'identity'} and
                identities.get(_string(ref['identity']), {}).get('opaque_abi_width')
                for ref in (row['return_type'], *_rows(row['parameters']))):
            _fail('OPAQUE_VARIADIC_UNSUPPORTED')
        (_expr_ref(row['return_type'], identities, context='return', allow_arrays=array_mode, alias_mode=primitive_alias_mode, v13_mode=v13_mode, signature_mode=signature_mode)
         if type_expression_mode else _ref(row['return_type'], identities, context='return'))
        for arg in _rows(row['parameters']):
            (_expr_ref(arg, identities, context='parameter', allow_arrays=array_mode, alias_mode=primitive_alias_mode, v13_mode=v13_mode, signature_mode=signature_mode, callable_ids=callable_rows if signature_mode else None)
             if type_expression_mode else _ref(arg, identities, context='parameter'))
        if 'method' in row:
            method = row['method']
            _keys(method, ('owner_identity', 'is_static', 'this_const',
                           'this_adjust', 'calling_convention'),
                  ('declaration', 'receiver_only_evidence', 'forward_static_evidence')
                  if _forward_static_member else
                  ('declaration', 'receiver_only_evidence') if forward_receiver_mode else ('declaration',))
            owner_id = _string(method['owner_identity'])
            owner = identities.get(owner_id)
            if owner is None or owner['family'] != 'types':
                _fail('METHOD_OWNER_NOT_UDT')
            # Only new opt-in v6 may reference a staged, truly empty forward
            # as the *receiver* owner of a nonstatic method. Nothing in this
            # admission claims storage layout or creates a class field list.
            owner_forward = owner['decision'] == 'EMIT_TRUE_EMPTY_FORWARD'
            if native_layout_mode and owner['kind'] == 'union':
                _fail('UNION_METHOD_OWNER_UNSUPPORTED')
            if owner['decision'] != 'RETAIN_COMPLETE':
                if not forward_receiver_mode or not owner_forward:
                    _fail('METHOD_OWNER_INCOMPLETE')
                if method['is_static'] is True:
                    if not _forward_static_member:
                        _fail('FORWARD_METHOD_STATIC_UNSUPPORTED')
                    if 'forward_static_evidence' not in method:
                        _fail('FORWARD_STATIC_EVIDENCE_REQUIRED')
                    if 'receiver_only_evidence' in method:
                        _fail('FORWARD_STATIC_RECEIVER_EVIDENCE_NOT_APPLICABLE')
                    _evidence(method['forward_static_evidence'])
                else:
                    if 'forward_static_evidence' in method:
                        _fail('FORWARD_STATIC_EVIDENCE_NOT_APPLICABLE')
                    if 'receiver_only_evidence' not in method:
                        _fail('FORWARD_METHOD_RECEIVER_EVIDENCE_REQUIRED')
                    _evidence(method['receiver_only_evidence'])
                if 'declaration' in method:
                    _fail('FORWARD_METHOD_DECLARATION_UNSUPPORTED')
            elif 'receiver_only_evidence' in method:
                _fail('FORWARD_METHOD_RECEIVER_EVIDENCE_NOT_APPLICABLE')
            elif 'forward_static_evidence' in method:
                _fail('FORWARD_STATIC_EVIDENCE_NOT_APPLICABLE')
            if type(method['is_static']) is not bool or type(method['this_const']) is not bool:
                _fail('METHOD_FLAGS_INVALID')
            if method['is_static'] and method['this_const']:
                _fail('STATIC_CONST_RECEIVER')
            if type(method['this_adjust']) is not int or method['this_adjust'] != 0:
                _fail('THIS_ADJUST_UNSUPPORTED')
            if method['calling_convention'] != 'near_c':
                _fail('CALL_CONVENTION_UNSUPPORTED')
            member_functions[ident] = {'owner_identity': owner_id,
                'is_static': method['is_static'], 'this_const': method['this_const'],
                'this_adjust': 0, 'calling_convention': 'near_c',
                'forward_owner': owner_forward,
                **({'receiver_only_evidence': list(method['receiver_only_evidence'])}
                   if owner_forward and not method['is_static'] else {}),
                **({'forward_static_evidence': list(method['forward_static_evidence'])}
                   if owner_forward and method['is_static'] else {})}
            if 'declaration' in method:
                declaration = method['declaration']
                _keys(declaration, ('name', 'access', 'evidence'),
                      ('method_kind','vftable_offset_bytes','vfptr_offset','virtual_slot_evidence')
                      if rich_method_mode else ())
                display_name = _string(declaration['name'])
                if len(display_name.encode('utf-8')) > 4096:
                    _fail('METHOD_DECLARATION_NAME_TOO_LONG')
                if type(declaration['access']) is not str or declaration['access'] not in (
                        'private', 'protected', 'public'):
                    _fail('METHOD_DECLARATION_ACCESS_UNSUPPORTED')
                _evidence(declaration['evidence'])
                kind = declaration.get('method_kind','vanilla')
                if row.get('variadic') and kind != 'vanilla':
                    _fail('VARIADIC_VIRTUAL_UNSUPPORTED')
                if rich_method_mode:
                    if kind not in ('vanilla','introducing_virtual','pure_introducing_virtual'):
                        _fail('METHOD_DECLARATION_KIND_UNSUPPORTED')
                    if kind != 'vanilla':
                        if method['is_static']:
                            _fail('STATIC_VIRTUAL_UNSUPPORTED')
                        if set(('vftable_offset_bytes','vfptr_offset','virtual_slot_evidence')) - set(declaration):
                            _fail('VIRTUAL_SLOT_EVIDENCE_REQUIRED')
                        slot = _number(declaration['vftable_offset_bytes'], high=65528)
                        _number(declaration['vfptr_offset'], high=owner['size']-8)
                        if slot % 8 or owner['size']<8:
                            _fail('VIRTUAL_SLOT_ALIGNMENT_UNSUPPORTED')
                        _evidence(declaration['virtual_slot_evidence'])
                        # A declared physical vfptr member must cover the exact
                        # slot. Method records alone never prove native layout.
                        owner_row=next(t for t in document['types'] if t['id']==owner_id)
                        if not any(field['offset']==declaration['vfptr_offset'] and
                                   field['type']=={'pointer':{'builtin':'void'}}
                                   for field in owner_row['fields']):
                            _fail('VIRTUAL_VFPTR_LAYOUT_EVIDENCE_REQUIRED')
                    elif any(k in declaration for k in ('vftable_offset_bytes','vfptr_offset','virtual_slot_evidence')):
                        _fail('NONVIRTUAL_SLOT_UNEXPECTED')
                elif any(k in declaration for k in ('method_kind','vftable_offset_bytes','vfptr_offset','virtual_slot_evidence')):
                    _fail('METHOD_DECLARATION_SCHEMA_KEYS')
                member_functions[ident]['declaration'] = {
                    'name': display_name, 'access': declaration['access'],
                    'evidence': list(declaration['evidence']),
                    **({'method_kind':kind,
                        'vftable_offset_bytes':declaration.get('vftable_offset_bytes'),
                        'vfptr_offset':declaration.get('vfptr_offset'),
                        **({'virtual_slot_evidence':list(declaration['virtual_slot_evidence'])}
                           if kind!='vanilla' else {})}
                        if rich_method_mode else {})}
        functions[ident] = {'name': row['name'], 'rva': row['rva'],
                            'module_id': row['module_id'], 'address': location, 'length': length}
    # Names must be distinct within one owner for the LF_ONEMETHOD encoding.
    # Overloaded names require LF_METHOD / LF_METHODLIST, not inferred slots.
    declaration_names = {}
    for method in member_functions.values():
        if 'declaration' not in method:
            continue
        owner_name = method['owner_identity']
        name = method['declaration']['name']
        names = declaration_names.setdefault(owner_name, set())
        if name in names and not rich_method_mode:
            _fail('METHOD_DECLARATION_OVERLOAD_UNSUPPORTED')
        names.add(name)
        # A C++ member method cannot share a name with an existing data member.
        source_owner = next(t for t in document['types'] if t['id'] == owner_name)
        if name in {f['name'] for f in source_owner['fields']}:
            _fail('METHOD_DECLARATION_FIELD_COLLISION')
    if rich_method_mode:
        # C++ cannot overload by return type alone. Treat static/nonstatic,
        # receiver qualifiers and parameter types as an exact declaration ABI.
        seen_overloads=set()
        seen_virtual_slots=set()
        for row in document['functions']:
            method=member_functions.get(row['id'])
            if method is None or 'declaration' not in method:
                continue
            key=(method['owner_identity'],method['declaration']['name'],
                 method['this_const'] if not method['is_static'] else False,
                 tuple(canonical_bytes(p) for p in row['parameters']), bool(row.get('variadic')))
            if key in seen_overloads:
                _fail('METHOD_DUPLICATE_OVERLOAD_SIGNATURE')
            seen_overloads.add(key)
            declaration=method['declaration']
            if declaration['method_kind']!='vanilla':
                slot_key=(method['owner_identity'],declaration['vfptr_offset'],
                          declaration['vftable_offset_bytes'])
                if slot_key in seen_virtual_slots:
                    _fail('DUPLICATE_VIRTUAL_SLOT')
                seen_virtual_slots.add(slot_key)
    publics = {}; addresses=set(); public_names={}; public_links={}; public_flags={}
    for row in _rows(document['publics'], limit=MAX_CAPACITY_PUBLICS if capacity_mode else MAX_ROWS):
        if public_inventory_v3:
            # This is deliberately a separate schema, not a relaxation of
            # the original typed-procedure-only v1 or C2 detached contract.
            _keys(row, ('id','name','rva','flags','evidence'), ('function_id',))
        else:
            _keys(row, ('id','name','kind','rva','function_id','evidence'))
        ident = _identity(row, seen)
        name = (_public_string(row['name']) if large else _string(row['name']))
        if public_inventory_v3:
            flags = row['flags']
            if type(flags) is not int or flags not in (0,1,2,3):
                _fail('PUBLIC_FLAGS_UNSUPPORTED')
            # Both code and function flags designate a code public. Do not
            # infer a procedure type merely from these two public bits.
            location = _mapped_rva(actual, row['rva'], executable=bool(flags & 3))
            link = row.get('function_id')
            if link is not None:
                if type(link) is not str or link not in functions or functions[link]['rva'] != row['rva']:
                    _fail('PUBLIC_FUNCTION_LINK_MISMATCH')
                if not flags & 2:
                    _fail('PUBLIC_TYPED_LINK_FLAGS')
        else:
            if row['kind'] not in ('function','data'):
                _fail('PUBLIC_KIND_UNSUPPORTED')
            location = _mapped_rva(actual,row['rva'],executable=row['kind']=='function')
            link = row['function_id']
            if row['kind'] == 'function':
                func = functions.get(link)
                if not func or func['rva'] != row['rva'] or func['name'] != name:
                    _fail('PUBLIC_FUNCTION_LINK_MISMATCH')
            elif link is not None:
                _fail('DATA_HAS_FUNCTION_ID')
            flags = 2 if row['kind'] == 'function' else 0
        # C1.1: explicitly opt-in v4/v5 inventories identify physical publics
        # by their complete CodeView identity, never by name alone.  Different
        # records may have identical text, including aliases with different
        # addresses or distinct valid flags.  Exact physical duplicates HOLD.
        # Keep legacy v1-v3 name semantics unchanged.
        distinct_publics = large
        if public_inventory_v3 and not distinct_publics:
            if name in public_names:
                if public_names[name] == row['rva']:
                    _fail('DUPLICATE_PUBLIC')
                _fail('PUBLIC_NAME_COLLISION')
            public_names[name] = row['rva']
        physical_key = (name, location['segment'], location['offset'], flags) if distinct_publics else (name, row['rva'])
        if physical_key in addresses:
            _fail('DUPLICATE_PUBLIC')
        addresses.add(physical_key)
        publics[ident] = location
        public_links[ident] = link
        public_flags[ident] = flags
    report = {
        'schema': 'pe_pdb_workbench.fresh_metadata_preflight.v1',
        'metadata_sha256': digest,
        'pe_sha256': actual['sha256'],
        'rsds': actual['rsds'],
        'counts': {'modules':len(modules),'types':len(document['types']),
                   'enums':len(document['enums']),'functions':len(functions),
                   'publics':len(publics)},
        'type_dependency_order':order,
        'held_identities':sorted(key for key,v in identities.items() if v['decision']=='HOLD'),
        'forward_identities':sorted(key for key,v in identities.items() if v['decision']=='EMIT_TRUE_EMPTY_FORWARD'),
        'function_addresses':{key:{**functions[key]['address'], 'length': functions[key]['length']} for key in sorted(functions)},
        'public_addresses':{key:publics[key] for key in sorted(publics)},
        'crosswalk_state':'NOT_ALLOCATED_G2_REQUIRED',
        'authorizes_pdb_writing':False,
        'status':'G1_PREFLIGHT_ONLY',
    }
    if public_inventory_v3:
        report.update(public_inventory_mode=('v10_rich_member_declarations' if rich_method_mode else 'v9_native_layouts' if native_layout_mode else 'v8_arrays_enum_forwards' if array_mode else 'v7_recursive_type_expressions' if type_expression_mode else
                                    'v4_large_explicit_flags' if large else 'v3_explicit_flags'),
            public_only_count=sum(v is None for v in public_links.values()),
            typed_public_count=sum(v is not None for v in public_links.values()),
            public_associations={key:public_links[key] for key in sorted(public_links)},
            public_flags={key:public_flags[key] for key in sorted(public_flags)})
    if large:
        report.update(large_metadata_mode=True,
            metadata_budget_bytes=input_budget,
            metadata_payload_bytes=len(raw_payload),
            total_catalog_rows=top_rows,
            nested_catalog_rows=nested_rows)
    if methods_v5:
        report.update(member_function_mode=('v10_rich_member_declarations' if rich_method_mode else 'v9_native_layouts' if native_layout_mode else 'v8_arrays_enum_forwards' if array_mode else 'v7_recursive_type_expressions' if type_expression_mode else
                                            'v6_forward_receiver_opt_in' if forward_receiver_mode else 'v5_x64_near_c'),
                      member_functions=dict(sorted(member_functions.items())),
                      instance_method_count=sum(not m['is_static'] for m in member_functions.values()),
                      static_method_count=sum(m['is_static'] for m in member_functions.values()),
                      forward_receiver_method_count=sum(m['forward_owner'] for m in member_functions.values()))
    if callable_mode:
        report['callable_types'] = {k:callable_rows[k] for k in sorted(callable_rows)}
    if detached:
        report.update(identity_mode='detached_no_rsds',
                      pdb_identity=dict(identity), rsds=None,
                      detached_manual_load_required=True,
                      source_has_embedded_rsds=False)
    return report


def load_document(path):
    """Load duplicate-key-safe JSON with a hard transport bound.

    Larger inputs require an explicitly selected schema. Invalid oversized
    legacy documents retain their historical budget error. JSON key
    uniqueness is checked at every nesting level.
    """
    path = Path(path)
    if path.stat().st_size > MAX_CAPACITY_BYTES:
        _fail('BYTE_BUDGET')
    def unique(pairs):
        return unique_object(pairs, lambda _: _fail('DUPLICATE_JSON_KEY'))
    try:
        result=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                          parse_constant=lambda _: _fail('NONFINITE_JSON'))
    except (UnicodeError, json.JSONDecodeError):
        # The old transport limit rejected oversized input before parsing.
        # v16 must parse large documents to authenticate their schema, but
        # malformed oversized input cannot opt into that larger budget.
        if path.stat().st_size > MAX_LARGE_BYTES:
            _fail('BYTE_BUDGET')
        _fail('INVALID_JSON')
    if type(result) is not dict:
        _fail('SCHEMA_KEYS')
    large = result.get('schema') in schemas_since(SCHEMA_LARGE)
    if path.stat().st_size > (MAX_CAPACITY_BYTES if result.get('schema') in schemas_since(SCHEMA_CAPACITY) else MAX_LARGE_BYTES if large else MAX_BYTES):
        _fail('BYTE_BUDGET')
    return result
