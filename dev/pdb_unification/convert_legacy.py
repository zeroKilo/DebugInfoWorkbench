"""Offline, pinned historical JSON conversion; never imported by the runtime."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ARCHIVE = 'DebugInfo_Workbench_U08B_UNIFICATION_CHECKPOINT.zip'
ARCHIVE_SHA256 = '16c26bf8a98102e1cb562853f280b69c383dac6198cfb211689cd32a2d1ec8ce'
WORKER = r'''
import hashlib,json,sys
from pathlib import Path
root,source,legacy,target,archive_pin=map(str,sys.argv[1:])
sys.path.insert(0,root)
from workbench import fresh_metadata as fm
from workbench.metadata_primitives import canonical_utf8
from workbench._pdb_model.model import load_fragment
from workbench._pdb_model.admission import prepare_admission
from dev.pdb_unification.migrate import migrate_base,migrate_extension,EXTENSION_SCHEMAS
from workbench.util import file_sha256
source,legacy,target=map(Path,(source,legacy,target))
source_pin,legacy_pin=file_sha256(source),file_sha256(legacy)
doc=load_fragment(legacy)
if not isinstance(doc,dict):
    raise ValueError('MIGRATION_DOCUMENT_REQUIRED')
schema=doc.get('schema')
if schema in fm.schemas_since(fm.SCHEMA):
    model,receipt=migrate_base(doc,source)
elif schema in EXTENSION_SCHEMAS:
    model,receipt=migrate_extension(doc,source)
else:
    raise ValueError('MIGRATION_UNSUPPORTED_SCHEMA')
flat=canonical_utf8(model.snapshot())
report=prepare_admission(model).report
if file_sha256(source)!=source_pin or file_sha256(legacy)!=legacy_pin or model.source['sha256']!=source_pin:
    raise ValueError('MIGRATION_INPUT_DRIFT')
receipt.update(offline_archive_sha256=archive_pin, source_sha256=source_pin,
               legacy_file_sha256=legacy_pin, flat_file_sha256=hashlib.sha256(flat).hexdigest(),
               admission_status=report['status'], allocation_holds=report['allocation_holds'],
               native_output_written=False, independent_verification=False)
(target/'flat.json').write_bytes(flat)
(target/'receipt.json').write_bytes(canonical_utf8(receipt))
'''

def sha(data):
    return hashlib.sha256(data).hexdigest()

def extract_pinned(archive, root):
    raw = Path(archive).read_bytes()
    if sha(raw) != ARCHIVE_SHA256:
        raise ValueError('MIGRATION_ARCHIVE_PIN_MISMATCH')
    # The exact archive is trusted, but also check its manifest and safe paths.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest = json.loads(z.read('REPOSITORY_MANIFEST.json'))
        files = manifest['files']
        names = z.namelist()
        if manifest['checkpoint'] != 'U08B' or len(names) != len(set(names)) or set(names) != set(files) | {'REPOSITORY_MANIFEST.json'}:
            raise ValueError('MIGRATION_ARCHIVE_MANIFEST_MISMATCH')
        for name in names:
            parts = name.split('/')
            if any(not p or p in ('.', '..') or '\\' in p or ':' in p for p in parts):
                raise ValueError('MIGRATION_ARCHIVE_PATH')
            payload = z.read(name)
            if name in files and (sha(payload) != files[name]['sha256'] or len(payload) != files[name]['size']):
                raise ValueError('MIGRATION_ARCHIVE_MEMBER_DRIFT')
            path = root.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)

def convert(archive, source, legacy, output):
    """Publish a flat.json/receipt.json ZIP, without overwriting or writing a PDB."""
    output = Path(output).absolute()
    if output.suffix.lower() != '.zip' or output.exists() or output.is_symlink():
        raise ValueError('MIGRATION_OUTPUT_MUST_BE_NEW_ZIP')
    if not output.parent.is_dir():
        raise ValueError('MIGRATION_OUTPUT_PARENT_REQUIRED')
    source, legacy = (Path(p).resolve(strict=True) for p in (source, legacy))
    with tempfile.TemporaryDirectory(prefix='pdb-offline-migration-') as scratch:
        root = Path(scratch)
        extract_pinned(archive, root/'parent')
        subprocess.run([sys.executable, '-I', '-c', WORKER, str(root/'parent'), str(source), str(legacy),
                        str(root), ARCHIVE_SHA256], cwd=root, check=True)
        # Stage in the destination filesystem, then publish without replacing an existing file.
        with tempfile.TemporaryDirectory(prefix='.pdb-migration-', dir=output.parent) as publish:
            candidate = Path(publish)/'converted.zip'
            with zipfile.ZipFile(candidate, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for name in ('flat.json', 'receipt.json'):
                    info = zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0))
                    info.external_attr = 0o100644 << 16
                    z.writestr(info, (root/name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            with zipfile.ZipFile(candidate) as z:
                if z.testzip() is not None:
                    raise ValueError('MIGRATION_OUTPUT_READBACK')
                receipt = json.loads(z.read('receipt.json'))
                if receipt['flat_file_sha256'] != sha(z.read('flat.json')):
                    raise ValueError('MIGRATION_OUTPUT_PIN_MISMATCH')
            os.link(candidate, output)
    return output

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', required=True, help=f'Exact {ARCHIVE}')
    parser.add_argument('--source', required=True, help='Original source PE, unchanged')
    parser.add_argument('--metadata', required=True, help='Sealed legacy JSON envelope')
    parser.add_argument('--output', required=True, help='New ZIP containing flat.json and receipt.json')
    args = parser.parse_args()
    try:
        path = convert(args.archive, args.source, args.metadata, args.output)
    except (OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        parser.exit(1, f'Migration failed: {exc}\n')
    print(path)

if __name__ == '__main__':
    main()
