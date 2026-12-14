"""Bounded maintenance-only integrity checks for the current repository manifest.

Content consistency is not a signature, provenance authentication, or native
format qualification. The original V15 manifest location is read for comparison.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path


class ReleaseIntegrityError(ValueError):
    """The repository package violates its integrity contract."""


MAX_MEMBERS = 2000
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
RELEASE_DATE = (1980, 1, 1, 0, 0, 0)
ENTRY_MODE = stat.S_IFREG | 0o644
MANIFEST = 'metadata/REPOSITORY_MANIFEST.json'
OLD_LOCATION = 'REPOSITORY_MANIFEST.json'
VERSION_PATTERN = re.compile(r'[1-9][0-9]*\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)')
SHA_PATTERN = re.compile(r'[0-9a-f]{64}')


def _fail(reason):
    raise ReleaseIntegrityError(reason)

def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + '\n').encode('utf-8')

def _strict_json(data, label):
    def distinct(items):
        obj = {}
        for key, value in items:
            if key in obj:
                _fail(f'{label}: duplicate JSON key {key!r}')
            obj[key] = value
        return obj
    try:
        return json.loads(data.decode('utf-8'), object_pairs_hook=distinct,
                          parse_constant=lambda v: _fail(f'{label}: nonfinite number {v}'))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        _fail(f'{label}: invalid JSON: {exc}')

def _safe_member(name):
    if (not isinstance(name, str) or not name or '\\' in name or ':' in name or
            any(ord(c) < 32 for c in name) or
            any(p in ('', '.', '..') or p.endswith((' ', '.')) for p in name.split('/'))):
        _fail(f'unsafe release member path: {name!r}')
    return name

def _check_names(names):
    # Detect directory spelling collisions and file/directory conflicts as well.
    paths = {}
    for name in names:
        parts = _safe_member(name).split('/')
        for i in range(1, len(parts)+1):
            part = '/'.join(parts[:i]); kind = i == len(parts)
            key = part.casefold()
            if key in paths and (paths[key] != (part, kind) or kind):
                _fail(f'duplicate or case-colliding release path: {part}')
            paths[key] = (part, kind)

def _limits(sizes):
    sizes = list(sizes)
    if len(sizes) > MAX_MEMBERS or any(s > MAX_MEMBER_BYTES for s in sizes) or sum(sizes) > MAX_TOTAL_BYTES:
        _fail('release expansion exceeds budget')

def check_release_tree(root, *, output=None):
    """Read a clean export only; caches are excluded, other extras are errors."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        _fail('source tree is not a directory')
    if output is not None:
        output = Path(output).resolve()
        if output == root or root in output.parents:
            _fail('release output must be outside the source tree')
    files = []
    for path in root.rglob('*'):
        rel = path.relative_to(root)
        if path.is_symlink():
            _fail(f'source tree symlink not permitted: {rel}')
        if '__pycache__' in rel.parts or '.pytest_cache' in rel.parts:
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            _fail(f'unexpected source tree entry: {rel}')
        files.append((rel.as_posix(), path))
    _check_names(n for n, _ in files)
    _limits(p.stat().st_size for _, p in files)
    return tuple(sorted(files))

def tree_bytes(root, *, output=None):
    blobs = {name: path.read_bytes() for name, path in check_release_tree(root, output=output)}
    _limits(map(len, blobs.values()))
    return blobs

def file_record(data):
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def _identity(blob, prefix):
    required = ('workbench/__init__.py', 'workbench.py', prefix+'VERSION_HISTORY.json', prefix+'RUNTIME_HASHES.json')
    if not all(name in blob for name in required):
        _fail('missing required release identity file')
    try:
        tree = ast.parse(blob[required[0]].decode('utf-8'))
        values = {t.id: ast.literal_eval(s.value) for s in tree.body if isinstance(s, ast.Assign)
                  for t in s.targets if isinstance(t, ast.Name) and t.id in ('__version__', 'API_VERSION')}
    except (SyntaxError, UnicodeError, ValueError, TypeError, RecursionError) as exc:
        _fail(f'invalid module identity: {exc}')
    version, api = values.get('__version__'), values.get('API_VERSION')
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version) or type(api) is not int or api != 1:
        _fail('invalid version or API identity')
    ledger = _strict_json(blob[required[2]], required[2])
    runtime = _strict_json(blob[required[3]], required[3])
    if not isinstance(ledger, dict) or ledger.get('version') != version or type(ledger.get('api_version')) is not int or ledger['api_version'] != api:
        _fail('version ledger differs from module identity')
    if not isinstance(runtime, dict) or runtime.get('version') != version:
        _fail('runtime ledger differs from module identity')
    checkpoint = ledger.get('development_checkpoint')
    if not isinstance(checkpoint, dict) or checkpoint.get('candidate_runtime_ledger') != required[3]:
        _fail('runtime ledger path differs from version ledger')
    paths = {n for n in blob if n == 'workbench.py' or n.startswith('workbench/') and n.endswith('.py')}
    expected = {n: file_record(blob[n])['sha256'] for n in paths}
    if runtime.get('source_hashes') != expected or type(runtime.get('runtime_source_count')) is not int or runtime['runtime_source_count'] != len(paths):
        _fail('runtime ledger inventory differs from actual source')
    if b'from workbench.runner import main' not in blob['workbench.py']:
        _fail('unexpected Workbench task entrypoint')
    return version, api

def verify_members(blob, *, expected_version=None):
    """Verify exact inventory and hashes from a single detached byte snapshot."""
    _check_names(blob)
    _limits(map(len, blob.values()))
    locations = [n for n in (MANIFEST, OLD_LOCATION) if n in blob]
    if len(locations) != 1:
        _fail('exactly one repository manifest required')
    name = locations[0]
    manifest = _strict_json(blob[name], name)
    if not isinstance(manifest, dict) or set(manifest) != {'development_base','files','scope','version'}:
        _fail('invalid repository manifest schema')
    if blob[name] != json_bytes(manifest):
        _fail('manifest is not canonically encoded')
    base = manifest['development_base']
    if (not isinstance(base, dict) or set(base) != {'version','archive_sha256'} or
            not isinstance(base['version'], str) or not VERSION_PATTERN.fullmatch(base['version']) or
            not isinstance(base['archive_sha256'], str) or not SHA_PATTERN.fullmatch(base['archive_sha256']) or
            not isinstance(manifest['scope'], str) or not manifest['scope']):
        _fail('invalid repository provenance declaration')
    files = manifest['files']
    if not isinstance(files, dict) or set(files) != set(blob)-{name}:
        _fail('manifest inventory differs from actual release files')
    for path, entry in files.items():
        if not isinstance(entry, dict) or type(entry.get('size')) is not int or entry != file_record(blob[path]):
            _fail(f'release content mismatch: {path}')
    version, api = _identity(blob, 'metadata/' if name == MANIFEST else '')
    if manifest['version'] != version or expected_version is not None and version != expected_version:
        _fail('unexpected release version')
    return {'status':'release_integrity_verified', 'release_version':version, 'api_version':api,
            'manifest_path':name, 'files_verified':len(files), 'expanded_bytes':sum(map(len, blob.values())),
            'native_semantics_certified':False, 'provenance_authenticated':False, 'seed_promotion_authorized':False}

def _read_archive(path, require_canonical):
    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            names = [item.filename for item in members]
            _check_names(names)
            _limits(item.file_size for item in members)
            if require_canonical and names != sorted(names):
                _fail('release member order is not canonical')
            blob = {}
            for item in members:
                mode = item.external_attr >> 16
                if item.is_dir() or stat.S_IFMT(mode) not in (0, stat.S_IFREG):
                    _fail(f'nonregular release item: {item.filename}')
                if require_canonical and (item.date_time != RELEASE_DATE or item.compress_type != zipfile.ZIP_DEFLATED or
                        item.create_system != 3 or mode != ENTRY_MODE):
                    _fail(f'noncanonical ZIP metadata: {item.filename}')
                blob[item.filename] = archive.read(item)
            return blob
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError, NotImplementedError) as exc:
        _fail(f'cannot verify release archive: {exc}')

def _verified_archive(path, *, expected_version=None, require_canonical=True):
    import io
    try:
        with Path(path).open('rb') as stream:
            data = stream.read(MAX_TOTAL_BYTES+1)
    except OSError as exc:
        _fail(f'cannot read release archive: {exc}')
    if len(data) > MAX_TOTAL_BYTES:
        _fail('release archive exceeds budget')
    blob = _read_archive(io.BytesIO(data), require_canonical)
    report = verify_members(blob, expected_version=expected_version)
    return dict(report, archive_sha256=file_record(data)['sha256']), blob

def verify_release_archive(path, *, expected_version=None, require_canonical=True):
    """Verify a current-format ZIP; its bytes are read once and hash-pinned."""
    return _verified_archive(path, expected_version=expected_version, require_canonical=require_canonical)[0]

def compare_release_provenance(parent_path, candidate_path, *, expected_changes, expected_additions,
                               expected_removals=(), required_unchanged=()):
    """Check declared source deltas, not the authenticity of either package."""
    def inventory(path):
        report, blob = _verified_archive(path)
        return report, _strict_json(blob[report['manifest_path']], 'manifest')['files']
    parent, old = inventory(parent_path); candidate, new = inventory(candidate_path)
    changes = sorted(n for n in old.keys() & new.keys() if old[n] != new[n])
    additions = sorted(new.keys()-old.keys()); removals = sorted(old.keys()-new.keys())
    if (changes != sorted(expected_changes) or additions != sorted(expected_additions) or removals != sorted(expected_removals)):
        _fail('release provenance differs from declared source delta')
    for name in required_unchanged:
        if name not in old or name not in new or old[name] != new[name]:
            _fail(f'required unchanged source differs: {name}')
    return {'status':'declared_source_delta_verified', 'parent_version':parent['release_version'],
            'candidate_version':candidate['release_version'], 'changed':changes, 'added':additions,
            'removed':removals, 'inherited_byte_identical':len(old.keys() & new.keys())-len(changes)}
