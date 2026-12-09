"""Source-pinned, read-only PE file / separately declared RAM reservation audit.

Only caller-supplied intervals count as occupied. Nothing in this module infers
free code caves, a runtime memory map, or permission to modify a PE/process.
"""
from pathlib import Path
import re

from .errors import WorkbenchError
from .pe_allowed_changes import _map_interval, _integer
from .pe_image import _sha256
from .pe import PE

_NAME = re.compile(r'[A-Za-z][A-Za-z0-9_.:-]{0,95}\Z')
_DIGEST = re.compile(r'[0-9a-f]{64}\Z')
_FIELDS = {'name', 'namespace', 'coordinate', 'start', 'size', 'provenance'}


def _normalize(pe, entries, kind, max_intervals, max_interval_bytes, known_names):
    if not isinstance(entries, (tuple, list)) or len(entries) > max_intervals:
        raise WorkbenchError('%s must be a bounded collection of intervals' % kind)
    result = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != _FIELDS:
            raise WorkbenchError('%s entry requires exactly name/namespace/coordinate/start/size/provenance' % kind)
        name, namespace, coord = entry['name'], entry['namespace'], entry['coordinate']
        if not isinstance(name, str) or not _NAME.fullmatch(name):
            raise WorkbenchError('Reservation name must be unique and ASCII identifier-like')
        if name in known_names:
            raise WorkbenchError('Duplicate interval name: ' + name)
        known_names.add(name)
        provenance = entry['provenance']
        if not isinstance(provenance, str) or not 4 <= len(provenance) <= 1024 or not provenance.strip():
            raise WorkbenchError('Every interval requires bounded external provenance')
        start = _integer(entry['start'], 'interval start', maximum=(1 << 64) - 1)
        size = _integer(entry['size'], 'interval size', minimum=1, maximum=max_interval_bytes)
        if start + size > (1 << 64):
            raise WorkbenchError('Interval exceeds 64-bit address space')
        if namespace == 'pe_file':
            if coord not in ('rva', 'va', 'file_offset'):
                raise WorkbenchError('PE file interval coordinate must be rva, va or file_offset')
            offset = _map_interval(pe, coord, start, size)
            normal = {'coordinate': 'file_offset', 'start': offset, 'end_exclusive': offset + size}
        elif namespace == 'ram_stub':
            if coord != 'va':
                raise WorkbenchError('RAM stub intervals require a caller-evidenced VA')
            normal = {'coordinate': 'ram_va', 'start': start, 'end_exclusive': start + size}
        else:
            raise WorkbenchError('Unsupported interval namespace')
        result.append({'kind': kind, 'name': name, 'namespace': namespace,
                       'coordinate': coord, 'start': start, 'size': size,
                       'provenance': provenance, 'normalized': normal})
    return sorted(result, key=lambda d: (d['namespace'], d['normalized']['start'], d['name']))


def _overlap(a, b):
    if a['namespace'] != b['namespace']:
        return None
    x, y = a['normalized'], b['normalized']
    lo, hi = max(x['start'], y['start']), min(x['end_exclusive'], y['end_exclusive'])
    if lo >= hi:
        return None
    return lo, hi


def audit_reserved_ranges(source, *, expected_source_sha256, reservations,
                          occupied, candidates, max_intervals=1024,
                          max_interval_bytes=16 << 20, max_report_collisions=256):
    """Check named candidate ranges against caller-declared occupied/reserved ranges.

    File-backed PE ranges normalize to unique physical offsets; RAM stub ranges
    live in an *independent* VA namespace with no assertion about live mapping.
    A collision yields status='collision', never a write authorization. Unknown
    occupancy is unobserved, never automatically considered available.
    """
    _integer(max_intervals, 'max_intervals', minimum=1, maximum=4096)
    _integer(max_interval_bytes, 'max_interval_bytes', minimum=1, maximum=1 << 28)
    _integer(max_report_collisions, 'max_report_collisions', minimum=0, maximum=100000)
    if not isinstance(expected_source_sha256, str) or not _DIGEST.fullmatch(expected_source_sha256):
        raise WorkbenchError('Expected original PE SHA-256 must be lowercase hexadecimal')
    pe = source if isinstance(source, PE) else PE(source)
    pe._require_amd64()
    actual = _sha256(pe.path)
    if actual != expected_source_sha256:
        raise WorkbenchError('Source PE SHA-256 pin does not match')
    named = set()
    reserved = _normalize(pe, reservations, 'reservation', max_intervals, max_interval_bytes, named)
    used = _normalize(pe, occupied, 'occupied', max_intervals, max_interval_bytes, named)
    proposed = _normalize(pe, candidates, 'candidate', max_intervals, max_interval_bytes, named)
    if len(reserved) + len(used) + len(proposed) > max_intervals:
        raise WorkbenchError('Total reservation inventory limit exceeded')
    blockers = sorted(reserved + used, key=lambda r: (r['namespace'], r['normalized']['start'], r['name']))
    conflicts = []
    count = 0
    counts = {'candidate_vs_reservation': 0, 'candidate_vs_occupied': 0,
              'candidate_vs_candidate': 0}

    def record(left, right, overlap, cls):
        nonlocal count
        count += 1
        counts[cls] += 1
        if len(conflicts) < max_report_collisions:
            lo, hi = overlap
            conflicts.append({'candidate': left['name'], 'other': right['name'],
                              'other_kind': right['kind'], 'namespace': left['namespace'],
                              'normalized_coordinate': left['normalized']['coordinate'],
                              'start': lo, 'end_exclusive': hi, 'size': hi - lo,
                              'classification': cls})

    # Bounded original occupancy and candidate inventory, sorted for stable output.
    for idx, candidate in enumerate(proposed):
        for blocker in blockers:
            if blocker['namespace'] != candidate['namespace']:
                continue
            overlap = _overlap(candidate, blocker)
            if overlap is not None:
                record(candidate, blocker, overlap, 'candidate_vs_' + blocker['kind'])
        for other in proposed[idx + 1:]:
            overlap = _overlap(candidate, other)
            if overlap is not None:
                record(candidate, other, overlap, 'candidate_vs_candidate')
    conflicts.sort(key=lambda c: (c['namespace'], c['start'], c['candidate'], c['other']))
    return {'status': 'collision' if count else 'pass',
            'source_sha256': actual, 'source_file_size': pe.file_size,
            'counts': {'reservations': len(reserved), 'occupied': len(used),
                       'candidates': len(proposed), 'collisions': count, **counts},
            'reservations': reserved, 'occupied': used, 'candidates': proposed,
            'collisions': conflicts, 'omitted_collisions': count - len(conflicts),
            'read_only': True, 'write_authorized': False,
            'free_space_inferred': False, 'live_ram_map_verified': False,
            'complete_occupancy_certified': False}
