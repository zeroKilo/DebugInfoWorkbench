"""Inventory native PDBs and Windows images by embedded identity, without editing.

Run on a directory. Emit deterministic JSON to stdout. Only a unique match
of machine, GUID and age can reach the independent section checks. All
observations are diagnostic, including the compiler and linker labels.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from workbench import aslr
from workbench._pdb_model.source_geometry import pe_identity
from workbench.errors import PdbError, WorkbenchError
from workbench.pe import PE
from workbench.pdb import PDB
from workbench.util import file_sha256

_ARCH = {0x14c:'x86', 0x8664:'x64'}
_SUFFIXES = {'.pdb','.exe','.dll','.pyd','.sys','.ocx'}
_NAMES = {b'Microsoft (R) LINK', b'LLVM Linker', b'Microsoft (R) Optimizing Compiler',
          b'Microsoft (R) Macro Assembler', b'Microsoft (R) CVTRES', b'Microsoft (R) ALIASOBJ'}
_MAX_SYMBOL_BYTES = 128 << 20

def _require(state, message):
    if not state:
        raise PdbError('INVENTORY_' + message)

def _json_hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',',':')).encode()).hexdigest()

def _label(raw):
    if raw in _NAMES:
        return raw.decode('ascii')
    if raw.startswith(b'clang version '):
        return 'clang'
    return 'other'

def _compilers(pdb):
    modules = pdb.modules()
    roles = set()
    seen = Counter()
    compilers = set()
    versions = Counter()
    linker = []
    linker_modules = total = records = 0
    for m in modules:
        if m.name == '* Linker *':
            linker_modules += 1
        if not m.symbol_bytes:
            continue
        _require(m.stream >= 5 and m.stream != 65535 and m.stream not in roles, 'MODULE_ALIAS')
        roles.add(m.stream)
        total += m.symbol_bytes
        _require(total <= _MAX_SYMBOL_BYTES, 'MODULE_BYTES')
        raw = pdb.msf.read_stream_range(m.stream, 0, m.symbol_bytes)
        _require(raw[:4] == b'\x04\0\0\0', 'MODULE_SIGNATURE')
        pos = 4
        while pos < len(raw):
            records += 1
            _require(records <= 1_000_000 and pos + 4 <= len(raw), 'MODULE_RECORDS')
            size, kind = struct.unpack_from('<HH',raw,pos)
            end = pos + 2 + size
            _require(size >= 2 and end <= len(raw) and end % 4 == 0, 'MODULE_FRAME')
            if kind in (0x1116,0x113c):  # S_COMPILE2, S_COMPILE3
                fields = 3 if kind == 0x1116 else 4
                start = pos + 10 + fields * 4
                stop = raw.find(b'\0',start,end)
                _require(stop > start, 'COMPILER_RECORD')
                name = _label(raw[start:stop])
                a = struct.unpack_from('<' + 'H' * (2 * fields),raw,pos+10)
                front = '.'.join(map(str,a[:fields]))
                back = '.'.join(map(str,a[fields:]))
                if m.name != '* Linker *' and raw[pos+4] in (0,1):
                    compilers.add(name)
                seen[name] += 1
                versions[(name,front,back)] += 1
                if m.name == '* Linker *' and raw[pos+4] == 7:
                    linker.append(dict(module=m.index,stream=m.stream,offset=pos,
                                       producer=name,backend=back))
            pos = end
    single = linker[0] if linker_modules == len(linker) == 1 else None
    producer = None
    if single and single['producer'] == 'Microsoft (R) LINK' and 'Microsoft (R) Optimizing Compiler' in compilers:
        producer = 'MSVC+LINK'
    if single and single['producer'] == 'LLVM Linker' and 'clang' in compilers:
        producer = 'Clang+LLD'
    missing = [m.index for m in modules if m.stream == 0xffff]
    return dict(module_count=len(modules), missing_modules=missing, linker_record=single, observed_toolchain=producer,
                producer_records=dict(seen), versions=[dict(label=k[0],frontend=k[1],backend=k[2],count=v)
                    for k,v in sorted(versions.items())])

def _check_pdb(pdb):
    _require(5 <= len(pdb.msf.streams) <= 65535, 'STREAM_COUNT')
    _require(sum(e[0] for e in pdb.msf.streams if e) <= 512 << 20, 'LOGICAL_BYTES')
    _require(28 <= (pdb.msf.stream_size(1) or 0) <= 16 << 20, 'INFO_BYTES')
    _require(64 <= (pdb.msf.stream_size(3) or 0) <= 64 << 20, 'NO_USABLE_DBI')
    info, dbi = pdb.info(), pdb.dbi()
    _require(info['age'] == dbi['age'] > 0, 'DBI_AGE')
    _require(info['guid_bytes'] != '00'*16, 'ZERO_GUID')
    raw = pdb.msf.read_stream(3)
    machine = struct.unpack_from('<H',raw,58)[0]
    _require(machine in _ARCH, 'MACHINE')
    sizes = struct.unpack_from('<8i',raw,24)
    _require(min(sizes) >= 0 and 64 + sum(sizes) == len(raw) and sizes[6] % 2 == 0, 'DBI_LENGTHS')
    return dict(machine=machine, guid_bytes=info['guid_bytes'], age=info['age'],
                dbi_debug_slots=sizes[6]//2, dbi_version=dbi['version'])

def _image(path):
    identity = pe_identity(path, allow_x86=True, allow_no_rsds=True)
    pe = PE(path)
    aslr._geometry(pe)
    aslr._pe_debug(pe)
    sections = [[i,s['rva'],s['virtual_size'],s['offset'],s['raw_size']] for i,s in enumerate(pe.sections,1)]
    rsds = identity['rsds']
    out = dict(machine=pe.machine, sections=sections)
    if rsds is None:
        return dict(out, hold='NO_RSDS')
    d = pe.data_directories[6]
    with pe.path.open('rb') as f:
        f.seek(pe.rva_to_offset(d['rva']))
        debug = f.read(d['size'])
    _require(sum(r[4] == 2 for r in struct.iter_unpack('<IIHHIIII',debug)) == 1, 'MULTIPLE_CODEVIEW')
    _require(rsds['guid_bytes'] != '00'*16, 'ZERO_GUID')
    return dict(out, guid_bytes=rsds['guid_bytes'], age=rsds['age'])

def _coordinates(pe, db, dbi, limits, absolute):
    rows, scanned, _ = aslr._records(db, dbi, 1_000_000, _MAX_SYMBOL_BYTES)
    counts, mapped, held = Counter(), Counter(), Counter()
    coords = []
    n = len(limits)
    for r in rows:
        kind, segment, off, size = (r[k] for k in ('family','segment','offset','extent'))
        coords.append([kind,segment,off,size or 0])
        counts[kind] += 1
        if not 1 <= segment <= n:
            reason = ('zero_segment' if not segment else 'absolute_segment'
                      if absolute and segment == n + 1 else 'outside_map')
            held[kind + '/' + reason] += 1
            continue
        s = pe.sections[segment-1]
        extent = 1 if size is None else size
        if not extent or off+extent > min(limits[segment-1],aslr._extent(s)):
            held[kind + '/extent'] += 1
        elif kind == 'procedure' and (not s['characteristics'] & 0x20000000 or off+extent > s['raw_size']):
            held[kind + '/not_executable_or_unbacked'] += 1
        else:
            mapped[kind] += 1
    return dict(counts=dict(counts), mapped=dict(mapped), held=dict(held), scanned=scanned,
                coordinate_sha256=_json_hash(sorted(coords)))

def _pair(pdb_path, image_path, expected):
    pe = PE(image_path)
    aslr._geometry(pe)
    aslr._pe_debug(pe)
    with PDB(pdb_path) as db:
        profile = _check_pdb(db)
        _require(_key(profile) == _key(_image(image_path)) == expected, 'IDENTITY_DRIFT')
        dbi, limits, _extended = aslr._section_map(pe, db, inventory=True)
        raw = db.msf.read_stream(3)
        sizes = struct.unpack_from('<8i',raw,24)
        count = struct.unpack_from('<H',raw,64+sizes[0]+sizes[1])[0]
        absolute = count == len(limits)+1
        roles = [v for (v,) in struct.iter_unpack('<H',raw[len(raw)-sizes[6]:]) if v != 65535]
        taken = {m.stream for m in db.modules()} | {dbi[k] for k in ('global_stream','public_stream','symbol_stream')}
        for stream in (2,4):
            if (db.msf.stream_size(stream) or 0) >= 24:
                taken.update(struct.unpack('<HH',db.msf.read_stream_range(stream,20,4)))
        _require(len(roles)==len(set(roles)) and not taken.intersection(roles) and
                 all(5 <= r < len(db.msf.streams) and db.msf.stream_size(r) is not None for r in roles),
                 'DEBUG_STREAM_ALIAS')
        result = _coordinates(pe, db, dbi, limits, absolute)
        return dict(section_count=len(limits), absolute_descriptor=absolute,
                    section_header_sha256=sha256(b''.join(pe.raw_section_headers)).hexdigest(),
                    inventory_extension=profile['dbi_debug_slots']==12, **result)

def _key(entry):
    return entry['machine'],entry['guid_bytes'],entry['age']

def _reason(exc):
    # Never include paths or file-derived names from arbitrary parser errors.
    label = str(exc)
    if isinstance(exc, WorkbenchError) and label.isascii() and len(label)<100 and all(
            c.isupper() or c.isdigit() or c=='_' for c in label):
        return label
    return 'UNSUPPORTED_OR_MALFORMED_INPUT'

def _inputs(root,max_files,max_bytes):
    def failed(exc):
        raise exc
    paths = {}
    total = 0
    _require(root.is_dir() and not root.is_symlink(), 'ROOT')
    for base, directories, files in os.walk(root,onerror=failed,followlinks=False):
        for name in directories:
            _require(not (Path(base)/name).is_symlink(), 'SYMLINK')
        for name in files:
            p = Path(base)/name
            _require(not p.is_symlink(), 'SYMLINK')
            if p.suffix.lower() not in _SUFFIXES:
                continue
            _require(p.is_file(), 'FILE')
            n = p.stat().st_size
            total += n
            _require(len(paths) < max_files and n <= 256 << 20 and total <= max_bytes, 'BUDGET')
            paths[p.relative_to(root).as_posix()] = p
    _require(paths, 'NO_INPUTS')
    return paths

def inventory(root, *, expected_manifest_sha256=None, max_files=4096, max_bytes=2<<30):
    """Group by eager source pins. Never select one of several matching paths."""
    root = Path(root)
    _require(type(max_files) is int and 0 < max_files <= 65535 and
             type(max_bytes) is int and 0 < max_bytes <= 16<<30, 'LIMIT')
    paths = _inputs(root,max_files,max_bytes)
    pins = {k:file_sha256(paths[k]) for k in sorted(paths)}
    digest = _json_hash(pins)
    _require(expected_manifest_sha256 is None or digest==expected_manifest_sha256, 'PIN')
    files = {}
    groups = defaultdict(lambda: {'pdb':[], 'pe':[]})
    for key, pin in pins.items():
        p = paths[key]
        kind = 'pdb' if p.suffix.lower()=='.pdb' else 'pe'
        item = files[key] = dict(kind=kind,sha256=pin,bytes=p.stat().st_size)
        try:
            if kind=='pdb':
                with PDB(p) as db:
                    item.update(_check_pdb(db))
                    # Count all identified candidates before considering compiler
                    # evidence. An unreadable module must never disambiguate a pair.
                    groups[_key(item)][kind].append(key)
                    item['architecture'] = _ARCH[item['machine']]
                    item.update(_compilers(db))
            else:
                item.update(_image(p))
            if kind=='pe' and 'hold' not in item:
                item['architecture'] = _ARCH[item['machine']]
                groups[_key(item)][kind].append(key)
        except (WorkbenchError,struct.error,UnicodeError,IndexError,ValueError) as exc:
            item['hold'] = _reason(exc)
    pairs = []
    for identity, names in sorted(groups.items()):
        pdbs, images = names['pdb'],names['pe']
        if len(pdbs)!=1 or len(images)!=1:
            why = 'AMBIGUOUS' if max(len(pdbs),len(images))>1 else 'NO_PE' if pdbs else 'NO_PDB'
            for k in pdbs + images:
                files[k].setdefault('hold',why)
            continue
        pdb, pe = pdbs[0],images[0]
        row = dict(pdb=pdb,pe=pe,architecture=files[pdb]['architecture'])
        if 'hold' in files[pdb]:
            row['hold'] = files[pdb]['hold']
            pairs.append(row)
            continue
        try:
            row.update(_pair(paths[pdb],paths[pe],identity))
        except (WorkbenchError,struct.error,UnicodeError,IndexError,ValueError) as exc:
            row['hold'] = _reason(exc)
        pairs.append(row)
    _require(_inputs(root,max_files,max_bytes)==paths, 'SOURCE_DRIFT')
    for key, p in paths.items():
        _require(not p.is_symlink() and file_sha256(p)==pins[key], 'SOURCE_DRIFT')
    return dict(schema='workbench.producer_inventory.v1',manifest_sha256=digest,files=files,pairs=pairs,
                identity_pairs=len(pairs),section_maps=sum('hold' not in row for row in pairs),
                write_authorized=False,abi_certified=False)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--expected-manifest-sha256')
    args = parser.parse_args()
    try:
        result = inventory(args.directory, expected_manifest_sha256=args.expected_manifest_sha256)
    except (OSError,WorkbenchError) as e:
        parser.error(_reason(e))
    print(json.dumps(result,sort_keys=True,indent=2))

if __name__ == '__main__':
    main()
