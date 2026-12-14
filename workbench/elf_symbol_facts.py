"""Physical ELF32 symbol identities and section/load geometry.

No metadata profile selection, recovered catalog admission or native emission.
"""
import hashlib
import mmap
import re
from pathlib import Path
import struct

from .errors import DwarfMetadataError

MAX_ORIGINAL = 262144
MAX_NAME_BYTES = 4096
MAX_ORIGINAL_NAME_BYTES = 32 * 1024 * 1024
U32_END = 1 << 32
SOURCE_KEYS = ('sha256', 'file_size', 'elf_class', 'endianness', 'elf_type', 'machine',
               'abi_flags', 'section_header_sha256', 'program_header_sha256')


def source_identity(inv):
    summary = inv.summary()
    return {k: summary[k] for k in SOURCE_KEYS}

def _int(v, low=0, high=U32_END-1):
    return type(v) is int and low <= v <= high


_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def _string(v, limit):
    if not isinstance(v, str) or not v.strip() or (_CONTROL_CHARS.search(v) if type(v) is str else any(ord(c) < 32 or ord(c) == 127 for c in v)):
        return False
    try:
        return len(v.encode('utf-8', 'strict')) <= limit
    except UnicodeError:
        return False

def _originals(inv, path):
    # Legacy inspect decodes invalid UTF-8 with replacement. Verify that every
    # physical symbol name is losslessly representable before admitting it here.
    if len(inv.symbols) > MAX_ORIGINAL:
        raise DwarfMetadataError('ELF_RECOVERED_ORIGINAL_COUNT_LIMIT')
    out = []
    name_bytes = 0
    with Path(path).open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        if hashlib.sha256(mm).hexdigest() != inv.sha256:
            raise DwarfMetadataError('ELF_RECOVERED_SOURCE_CHANGED')
        # Section names also participate in the identity crosswalk. Refuse
        # replacement-decoded section names rather than report false identities.
        shoff = struct.unpack_from('<I', mm, 32)[0]
        stridx = struct.unpack_from('<H', mm, 50)[0]
        shstr = inv.sections[stridx]
        for sec in inv.sections:
            start = shstr['offset'] + struct.unpack_from('<I',mm,shoff+40*sec['index'])[0]
            end = mm.find(b'\0',start,shstr['offset']+shstr['size'])
            if end < start or end-start > MAX_NAME_BYTES:
                raise DwarfMetadataError('ELF_RECOVERED_SECTION_NAME_LIMIT')
            try:
                name = mm[start:end].decode('utf-8','strict')
            except UnicodeError as exc:
                raise DwarfMetadataError('ELF_RECOVERED_SECTION_NAME_NOT_UTF8') from exc
            if name != sec['name']:
                raise DwarfMetadataError('ELF_RECOVERED_SECTION_NAME_MISMATCH')
        for s in inv.symbols:
            tab = inv.sections[s['table_section_index']]
            strings = inv.sections[tab['link']]
            offset = tab['offset']+16*s['symbol_index']
            nameoff = struct.unpack_from('<I', mm, offset)[0]
            start = strings['offset']+nameoff
            end = mm.find(b'\0', start, strings['offset']+strings['size'])
            if end < start or end-start > MAX_NAME_BYTES:
                raise DwarfMetadataError('ELF_RECOVERED_ORIGINAL_NAME_LIMIT')
            raw = mm[start:end]
            name_bytes += len(raw)
            if name_bytes > MAX_ORIGINAL_NAME_BYTES:
                raise DwarfMetadataError('ELF_RECOVERED_ORIGINAL_NAME_TOTAL_LIMIT')
            try:
                name = raw.decode('utf-8', 'strict')
            except UnicodeError as exc:
                raise DwarfMetadataError('ELF_RECOVERED_ORIGINAL_NAME_NOT_UTF8') from exc
            if name != s['name']:
                raise DwarfMetadataError('ELF_RECOVERED_ORIGINAL_NAME_MISMATCH')
            out.append(dict(s, id=f"original:{s['table_section_index']}:{s['symbol_index']}",
                            origin='original', name_utf8_hex=raw.hex(), name_offset=nameoff,
                            raw_record_hex=mm[offset:offset+16].hex(), source_sha256=inv.sha256))
    return out

def _section_mapping(inv, section_index, kind):
    if not _int(section_index, 1, len(inv.sections)-1):
        return None, 'SECTION_INDEX_INVALID'
    sec = inv.sections[section_index]
    flags, typ = sec['flags'], sec['type']
    if not flags & 2 or flags & 0x400 or not sec['size']:
        return None, 'SECTION_NOT_SUPPORTED_ALLOCATED_STORAGE'
    if kind == 'function':
        if typ != 1 or not flags & 4:
            return None, 'CODE_SECTION_NOT_FILE_BACKED_EXECUTABLE'
    elif typ not in (1, 8) or flags & 4:
        return None, 'DATA_SECTION_NOT_SUPPORTED'
    lo, hi = sec['address'], sec['address']+sec['size']
    if hi > U32_END:
        return None, 'SECTION_ADDRESS_OVERFLOW'
    # Refuse ambiguous allocated sections and any intersecting PT_LOAD mapping,
    # even if one segment happens to contain the entire requested section.
    if any(t['index'] != section_index and t['flags'] & 2 and t['size'] and
           max(lo,t['address']) < min(hi,t['address']+t['size']) for t in inv.sections):
        return None, 'AMBIGUOUS_SECTION_MAPPING'
    matches = [p for p in inv.segments if p['type'] == 1 and p['mem_size'] and
               max(lo,p['vaddr']) < min(hi,p['vaddr']+p['mem_size'])]
    if len(matches) != 1:
        return None, 'AMBIGUOUS_OR_MISSING_LOAD_MAPPING'
    p = matches[0]
    if not (p['vaddr'] <= lo < hi <= p['vaddr']+p['mem_size'] <= U32_END):
        return None, 'SECTION_OUTSIDE_LOAD_MAPPING'
    if kind == 'function' and not p['flags'] & 1:
        return None, 'LOAD_NOT_EXECUTABLE'
    delta = lo-p['vaddr']
    if typ == 1:
        if delta+sec['size'] > p['file_size'] or p['offset']+delta != sec['offset']:
            return None, 'FILE_MAPPING_MISMATCH'
    elif delta < p['file_size']:
        return None, 'NOBITS_IN_FILE_BACKED_RANGE'
    return (sec,p), None
