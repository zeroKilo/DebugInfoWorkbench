"""Pass 6c: immutable, fail-closed PDB source size/stream preflight.

A successful preflight is evidence about bounded decoding ONLY. It never
certifies an editor, source C++ declaration, native ABI, or producer rebuild.
Timing and memory readings belong in external benchmarks, not this report.
"""
import hashlib
import struct
from pathlib import Path

from .errors import PdbError
from .msf import MAGIC, MSF

_DEFAULTS = {
    'max_file_bytes': 512 * 1024 * 1024,
    'max_directory_bytes': 16 * 1024 * 1024,
    'max_streams': 50000,
    'max_stream_bytes': 256 * 1024 * 1024,
    'max_declared_bytes': 1024 * 1024 * 1024,
}


def _require(value, reason):
    if not value:
        raise PdbError('RESOURCE_ENVELOPE_' + reason)


def _hash(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def inspect_source(path, *, include_producer=False, **budgets):
    """Check file/superblock/stream budgets *before* producer type decoding.

    Caller-supplied budgets may be tightened or expanded, but must be exact
    positive integers; bool and unknown budget keys are rejected. File, stream
    directory and logical stream budgets are separate from parser compatibility.
    A stream directory is bounded before MSF opens it.  Checks source identity
    and content twice to fail closed if the file is modified during inspection.
    """
    _require(type(include_producer) is bool, 'INVALID_PROFILE_FLAG')
    _require(not (set(budgets) - set(_DEFAULTS)), 'UNKNOWN_BUDGET')
    limits = dict(_DEFAULTS)
    limits.update(budgets)
    _require(all(type(v) is int and v > 0 for v in limits.values()), 'INVALID_BUDGET')
    source = Path(path)
    _require(source.is_file() and not source.is_symlink(), 'UNSUPPORTED_SOURCE_PATH')
    initial = source.stat()
    _require(initial.st_size >= 56, 'TRUNCATED_SOURCE')
    _require(initial.st_size <= limits['max_file_bytes'], 'FILE_BYTES_BUDGET')
    before_hash = _hash(source)
    with source.open('rb') as f:
        header = f.read(56)
    _require(len(header) == 56 and header[:32] == MAGIC, 'INVALID_SUPERBLOCK')
    block_size, _free, blocks, directory_bytes, _reserved, _map = struct.unpack_from('<6I', header, 32)
    _require(512 <= block_size <= 65536 and (block_size & (block_size - 1)) == 0,
             'INVALID_BLOCK_GEOMETRY')
    _require(blocks * block_size <= initial.st_size, 'INVALID_FILE_GEOMETRY')
    _require(directory_bytes <= limits['max_directory_bytes'], 'DIRECTORY_BYTES_BUDGET')
    # The directory is bounded above before MSF._parse() allocates it.
    with MSF(source) as msf:
        sizes = [entry[0] for entry in msf.streams if entry is not None]
        _require(len(msf.streams) <= limits['max_streams'], 'STREAM_COUNT_BUDGET')
        _require(all(n <= limits['max_stream_bytes'] for n in sizes),
                 'INDIVIDUAL_STREAM_BUDGET')
        _require(sum(sizes) <= limits['max_declared_bytes'], 'LOGICAL_STREAM_BUDGET')
        inventory = {
            'stream_count': len(msf.streams),
            'present_streams': len(sizes),
            'declared_stream_bytes': sum(sizes),
            'largest_stream_bytes': max(sizes, default=0),
            'directory_bytes': msf.dir_size,
            'block_size': msf.block_size,
            'block_count': msf.block_count,
        }
    producer = None
    if include_producer:
        from .pdb import PDB
        with PDB(source) as p:
            producer = p.inspect_candidate_producer(
                max_type_bytes=min(limits['max_stream_bytes'], 64 * 1024 * 1024),
                max_global_bytes=min(limits['max_stream_bytes'], 64 * 1024 * 1024),
                max_gsi_bytes=min(limits['max_stream_bytes'], 64 * 1024 * 1024),
                max_modules=min(limits['max_streams'], 100000))
            _require(producer['source_sha256'] == before_hash, 'PRODUCER_SOURCE_MISMATCH')
    final = source.stat()
    _require((initial.st_dev, initial.st_ino, initial.st_size, initial.st_mtime_ns) ==
             (final.st_dev, final.st_ino, final.st_size, final.st_mtime_ns),
             'SOURCE_IDENTITY_CHANGED')
    _require(before_hash == _hash(source), 'SOURCE_CONTENT_CHANGED')
    report = {
        'schema': 'workbench.resource_envelope.v1',
        'status': 'READ_ONLY_SOURCE_ENVELOPE_VERIFIED',
        'source_sha256': before_hash,
        'source_file_bytes': initial.st_size,
        'budgets': dict(sorted(limits.items())),
        'inventory': inventory,
        'full_producer_profile_requested': include_producer,
        'producer_readback_verified': producer is not None,
        'producer_profile_grants_write_permission': False,
        'general_graph_rebuild_authorized': False,
        'native_abi_certified': False,
        'seed_promotion_authorized': False,
        'holds': ['RESOURCE_PREFLIGHT_IS_NOT_WRITE_AUTHORIZATION',
                  'TIME_AND_MEMORY_NOT_MACHINE_INDEPENDENT',
                  'PRODUCER_AND_GRAPH_COMPLETENESS_REQUIRE_SEPARATE_CHECKS'],
    }
    if producer is not None:
        report['producer_profile'] = producer
    return report
