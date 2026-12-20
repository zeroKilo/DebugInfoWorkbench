"""Phase 1B WB-03: immutable, component-scoped producer diagnostics.

A partial source inspection is deliberately *not* a writer preflight.  Each
component is independently inspected from original physical MSF records; an
unsupported IPI hash or missing PSI cannot be used to infer that it is safe to
rebuild either index.  The original strict producer readback is unchanged.
"""
import hashlib
import struct

from .codeview import parse_tpi
from .errors import PdbError

_SCHEMA = 'pe_pdb_workbench.partial_producer_v1'
_DEFAULTS = {
    'max_source_bytes': 256 * 1024 * 1024,
    'max_type_bytes': 64 * 1024 * 1024,
    'max_global_bytes': 64 * 1024 * 1024,
    'max_gsi_bytes': 64 * 1024 * 1024,
    'max_psi_bytes': 64 * 1024 * 1024,
    'max_modules': 100000,
    'max_entries': 200000,
    'max_symbols': 200000,
    'max_publics': 200000,
}


def _digest(path):
    h = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def _held(code, *, details=None):
    return {'status': 'HELD', 'reason': code,
            **({'observations': details} if details is not None else {})}

def _inspect_type(pdb, stream_id, budget):
    """Physical type records and source-declared hash are separate checks."""
    msf = pdb.msf
    name = 'TPI' if stream_id == 2 else 'IPI'
    if stream_id >= len(msf.streams):
        return _held('MISSING_' + name + '_STREAM')
    size = msf.stream_size(stream_id)
    if size is None:
        return _held('ABSENT_' + name + '_STREAM')
    if size < 56:
        return _held('TRUNCATED_' + name + '_HEADER', details={'stream': stream_id, 'size': size})
    if size > budget:
        return _held(name + '_SIZE_BUDGET', details={'stream': stream_id, 'size': size})
    raw = msf.read_stream(stream_id)
    summary = {'stream': stream_id, 'stream_size': len(raw),
               'stream_sha256': hashlib.sha256(raw).hexdigest()}
    # The producer declares its hash stream via a physical uint16 field
    # at byte offset 20 within the original logical type stream header.
    hash_id, aux_id = struct.unpack_from('<HH', raw, 20)
    summary['hash_stream_field'] = {'logical_stream': stream_id,
                                    'byte_offset': 20, 'byte_width': 2,
                                    'declared_index': hash_id}
    summary['hash_aux_declared_index'] = aux_id
    try:
        rows = parse_tpi(raw)['records']
    except PdbError as exc:
        return _held('TYPE_RECORD_READBACK_FAILED',
                     details={**summary, 'type_readback_error': str(exc)})
    summary['type_records_verified'] = len(rows)
    summary['type_record_readback'] = 'PASS'
    if hash_id == 0xffff:
        if aux_id != 0xffff:
            return _held('UNSUPPORTED_HASHLESS_AUX_STREAM', details=summary)
        return {'status': 'PASS', 'hash_mode': 'hashless', **summary}
    if hash_id >= len(msf.streams):
        return _held('DECLARED_HASH_STREAM_OUT_OF_RANGE',
                     details={**summary, 'msf_stream_count': len(msf.streams)})
    if msf.stream_size(hash_id) is None:
        return _held('DECLARED_HASH_STREAM_ABSENT', details=summary)
    if msf.stream_size(hash_id) > budget:
        return _held('HASH_STREAM_SIZE_BUDGET', details=summary)
    from .indexed_tpi import inspect as inspect_index, inspect_sparse_readonly
    try:
        indexed = inspect_index(raw, msf.read_stream(hash_id))
    except PdbError as exc:
        # Read-only classification of the observed first-start sparse layout
        # (MSVC TPI and IPI; IPI records are 2-byte aligned). Never a writer
        # admission: the strict crossing-rule inspection above stays the only
        # accepted write geometry.
        try:
            sparse = inspect_sparse_readonly(
                raw, msf.read_stream(hash_id), record_alignment=2 if stream_id == 4 else 4)
        except PdbError:
            return _held('UNSUPPORTED_INDEXED_HASH_GEOMETRY',
                         details={**summary, 'hash_error': str(exc)})
        if sparse['sparse_scheme'] != '8KiB-first-start' or sparse['classification'] != 'unique':
            return _held('UNSUPPORTED_INDEXED_HASH_GEOMETRY',
                         details={**summary, 'hash_error': str(exc),
                                  'sparse_scheme': sparse['sparse_scheme']})
        if sparse['record_count'] != len(rows):
            return _held('HASH_RECORD_COUNT_MISMATCH', details=summary)
        return {'status': 'PASS', 'hash_mode': 'indexed_v80_sparse_read_only',
                'hash_stream': hash_id, 'sparse_offset_entries': sparse['entry_count'],
                'sparse_scheme': sparse['sparse_scheme'], **summary}
    if indexed['record_count'] != len(rows):
        return _held('HASH_RECORD_COUNT_MISMATCH', details=summary)
    return {'status': 'PASS', 'hash_mode': 'indexed_v80',
            'hash_stream': hash_id, 'sparse_offset_entries': len(indexed['offsets']),
            **summary}

def _inspect_dbi(pdb, max_modules):
    dbi = pdb.dbi()
    modules = pdb.modules()
    if len(modules) > max_modules:
        raise PdbError('PARTIAL_PRODUCER_MODULE_BUDGET')
    return {'status': 'PASS', 'dbi_stream': 3,
            'module_descriptor_count': len(modules),
            'present_module_stream_count': sum(m.stream != 0xffff for m in modules),
            'global_symbol_stream': dbi['symbol_stream'],
            'gsi_stream': dbi['global_stream'],
            'psi_stream': dbi['public_stream'],
            'dbi_header_version': dbi['version']}

def _component(fn):
    """Only known producer decoding errors become HELD; bugs still surface."""
    try:
        return fn()
    except PdbError as exc:
        return _held('UNSUPPORTED_OR_INVALID_PRODUCER_COMPONENT',
                     details={'diagnostic': str(exc)})

def inspect(pdb, **limits):
    """Return source-pinned PASS/HELD evidence per producer component.

    Limits are independent positive-int budgets; fails for unsupported limit
    names, invalid MSF source, oversized files, or a source identity change.
    No result can be used as PDB writer admission or complete graph closure.
    """
    if set(limits) - set(_DEFAULTS):
        raise PdbError('PARTIAL_PRODUCER_UNKNOWN_LIMIT')
    budgets = {**_DEFAULTS, **limits}
    if any(type(v) is not int or v <= 0 for v in budgets.values()):
        raise PdbError('PARTIAL_PRODUCER_INVALID_LIMIT')
    path = pdb.path
    if not path.is_file() or path.is_symlink():
        raise PdbError('PARTIAL_PRODUCER_INVALID_SOURCE')
    before_stat = path.stat()
    if before_stat.st_size > budgets['max_source_bytes']:
        raise PdbError('PARTIAL_PRODUCER_SOURCE_SIZE_BUDGET')
    before = _digest(path)
    # These five components do not depend on one another's acceptance.
    # In particular, invalid IPI indexing must not hide valid TPI/DBI/GSI.
    components = {
        'TPI': _component(lambda: _inspect_type(pdb, 2, budgets['max_type_bytes'])),
        'IPI': _component(lambda: _inspect_type(pdb, 4, budgets['max_type_bytes'])),
        'DBI': _component(lambda: _inspect_dbi(pdb, budgets['max_modules'])),
        'GSI': _component(lambda: pdb.inspect_producer_global_index(
            max_global_bytes=budgets['max_global_bytes'],
            max_gsi_bytes=budgets['max_gsi_bytes'],
            max_entries=budgets['max_entries'],
            max_symbols=budgets['max_symbols'])),
        'PSI': _component(lambda: pdb.inspect_producer_public_index(
            max_psi_bytes=budgets['max_psi_bytes'],
            max_symbol_bytes=budgets['max_global_bytes'],
            max_publics=budgets['max_publics'],
            max_symbols=budgets['max_symbols'],
            max_source_bytes=budgets['max_source_bytes'])),
    }
    for component in ('GSI', 'PSI'):
        if components[component].get('status') != 'HELD':
            # Normalize the existing reader's informative status to PASS,
            # retaining its exact original outcome and source observations.
            components[component] = {
                'status': 'PASS', 'reader_status': components[component]['status'],
                'observations': components[component]}
    after_stat = path.stat()
    if (before_stat.st_dev, before_stat.st_ino, before_stat.st_size, before_stat.st_mtime_ns) != (
        after_stat.st_dev, after_stat.st_ino, after_stat.st_size, after_stat.st_mtime_ns):
        raise PdbError('PARTIAL_PRODUCER_SOURCE_IDENTITY_CHANGED')
    if _digest(path) != before:
        raise PdbError('PARTIAL_PRODUCER_SOURCE_BYTES_CHANGED')
    held = [name for name, value in components.items() if value['status'] == 'HELD']
    return {'schema': _SCHEMA,
            'status': 'PARTIAL_READ_ONLY' if held else 'COMPONENTS_READ_ONLY_VERIFIED',
            'source_sha256': before,
            'msf_stream_count': len(pdb.msf.streams),
            'components': components,
            'verified_components': [x for x in components if x not in held],
            'held_components': held,
            'explicit_holds': sorted(set([
                'PRODUCER_PROFILE_NOT_WRITER_ADMISSION',
                'COMPONENT_VALIDATION_NOT_WHOLE_PDB_CLOSURE',
                'UNMODELED_PRODUCER_RECORD_FAMILIES_REMAIN_HELD',
                'NO_NATIVE_ABI_OR_SEED_PROMOTION',
            ] + ['PRODUCER_' + x + '_HELD' for x in held])),
            'write_authorized': False,
            'producer_profile_grants_write_permission': False,
            'whole_pdb_dependency_closure_certified': False,
            'native_abi_certified': False,
            'seed_promotion_authorized': False}
