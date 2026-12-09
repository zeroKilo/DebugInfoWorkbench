"""Read-only, byte-exact whole-disk PE allowlist verification.

Never normalizes relocations or interprets unspecified differences as safe.
Every accepted changed byte belongs to a source-pinned, exact pre/post-image
interval with a unique mapping in both original PE files.
"""
from bisect import bisect_right
import hashlib
from pathlib import Path
from .errors import WorkbenchError
from .pe import PE
from .pe_image import _sha256

_MAX_FILE = 1 << 31
_MAX_ALLOWED = 16 << 20


def _integer(v, name, *, minimum=0, maximum=_MAX_FILE):
    if isinstance(v, bool) or not isinstance(v, int) or not minimum <= v <= maximum:
        raise WorkbenchError('%s must be an integer in [%d, %d]' % (name, minimum, maximum))
    return v


def _hex_bytes(value, size, label):
    if not isinstance(value, str) or len(value) != size * 2 or any(c not in '0123456789abcdefABCDEF' for c in value):
        raise WorkbenchError('%s must contain exactly %d hexadecimal bytes' % (label, size))
    return bytes.fromhex(value)


def _raw_file_alias_check(obj, start, size):
    """A file-offset declaration may include overlays/gaps, not raw-file aliases."""
    end = start + size
    spans = [(0, min(obj.file_size, obj.size_of_headers), '<headers>')]
    for s in obj.sections:
        if s['raw_size']:
            spans.append((s['offset'], s['offset'] + s['raw_size'], s['name']))
    cuts = {start, end}
    for lo, hi, _ in spans:
        if start < lo < end:cuts.add(lo)
        if start < hi < end:cuts.add(hi)
    cuts = sorted(cuts)
    for lo, hi in zip(cuts, cuts[1:]):
        if sum(a <= lo < b for a, b, _ in spans) > 1:
            raise WorkbenchError('Ambiguous PE raw-file alias at file offset 0x%x' % lo)
    return True


def _map_interval(obj, coord, start, size):
    if coord == 'file_offset':
        if start + size > obj.file_size:
            raise WorkbenchError('Allowlist file interval crosses EOF')
        _raw_file_alias_check(obj, start, size)
        return start
    rva = start if coord == 'rva' else start - obj.image_base
    if rva < 0 or rva >= (1 << 32) or rva + size > (1 << 32):
        raise WorkbenchError('Allowlist %s interval outside image address space' % coord)
    runs = list(obj.iter_rva_runs(rva, size, view='raw'))
    if not runs or any(r['status'] != 'file_backed' for r in runs):
        raise WorkbenchError('Allowlist %s interval is not uniquely file-backed' % coord)
    first = runs[0]['file_offset']
    pos = first
    for run in runs:
        if run['file_offset'] != pos:
            raise WorkbenchError('Allowlist %s interval is not physically contiguous' % coord)
        pos += run['size']
    _raw_file_alias_check(obj, first, size)
    return first


def _prepare_regions(original, candidate, allowed, max_regions, max_allowed_bytes):
    if not isinstance(allowed, (list, tuple)):
        raise WorkbenchError('Allowed intervals must be an ordered collection')
    if len(allowed) > max_regions:
        raise WorkbenchError('Allowlist region limit exceeded')
    result = []
    total = 0
    for n, item in enumerate(allowed):
        if not isinstance(item, dict) or set(item) != {'coordinate', 'start', 'size', 'before_hex', 'after_hex'}:
            raise WorkbenchError('Allowlist entry must have exact coordinate/start/size/before_hex/after_hex fields')
        coord = item['coordinate']
        if coord not in ('file_offset', 'rva', 'va'):
            raise WorkbenchError('Unsupported allowlist coordinate system')
        start = _integer(item['start'], 'allowlist start', maximum=(1 << 64)-1)
        size = _integer(item['size'], 'allowlist size', minimum=1, maximum=max_allowed_bytes)
        total += size
        if total > max_allowed_bytes:
            raise WorkbenchError('Total allowlist byte budget exceeded')
        if coord == 'va' and original.image_base != candidate.image_base:
            raise WorkbenchError('VA allowlist needs equal original/candidate image bases; use RVA instead')
        source_offset = _map_interval(original, coord, start, size)
        target_offset = _map_interval(candidate, coord, start, size)
        if source_offset != target_offset:
            raise WorkbenchError('Allowlist interval maps to different physical file offsets')
        before = _hex_bytes(item['before_hex'], size, 'before_hex')
        after = _hex_bytes(item['after_hex'], size, 'after_hex')
        result.append({'index': n, 'coordinate': coord, 'start': start, 'size': size,
                       'file_offset': source_offset, 'before': before, 'after': after})
    result.sort(key=lambda x: (x['file_offset'], x['index']))
    for a, b in zip(result, result[1:]):
        if b['file_offset'] < a['file_offset'] + a['size']:
            raise WorkbenchError('Overlapping/aliased PE allowlist intervals')
    return result


def audit_allowed_changes(original, candidate, *, allowed, expected_source_sha256,
                          expected_candidate_sha256=None, chunk_size=1 << 16,
                          max_regions=1024, max_allowed_bytes=_MAX_ALLOWED,
                          max_file_bytes=_MAX_FILE, max_report_runs=256):
    """Audit all physical file bytes, including headers, gaps, and overlays.

    `allowed` entries must specify coordinate ('file_offset', 'rva', 'va'),
    start, size and byte-exact `before_hex`/`after_hex`. A changed byte is
    accepted only if the entire containing interval matches those pre/post
    images. No mutation, relocation normalization or inferred writer approval.
    Both PE files must have identical length; file extensions/truncations HOLD.
    """
    _integer(chunk_size, 'chunk_size', minimum=1, maximum=1 << 20)
    _integer(max_regions, 'max_regions', minimum=1, maximum=100000)
    _integer(max_allowed_bytes, 'max_allowed_bytes', minimum=1, maximum=1 << 28)
    _integer(max_file_bytes, 'max_file_bytes', minimum=1, maximum=1 << 40)
    _integer(max_report_runs, 'max_report_runs', minimum=0, maximum=100000)
    if not isinstance(expected_source_sha256, str) or len(expected_source_sha256) != 64 or any(c not in '0123456789abcdef' for c in expected_source_sha256):
        raise WorkbenchError('Expected source SHA-256 must be a lowercase 64-character hex digest')
    if expected_candidate_sha256 is not None and (not isinstance(expected_candidate_sha256, str) or len(expected_candidate_sha256) != 64 or any(c not in '0123456789abcdef' for c in expected_candidate_sha256)):
        raise WorkbenchError('Invalid candidate SHA-256 pin')
    original = original if isinstance(original, PE) else PE(original)
    candidate = candidate if isinstance(candidate, PE) else PE(candidate)
    original._require_amd64(); candidate._require_amd64()
    if original.file_size != candidate.file_size:
        raise WorkbenchError('Whole-file PE audit requires equal file lengths; extension/truncation held')
    if original.file_size > max_file_bytes:
        raise WorkbenchError('Whole-file PE audit file budget exceeded')
    source_sha = _sha256(original.path)
    candidate_sha = _sha256(candidate.path)
    if source_sha != expected_source_sha256:
        raise WorkbenchError('Original PE SHA-256 pin does not match')
    if expected_candidate_sha256 is not None and candidate_sha != expected_candidate_sha256:
        raise WorkbenchError('Candidate PE SHA-256 pin does not match')
    regions = _prepare_regions(original, candidate, allowed, max_regions, max_allowed_bytes)
    # Byte-exact pins check *all* declared bytes, including unchanged bytes.
    pin_errors = []
    with original.path.open('rb') as f, candidate.path.open('rb') as g:
        for region in regions:
            offset = region['file_offset']; size = region['size']
            f.seek(offset); g.seek(offset)
            actual_before = f.read(size); actual_after = g.read(size)
            for label, actual, expected in (('preimage_mismatch', actual_before, region['before']),
                                            ('afterimage_mismatch', actual_after, region['after'])):
                if actual != expected:
                    first = next((i for i, (a, b) in enumerate(zip(actual, expected)) if a != b), min(len(actual), len(expected)))
                    pin_errors.append({'reason': label, 'file_offset': offset + first, 'region_index': region['index']})
    starts = [x['file_offset'] for x in regions]
    counts = {'equal': 0, 'allowed_changed': 0, 'outside_changed': 0}
    runs = []
    region_counts = {r['index']: 0 for r in regions}
    omitted = 0
    first_outside = None

    def emit(kind, offset, length, region_index=None):
        nonlocal omitted, first_outside
        if length <= 0:return
        counts[kind] += length
        if kind == 'allowed_changed':region_counts[region_index] += length
        if kind == 'outside_changed' and (first_outside is None or offset < first_outside):
            first_outside = offset
        if kind == 'equal':return
        if runs and runs[-1]['kind'] == kind and runs[-1]['file_offset'] + runs[-1]['size'] == offset and runs[-1].get('region_index') == region_index:
            runs[-1]['size'] += length
        elif len(runs) < max_report_runs:
            entry = {'kind': kind, 'file_offset': offset, 'size': length}
            if region_index is not None:entry['region_index'] = region_index
            runs.append(entry)
        else:omitted += 1

    def account_changed(lo, hi):
        pos = lo
        while pos < hi:
            index = bisect_right(starts, pos) - 1
            region = regions[index] if index >= 0 else None
            if region and pos < region['file_offset'] + region['size']:
                stop = min(hi, region['file_offset'] + region['size'])
                emit('allowed_changed', pos, stop - pos, region['index'])
            else:
                next_start = regions[index+1]['file_offset'] if index+1 < len(regions) else hi
                stop = min(hi, next_start)
                emit('outside_changed', pos, stop - pos)
            pos = stop

    with original.path.open('rb') as f, candidate.path.open('rb') as g:
        pos = 0
        while pos < original.file_size:
            length = min(chunk_size, original.file_size - pos)
            a = f.read(length); b = g.read(length)
            if len(a) != length or len(b) != length:
                raise WorkbenchError('Source or candidate PE changed during read')
            if a == b:
                counts['equal'] += length
            else:
                i = 0
                while i < length:
                    changed = a[i] != b[i]
                    j = i + 1
                    while j < length and (a[j] != b[j]) == changed:
                        j += 1
                    if changed:account_changed(pos + i, pos + j)
                    else:counts['equal'] += j - i
                    i = j
            pos += length
    if sum(counts.values()) != original.file_size:
        raise WorkbenchError('Whole-file PE count conservation failed')
    issues = list(pin_errors)
    if first_outside is not None:
        issues.append({'reason': 'change_outside_allowlist', 'file_offset': first_outside})
    issues.sort(key=lambda i: (i['file_offset'], i['reason']))
    # Source pin checked before and after inspection to reject concurrent edits.
    if _sha256(original.path) != source_sha or _sha256(candidate.path) != candidate_sha:
        raise WorkbenchError('Original/candidate changed during whole-file audit')
    return {
        'status': 'pass' if not issues else 'rejected',
        'read_only': True, 'write_authorized': False,
        'source_sha256': source_sha, 'candidate_sha256': candidate_sha,
        'file_size': original.file_size, 'counts': counts,
        'allowed_intervals': [{'index':r['index'], 'coordinate':r['coordinate'],
                               'start':r['start'], 'size':r['size'], 'file_offset':r['file_offset'],
                               'changed_bytes': region_counts[r['index']]
                               } for r in regions],
        'issues': issues, 'first_failure_offset': issues[0]['file_offset'] if issues else None,
        'change_runs': runs, 'omitted_change_runs': omitted,
        'scope': 'entire_disk_file_including_headers_padding_overlay',
        'same_file_size_required': True,
    }
