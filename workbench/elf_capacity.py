"""Explicit higher-capacity ELF metadata admission, not a new DWARF format.

File limits and collection limits are separate. The legacy loader remains
unchanged; callers select this loader only for recovered/reconstructed inputs.
"""
import hashlib
import json
from pathlib import Path

RECOVERED_SCHEMA = 'workbench.elf_recovered_symbols.v2'
RECOVERED_PROFILE = 'elf32_arm_eabi5_link_time_symbols_large'
MAX_RECOVERED_LARGE = 262144
MAX_METADATA_LARGE = 256 * 1024 * 1024


def is_large(symbols):
    return isinstance(symbols, dict) and (symbols.get('schema'), symbols.get('profile')) == (RECOVERED_SCHEMA, RECOVERED_PROFILE)


def load(path, *, reconstructed=False):
    from .elf_dwarf_metadata import MAX_METADATA, DwarfMetadataError, _object_no_duplicates
    path = Path(path)
    if path.stat().st_size > MAX_METADATA_LARGE:
        raise DwarfMetadataError('DWARF_R02_METADATA_TOO_LARGE')
    # Bound the read itself too, not simply the preceding stat result.
    with path.open('rb') as f:
        raw = f.read(MAX_METADATA_LARGE + 1)
    if len(raw) > MAX_METADATA_LARGE:
        raise DwarfMetadataError('DWARF_R02_METADATA_TOO_LARGE')
    size = len(raw)
    try:
        doc = json.loads(raw.decode('utf-8'), object_pairs_hook=_object_no_duplicates,
                         parse_constant=lambda v: (_ for _ in ()).throw(
                             DwarfMetadataError('DWARF_R02_NONFINITE_NUMBER: ' + v)))
    except (UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        if isinstance(exc, DwarfMetadataError): raise
        raise DwarfMetadataError('DWARF_R02_INVALID_JSON: ' + str(exc)) from exc
    symbols = doc.get('symbols') if reconstructed and isinstance(doc, dict) else doc
    if size > MAX_METADATA and not is_large(symbols):
        raise DwarfMetadataError('DWARF_R02_METADATA_TOO_LARGE')
    return doc


def canonical_digest(doc):
    """Hash byte-for-byte the old canonical encoding without a full JSON copy."""
    enc = json.JSONEncoder(sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    h = hashlib.sha256(); parts = []; size = 0
    for chunk in enc.iterencode(doc):
        parts.append(chunk); size += len(chunk)
        if size >= 65536:
            h.update(''.join(parts).encode('utf-8', 'strict')); parts.clear(); size = 0
    if parts: h.update(''.join(parts).encode('utf-8', 'strict'))
    return h.hexdigest()


def _admitted_catalog_digest(doc):
    """Canonical digest of an admitted reconstructed catalog, with bounded row encoding.

    Only the already-admitted recovered-symbol rows use the C JSON encoder.
    These have bounded names/evidence and fixed scalar fields. Other values
    (including potentially large type/function rows) retain streaming encoding.
    The ordinary canonical_digest remains the general-purpose reference path.
    """
    if type(doc) is not dict:
        return canonical_digest(doc)
    symbols = doc.get('symbols')
    if (type(symbols) is not dict or
            type(symbols.get('recovered')) is not list or
            any(type(k) is not str for k in doc) or
            any(type(k) is not str for k in symbols)):
        return canonical_digest(doc)
    enc = json.JSONEncoder(sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)

    def mapping(value, emit_value):
        yield '{'
        for i, key in enumerate(sorted(value)):
            if i: yield ','
            yield enc.encode(key)
            yield ':'
            yield from emit_value(key, value[key])
        yield '}'

    def symbol_value(key, value):
        if key != 'recovered':
            yield from enc.iterencode(value)
            return
        yield '['
        for i, row in enumerate(value):
            if i: yield ','
            yield enc.encode(row)
        yield ']'

    def root_value(key, value):
        if key == 'symbols':
            yield from mapping(value, symbol_value)
        else:
            yield from enc.iterencode(value)

    try:
        h = hashlib.sha256(); parts = []; size = 0
        for chunk in mapping(doc, root_value):
            parts.append(chunk); size += len(chunk)
            if size >= 65536:
                h.update(''.join(parts).encode('utf-8', 'strict')); parts.clear(); size = 0
        if parts: h.update(''.join(parts).encode('utf-8', 'strict'))
        return h.hexdigest()
    except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        # Retain the original error semantics for non-JSON Python objects.
        return canonical_digest(doc)
