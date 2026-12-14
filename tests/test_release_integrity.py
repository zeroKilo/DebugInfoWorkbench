"""Current release tooling: exact inventory, stable bytes, and fail-closed controls."""
import json
from pathlib import Path
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
try:
    from release_integrity import (MANIFEST, OLD_LOCATION, ReleaseIntegrityError, file_record,
                                   json_bytes, verify_members, verify_release_archive,
                                   compare_release_provenance)
    from build_release import build_release, refresh_manifest
finally:
    sys.path.pop(0)


def fixture(*, old=False):
    prefix = '' if old else 'metadata/'
    location = OLD_LOCATION if old else MANIFEST
    blobs = {'workbench/__init__.py': b"__version__='15.249.445'\nAPI_VERSION=1\n",
             'workbench.py': b'from workbench.runner import main\n', 'README.md': b'example\n'}
    ledger = {'version':'15.249.445','runtime_source_count':2,
              'source_hashes':{n:file_record(b)['sha256'] for n,b in blobs.items() if n.endswith('.py')}}
    blobs[prefix+'RUNTIME_HASHES.json'] = json_bytes(ledger)
    blobs[prefix+'VERSION_HISTORY.json'] = json_bytes({'version':'15.249.445','api_version':1,
        'development_checkpoint':{'candidate_runtime_ledger':prefix+'RUNTIME_HASHES.json'}})
    blobs[location] = json_bytes({'version':'15.249.445','scope':'test fixture',
        'development_base':{'version':'14.248.444','archive_sha256':'0'*64},
        'files':{n:file_record(b) for n,b in blobs.items()}})
    return blobs

def write_tree(root, blobs):
    for name, data in blobs.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

def reseal(blobs):
    m = json.loads(blobs[MANIFEST]); m['files'] = {n:file_record(b) for n,b in blobs.items() if n != MANIFEST}
    blobs[MANIFEST] = json_bytes(m)

@pytest.mark.parametrize('old', [False, True])
def test_current_manifest_locations(old):
    assert verify_members(fixture(old=old))['files_verified'] == 5

@pytest.mark.parametrize('change', ['missing','extra','tampered','duplicate_json','bad_size','bad_hash','bad_version',
                                    'runtime_drift','wrong_ledger','unsafe','case_collision','dir_collision','prefix_conflict','two_manifests'])
def test_reject_bad_inventory(change):
    b = fixture()
    if change == 'missing': del b['README.md']
    elif change == 'extra': b['extra.txt'] = b'new'
    elif change == 'tampered': b['README.md'] = b'changed'
    elif change == 'duplicate_json': b[MANIFEST] = b'{"files":{},"files":{}}'
    elif change in ('bad_size','bad_hash','bad_version'):
        m = json.loads(b[MANIFEST])
        if change == 'bad_size': m['files']['README.md']['size'] = True
        elif change == 'bad_hash': m['files']['README.md']['sha256'] = '0'*64
        else: m['version'] = '99.0.0'
        b[MANIFEST] = json_bytes(m)
    elif change == 'runtime_drift':
        b['workbench.py'] += b'# changed\n'; reseal(b)
    elif change == 'wrong_ledger':
        b['metadata/VERSION_HISTORY.json'] = json_bytes({'version':'15.249.445','api_version':True}); reseal(b)
    elif change == 'unsafe': b['../bad'] = b''
    elif change == 'case_collision': b['readme.md'] = b''
    elif change == 'dir_collision': b['Metadata/new.json'] = b''
    elif change == 'prefix_conflict': b['README.md/x'] = b''
    elif change == 'two_manifests': b[OLD_LOCATION] = b[MANIFEST]
    with pytest.raises(ReleaseIntegrityError): verify_members(b)

def test_build_deterministic_and_no_overwrite(tmp_path):
    root = tmp_path / 'src'; write_tree(root, fixture())
    first = tmp_path/'one.zip'; second = tmp_path/'two.zip'
    report = build_release(root, first); build_release(root, second)
    assert first.read_bytes() == second.read_bytes()
    assert report == verify_release_archive(first)
    with pytest.raises(ReleaseIntegrityError): build_release(root, first)
    with pytest.raises(ReleaseIntegrityError): build_release(root, root/'inside.zip')
    (root/'README.md').write_text('new content')
    with pytest.raises(ReleaseIntegrityError): build_release(root, tmp_path/'bad.zip')
    refresh_manifest(root)
    third = tmp_path/'three.zip'; build_release(root, third)
    assert compare_release_provenance(first, third, expected_changes=['README.md'], expected_additions=[])['changed'] == ['README.md']
    with pytest.raises(ReleaseIntegrityError):
        compare_release_provenance(first, third, expected_changes=[], expected_additions=[])

@pytest.mark.parametrize('kind', ['duplicate','directory','symlink','timestamp','corrupt'])
def test_bad_zip(tmp_path, kind):
    path = tmp_path/'bad.zip'
    if kind == 'corrupt': path.write_bytes(b'not zip')
    else:
        with zipfile.ZipFile(path, 'w') as z:
            if kind == 'duplicate':
                z.writestr('x', b'x')
                with pytest.warns(UserWarning): z.writestr('x', b'x')
            elif kind == 'directory': z.writestr('x/', b'')
            elif kind == 'symlink':
                item = zipfile.ZipInfo('x'); item.create_system = 3; item.external_attr = 0o120777 << 16
                z.writestr(item,b'elsewhere')
            else: z.writestr('x', b'x')
    with pytest.raises(ReleaseIntegrityError): verify_release_archive(path)

def test_root_hygiene_and_moved_links():
    assert {p.name for p in ROOT.iterdir() if p.is_file() and p.suffix in ('.md','.json')} == {'README.md','AGENTS.md'}
    for name in ('doc/CONTRIBUTING.md','doc/release/SOURCE_PROVENANCE.md','doc/release/PUBLIC_TEST_RESULTS.md',
                 MANIFEST,'metadata/RUNTIME_HASHES.json','metadata/VERSION_HISTORY.json'):
        assert (ROOT/name).is_file()
