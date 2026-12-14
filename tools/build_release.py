"""Seal or build a deterministic current-format repository ZIP from a clean export."""
import argparse
import json
import os
import tempfile
import zipfile
from pathlib import Path

from release_integrity import (MANIFEST, ENTRY_MODE, RELEASE_DATE, ReleaseIntegrityError,
                               file_record, json_bytes, tree_bytes, verify_members, verify_release_archive, _strict_json)


def refresh_manifest(root):
    """Explicitly reseal a reviewed clean tree; no implicit exclusions beyond caches."""
    root = Path(root)
    blob = tree_bytes(root)
    if MANIFEST not in blob:
        raise ReleaseIntegrityError('missing current manifest template')
    if any(n.split('/')[0] in ('.git', '.venv', 'venv', 'private', 'input', 'output') for n in blob):
        raise ReleaseIntegrityError('seal a clean export, not a development workspace')
    manifest = _strict_json(blob[MANIFEST], MANIFEST)
    if not isinstance(manifest, dict):
        raise ReleaseIntegrityError('invalid manifest template')
    manifest['files'] = {name: file_record(data) for name, data in blob.items() if name != MANIFEST}
    data = json_bytes(manifest)
    blob[MANIFEST] = data
    report = verify_members(blob)
    destination = root / MANIFEST
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        staged = Path(temp) / destination.name
        staged.write_bytes(data)
        os.replace(staged, destination)
    return report

def build_release(root, output):
    """Pack only the sealed inventory and publish a new verified file."""
    output = Path(output).absolute()
    blob = tree_bytes(root, output=output)
    if MANIFEST not in blob:
        raise ReleaseIntegrityError('build requires relocated repository manifest')
    report = verify_members(blob)
    if output.exists() or output.is_symlink():
        raise ReleaseIntegrityError('release output already exists')
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / 'release.zip'
        with zipfile.ZipFile(staged, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(blob.items()):
                item = zipfile.ZipInfo(name, RELEASE_DATE)
                item.create_system = 3
                item.external_attr = ENTRY_MODE << 16
                archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        verified = verify_release_archive(staged, expected_version=report['release_version'])
        os.link(staged, output)
    return verified

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    refresh = sub.add_parser('refresh'); refresh.add_argument('root', type=Path)
    build = sub.add_parser('build'); build.add_argument('root', type=Path); build.add_argument('output', type=Path)
    verify = sub.add_parser('verify'); verify.add_argument('archive', type=Path)
    args = parser.parse_args()
    try:
        if args.operation == 'refresh':
            report = refresh_manifest(args.root)
        elif args.operation == 'build':
            report = build_release(args.root, args.output)
        else:
            report = verify_release_archive(args.archive)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')
    print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == '__main__':
    main()
