"""Offline, read-only direct PE/PDB section-relative address validation.

This is address arithmetic, not loader, relocation or symbol certification.
No writer is called. Unsupported address layouts fail closed.
"""
from collections import Counter
import struct
import re
from pathlib import Path

from . import codeview, module_symbols
from ._pdb_model.source_geometry import pe_identity
from .errors import PdbError
from .pdb import PDB
from .pe import PE
from .pe_target_profile import for_pe
from .util import file_sha256

_PROC = {0x110f, 0x1110, 0x1146, 0x1147}  # ordinary and ID procedures
_DATA = {0x110c, 0x110d}  # LDATA32 / GDATA32 (not TLS)


def _require(ok, reason):
    if not ok:
        raise PdbError('ASLR_' + reason)

def _extent(s):
    return max(s['virtual_size'], s['raw_size'])

def _geometry(pe):
    """Reject ambiguous virtual/raw geometry before interpreting any symbols."""
    _require(0 < pe.size_of_headers <= pe.file_size and
             pe.size_of_headers <= pe.size_of_image < 1 << 32 and
             0 < len(pe.sections) <= 0xffff and
             pe.section_table_offset + 40 * len(pe.sections) <= pe.size_of_headers,
             'PE_HEADER_GEOMETRY')
    mapped, raw = [], []
    for s in pe.sections:
        size = _extent(s)
        _require(size > 0 and pe.size_of_headers <= s['rva'] and
                 s['rva'] + size <= pe.size_of_image, 'PE_SECTION_GEOMETRY')
        mapped.append((s['rva'], s['rva'] + size))
        if s['raw_size']:
            _require(pe.size_of_headers <= s['offset'] and
                     s['offset'] + s['raw_size'] <= pe.file_size, 'PE_RAW_GEOMETRY')
            raw.append((s['offset'], s['offset'] + s['raw_size']))
    for ranges in (mapped, raw):
        ranges.sort()
        _require(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])),
                 'OVERLAPPING_PE_SECTIONS')

def _pe_debug(pe):
    """Hold PE-side OMAP, and bound the whole debug-directory interval."""
    if len(pe.data_directories) <= 6:
        return
    d = pe.data_directories[6]
    rva, size = d['rva'], d['size']
    if not (rva or size):
        return
    _require(rva and size and size % 28 == 0 and size <= 28 * 64,
             'PE_DEBUG_DIRECTORY_GEOMETRY')
    _require(any(s['rva'] <= rva and rva + size <= s['rva'] + s['raw_size']
                 for s in pe.sections), 'PE_DEBUG_DIRECTORY_GEOMETRY')
    with pe.path.open('rb') as f:
        f.seek(pe.rva_to_offset(rva))
        data = f.read(size)
    _require(len(data) == size, 'PE_DEBUG_DIRECTORY_GEOMETRY')
    for row in struct.iter_unpack('<IIHHIIII', data):
        _require(row[4] not in (7, 8), 'UNSUPPORTED_PE_OMAP')
        if row[4] == 2:
            n, a, off = row[5:]
            _require(any(s['rva'] <= a and a+n <= s['rva']+s['raw_size'] and
                         off == s['offset'] + a-s['rva'] for s in pe.sections),
                     'PE_CODEVIEW_GEOMETRY')

def _direct_map(pe, db):
    return _section_map(pe, db, inventory=False)

def _section_map(pe, db, *, inventory):
    """Validate DBI geometry and the PE/PDB section map.

    The 24-byte, 12-slot optional debug header layout is validated identically
    in inventory and strict modes; the `inventory` profile no longer widens
    admission. Slot roles, remap slots, referenced streams, the section-header
    stream, the absolute descriptor and per-section descriptors are all checked
    before any coordinate is converted.
    """
    d = db.msf.read_stream(3)
    _require(d is not None and len(d) >= 64, 'DBI_HEADER')
    info = db.dbi()
    _require(struct.unpack_from('<H', d, 58)[0] == pe.machine, 'DBI_MACHINE_MISMATCH')
    sizes = struct.unpack_from('<8i', d, 24)
    _require(all(n >= 0 for n in sizes) and 64 + sum(sizes) == len(d), 'DBI_GEOMETRY')
    debug_at = 64 + sum(sizes[:6]) + sizes[7]
    extended = sizes[6] == 24
    _require(extended or (sizes[6] % 2 == 0 and 12 <= sizes[6] <= 22),
             'UNSUPPORTED_DBI_DEBUG_HEADER')
    slots = [x[0] for x in struct.iter_unpack('<H', d[debug_at:])]
    for i in (3, 4, 10):  # OMAP to/from source and original section headers
        _require(i >= len(slots) or slots[i] == 0xffff, 'UNSUPPORTED_DBI_REMAP')
    if extended:
        # The twelfth slot (index 11) has no assigned meaning here; it must
        # stay unused. Never follow it.
        present = [i for i, sid in enumerate(slots) if sid != 0xffff]
        expected = {0x14c: [0,5,9], 0x8664: [5]}
        _require(present == expected.get(pe.machine), 'UNSUPPORTED_DBI_DEBUG_ROLES')
        refs = {slots[i] for i in present}
        _require(len(refs) == len(present) and
                 all(5 <= i < len(db.msf.streams) and db.msf.stream_size(i) is not None
                     for i in refs), 'DBI_DEBUG_STREAM_REFERENCE')
        # Debug-header roles must not alias owned streams (modules, DBI
        # global/public/symbol streams or TPI/IPI hash/aux references).
        taken = {m.stream for m in module_symbols.modules(db)} | {
            info[k] for k in ('global_stream','public_stream','symbol_stream')}
        for stream in (2, 4):
            if (db.msf.stream_size(stream) or 0) >= 24:
                taken.update(struct.unpack('<HH', db.msf.read_stream_range(stream, 20, 4)))
        _require(not taken.intersection(refs), 'DEBUG_STREAM_ALIAS')
    sid = slots[5]
    _require(sid != 0xffff and sid < len(db.msf.streams) and
             db.msf.stream_size(sid) == 40 * len(pe.sections), 'SECTION_HEADER_STREAM')
    _require(db.msf.read_stream(sid) == b''.join(pe.raw_section_headers),
             'PE_PDB_SECTION_HEADER_MISMATCH')
    start = 64 + sizes[0] + sizes[1]
    m = d[start:start+sizes[2]]
    _require(len(m) >= 4, 'SECTION_MAP_MISSING')
    count, logical = struct.unpack_from('<HH', m)
    n = len(pe.sections)
    _require(count == logical and count in (n, n+1) and len(m) == 4+20*count,
             'UNSUPPORTED_SECTION_MAP_COUNT')
    if extended:
        _require(count == n + 1, 'MISSING_ABSOLUTE_MAP')
    limits = []
    for i, row in enumerate(struct.iter_unpack('<HHHHHHII', m[4:]), 1):
        flags, overlay, group, frame, name, cls, offset, length = row
        if i == n+1:
            _require(row == (0x208, 0, 0, 0 if extended else i, 0xffff, 0xffff, 0, 0xffffffff),
                     'UNSUPPORTED_ABSOLUTE_MAP')
            continue
        s = pe.sections[i-1]
        # 32-bit flat-address descriptor; R/W/X flags may differ by producer.
        _require(flags & ~0x10f == 0 and flags & 0x100 and
                 overlay == group == offset == 0 and frame == i and
                 length > 0 and length in (s['virtual_size'], _extent(s)),
                 'UNSUPPORTED_SECTION_MAP_DESCRIPTOR')
        limits.append(length)
    return info, limits, extended

def _spans(raw, budget):
    # Reuse the same checked packed/aligned framing as the symbol readers.
    for alignment in (1, 4):
        try:
            result = []
            for span in codeview._symbol_framing(raw, alignment):
                if len(result) >= budget:
                    raise PdbError('ASLR_SYMBOL_RECORD_BUDGET')
                result.append(span)
            return result
        except PdbError as exc:
            if alignment == 4 or str(exc) == 'ASLR_SYMBOL_RECORD_BUDGET':
                raise

def _records(db, info, max_records, max_symbol_bytes):
    scanned = total = 0
    kinds = Counter()
    rows = []
    streams = []
    if info['symbol_stream'] != 0xffff:
        streams.append((info['symbol_stream'], None, None))
    for m in module_symbols.modules(db):
        if m.stream != 0xffff and m.symbol_bytes:
            streams.append((m.stream, m.index, m.symbol_bytes))
    _require(len({s[0] for s in streams}) == len(streams), 'ALIASED_SYMBOL_STREAMS')
    for sid, module, end in streams:
        size = db.msf.stream_size(sid)
        _require(size is not None, 'SYMBOL_STREAM_MISSING')
        n = size if end is None else end
        total += n
        _require(n <= size and total <= max_symbol_bytes, 'SYMBOL_BYTES_BUDGET')
        raw = db.msf.read_stream_range(sid, 0, n)
        start = 0
        if module is not None:
            _require(n >= 4 and raw[:4] == b'\x04\0\0\0', 'MODULE_SYMBOL_PREFIX')
            start = 4
        spans = _spans(raw[start:], max_records-scanned)
        scanned += len(spans)
        for a, b, kind in spans:
            a += start; b += start
            body = raw[a+4:b]
            kinds[kind] += 1
            length = typ = None
            if kind in _PROC:
                _require(len(body) >= 36, 'TRUNCATED_PROCEDURE')
                length = struct.unpack_from('<I', body, 12)[0]
                typ, off, seg = struct.unpack_from('<IIH', body, 24)
                family, name_at = 'procedure', 35
            elif kind in _DATA or kind == codeview.S_PUB32:
                _require(len(body) >= 11, 'TRUNCATED_ADDRESS_RECORD')
                value, off, seg = struct.unpack_from('<IIH', body)
                family, name_at = ('public' if kind == codeview.S_PUB32 else 'typed_data'), 10
                if family == 'typed_data': typ = value
            else:
                continue
            stop = body.find(b'\0', name_at)
            _require(stop >= 0, 'UNTERMINATED_SYMBOL_NAME')
            rows.append({'stream': sid, 'record_offset': a, 'module_index': module,
                         'kind': kind, 'family': family, 'name': body[name_at:stop].decode('utf-8','replace'),
                         'segment': seg, 'offset': off, 'extent': length, 'type_index': typ})
    return rows, scanned, kinds

def validate(pe_path, pdb_path, *, load_bases, expected_rvas=None,
             max_records=1000000, max_symbol_bytes=128*1024*1024,
             expected_pe_sha256=None, expected_pdb_sha256=None):
    """Return deterministic physical-record report, or raise on unsupported pair.

    expected_rvas: optional dict keyed by (stream, record_offset). Unknown
    keys and unequal RVAs fail explicitly. Data/public extents are not inferred.
    The preferred base is always included; alternates retain caller order.
    Detached PE without RSDS requires both explicit source SHA-256 pins.
    Those pins establish input identity, not original producer association.
    No result certifies a real loader, debugger, ABI or promotion.
    """
    _require(type(max_records) is int and 0 < max_records <= 2000000 and
             type(max_symbol_bytes) is int and 0 < max_symbol_bytes <= 512*1024*1024,
             'INVALID_BUDGET')
    _require(type(load_bases) in (tuple,list) and 0 < len(load_bases) <= 32,
             'INVALID_LOAD_BASES')
    expected = {} if expected_rvas is None else expected_rvas
    _require(type(expected) is dict and len(expected) <= max_records and
             all(type(k) is tuple and len(k)==2 and all(type(x) is int and x>=0 for x in k)
                 and type(v) is int and 0 <= v < 1<<32 for k,v in expected.items()),
             'INVALID_EXPECTED_RVAS')
    pe_path, pdb_path = Path(pe_path), Path(pdb_path)
    before = {'pe':file_sha256(pe_path), 'pdb':file_sha256(pdb_path)}
    for key, pin in (('pe',expected_pe_sha256),('pdb',expected_pdb_sha256)):
        if pin is not None:
            _require(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) is not None, 'INVALID_SOURCE_PIN')
            _require(pin==before[key], 'SOURCE_PIN_MISMATCH')
    try:
        pe = PE(pe_path)
        profile = for_pe(pe, allow_x86=True)
        _geometry(pe)
        _pe_debug(pe)
        identity = pe_identity(pe_path, allow_x86=True, allow_no_rsds=True)
        _require(identity['sha256'] == before['pe'], 'SOURCE_CHANGED')
        width = 8*profile.pointer_size
        bases = [pe.image_base]
        for b in load_bases:
            _require(type(b) is int and 0 <= b < 1<<width, 'ADDRESS_WIDTH_OVERFLOW')
            if b not in bases: bases.append(b)
        _require(all(0 <= b and b+pe.size_of_image <= 1<<width for b in bases),
                 'ADDRESS_WIDTH_OVERFLOW')
        with PDB(pdb_path) as db:
            dbi, limits, extended = _direct_map(pe, db)
            info = db.info(); rsds = identity['rsds']
            _require(info['age']>0 and info['age']==dbi['age'], 'PDB_DBI_AGE_MISMATCH')
            if rsds is None:
                _require(expected_pe_sha256 is not None and expected_pdb_sha256 is not None,
                         'DETACHED_PAIR_REQUIRES_BOTH_PINS')
                association = 'detached_explicit_source_pins_only'
            else:
                _require(info['guid_bytes']==rsds['guid_bytes'] and
                         info['age']==rsds['age'], 'PE_PDB_IDENTITY_MISMATCH')
                association = 'matching_rsds_guid_and_age'
            rows, scanned, kinds = _records(db, dbi, max_records, max_symbol_bytes)
        matched = set()
        counts = Counter()
        errors = 0
        held = 0
        for row in rows:
            seg, off = row['segment'], row['offset']
            key = row['stream'], row['record_offset']
            if key in expected: matched.add(key)
            issues = []
            row.update(rva=None, vas=[], backing=None, round_trip=None,
                       expected_rva=expected.get(key))
            if extended and seg in (0, len(pe.sections) + 1):
                # Extended MSVC layouts carry zero-segment and absolute-segment
                # records. Keep them outside ordinary address conversion: no
                # RVA/VA projection is attempted and they are reported as held,
                # not as failures.
                row['issues'] = []
                row['status'] = ('held_zero_segment' if seg == 0
                                 else 'held_absolute_descriptor')
                counts[row['family']] += 1
                held += 1
                continue
            if not 1 <= seg <= len(pe.sections):
                issues.append('INVALID_SECTION_INDEX')
            else:
                s = pe.sections[seg-1]
                length = row['extent']
                n = length if length is not None else 1
                if not n or off+n > limits[seg-1] or off+n > _extent(s):
                    issues.append('OFFSET_OR_EXTENT_OUT_OF_RANGE')
                else:
                    rva = s['rva'] + off
                    vals = [b+rva for b in bases]
                    raw_n = max(0, min(n, s['raw_size']-off))
                    row.update(rva=rva, vas=vals,
                               backing='file_backed' if raw_n==n else 'zero_fill' if raw_n==0 else 'file_and_zero_fill',
                               round_trip=all(va-b == rva and va-b-s['rva']==off for b,va in zip(bases,vals)))
                    if key in expected and expected[key]!=rva: issues.append('EXPECTED_RVA_MISMATCH')
            row['issues'] = issues
            row['status'] = 'invalid' if issues else 'resolved'
            counts[row['family']] += 1
            errors += bool(issues)
        missing = [list(k) for k in sorted(set(expected)-matched)]
        _require(before == {'pe':file_sha256(pe_path), 'pdb':file_sha256(pdb_path)}, 'SOURCE_CHANGED')
        if errors or missing:
            overall = 'invalid'
        elif not rows:
            overall = 'held_no_records'
        elif held:
            overall = 'resolved_with_held'
        else:
            overall = 'resolved'
        return {'schema':'workbench.aslr_address_validation.v1', 'status': overall,
                'source_sha256':before, 'identity':{'guid_bytes':info['guid_bytes'],'age':info['age'],
                                                    'association':association},
                'architecture':profile.name, 'address_width':width, 'preferred_base':pe.image_base,
                'load_bases':bases, 'section_count':len(pe.sections), 'records':rows,
                'counts':{k:counts[k] for k in ('public','procedure','typed_data')},
                'invalid_records':errors, 'held_records':held,
                'missing_expected_records':missing, 'scanned_records':scanned,
                'other_record_kinds':{str(k):v for k,v in sorted(kinds.items()) if k not in _PROC|_DATA|{codeview.S_PUB32}},
                'loader_verified':False, 'promotion_authorized':False}
    except (struct.error, IndexError) as exc:
        raise PdbError('ASLR_MALFORMED_INPUT') from exc
