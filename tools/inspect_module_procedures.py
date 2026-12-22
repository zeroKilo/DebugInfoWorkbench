"""Audit indexed module procedure references in a pinned compiler PDB.

This developer command reads a narrow Clang/LLD layout. It never writes a
candidate or authorizes a module edit. All offsets are stream-relative unless
explicitly identified as a section offset.
"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workbench import codeview, gsi_producer_audit as gsi, indexed_tpi
from workbench import module_symbols as modules, procedures, psi_producer_audit
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_budget import _budget, _check_stream_budget
from workbench.pdb_edit_stream_roles import _protected_roles
from workbench.util import file_sha256

KINDS = {modules.S_PROCREF: procedures.S_GPROC32, modules.S_LPROCREF: procedures.S_LPROC32}

def _require(condition, code):
    if not condition:
        raise PdbError('MODULE_AUDIT_' + code)

def _sha(data):
    return sha256(data).hexdigest()

def _stream_roles(db, descriptors):
    meta = db.dbi()
    sid, gid, pid = (meta[k] for k in ('symbol_stream', 'global_stream', 'public_stream'))
    roles = _protected_roles(db)
    other = roles['DEBUG_STREAM_ALIAS'] | roles['TYPE_HASH_STREAM_ALIAS']
    streams = [sid, gid, pid] + [m.stream for m, _, _ in descriptors]
    _require(len(set(streams)) == len(streams) and not other.intersection(streams)
             and all(5 <= i < len(db.msf.streams) and i != 0xffff
                     and db.msf.stream_size(i) is not None for i in streams), 'STREAM_ROLE')
    return sid, gid, pid

def _contributions(dbi, module_count, limit):
    # S_PROCREF uses one-based imod. Section contributions use DBI ordinals.
    mod_bytes, size = struct.unpack_from('<II', dbi, 24)
    start = 64 + mod_bytes
    _require(size >= 4 and (size - 4) % 28 == 0 and (size - 4) // 28 <= limit
             and struct.unpack_from('<I', dbi, start)[0] == 0xf12eba2d, 'CONTRIBUTION_FORMAT')
    by_section = defaultdict(list)
    for pos in range(start + 4, start + size, 28):
        section, off, length, flags, mod = struct.unpack_from('<H2xiiIH', dbi, pos)
        _require(mod < module_count and off >= 0 and length >= 0, 'CONTRIBUTION_DESCRIPTOR')
        if length and flags & 0x20000000:
            _require(section > 0, 'CONTRIBUTION_SECTION')
            by_section[section].append((off, off + length, mod, pos))
    for rows in by_section.values():
        rows.sort()
        _require(all(a[1] <= b[0] for a, b in zip(rows, rows[1:])), 'AMBIGUOUS_CONTRIBUTION')
    return by_section

def _owner(owners, section, offset, length, ordinal):
    rows = owners.get(section, ())
    index = bisect_right(rows, offset, key=lambda row: row[0]) - 1
    _require(index >= 0 and rows[index][2] == ordinal and offset + length <= rows[index][1],
             'CODE_OUTSIDE_MODULE_CONTRIBUTION')
    return rows[index][3]

def _line_ranges(raw, mod, c11, c13, limit, global_starts):
    pos = mod.symbol_bytes
    stop = pos + c13
    # MSVC writes a non-empty global-refs substream: a u32 byte length followed
    # by that many record offsets into the global symbol stream. Clang/LLD
    # fixtures have a zero-length one.
    _require(c11 == 0 and stop + 4 <= len(raw), 'MODULE_LAYOUT')
    refs_size = struct.unpack_from('<I', raw, stop)[0]
    _require(stop + 4 + refs_size == len(raw) and refs_size % 4 == 0, 'MODULE_LAYOUT')
    for offset in struct.unpack_from('<%dI' % (refs_size // 4), raw, stop + 4):
        _require(offset in global_starts, 'MODULE_LAYOUT')
    ranges = Counter()
    seen = 0
    while pos < stop:
        seen += 1
        _require(seen <= limit and pos + 8 <= stop, 'C13_HEADER')
        kind, size = struct.unpack_from('<II', raw, pos)
        pos += 8
        end = pos + size
        _require(kind in (0xf2, 0xf4, 0xf6, 0xf7, 0xf8) and end <= stop and size and size % 4 == 0, 'C13_EXTENT')
        if kind == 0xf2:  # DEBUG_S_LINES. Check ranges and the extent of each file block.
            _require(size >= 24, 'C13_LINES')
            off, section, flags, length = struct.unpack_from('<IHHI', raw, pos)
            _require(section and length and flags in (0, 1), 'C13_GEOMETRY')
            cursor = pos + 12
            while cursor < end:
                _require(cursor + 12 <= end, 'C13_BLOCK')
                _, count, extent = struct.unpack_from('<III', raw, cursor)
                _require(count and extent == 12 + count * (8 + 4 * flags)
                         and cursor + extent <= end, 'C13_BLOCK')
                cursor += extent
            ranges[(section, off, length)] += 1
        elif kind == 0xf6:  # DEBUG_S_INLINEELINES (MSVC)
            _require(size >= 4, 'C13_INLINE')
            signature = struct.unpack_from('<I', raw, pos)[0]
            if signature == 0:
                _require((size - 4) % 12 == 0, 'C13_INLINE')
            elif signature == 1:  # InlineeSourceLineEx: 12 bytes + count + count*4
                cursor = pos + 4
                while cursor < end:
                    _require(cursor + 16 <= end, 'C13_INLINE')
                    count = struct.unpack_from('<I', raw, cursor + 12)[0]
                    cursor += 16 + count * 4
                    _require(cursor <= end, 'C13_INLINE')
                _require(cursor == end, 'C13_INLINE')
            else:
                _require(False, 'C13_INLINE')
        elif kind == 0xf7:  # DEBUG_S_CROSSSCOPEIMPORTS: (scope u32, count u32, ids)
            cursor = pos
            while cursor < end:
                _require(cursor + 8 <= end, 'C13_EXTENT')
                count = struct.unpack_from('<I', raw, cursor + 4)[0]
                cursor += 8 + count * 4
                _require(cursor <= end, 'C13_EXTENT')
            _require(cursor == end, 'C13_EXTENT')
        elif kind == 0xf8:  # DEBUG_S_CROSSSCOPEEXPORTS: (local u32, global u32) pairs
            _require(size % 8 == 0, 'C13_EXTENT')
        pos = end
    return ranges

def _module_table(db, descriptors, owners, limit):
    by_position = {}
    observations = []
    remaining = limit
    global_starts = {a for a, b, kind in procedures._raw_spans(
        db.msf.read_stream(db.dbi()['symbol_stream']), 1)}
    for mod, c11, c13 in descriptors:
        raw = db.msf.read_stream(mod.stream)
        spans = Counter()
        index = modules._procedure_starts(raw, mod.symbol_bytes, modern_only=True, max_records=remaining, spans=spans)
        starts, _, count = index
        remaining -= count
        cache = {(raw, mod.symbol_bytes): index}
        lines = _line_ranges(raw, mod, c11, c13, limit, global_starts)
        for pos in sorted(starts):
            name, sec, off, length, ti, slot, kind, stop = modules._record_at(
                raw, pos, mod.symbol_bytes, scope_cache=cache)
            size = struct.unpack_from('<H', raw, pos)[0] + 2
            _require(struct.unpack_from('<I', raw, pos + 12)[0] == 0, 'PROCEDURE_NEXT')
            _require(gsi._name(raw[pos + 4:pos + size], 35) == name.encode(), 'BACKING_NAME')
            key = sec, off, length
            by_position[(mod.index, pos)] = dict(
                module_index=mod.index, module_stream=mod.stream, module_offset=pos, name=name,
                procedure_kind=kind, procedure_size=size, procedure_sha256=_sha(raw[pos:pos + size]),
                scope_end=stop, section=sec, section_offset=off, length=length, type_index=ti,
                type_field_offset=slot, c13_range_multiplicity=lines[key],
                contribution_offset=_owner(owners, sec, off, length, mod.index))
        # Read-only producer profile (MSVC): a C13 line block may be wider than
        # the procedure range (same end / enclosing), and compiler-generated
        # procedures (ctors/dtors/scalar deleting destructors) may have no line
        # block at all. A line block must still overlap a code range.
        covered = 0
        uncovered = 0
        for (sec, off, length), amount in spans.items():
            if any(s2 == sec and lo <= off and off + length <= lo + ll for s2, lo, ll in lines):
                covered += amount
            else:
                uncovered += amount
        for (sec, lo, ll) in lines:
            _require(any(s2 == sec and lo <= l2 and l2 + ll2 <= lo + ll for s2, l2, ll2 in spans),
                     'C13_PROCEDURE_RANGES')
        observations.append(dict(index=mod.index, stream=mod.stream, name=mod.name,
                                 symbol_bytes=mod.symbol_bytes, c13_bytes=c13,
                                 framed_records=count, procedures=len(starts), sha256=_sha(raw),
                                 c13_covered_ranges=covered, c13_uncovered_ranges=uncovered,
                                 c13_line_ranges=sum(lines.values())))
    return by_position, observations

def _type_map(db, limit):
    tpi = db.msf.read_stream(2)
    _require(tpi is not None and len(tpi) >= 56, 'TPI_HEADER')
    first, end = struct.unpack_from('<II', tpi, 8)
    _require(first == 0x1000 and 0 <= end - first <= limit, 'TPI_BUDGET')
    hs = struct.unpack_from('<H', tpi, 20)[0]
    _require(5 <= hs < len(db.msf.streams) and hs != 0xffff, 'TPI_HASH_STREAM')
    # Read-only: accept both the crossing layout and the observed sparse
    # first-start scheme (single_structure); no write admission is implied.
    indexed_tpi._inspect(tpi, db.msf.read_stream(hs), single_structure=True)
    return {r.index: r for r in db.tpi()['records']}

def _signature(index, types):
    if index == 0:
        return None
    decoded = procedures.decode_type(index, types, allow_function_options=True, readonly_profile=True)
    record = types[index]
    arg = struct.unpack_from('<I', record.payload, 16 if decoded.member else 8)[0]
    return dict(kind=record.kind, argument_list=arg, arity=len(decoded.parameters),
                return_type=decoded.return_type, calling_convention=decoded.call,
                procedure_payload_sha256=_sha(record.payload), arguments_payload_sha256=_sha(types[arg].payload))

def _public_state(row, choices):
    if not choices:
        return 'NO_PUBLIC'
    if len(choices) > 1:
        return 'MULTIPLE_PUBLICS'
    if choices[0].name != row['name']:
        return 'DIFFERENT_NAME'
    return 'EXACT_NAME_AND_ADDRESS'

def _link(raw, names, targets, publics, types):
    by_site = defaultdict(list)
    for public in publics:
        by_site[(public.segment, public.offset)].append(public)
    rows = []
    seen = set()
    signatures = {}
    for pos, (spelling, kind) in names.items():
        if kind not in KINDS:
            continue
        size = struct.unpack_from('<H', raw, pos)[0] + 2
        checksum, offset, imod = struct.unpack_from('<IIH', raw, pos + 4)
        _require(not checksum, 'REFERENCE_CHECKSUM')
        key = imod - 1, offset
        _require(imod > 0 and key in targets, 'REFERENCE_TARGET')
        _require(key not in seen, 'DUPLICATE_TARGET')
        seen.add(key)
        row = targets[key]
        _require(row['procedure_kind'] == KINDS[kind], 'REFERENCE_KIND')
        _require(spelling == row['name'].encode('utf-8'), 'REFERENCE_NAME')
        choices = by_site.get((row['section'], row['section_offset']), ())
        ti = row['type_index']
        if ti not in signatures:
            signatures[ti] = _signature(ti, types)
        rows.append(dict(row, reference_kind=kind, reference_offset=pos, reference_size=size,
                         reference_sha256=_sha(raw[pos:pos + size]), raw_imod=imod,
                         signature=signatures[ti], public_status=_public_state(row, choices),
                         public_count=len(choices)))
    _require(rows and len(seen) == len(targets), 'INCOMPLETE_PROCEDURE_COVERAGE')
    return rows

def inspect(path, expected_source_sha256, *, max_records=200000, max_report_entries=1024):
    """Return bounded physical evidence. Every reference counts even if rows are omitted."""
    path = Path(path)
    budget = _budget()
    _require(type(max_records) is int and 1 <= max_records <= 1000000
             and type(max_report_entries) is int and 1 <= max_report_entries <= 100000, 'BUDGET')
    _require(path.stat().st_size <= budget.source_bytes, 'SOURCE_BYTES')
    _require(type(expected_source_sha256) is str and re.fullmatch('[a-f0-9]{64}', expected_source_sha256)
             and file_sha256(path) == expected_source_sha256, 'SOURCE_PIN')
    with PDB(path) as db:
        _check_stream_budget(db.msf, budget, lambda reason: _require(False, reason))
        dbi = db.msf.read_stream(3)
        _require(dbi is not None and len(dbi) >= 64, 'DBI')
        machine = struct.unpack_from('<H', dbi, 58)[0]
        _require(machine in (0x14c, 0x8664), 'MACHINE')
        descriptors = modules._descriptors(db)
        sid, gid, pid = _stream_roles(db, descriptors)
        raw = db.msf.read_stream(sid)
        codeview.count_symbols(raw, max_symbols=max_records, max_publics=max_records)
        names, _, _, _ = gsi._symbol_names(raw, max_records, local_refs=True)
        index = db.msf.read_stream(gid)
        try:
            entries, _ = gsi._inspect_gsi(index, names, max_records, canonical=True)
        except PdbError:
            entries, _ = gsi._inspect_gsi(index, names, max_records, canonical=False)
        psi = psi_producer_audit.inspect(db, max_symbols=max_records, max_publics=max_records)
        owners = _contributions(dbi, len(descriptors), max_records)
        targets, observations = _module_table(db, descriptors, owners, max_records)
        types = _type_map(db, min(max_records, budget.tpi_records))
        rows = _link(raw, names, targets, db.publics(), types)
    _require(file_sha256(path) == expected_source_sha256, 'SOURCE_DRIFT')
    local = sum(r['reference_kind'] == modules.S_LPROCREF for r in rows)
    return dict(schema='workbench.module_procedure_audit.v1', read_only=True, write_authorized=False,
                native_abi_certified=False, source_sha256=expected_source_sha256,
                architecture='x86' if machine == 0x14c else 'x64', modules=observations,
                dbi_sha256=_sha(dbi), symbol_stream=sid, symbol_sha256=_sha(raw),
                gsi_stream=gid, gsi_sha256=_sha(index), gsi_entries=entries,
                psi_stream=pid, psi_sha256=psi['psi_sha256'], public_records=psi['public_symbols'],
                reference_count=len(rows), local_references=local, global_references=len(rows)-local,
                typed_references=sum(bool(r['type_index']) for r in rows),
                public_matches=dict(Counter(r['public_status'] for r in rows)),
                entries=rows[:max_report_entries], entries_omitted=max(0, len(rows)-max_report_entries))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdb', type=Path)
    parser.add_argument('--sha256', required=True, help='Pinned lower-case source SHA-256')
    parser.add_argument('--max-records', type=int, default=200000)
    parser.add_argument('--max-report-entries', type=int, default=1024)
    args = parser.parse_args()
    try:
        report = inspect(args.pdb, args.sha256, max_records=args.max_records,
                         max_report_entries=args.max_report_entries)
    except (OSError, PdbError) as exc:
        parser.exit(2, f'Module inspection held ({exc})\n')
    print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
