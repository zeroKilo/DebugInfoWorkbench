"""Project-neutral, bounded release archive integrity and provenance checks.

This is release-maintenance tooling only: it does not interpret native ABI,
authorize candidate PDB writing, or change the three-argument task runner.
"""
from __future__ import annotations

from .util import file_sha256

import ast
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path


class ReleaseIntegrityError(ValueError):
    """A release does not satisfy the deterministic integrity contract."""


MAX_MEMBERS = 2000
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 512 * 1024 * 1024
RELEASE_DATE = (1980, 1, 1, 0, 0, 0)
ENTRY_MODE = stat.S_IFREG | 0o644
VERSION_PATTERN = re.compile(r"^([1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


def _fail(reason):
    raise ReleaseIntegrityError(reason)


def _json_bytes(value):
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
    except (UnicodeError, json.JSONDecodeError) as exc:
        _fail(f'{label}: invalid JSON: {exc}')


def _safe_member(name):
    if (not isinstance(name, str) or not name or '\\' in name or '\x00' in name or
            name.startswith('/') or ':' in name.split('/')[0] or
            any(part in ('', '.', '..') for part in name.split('/'))):
        _fail(f'unsafe release member path: {name!r}')
    return name


def check_release_tree(root, *, output=None):
    """Reject symlinks and unsafe/colliding source paths before a release build.

    Ignore only Python cache directories, matching the preexisting packager.
    Does not modify files; the caller controls artifact publication.
    """
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        _fail('source tree is not a directory')
    if output is not None:
        output = Path(output).resolve()
        if output == root or root in output.parents:
            _fail('release output must be outside the source tree')
    all_files = []
    encountered = set()
    for path in root.rglob('*'):
        rel = path.relative_to(root)
        if '__pycache__' in rel.parts or '.pytest_cache' in rel.parts:
            continue
        if path.is_symlink():
            _fail(f'source tree symlink not permitted: {rel.as_posix()}')
        if path.is_dir():
            continue
        if not path.is_file():
            _fail(f'unexpected source tree entry: {rel.as_posix()}')
        if path.name == 'RELEASE_MANIFEST.json':
            continue
        name = _safe_member(rel.as_posix())
        if name.casefold() in encountered:
            _fail(f'case-colliding source path: {name}')
        encountered.add(name.casefold())
        if path.stat().st_size > MAX_MEMBER_BYTES:
            _fail(f'oversized source file: {name}')
        all_files.append((name, path))
    if len(all_files) > MAX_MEMBERS - 1:
        _fail('source file count exceeds release limit')
    if sum(path.stat().st_size for _, path in all_files) > MAX_TOTAL_BYTES:
        _fail('release source bytes exceed limit')
    return tuple(sorted(all_files))


def _literal_assignment(tree, name):
    for statement in tree.body:
        if isinstance(statement, (ast.Assign, ast.AnnAssign)):
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                try:
                    return ast.literal_eval(statement.value)
                except (ValueError, TypeError, SyntaxError, RecursionError):
                    _fail(f'{name}: expected literal assignment')
    _fail(f'missing literal version assignment {name}')


def _packager_version(source):
    tree = ast.parse(source.decode('utf-8'), filename='build_release.py')
    try:
        value = _literal_assignment(tree, 'RELEASE_VERSION')
        if isinstance(value, str):
            return value
    except ReleaseIntegrityError:
        pass
    # Legacy packagers store the version as a literal in the manifest dict.
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == 'release_version':
                    if isinstance(value, ast.Constant) and isinstance(value.value, str):
                        return value.value
    _fail('build_release.py has no auditable release version')


def _identity(member_bytes):
    version_module = ast.parse(member_bytes['workbench/__init__.py'].decode('utf-8'),
                               filename='workbench/__init__.py')
    module_version = _literal_assignment(version_module, '__version__')
    api_version = _literal_assignment(version_module, 'API_VERSION')
    ledger = _strict_json(member_bytes['VERSION_HISTORY.json'], 'VERSION_HISTORY.json')
    if not isinstance(ledger, dict) or not isinstance(ledger.get('current'), dict):
        _fail('missing version ledger current field')
    version = ledger.get('version')
    if not isinstance(version, str) or not VERSION_PATTERN.fullmatch(version):
        _fail('invalid ledger version')
    parts = version.split('.')
    legacy = ledger.get('legacy_0x')
    if not isinstance(legacy, dict):
        _fail('missing frozen legacy version ledger')
    for column, part in (('features', 1), ('changes', 2)):
        recent = ledger['current'].get(column)
        historic = legacy.get(column)
        if type(recent) is not int or type(historic) is not int or recent < 0 or historic < 0 or recent + historic != int(parts[part]):
            _fail('version and cumulative legacy-plus-current counters disagree: ' + column)
    if not (module_version == version == _packager_version(member_bytes['build_release.py'])):
        _fail('packager/module/version-ledger release version mismatch')
    if type(api_version) is not int or api_version != 1:
        _fail('unsupported API_VERSION identity')
    return version, api_version


def verify_release_archive(path, *, expected_version=None, require_canonical=True):
    """Read/re-hash every file and verify manifest, version, and ZIP geometry.

    Returns a deterministic report with NO write/candidate authorization.
    The input archive is never changed.
    """
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > MAX_MEMBERS or len(members) < 5:
                _fail('invalid release member count')
            names = [item.filename for item in members]
            if names != sorted(names):
                _fail('release member order is not canonical')
            if len(names) != len(set(n.casefold() for n in names)):
                _fail('duplicate or case-colliding release members')
            total = 0
            blob = {}
            for item in members:
                name = _safe_member(item.filename)
                total += item.file_size
                if item.file_size > MAX_MEMBER_BYTES or total > MAX_TOTAL_BYTES:
                    _fail('release expansion exceeds budget')
                if item.is_dir() or (item.external_attr >> 16) & stat.S_IFMT(0o170000) == stat.S_IFLNK:
                    _fail(f'nonregular release item: {name}')
                if require_canonical and (item.date_time != RELEASE_DATE or
                        item.compress_type != zipfile.ZIP_DEFLATED or
                        item.create_system != 3 or
                        (item.external_attr >> 16) != ENTRY_MODE):
                    _fail(f'noncanonical ZIP metadata: {name}')
                blob[name] = archive.read(item)
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError) as exc:
        _fail(f'cannot verify release archive: {exc}')
    if 'RELEASE_MANIFEST.json' not in blob:
        _fail('release manifest absent')
    manifest = _strict_json(blob['RELEASE_MANIFEST.json'], 'RELEASE_MANIFEST.json')
    if not isinstance(manifest, dict) or set(manifest) != {'release_version', 'api_version', 'files'}:
        _fail('invalid release manifest schema')
    if blob['RELEASE_MANIFEST.json'] != _json_bytes(manifest):
        _fail('manifest is not canonically encoded')
    files = manifest['files']
    if not isinstance(files, dict) or set(files) != set(blob)-{'RELEASE_MANIFEST.json'}:
        _fail('manifest inventory differs from actual release files')
    for name in sorted(files):
        entry = files[name]
        if not isinstance(entry, dict) or set(entry) != {'size', 'sha256'} or type(entry['size']) is not int:
            _fail(f'invalid manifest entry: {name}')
        data = blob[name]
        if len(data) != entry['size'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            _fail(f'release content mismatch: {name}')
    for required in ('VERSION_HISTORY.json', 'workbench/__init__.py', 'build_release.py', 'workbench.py'):
        if required not in blob:
            _fail(f'missing required release file: {required}')
    version, api_version = _identity(blob)
    if manifest['release_version'] != version or manifest['api_version'] != api_version:
        _fail('manifest version or API identity differs from source')
    if expected_version is not None and version != expected_version:
        _fail('unexpected release version')
    # Exact preserved single-entry functional CLI. This is a structural identity
    # check, not a native ABI or parser correctness certification.
    entrypoint = blob['workbench.py'].decode('utf-8')
    if 'from workbench.runner import main' not in entrypoint:
        _fail('unexpected Workbench task entrypoint')
    result = {
        'status': 'release_integrity_verified',
        'release_version': version,
        'api_version': api_version,
        'archive_sha256': file_sha256(path),
        'files_verified': len(files),
        'expanded_bytes': sum(len(data) for data in blob.values()),
        'functional_runner_changed': False,
        'native_semantics_certified': False,
        'graph_write_authorized': False,
        'seed_promotion_authorized': False,
    }
    return result


def compare_release_provenance(parent_path, candidate_path, *, expected_changes, expected_additions,
                               expected_removals=(), required_unchanged=()):
    """Fail closed on surprising source changes; independent of packaging logic."""
    parent = verify_release_archive(parent_path)
    candidate = verify_release_archive(candidate_path)
    def manifest(path):
        with zipfile.ZipFile(path) as z:
            return _strict_json(z.read('RELEASE_MANIFEST.json'), 'release manifest')['files']
    old = manifest(parent_path); new = manifest(candidate_path)
    changes = sorted(n for n in old.keys() & new.keys() if old[n] != new[n])
    additions = sorted(new.keys()-old.keys())
    removals = sorted(old.keys()-new.keys())
    if (changes != sorted(expected_changes) or additions != sorted(expected_additions) or
            removals != sorted(expected_removals)):
        _fail('release provenance differs from declared source delta')
    for name in required_unchanged:
        if name not in old or name not in new or old[name] != new[name]:
            _fail(f'required unchanged source differs: {name}')
    return {
        'status': 'declared_source_delta_verified',
        'parent_version': parent['release_version'],
        'candidate_version': candidate['release_version'],
        'inherited_byte_identical': len(old.keys() & new.keys())-len(changes),
        'changed': changes,
        'added': additions,
        'removed': removals,
        'frozen_fixture_count': len([n for n in required_unchanged if n.startswith('tests/fixtures/')]),
        'no_arbitrary_edit_authorization': True,
    }
