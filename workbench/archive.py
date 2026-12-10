"""Deterministic, bounded archive access and bundling (stdlib-only)."""
import hashlib
import re
import stat
import unicodedata
import zipfile
from pathlib import Path
from .errors import ArchiveError
from .util import json_bytes

ARCHIVE_VERSION = 1
MAX_FILES = 50000
MAX_UNCOMPRESSED = 8 * 1024**3
MAX_MEMBER = 4 * 1024**3
ZIP_DATE = (1980, 1, 1, 0, 0, 0)

def safe_name(name):
    if not isinstance(name, str) or not name or '\\' in name or '\x00' in name or name.startswith('/'):
        raise ArchiveError('Unsafe archive path: %r' % name)
    if name.endswith('/') or name.startswith('./') or '//' in name:
        raise ArchiveError('Noncanonical archive path: %r' % name)
    if any(ord(c)<32 for c in name) or any(c in name for c in ':<>"|?*'):
        raise ArchiveError('Nonportable archive path: %r' % name)
    if unicodedata.normalize('NFC',name)!=name:
        raise ArchiveError('Non-normalized archive path: %r' % name)
    for component in name.split('/'):
        stem=component.split('.')[0].upper()
        if component in ('.','..','') or component[-1] in ('.',' ') or stem in ('CON','PRN','AUX','NUL') or re.fullmatch(r'(COM|LPT)[1-9]',stem):
            raise ArchiveError('Unsafe/nonportable archive path: %r' % name)
    return name

def _zipinfo(name):
    info = zipfile.ZipInfo(safe_name(name), ZIP_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = (0o100644 << 16)
    return info

def write_zip(path, data):
    """Write {archive_path: bytes/path} with fixed metadata and sorted entries."""
    path = Path(path)
    seen = set()
    if path.parent: path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', allowZip64=True) as z:
        for name, value in sorted(data.items()):
            safe_name(name)
            if name.casefold() in seen: raise ArchiveError('Case-colliding name: ' + name)
            seen.add(name.casefold())
            with z.open(_zipinfo(name), 'w', force_zip64=True) as dst:
                if isinstance(value, (bytes, bytearray)):
                    dst.write(value)
                else:
                    with open(value, 'rb') as src:
                        for part in iter(lambda: src.read(1 << 20), b''): dst.write(part)
    return path

class Archive:
    def __init__(self, path, verify=True, max_files=MAX_FILES, max_uncompressed=MAX_UNCOMPRESSED):
        self.path = Path(path)
        try: self.zip = zipfile.ZipFile(self.path, 'r')
        except (OSError, zipfile.BadZipFile) as e: raise ArchiveError(str(e)) from e
        self.entries = {}
        seen = set(); total = 0
        for item in self.zip.infolist():
            if item.is_dir():
                # directory entries are not files; still validate path.
                safe_name(item.filename.rstrip('/'))
                continue
            name = safe_name(item.filename)
            if name.casefold() in seen: raise ArchiveError('Duplicate/case-colliding entry: '+ name)
            seen.add(name.casefold())
            mode = (item.external_attr >> 16) & 0xffff
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG): raise ArchiveError('Non-regular ZIP member: '+name)
            if item.flag_bits & 1: raise ArchiveError('Encrypted entry not supported: '+name)
            if item.file_size > MAX_MEMBER: raise ArchiveError('Member too large: '+name)
            total += item.file_size
            if total > max_uncompressed or len(seen) > max_files: raise ArchiveError('ZIP exceeds extraction limits')
            self.entries[name] = item
        self.hashes = {}
        self.manifest = None
        self.manifest_path = None
        if verify: self.verify()

    def names(self): return sorted(self.entries)

    def has(self, name): return name in self.entries

    def open(self, name):
        if name not in self.entries: raise ArchiveError('Missing entry: '+name)
        return self.zip.open(self.entries[name], 'r')

    def read(self, name, max_bytes=64 * 1024 * 1024):
        if self.entries[name].file_size > max_bytes: raise ArchiveError('Use open() for large member: '+name)
        with self.open(name) as f: return f.read()

    def extract_one(self, name, directory):
        safe_name(name)
        target = Path(directory).joinpath(*name.split('/'))
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with self.open(name) as src, target.open('wb') as dst:
                for part in iter(lambda:src.read(1 << 20), b''): dst.write(part)
            target.chmod(0o444)
        return target

    def verify(self):
        # Fully stream each file to check CRC and collect hashes; never inflate into RAM.
        for name in self.names():
            h = hashlib.sha256()
            try:
                with self.open(name) as f:
                    for part in iter(lambda:f.read(1 << 20), b''): h.update(part)
            except (OSError, ValueError, zipfile.BadZipFile) as e: raise ArchiveError('Corrupt ZIP entry '+name+': '+str(e)) from e
            self.hashes[name] = h.hexdigest()
        locations = ('metadata/manifest.json', 'results/manifest.json', 'manifest.json')
        found = [n for n in locations if n in self.entries]
        if len(found) > 1:
            raise ArchiveError('Ambiguous archive manifests: ' + ', '.join(found))
        self.manifest_path = found[0] if found else None
        if self.manifest_path:
            import json
            try: m = json.loads(self.read(self.manifest_path))
            except (ValueError, UnicodeDecodeError) as e: raise ArchiveError('Invalid manifest JSON') from e
            if not isinstance(m, dict): raise ArchiveError('Manifest must be an object')
            if 'files' not in m or not isinstance(m['files'], dict):
                raise ArchiveError('Manifest files must be a mapping')
            files = m['files']
            for name, spec in files.items():
                safe_name(name)
                if name == self.manifest_path:
                    raise ArchiveError('Manifest must not include its own hash')
                if name not in self.hashes: raise ArchiveError('Manifest references missing file: '+name)
                if not isinstance(spec, dict) or not isinstance(spec.get('sha256'), str):
                    raise ArchiveError('Manifest requires SHA-256 for '+name)
                if not re.fullmatch(r'[0-9a-fA-F]{64}', spec['sha256']) or spec['sha256'].lower() != self.hashes[name]:
                    raise ArchiveError('Manifest hash mismatch: '+name)
                if self.manifest_path == 'manifest.json' and 'size' not in spec:
                    raise ArchiveError('Root manifest requires a file size: '+name)
                if 'size' in spec and (type(spec['size']) is not int or spec['size'] != self.entries[name].file_size):
                    raise ArchiveError('Manifest size mismatch: '+name)
            # Generic root manifests and workbench-generated archives are exhaustive;
            # foreign metadata/ manifests may legitimately list only derived datasets.
            if self.manifest_path in ('manifest.json', 'results/manifest.json') or m.get('format')=='pdb-workbench-input':
                expected=set(self.hashes)-{self.manifest_path}
                if set(files)!=expected:
                    raise ArchiveError('Manifest file inventory mismatch: unlisted or missing entries')
            self.manifest = m
        return self.hashes

    def close(self): self.zip.close()

    def __enter__(self): return self

    def __exit__(self, *_): self.close()

def bundle(output, paths):
    """Package source paths unchanged (nested ZIPs remain ZIPs)."""
    files = {}
    from .util import file_sha256
    for path in paths:
        p = Path(path)
        if not p.is_file(): raise ArchiveError('Source not found: '+str(p))
        if p.name in files: raise ArchiveError('Duplicate source basename: '+p.name)
        files[p.name] = p
    manifest = {'format':'pdb-workbench-input','version':ARCHIVE_VERSION,
                'files': {name:{'size':p.stat().st_size,'sha256':file_sha256(p)} for name,p in sorted(files.items())}}
    files['metadata/manifest.json'] = json_bytes(manifest)
    return write_zip(output, files)
