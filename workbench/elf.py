"""V8-R01: bounded, read-only ELF32 ARM EABI5 inventory.

All physical symbol identities and raw ARM/Thumb address values are retained.
This module does not write ELF/DWARF or infer native prototypes from symbol names.
"""
from dataclasses import dataclass
import hashlib
import mmap
from pathlib import Path
import struct

from .errors import WorkbenchError

MAX_SOURCE = 512 * 1024 * 1024
MAX_SECTIONS = 4096
MAX_SEGMENTS = 512
MAX_SYMBOLS = 1_000_000
MAX_TABLE_BYTES = 96 * 1024 * 1024

class ElfError(WorkbenchError):
    pass


def _need(condition, code):
    if not condition:
        raise ElfError('ELF_R01_' + code)


def _range(off, size, total):
    return (type(off) is int and type(size) is int and off >= 0 and
            size >= 0 and off <= total and size <= total - off)


def _string(buf, pos, label):
    _need(0 <= pos < len(buf), label + '_NAME_OFFSET')
    end = buf.find(b'\0', pos)
    _need(end >= pos, label + '_UNTERMINATED_NAME')
    return buf[pos:end].decode('utf-8', 'replace')


@dataclass(frozen=True)
class ElfInventory:
    sha256: str
    file_size: int
    machine: int
    abi_flags: int
    elf_type: int
    sections: tuple
    segments: tuple
    symbols: tuple
    section_header_sha256: str
    program_header_sha256: str

    def summary(self):
        syms = [s for s in self.symbols if s['table'] == '.dynsym']
        return {
            'status': 'ELF32_ARM_EABI5_READ_ONLY',
            'sha256': self.sha256,
            'file_size': self.file_size,
            'elf_class': 32,
            'endianness': 'little',
            'elf_type': self.elf_type,
            'machine': self.machine,
            'abi_flags': self.abi_flags,
            'section_count': len(self.sections),
            'segment_count': len(self.segments),
            'section_header_sha256': self.section_header_sha256,
            'program_header_sha256': self.program_header_sha256,
            'dynamic_symbol_count': len(syms),
            'defined_function_count': sum(s['kind'] == 2 and s['defined'] for s in syms),
            'defined_object_count': sum(s['kind'] == 1 and s['defined'] for s in syms),
            'thumb_marked_function_count': sum(s['kind'] == 2 and s['defined'] and s['thumb'] for s in syms),
            'has_debug_info': any(s['name'] == '.debug_info' for s in self.sections),
            'has_gnu_debuglink': any(s['name'] == '.gnu_debuglink' for s in self.sections),
            'has_gnu_build_id': any(s['name'] == '.note.gnu.build-id' for s in self.sections),
        }


def _source_digest(path, *, expected_sha256=None, max_bytes=MAX_SOURCE):
    """Bounded byte identity check. A pinned identical file need not be reparsed."""
    path = Path(path)
    n = path.stat().st_size
    _need(52 <= n <= min(max_bytes, MAX_SOURCE), 'SOURCE_SIZE')
    h = hashlib.sha256()
    count = 0
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            count += len(part)
            _need(count <= min(max_bytes, MAX_SOURCE), 'SOURCE_SIZE')
            h.update(part)
    _need(count == n, 'SOURCE_SIZE_CHANGED')
    digest = h.hexdigest()
    if expected_sha256 is not None:
        _need(isinstance(expected_sha256, str) and len(expected_sha256) == 64 and
              expected_sha256.lower() == digest, 'SOURCE_SHA256_MISMATCH')
    return n, digest


def inspect(path, *, expected_sha256=None, max_bytes=MAX_SOURCE):
    """Read a source ELF without modifying it; no auto-association assumptions."""
    path = Path(path)
    n, digest = _source_digest(path, expected_sha256=expected_sha256, max_bytes=max_bytes)
    with path.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        ident = mm[:16]
        _need(ident[:4] == b'\x7fELF', 'MAGIC')
        _need(ident[4] == 1 and ident[5] == 1 and ident[6] == 1,
              'CLASS_ENDIAN_VERSION_UNSUPPORTED')
        (etype, machine, version, entry, phoff, shoff, flags, ehsize,
         phentsize, phnum, shentsize, shnum, shstrndx) = struct.unpack_from('<HHIIIIIHHHHHH',mm,16)
        _need(version == 1 and etype == 3 and machine == 40 and
              (flags & 0xff000000) == 0x05000000, 'ARM_EABI5_ET_DYN_UNSUPPORTED')
        _need(ehsize == 52 and phentsize == 32 and shentsize == 40,
              'HEADER_ENTRY_SIZE_UNSUPPORTED')
        _need(0 < shnum <= MAX_SECTIONS and 0 < phnum <= MAX_SEGMENTS and
              0 < shstrndx < shnum, 'EXTENDED_SECTION_OR_SEGMENT_COUNT_UNSUPPORTED')
        _need(_range(shoff,shentsize*shnum,n), 'SECTION_TABLE_BOUNDS')
        _need(_range(phoff,phentsize*phnum,n), 'SEGMENT_TABLE_BOUNDS')
        shraw = mm[shoff:shoff+shentsize*shnum]
        phraw = mm[phoff:phoff+phentsize*phnum]
        headers = [struct.unpack_from('<10I',shraw,i*40) for i in range(shnum)]
        shstr = headers[shstrndx]
        _need(shstr[1] == 3 and shstr[5] <= MAX_TABLE_BYTES and
              _range(shstr[4],shstr[5],n), 'SHSTRTAB_INVALID')
        shnames = mm[shstr[4]:shstr[4]+shstr[5]]
        sections = []
        for i,(nameoff,kind,attrs,addr,off,size,link,info,align,entsize) in enumerate(headers):
            _need(size <= MAX_SOURCE and (kind == 8 or _range(off,size,n)), 'SECTION_BOUNDS')
            if kind == 8:
                _need(off <= n, 'NOBITS_OFFSET')
            if align:
                _need(align & (align-1) == 0, 'SECTION_ALIGN')
            name = _string(shnames,nameoff,'SECTION')
            sections.append({'index':i,'name':name,'type':kind,'flags':attrs,
                             'address':addr,'offset':off,'size':size,'link':link,
                             'alignment':align,'entry_size':entsize})
        segments = []
        for i in range(phnum):
            ptype,poff,pvaddr,ppaddr,pfilesz,pmemsz,pflags,palign = struct.unpack_from('<8I',phraw,i*32)
            _need(_range(poff,pfilesz,n) and pfilesz <= pmemsz,'SEGMENT_BOUNDS')
            if palign:
                _need(palign == 1 or (palign & (palign-1) == 0),'SEGMENT_ALIGN')
            segments.append({'index':i,'type':ptype,'offset':poff,'vaddr':pvaddr,
                             'file_size':pfilesz,'mem_size':pmemsz,'flags':pflags})
        symbols = []
        for sec in sections:
            if sec['type'] not in (2,11):
                continue
            _need(sec['entry_size'] == 16 and sec['size'] % 16 == 0 and
                  sec['size'] <= MAX_TABLE_BYTES and 0 <= sec['link'] < shnum,
                  'SYMBOL_TABLE_INVALID')
            string_sec = sections[sec['link']]
            _need(string_sec['type'] == 3 and string_sec['size'] <= MAX_TABLE_BYTES,
                  'SYMBOL_STRING_TABLE_INVALID')
            string_table = mm[string_sec['offset']:string_sec['offset']+string_sec['size']]
            _need(sec['size']//16 <= MAX_SYMBOLS and
                  len(symbols)+sec['size']//16 <= 2*MAX_SYMBOLS, 'SYMBOL_COUNT_LIMIT')
            for i in range(sec['size']//16):
                nameoff,raw,size,info,other,shndx = struct.unpack_from('<IIIBBH',mm,sec['offset']+16*i)
                _need(shndx < shnum or shndx >= 0xff00, 'SYMBOL_SECTION_INDEX')
                name = _string(string_table,nameoff,'SYMBOL')
                kind=info&15
                defined = 0 < shndx < shnum
                source_section = sections[shndx] if defined else None
                # ARM ELF's bit 0 is Thumb state for code symbols; preserve both
                # the raw st_value and its explicitly derived even code address.
                thumb = bool(kind == 2 and defined and (raw & 1))
                code_address = raw & ~1 if thumb else raw
                symbols.append({'table':sec['name'],'table_section_index':sec['index'],
                                'symbol_index':i,'name':name,'raw_value':raw,
                                'code_address':code_address,'thumb':thumb,
                                'size':size,'kind':kind,'binding':info>>4,
                                'visibility':other&3,'raw_other':other,
                                'section_index':shndx,'section_name':source_section['name'] if defined else None,
                                'defined':defined})
        _need(any(s['name'] == '.dynsym' and s['type'] == 11 for s in sections),
              'DYNSYM_MISSING')
        return ElfInventory(digest,n,machine,flags,etype,tuple(sections),tuple(segments),
                            tuple(symbols),hashlib.sha256(shraw).hexdigest(),
                            hashlib.sha256(phraw).hexdigest())
