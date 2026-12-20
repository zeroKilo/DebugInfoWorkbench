"""Shared source preparation for bounded existing-PDB writers.

This is not edit authorization. Each caller still checks its operation-specific
layout, reference closure, evidence and independent candidate proof.
"""
import struct
from pathlib import Path
from typing import NamedTuple

from . import indexed_tpi
from .errors import PdbError
from .util import file_sha256


class EditTpi(NamedTuple):
    raw: bytes
    hash_index: int
    hashes: bytes | None
    rows: tuple
    block_starts: bool = False


def _reject(reason):
    raise PdbError('PDB_EDIT_SOURCE_' + reason)

def check_edit_paths(source, output, digest):
    """Resolve an existing source and require an absent, distinct destination."""
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if source == output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _reject('OUTPUT_MUST_BE_ABSENT_DISTINCT')
    if file_sha256(source) != digest:
        _reject('STALE_SOURCE_SHA256')
    return source, output

def read_edit_tpi(pdb, decoded, *, single_structure=False):
    """Read exact TPI rows for the selected operation.

    Compare the physical records with the caller's decoded inventory. The
    supported writers address rows relative to 0x1000 and preserve the original
    header; reject geometry which would make that mapping ambiguous.
    """
    raw = pdb.msf.read_stream(2)
    if raw is None or len(raw) < 56:
        _reject('TPI_HEADER_TRUNCATED')
    _, header, first, end, size = struct.unpack_from('<5I', raw)
    if header != 56 or first != 0x1000 or end < first or header + size != len(raw):
        _reject('TPI_HEADER_GEOMETRY')
    hs, aux = struct.unpack_from('<HH', raw, 20)
    if aux != 0xffff:
        _reject('HASH_AUX_UNSUPPORTED')
    hashes = None
    block_starts = False
    if hs != 0xffff:
        if not 5 <= hs < len(pdb.msf.streams):
            _reject('HASH_STREAM_UNSUPPORTED')
        hashes = pdb.msf.read_stream(hs)
        meta = indexed_tpi._inspect(raw, hashes, single_structure=single_structure)
        rows = meta['records']
        block_starts = meta['block_starts']
        if block_starts:
            from .pdb_edit_stream_roles import _check_block_roles
            _check_block_roles(pdb, _reject)
    else:
        rows = []
        pos = header
        while pos < len(raw):
            if pos + 4 > len(raw):
                _reject('HASHLESS_RECORD_FRAMING')
            length = struct.unpack_from('<H', raw, pos)[0] + 2
            if length < 4 or length % 4 or pos + length > len(raw):
                _reject('HASHLESS_RECORD_FRAMING')
            rows.append(raw[pos:pos + length])
            pos += length
    if len(rows) != len(decoded) or len(rows) != end - first:
        _reject('TPI_RECORD_COUNT_MISMATCH')
    for i, (row, record) in enumerate(zip(rows, decoded)):
        if (record.index != first + i or record.kind != struct.unpack_from('<H', row, 2)[0]
                or record.payload != row[4:]):
            _reject('TPI_DECODED_RECORD_MISMATCH')
    return EditTpi(raw, hs, hashes, tuple(rows), block_starts)
