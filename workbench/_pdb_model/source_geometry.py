"""Shared PE identity and object-storage geometry; no metadata-envelope admission."""
import struct
from pathlib import Path
from workbench.errors import PdbError, WorkbenchError
from workbench.pe import PE
from workbench.util import file_sha256

def _fail(code):
    raise PdbError('FRESH_METADATA_' + code)

def fail(code):
    raise PdbError('FRESH_DATA_' + code)

def _string(s):
    if type(s) is not str or not s.strip() or '\x00' in s or len(s) > 2048:
        _fail('INVALID_STRING')
    return s

def _number(x, *, low=0, high=0xffffffff):
    if type(x) is not int or not low <= x <= high:
        _fail('INVALID_INTEGER')
    return x

def pe_identity(path, *, allow_no_rsds=False, allow_x86=False):
    """Read the PE identity and section map, without changing the source.

    Legacy callers require embedded RSDS. Only explicit detached-profile
    callers can admit a missing debug directory or missing RSDS record.
    Malformed CodeView records, ambiguous RSDS and invalid directory bounds
    remain errors in either mode. V12 read-only PE32 identity is explicitly
    opt-in: it does not enable the x64-only metadata preflight or PDB writer.
    """
    from workbench.pe_target_profile import for_pe
    source = Path(path)
    pe = PE(source)
    try:
        for_pe(pe, allow_x86=allow_x86)
    except PdbError:
        _fail('UNSUPPORTED_PE_PROFILE')
    dirs = pe.data_directories
    if len(dirs) <= 6 or not dirs[6]['rva'] or not dirs[6]['size']:
        if len(dirs) > 6 and bool(dirs[6]['rva']) != bool(dirs[6]['size']):
            _fail('PE_DEBUG_DIRECTORY_SIZE')
        if not allow_no_rsds:
            _fail('PE_NO_DEBUG_DIRECTORY')
        return {'sha256': file_sha256(source), 'machine': pe.machine,
                'rsds': None, 'sections': tuple(pe.sections)}
    d = dirs[6]
    if d['size'] % 28 or d['size'] > 28*64:
        _fail('PE_DEBUG_DIRECTORY_SIZE')
    try:
        debug_off = pe.rva_to_offset(d['rva'])
    except WorkbenchError:
        _fail('PE_DEBUG_DIRECTORY_UNMAPPED')
    size = source.stat().st_size
    if debug_off + d['size'] > size:
        _fail('PE_DEBUG_DIRECTORY_TRUNCATED')
    rsds = []
    with source.open('rb') as f:
        f.seek(debug_off)
        entries = f.read(d['size'])
        for pos in range(0, len(entries), 28):
            _, _, _, _, typ, length, rva, ptr = struct.unpack_from('<IIHHIIII', entries, pos)
            if typ != 2:
                continue
            if length < 25 or length > 8192 or not ptr or ptr + length > size:
                _fail('PE_INVALID_CODEVIEW_DATA')
            try:
                mapped = pe.rva_to_offset(rva)
            except WorkbenchError:
                _fail('PE_CODEVIEW_RVA_UNMAPPED')
            if mapped != ptr:
                _fail('PE_CODEVIEW_POINTER_RVA_MISMATCH')
            f.seek(ptr)
            raw = f.read(length)
            if raw[:4] != b'RSDS':
                _fail('PE_UNSUPPORTED_CODEVIEW_IDENTITY')
            if not raw[24:].endswith(b'\0') or raw[24:].count(b'\0') != 1:
                _fail('PE_RSDS_PATH_TERMINATION')
            try:
                embedded_path = raw[24:-1].decode('utf-8', 'strict')
            except UnicodeDecodeError:
                _fail('PE_RSDS_PATH_ENCODING')
            _string(embedded_path)
            rsds.append({'guid_bytes': raw[4:20].hex(),
                         'age': struct.unpack_from('<I', raw, 20)[0],
                         'embedded_path': embedded_path})
    if not rsds:
        if not allow_no_rsds:
            _fail('PE_RSDS_MISSING_OR_CONFLICTING')
        return {'sha256': file_sha256(source), 'machine': pe.machine,
                'rsds': None, 'sections': tuple(pe.sections)}
    if any(item != rsds[0] for item in rsds[1:]):
        _fail('PE_RSDS_MISSING_OR_CONFLICTING')
    if rsds[0]['age'] < 1:
        _fail('PE_RSDS_INVALID_AGE')
    return {'sha256': file_sha256(source), 'machine': pe.machine,
            'rsds': rsds[0], 'sections': tuple(pe.sections)}

def mapped_object(pe, rva, extent, allowed):
    """Map actual virtual bytes, not raw alignment slack; extent None is a point.

    File/zero-fill crossing is meaningful for e.g. a partly initialized array.
    Return a classification, never infer that storage represents an object.
    """
    _number(rva,low=1)
    width=1 if extent is None else _number(extent,low=1)
    end=rva+width
    if end>0x100000000 or end>pe.size_of_image: fail('RANGE_OVERFLOW_OR_IMAGE_BOUND')
    touched=[]
    for i,s in enumerate(pe.sections,1):
        start=s['rva']; vs=s['virtual_size']; raw=s['raw_size']; fo=s['offset']
        if start+vs>pe.size_of_image or start+vs>0x100000000 or (raw and (fo<pe.size_of_headers or fo+raw>pe.file_size)):
            fail('MALFORMED_SECTION')
        if vs and start<end and rva<start+vs: touched.append((i,s))
    if len(touched)!=1: fail('UNMAPPED_OR_AMBIGUOUS_RANGE')
    i,s=touched[0]; off=rva-s['rva']; flags=s['characteristics']
    if rva<pe.size_of_headers or off<0 or off+width>s['virtual_size']: fail('CROSS_SECTION_OR_RAW_PADDING')
    if i not in allowed or flags & (0x20000000|0x02000000|0x20) or not flags&0x40000000 or not flags&0xc0:
        fail('SECTION_NOT_ADMITTED_FOR_OBJECTS')
    # Do not admit bytes belonging to PE directory structures. Security uses
    # file coordinates, not RVAs. TLS templates are checked separately below.
    for d in pe.data_directories:
        if d['index']==4: continue
        a,n=d['rva'],d['size']
        if a and n and a<end and rva<a+n: fail('DIRECTORY_OVERLAP')
        if d['index']==9 and (a or n):
            if not a or n<40: fail('TLS_DIRECTORY_UNSUPPORTED')
            backing=[s for s in pe.sections if s['rva']<=a and a+40<=s['rva']+min(s['virtual_size'],s['raw_size'])]
            if len(backing)!=1: fail('TLS_DIRECTORY_UNSUPPORTED')
            try:
                with pe.path.open('rb') as f:
                    f.seek(pe.rva_to_offset(a)); blob=f.read(40)
                start,stop=struct.unpack_from('<QQ',blob)
            except Exception as exc:
                raise PdbError('FRESH_DATA_TLS_DIRECTORY_UNSUPPORTED') from exc
            if start or stop:
                if not pe.image_base<=start<=stop<=pe.image_base+pe.size_of_image: fail('TLS_DIRECTORY_UNSUPPORTED')
                if start-pe.image_base<end and rva<stop-pe.image_base: fail('TLS_STORAGE_HELD')
    raw_bytes=max(0,min(width,s['raw_size']-off))
    if raw_bytes:
        file_start=s['offset']+off; file_end=file_start+raw_bytes
        for j,other in enumerate(pe.sections,1):
            if j!=i and other['raw_size'] and other['offset']<file_end and file_start<other['offset']+other['raw_size']:
                fail('AMBIGUOUS_FILE_BACKING')
    storage='file_backed' if raw_bytes==width else 'zero_fill' if not raw_bytes else 'file_and_zero_fill'
    return {'segment':i,'offset':off,'storage':storage,'extent_known':extent is not None,
            'file_bytes':raw_bytes if extent is not None else None}
