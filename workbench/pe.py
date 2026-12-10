"""Read-only PE RVA-to-file mapping and x64 runtime function ranges."""
import struct
from bisect import bisect_right
from pathlib import Path
from .errors import WorkbenchError
from .pe_image import PEImageMixin
class PE(PEImageMixin):
    def __init__(self,path):
        self.path=Path(path)
        self.file_size=self.path.stat().st_size
        with self.path.open('rb') as f:
            if f.read(2)!=b'MZ':raise WorkbenchError('Not an MZ/PE file')
            f.seek(0x3c);pe_off=struct.unpack('<I',f.read(4))[0]
            f.seek(pe_off)
            if f.read(4)!=b'PE\x00\x00':raise WorkbenchError('Invalid PE signature')
            machine,nsec,_,_,_,opt_size,_=struct.unpack('<HHIIIHH',f.read(20))
            self.machine=machine; opt=f.read(opt_size)
            if len(opt)!=opt_size:raise WorkbenchError('Truncated PE optional header')
            magic=struct.unpack_from('<H',opt)[0]
            if magic not in (0x10b,0x20b):raise WorkbenchError('Unsupported PE optional header')
            self.optional_magic=magic
            self.pe_kind='PE32+' if magic==0x20b else 'PE32'
            self.entry_point_rva=struct.unpack_from('<I',opt,16)[0] if len(opt)>=20 else 0
            self.subsystem=struct.unpack_from('<H',opt,68)[0] if len(opt)>=70 else None
            self.size_of_headers=struct.unpack_from('<I',opt,60)[0] if len(opt)>=64 else 0
            self.section_alignment=struct.unpack_from('<I',opt,32)[0] if len(opt)>=36 else 0
            self.file_alignment=struct.unpack_from('<I',opt,36)[0] if len(opt)>=40 else 0
            self.image_base=struct.unpack_from('<Q' if magic==0x20b else '<I',opt,24 if magic==0x20b else 28)[0]
            self.size_of_image=struct.unpack_from('<I',opt,56)[0] if len(opt)>=60 else 0
            # IMAGE_OPTIONAL_HEADER[32/64] DataDirectory[3] is the authoritative
            # x64 exception/RUNTIME_FUNCTION table locator; section names vary.
            count_offset, directory_offset=(108,112) if magic==0x20b else (92,96)
            self.exception_directory=None
            self.data_directories=[]
            from .pe_image import _DIRECTORY_NAMES
            if len(opt)>=count_offset+4:
                declared=struct.unpack_from('<I',opt,count_offset)[0]
                for di in range(min(declared,16)):
                    if directory_offset+8*(di+1)>len(opt):
                        raise WorkbenchError('Truncated PE data directory inventory')
                    value,size=struct.unpack_from('<II',opt,directory_offset+di*8)
                    self.data_directories.append({'index':di,'name':_DIRECTORY_NAMES[di],
                                                  'rva':value,'size':size})
            if len(opt)>=count_offset+4:
                directory_count=struct.unpack_from('<I',opt,count_offset)[0]
                if directory_count>3:
                    if len(opt)<directory_offset+8*4:
                        raise WorkbenchError('Truncated PE exception data directory')
                    rva,size=struct.unpack_from('<II',opt,directory_offset+3*8)
                    if bool(rva)!=bool(size):
                        raise WorkbenchError('Inconsistent PE exception directory RVA/size')
                    if rva:self.exception_directory=(rva,size)
            # Keep the exact IMAGE_SECTION_HEADER bytes separate from the
            # human-readable section-name presentation. PE Name[8] is opaque:
            # it need not be ASCII or NUL terminated.
            self.section_table_offset=f.tell()
            self.raw_section_headers=[]
            self.sections=[]
            for i in range(nsec):
                raw=f.read(40)
                if len(raw)!=40:raise WorkbenchError('Truncated PE sections')
                self.raw_section_headers.append(raw)
                name=raw[:8].split(b'\0',1)[0].decode('ascii','replace')
                vsize,rva,size,offset=struct.unpack_from('<IIII',raw,8)
                self.sections.append({'name':name,'rva':rva,'virtual_size':vsize,'raw_size':size,'offset':offset,'characteristics':struct.unpack_from('<I',raw,36)[0]})

    def rva_to_offset(self,rva):
        for s in self.sections:
            if s['rva']<=rva<s['rva']+s['raw_size']:
                return s['offset']+(rva-s['rva'])
        raise WorkbenchError('RVA not backed by raw file bytes: %x'%rva)

    def va_to_rva(self,va):return va-self.image_base

    def sections_by_name(self,name):return [s for s in self.sections if s['name']==name]

    def runtime_functions(self):
        """Read AMD64 RUNTIME_FUNCTION records from PE exception directory.

        The optional-header directory is authoritative, even if it lives in a
        renamed section. A literal .pdata section is a compatibility fallback
        only when no exception directory is declared. Reject malformed tables
        rather than accepting a partial inventory.
        """
        if self.machine!=0x8664:
            raise WorkbenchError('Runtime function table requires AMD64 PE')
        if self.exception_directory:
            rva,size=self.exception_directory
            matching=[s for s in self.sections if s['rva']<=rva and
                      rva+size<=s['rva']+s['raw_size']]
            if not matching:
                raise WorkbenchError('PE exception directory is not fully file-backed')
            offset=matching[0]['offset']+(rva-matching[0]['rva'])
            if size%12:
                raise WorkbenchError('PE exception directory size is not a multiple of 12')
        else:
            sections=self.sections_by_name('.pdata')
            if not sections:return []
            section=sections[0]
            offset,size=section['offset'],section['raw_size']
        with self.path.open('rb') as f:
            f.seek(0,2);file_size=f.tell()
            if offset>file_size or size>file_size-offset:
                raise WorkbenchError('Truncated runtime function table')
            f.seek(offset);raw=f.read(size)
        if len(raw)!=size:raise WorkbenchError('Truncated runtime function table')
        if not self.exception_directory:
            # Section fallback can include zero-filled alignment slack. A
            # declared exception directory, by contrast, must be exact.
            excess=len(raw)%12
            if excess:
                if any(raw[-excess:]):raise WorkbenchError('Nonzero partial runtime function entry')
                raw=raw[:-excess]
        entries=[]
        for begin,end,unwind in struct.iter_unpack('<III',raw):
            if not (begin or end or unwind):continue
            if begin>=end or unwind==0:
                raise WorkbenchError('Invalid runtime function range or unwind RVA')
            entries.append((begin,end,unwind))
        return entries

    def exception_table_location(self):
        """Locate the raw AMD64 exception table; no entries are certified.

        Prefer the PE exception directory. A named `.pdata` section is used
        only if the optional header declares no exception table. Malformed
        declared mappings do not fall back to a section by name.
        """
        if self.machine!=0x8664:
            raise WorkbenchError('Exception table inventory requires AMD64 PE')
        if self.exception_directory:
            rva,size=self.exception_directory
            matching=[s for s in self.sections if s['rva']<=rva and
                      size<=s['raw_size']-(rva-s['rva'])]
            if not matching:
                raise WorkbenchError('PE exception directory is not fully file-backed')
            section=matching[0]
            offset=section['offset']+(rva-section['rva'])
            source='pe_exception_directory'
        else:
            sections=self.sections_by_name('.pdata')
            if not sections:return None
            section=sections[0]
            rva,size=section['rva'],section['raw_size']
            offset=section['offset']
            source='pdata_section_fallback'
        file_size=self.path.stat().st_size
        if offset>file_size or size>file_size-offset:
            raise WorkbenchError('Truncated runtime function table')
        return {'source':source,'rva':rva,'size':size,'file_offset':offset,
                'section':section['name'],'complete_rows':size//12,
                'trailing_bytes':size%12}

    def iter_exception_records(self):
        """Stream all raw entries with stable per-row structural status.

        This is diagnostic only. `structurally_valid` checks RUNTIME_FUNCTION
        triple shape, not unwind correctness or actual function semantics.
        `runtime_functions()` remains the strict authoritative read API.
        """
        loc=self.exception_table_location()
        if loc is None:return
        with self.path.open('rb') as f:
            f.seek(loc['file_offset'])
            for idx in range(loc['complete_rows']):
                raw=f.read(12)
                if len(raw)!=12:raise WorkbenchError('Truncated runtime function table')
                begin,end,unwind=struct.unpack('<III',raw)
                issues=[]
                if not (begin or end or unwind):issues.append('ZERO_ENTRY')
                if begin>=end:issues.append('REVERSED_OR_EMPTY_RANGE')
                if not unwind:issues.append('ZERO_UNWIND_RVA')
                # Optional image bounds catch clearly impossible RVAs; still
                # never interpret structurally plausible entries as verified.
                image_size=getattr(self,'size_of_image',0)
                if image_size and (begin>=image_size or end>image_size or unwind>=image_size):
                    issues.append('OUT_OF_IMAGE_RANGE')
                yield {'index':idx,'begin_rva':begin,'end_rva':end,
                       'unwind_rva':unwind,
                       'status':'held_invalid' if issues else 'structurally_valid',
                       'reasons':issues}
            if loc['trailing_bytes']:
                remainder=f.read(loc['trailing_bytes'])
                if len(remainder)!=loc['trailing_bytes']:
                    raise WorkbenchError('Truncated runtime function table')
                yield {'index':loc['complete_rows'],'raw_hex':remainder.hex(),
                       'status':'held_invalid','reasons':['MALFORMED_TAIL']}

    def audit_exception_directory(self,*,limit=1000):
        """Bounded diagnostic report; iterate for full inventories.

        `limit` controls how many records are retained in-memory. All records
        are still scanned for complete totals and issue counters. Set limit=0
        for counts only; use `iter_exception_records()` to stream every row.
        """
        if not isinstance(limit,int) or isinstance(limit,bool) or limit<0:
            raise WorkbenchError('Diagnostic limit must be a nonnegative integer')
        loc=self.exception_table_location()
        totals={'structurally_valid':0,'held_invalid':0,'held_unsupported':0}
        issues={};records=[];count=0
        for rec in self.iter_exception_records():
            totals[rec['status']]+=1
            for reason in rec['reasons']:issues[reason]=issues.get(reason,0)+1
            if len(records)<limit:records.append(rec)
            count+=1
        return {'location':loc,'total_records':count,'status_counts':totals,
                'issue_counts':dict(sorted(issues.items())),
                'records':records,'omitted_records':count-len(records),
                'diagnostic_only':True}

    def runtime_function_at(self,rva,*,exact_start=False):
        """Look up an x64 runtime function; return (begin,end,unwind_rva) or None."""
        if not hasattr(self,'_runtime_index'):
            self._runtime_index=sorted(self.runtime_functions())
            self._runtime_begins=[r[0] for r in self._runtime_index]
        i=bisect_right(self._runtime_begins,rva)-1
        if i<0:return None
        entry=self._runtime_index[i]
        if exact_start:return entry if entry[0]==rva else None
        return entry if entry[0]<=rva<entry[1] else None

    def unwind_chain(self,begin_rva,*,max_depth=16):
        """Inspect UNWIND_INFO with UNW_FLAG_CHAININFO (Windows x64).

        Returns the first pdata entry and all validated chained entries.
        This does not infer split/noncontiguous procedure extents.
        """
        if self.machine!=0x8664:raise WorkbenchError('Windows x64 unwind parsing requires AMD64 PE')
        current=self.runtime_function_at(begin_rva,exact_start=True)
        if current is None:raise WorkbenchError('No exact .pdata function start at RVA 0x%x'%begin_rva)
        chain=[];visited=set()
        for _ in range(max_depth):
            if current in visited:raise WorkbenchError('Chained unwind record cycle')
            visited.add(current)
            begin,end,unwind_rva=current
            if begin>=end or (unwind_rva&3):raise WorkbenchError('Invalid runtime function entry')
            with self.path.open('rb') as f:
                f.seek(self.rva_to_offset(unwind_rva));header=f.read(4)
                if len(header)!=4:raise WorkbenchError('Truncated UNWIND_INFO header')
                flags=header[0]>>3;version=header[0]&7
                if version not in (1,2):raise WorkbenchError('Unsupported UNWIND_INFO version')
                num_codes=header[2]
                padded_slots=(num_codes+1)&~1
                f.seek(self.rva_to_offset(unwind_rva+4+padded_slots*2))
                chained=f.read(12) if flags&4 else None
            chain.append({'begin_rva':begin,'end_rva':end,'unwind_rva':unwind_rva,
                          'version':version,'flags':flags,'code_slots':num_codes})
            if not (flags&4):return chain
            if flags&3:raise WorkbenchError('CHAININFO cannot combine with EHANDLER/UHANDLER')
            if len(chained)!=12:raise WorkbenchError('Truncated chained RUNTIME_FUNCTION')
            current=struct.unpack('<III',chained)
        raise WorkbenchError('Unwind chain depth exceeded')

# Public module-level RVA-aligned comparison API.
from .pe_image import compare_images


def audit_allowed_changes(original, candidate, **options):
    """Independently verify all disk PE changes against exact allowlist bytes."""
    from .pe_allowed_changes import audit_allowed_changes as audit
    return audit(original, candidate, **options)

def audit_reserved_ranges(source, **options):
    """Read-only named PE file/RAM stub reservation collision audit."""
    from .pe_reservations import audit_reserved_ranges as audit
    return audit(source, **options)
