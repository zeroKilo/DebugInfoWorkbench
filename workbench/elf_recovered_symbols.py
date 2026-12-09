"""V10-R01: opt-in, read-only admission of caller-evidenced ELF symbol identities.

This does not discover symbols, certify supplied evidence, or write debug files.
The old ELF inventory and DWARF profiles are deliberately not changed.
"""
from bisect import bisect_left
from collections import defaultdict
import hashlib
import mmap
import re
from pathlib import Path
import struct

from .elf import inspect
from .elf_dwarf_metadata import DwarfMetadataError
from .elf_capacity import (load as load_document, is_large, RECOVERED_SCHEMA,
                           RECOVERED_PROFILE, MAX_RECOVERED_LARGE)

SCHEMA = 'workbench.elf_recovered_symbols.v1'
PROFILE = 'elf32_arm_eabi5_link_time_symbols'
ADDRESS_SPACE = 'elf_link_time_va'
MAX_RECOVERED = 32768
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


def preflight(document, source_path):
    """Return a deterministic all-or-nothing admission report (no emission)."""
    return _admit_inventory(document, source_path, inspect(source_path))


def _admit_inventory(document, source_path, inv):
    """Private shared admission path; _originals rechecks the source digest."""
    source = source_identity(inv)
    issues = []
    def issue(code, path):
        if len(issues) < 500:
            issues.append({'code':code, 'path':path})
    if not isinstance(document, dict):
        raise DwarfMetadataError('ELF_RECOVERED_DOCUMENT_NOT_OBJECT')
    large = is_large(document)
    schema, profile = (RECOVERED_SCHEMA, RECOVERED_PROFILE) if large else (SCHEMA, PROFILE)
    allowed = {'schema','profile','address_space','source','recovered'}
    if set(document) != allowed:
        issue('DOCUMENT_FIELDS_INVALID','document')
    for key, value in [('schema',schema),('profile',profile),('address_space',ADDRESS_SPACE)]:
        if document.get(key) != value:
            issue('UNSUPPORTED_'+key.upper(), key)
    pinned = document.get('source')
    if not isinstance(pinned, dict) or set(pinned) != set(source):
        issue('SOURCE_FIELDS_INVALID','source')
    else:
        for key, val in source.items():
            if type(pinned[key]) is not type(val) or pinned[key] != val:
                issue('SOURCE_IDENTITY_MISMATCH','source.'+key)
    rows = document.get('recovered')
    if not isinstance(rows,list) or len(rows)>(MAX_RECOVERED_LARGE if large else MAX_RECOVERED):
        issue('RECOVERED_COLLECTION_LIMIT','recovered')
        rows=[]
    if issues:
        return {'schema':schema,'profile':profile,'status':'REJECTED','source':source,
                'issues':issues,'originals':[],'recovered':[],'counts':{'original_physical':0,'recovered_admitted':0}}
    originals = _originals(inv, source_path)
    # Physical originals (even duplicate names, aliases, and undefined entries)
    # are retained individually. Only concrete original function/object ranges
    # participate in the conservative recovered-range collision check.
    original_spans = defaultdict(list)
    for o in originals:
        if o['defined'] and o['kind'] in (1,2):
            start = o['code_address']
            original_spans[o['section_index']].append((start,start+max(1,o['size'])))
    original_index = {}
    for idx, spans in original_spans.items():
        starts=[]; ends=[]; high=0
        for a,b in sorted(spans):
            starts.append(a); high=max(high,b); ends.append(high)
        original_index[idx]=(starts,ends)
    fields={'id','name','kind','section_index','address','raw_value','isa','size','binding','visibility','evidence'}
    seen=set(); admitted=[]; recovered_spans=defaultdict(list); mappings={}
    for i,row in enumerate(rows):
        path=f'recovered[{i}]'
        if not isinstance(row,dict) or set(row)!=fields:
            issue('RECOVERED_FIELDS_INVALID',path);continue
        rid=row['id']; name=row['name']; kind=row['kind']; isa=row['isa']; size=row['size']
        if (not _string(rid,160) or not rid.startswith('recovered:') or len(rid)<=10 or
                any(c.isspace() for c in rid)):
            issue('RECOVERED_ID_INVALID',path);continue
        if rid in seen:
            issue('DUPLICATE_RECOVERED_ID',path);continue
        seen.add(rid)
        if not _string(name,MAX_NAME_BYTES):
            issue('RECOVERED_NAME_INVALID',path);continue
        if kind not in ('function','object') or not _int(row['binding'],0,2) or not _int(row['visibility'],0,3):
            issue('SYMBOL_KIND_BINDING_VISIBILITY_INVALID',path);continue
        evidence=row['evidence']
        if not isinstance(evidence,list) or not 1<=len(evidence)<=32 or not all(_string(e,512) for e in evidence):
            issue('EVIDENCE_REQUIRED',path);continue
        a,raw,idx=row['address'],row['raw_value'],row['section_index']
        if not _int(a) or not _int(raw) or not _int(idx,1,len(inv.sections)-1) or (size is not None and not _int(size,1)):
            issue('ADDRESS_OR_SIZE_INVALID',path);continue
        if kind=='function':
            if isa not in ('arm','thumb'):
                issue('ISA_INVALID',path);continue
            alignment = 4 if isa=='arm' else 2
            if a%alignment or raw!=(a | (isa=='thumb')) or (size is not None and size%alignment):
                issue('ISA_ADDRESS_OR_EXTENT_MISMATCH',path);continue
        elif isa!='data' or raw!=a:
            issue('DATA_ADDRESS_MISMATCH',path);continue
        hi=a+(size if size is not None else 1)
        if hi>U32_END:
            issue('ADDRESS_OVERFLOW',path);continue
        key=(idx,kind)
        if key not in mappings:
            mappings[key]=_section_mapping(inv,idx,kind)
        mapping, error=mappings[key]
        if error:
            issue(error,path);continue
        sec,seg=mapping
        if not sec['address']<=a<hi<=sec['address']+sec['size'] or (kind=='function' and a+alignment>sec['address']+sec['size']):
            issue('RANGE_OUTSIDE_SECTION',path);continue
        if idx in original_index:
            starts,ends=original_index[idx]
            j=bisect_left(starts,hi)-1
            if j>=0 and ends[j]>a:
                issue('ORIGINAL_RANGE_OVERLAP_HELD',path);continue
        recovered_spans[idx].append((a,hi,path))
        admitted.append(dict(row,origin='recovered',source_sha256=inv.sha256,
                             section_name=sec['name'],segment_index=seg['index'],
                             file_offset=None if sec['type']==8 else sec['offset']+a-sec['address'],
                             name_utf8_hex=name.encode('utf-8').hex(),
                             extent_known=size is not None, range_end=None if size is None else hi))
    for spans in recovered_spans.values():
        high=0
        for a,b,path in sorted(spans):
            if a<high: issue('RECOVERED_RANGE_OVERLAP_HELD',path)
            high=max(high,b)
    return {'schema':schema,'profile':profile,'status':'REJECTED' if issues else 'READY_FOR_R02_SYMBOL_EMISSION',
            'source':source,'issues':issues,'originals':originals,'recovered':[] if issues else admitted,
            'counts':{'original_physical':len(originals),'recovered_admitted':0 if issues else len(admitted)},
            'limitations':['caller evidence is not independently certified','overlaps and aliases held',
                           'unknown extent is a point only','no typed linkage or emission in R01',
                           'link-time addresses only; no runtime rebasing or relocation evaluation']}
