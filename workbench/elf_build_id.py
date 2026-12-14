"""Preserve a uniquely witnessed GNU build ID, never synthesize one.
Bounded ELF32 note reader. The copied payload is identity metadata only.
"""
import hashlib
import re
import struct
from .errors import DwarfMetadataError

NAME = '.note.gnu.build-id'
MAX_NOTE_BYTES = 1 << 20
MAX_NOTE_TOTAL = 4 << 20

def fail(code):
    raise DwarfMetadataError('ELF_BUILD_ID_'+code)

def notes(raw, offset):
    pos=0
    while pos<len(raw):
        if len(raw)-pos<12:fail('NOTE_RECORD_TRUNCATED')
        namesz,descsz,kind=struct.unpack_from('<III',raw,pos)
        name_start=pos+12; desc_start=name_start+((namesz+3)&~3); end=desc_start+((descsz+3)&~3)
        if end>len(raw):fail('NOTE_RECORD_TRUNCATED')
        yield (offset+pos,raw[name_start:name_start+namesz],kind,raw[desc_start:desc_start+descsz],raw[pos:end])
        pos=end

def preserve(source_path,inv,expected):
    if not isinstance(expected,str) or not re.fullmatch(r'(?:[0-9a-f]{2}){1,64}',expected):
        fail('EXPECTED_BUILD_ID_INVALID')
    return _verified_note(source_path, inv, expected)

def discover(source_path, inv):
    """Automatic association is conservative; report a held note, never guess."""
    if not any(s['name'] == NAME for s in inv.sections):
        return {}, 'NO_NAMED_BUILD_ID'
    try:
        payloads, _ = _verified_note(source_path, inv, None)
    except DwarfMetadataError as exc:
        return {}, 'HELD: ' + str(exc)
    return payloads, 'SOURCE_VERIFIED'

def _verified_note(source_path, inv, expected):
    named=[s for s in inv.sections if s['name']==NAME]
    if len(named)!=1:fail('BUILD_ID_SECTION_NOT_UNIQUE')
    s=named[0]
    if (s['type'],s['flags'],s['alignment'],s['link'],s['entry_size'])!=(7,2,4,0,0) or s['address']%4 or s['offset']%4 or not 20<=s['size']<=80:
        fail('BUILD_ID_SECTION_GEOMETRY_INVALID')
    with open(source_path,'rb') as f:
        consumed=0
        def read(off,size):
            nonlocal consumed
            consumed+=size
            if size>MAX_NOTE_BYTES or consumed>MAX_NOTE_TOTAL:fail('NOTE_SCAN_LIMIT')
            f.seek(off);b=f.read(size)
            if len(b)!=size:fail('NOTE_READ_TRUNCATED')
            return b
        # sh_info is not exposed by the legacy inventory. Read its pinned
        # section header directly rather than changing that inventory schema.
        shoff=struct.unpack('<I',read(32,4))[0]
        if struct.unpack('<I',read(shoff+40*s['index']+28,4))[0]!=0 or s['address']+s['size']>1<<32:
            fail('BUILD_ID_SECTION_GEOMETRY_INVALID')
        raw=read(s['offset'],s['size']);records=list(notes(raw,s['offset']))
        if len(records)!=1:fail('BUILD_ID_RECORD_NOT_UNIQUE')
        off,owner,kind,desc,record=records[0]
        if owner!=b'GNU\0' or kind!=3 or not 1<=len(desc)<=64 or record[16+len(desc):]!=bytes((-len(desc))%4):
            fail('BUILD_ID_RECORD_INVALID')
        if expected is not None and desc.hex()!=expected:fail('BUILD_ID_MISMATCH')
        # Require a unique read-only file-backed LOAD and PT_NOTE mapping.
        def covers(seg):
            delta=s['offset']-seg['offset']
            return (delta>=0 and delta+s['size']<=seg['file_size'] and delta+s['size']<=seg['mem_size'] and seg['vaddr']+delta==s['address'])
        loads=[seg for seg in inv.segments if seg['type']==1 and covers(seg)]
        note_segs=[seg for seg in inv.segments if seg['type']==4 and covers(seg)]
        if len(loads)!=1 or len(note_segs)!=1 or loads[0]['flags']!=4 or note_segs[0]['flags']!=4:
            fail('BUILD_ID_SEGMENT_MAPPING_INVALID')
        # Reject alternate or duplicate GNU build IDs, including segment-only
        # records. Other conventional notes remain unmaterialized.
        for sec in inv.sections:
            if sec['type']!=7 or sec['index']==s['index']:continue
            for r in notes(read(sec['offset'],sec['size']),sec['offset']):
                if r[1]==b'GNU\0' and r[2]==3:fail('DUPLICATE_BUILD_ID')
        seen=[]
        for seg in inv.segments:
            if seg['type']!=4:continue
            for r in notes(read(seg['offset'],seg['file_size']),seg['offset']):
                if r[1]==b'GNU\0' and r[2]==3:seen.append(r)
        if seen!=records:fail('BUILD_ID_SEGMENT_RECORD_MISMATCH')
        for sec in inv.sections:
            if sec['index'] in (0,s['index']) or sec['type']==8 or not sec['size']:continue
            if sec['offset']<s['offset']+s['size'] and s['offset']<sec['offset']+sec['size']:
                fail('BUILD_ID_FILE_OVERLAP_HELD')
    return {s['index']:raw}, {'gnu_build_id':desc.hex(),'source_section_index':s['index'],
        'source_section_address':s['address'],'source_section_offset':s['offset'],
        'note_bytes':len(raw),'note_sha256':hashlib.sha256(raw).hexdigest(),
        'association':'PRESERVED_GNU_BUILD_ID','source_modified':False}
