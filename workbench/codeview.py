"""Read-only CodeView type and symbol primitives; do not infer uncertified layouts."""
from dataclasses import dataclass
import struct
from .errors import PdbError
LF_CLASS=0x1504; LF_STRUCTURE=0x1505; LF_UNION=0x1506; LF_ENUM=0x1507
LF_NESTTYPE=0x1510; LF_INTERFACE=0x1519; LF_ONEMETHOD=0x1511; LF_METHOD=0x150f; LF_METHODLIST=0x1206; LF_VTSHAPE=0x000a; LF_MEMBER=0x150d; LF_BCLASS=0x1400; LF_VBCLASS=0x1401; LF_IVBCLASS=0x1402; LF_VFUNCTAB=0x1409
S_PUB32=0x110e; S_GPROC32=0x1110; S_LPROC32=0x110f

@dataclass(frozen=True)
class Record:
    index: int
    kind: int
    payload: bytes
    name: str | None = None
    size: int | None = None
    forward: bool = False
    field_list: int | None = None

@dataclass(frozen=True)
class Public:
    kind: int
    name: str
    segment: int
    offset: int
    flags: int
    record_offset: int

def _cstring(data, pos):
    if pos>len(data): return None
    end=data.find(b'\x00',pos)
    if end<0:return None
    return data[pos:end].decode('utf-8','replace')

def numeric_leaf(data,offset):
    if len(data)<offset+2:return None,offset
    leaf=struct.unpack_from('<H',data,offset)[0]
    if leaf<0x8000:return leaf,offset+2
    specs={0x8000:'<b',0x8001:'<h',0x8002:'<H',0x8003:'<i',0x8004:'<I',0x8009:'<q',0x800a:'<Q'}
    fmt=specs.get(leaf)
    if fmt is None:return None,offset+2
    size=struct.calcsize(fmt)
    if len(data)<offset+2+size:return None,offset+2
    return struct.unpack_from(fmt,data,offset+2)[0],offset+2+size

def decode_type(index,kind,payload):
    name=None;size=None;forward=False;fields=None
    if kind in (LF_CLASS,LF_STRUCTURE,LF_INTERFACE,LF_UNION,LF_ENUM):
        if kind in (LF_CLASS,LF_STRUCTURE,LF_INTERFACE) and len(payload)>=16:
            prop=struct.unpack_from('<H',payload,2)[0]
            fields=struct.unpack_from('<I',payload,4)[0]
            size,pos=numeric_leaf(payload,16);name=_cstring(payload,pos)
        elif kind==LF_UNION and len(payload)>=8:
            prop=struct.unpack_from('<H',payload,2)[0]
            fields=struct.unpack_from('<I',payload,4)[0]
            size,pos=numeric_leaf(payload,8);name=_cstring(payload,pos)
        elif kind==LF_ENUM and len(payload)>=12:
            prop=struct.unpack_from('<H',payload,2)[0]
            fields=struct.unpack_from('<I',payload,8)[0]
            name=_cstring(payload,12)
        else:prop=0
        forward=bool(prop & 0x80)
    return Record(index,kind,payload,name,size,forward,fields)

def parse_tpi(data):
    if data is None or len(data)<56:raise PdbError('TPI/IPI header missing')
    version,header_size,first,end,byte_len=struct.unpack_from('<5I',data,0)
    if header_size<56 or header_size>len(data) or first>end:raise PdbError('Invalid TPI/IPI header')
    if header_size+byte_len>len(data):raise PdbError('Truncated TPI/IPI record area')
    pos=header_size;stop=pos+byte_len
    records=[]
    for idx in range(first,end):
        if pos+4>stop:raise PdbError('TPI record count/length mismatch')
        length,kind=struct.unpack_from('<HH',data,pos)
        if length<2 or pos+length+2>stop:raise PdbError('Malformed TPI record')
        records.append(decode_type(idx,kind,data[pos+4:pos+2+length]))
        pos+=length+2
    if pos!=stop:raise PdbError('TPI records do not fill declared size')
    return {'version':version,'first_index':first,'end_index':end,'records':records}

def _symbol_framing(data, alignment):
    """Yield original record coordinates under one strictly validated framing.

    Shared by full public decoding and allocation-light counting. Neither
    caller is permitted to skip unknown records, malformed padding or tails.
    """
    pos=0
    while pos<len(data):
        if pos+4>len(data):
            raise PdbError('Symbol stream trailing bytes at offset %d'%pos)
        length,kind=struct.unpack_from('<HH',data,pos)
        end=pos+length+2
        if length<2 or end>len(data):
            raise PdbError('Malformed symbol record at offset %d'%pos)
        yield pos,end,kind
        if alignment==4:
            aligned=(end+3)&~3
            if aligned>len(data):
                if end==len(data):break
                raise PdbError('Truncated symbol padding at offset %d'%end)
            if any(data[end:aligned]):
                raise PdbError('Nonzero symbol padding at offset %d'%end)
            pos=aligned
        else:
            pos=end

def _parse_symbol_records(data, alignment):
    """Parse one framing into original Public objects, preserving offsets."""
    publics=[];record_count=0
    for pos,end,kind in _symbol_framing(data,alignment):
        body=data[pos+4:end]
        if kind==S_PUB32:
            if len(body)<11:raise PdbError('Truncated S_PUB32 at offset %d'%pos)
            flags,offset,segment=struct.unpack_from('<IIH',body,0)
            name=_cstring(body,10)
            if name is None:raise PdbError('Unterminated S_PUB32 at offset %d'%pos)
            publics.append(Public(kind,name,segment,offset,flags,pos))
        record_count+=1
    return publics,record_count

def _count_symbol_records(data, alignment, *, max_symbols, max_publics):
    """Count physically framed symbols without Public/name allocations."""
    public_count=0;record_count=0;by_section={}
    for pos,end,kind in _symbol_framing(data,alignment):
        record_count+=1
        if record_count>max_symbols:
            raise PdbError('PUBLIC_COUNT_SYMBOL_BUDGET')
        if kind!=S_PUB32:continue
        if end-pos-4<11:
            raise PdbError('Truncated S_PUB32 at offset %d'%pos)
        # Name termination is checked without allocating or decoding a string.
        if data.find(b'\x00',pos+14,end)<0:
            raise PdbError('Unterminated S_PUB32 at offset %d'%pos)
        segment=struct.unpack_from('<H',data,pos+12)[0]
        public_count+=1
        if public_count>max_publics:
            raise PdbError('PUBLIC_COUNT_PUBLIC_BUDGET')
        by_section[segment]=by_section.get(segment,0)+1
    return {'public_symbols':public_count,'total_symbol_records':record_count,
            'by_section':[{'section':sec,'public_symbols':by_section[sec]}
                          for sec in sorted(by_section)],
            'unique_sections':len(by_section),
            'zero_section_publics':by_section.get(0,0)}

def count_symbols(data, *, max_symbols=1000000, max_publics=1000000):
    """Strict packed/aligned S_PUB32 census; no decoded Public objects.

    Independently validates all record boundaries, padding and public name
    termination. Unknown symbol kinds are counted, not silently skipped.
    The count is not a verification of GSI, PSI or native ABI semantics.
    """
    if type(max_symbols) is not int or not 1<=max_symbols<=10000000:
        raise PdbError('PUBLIC_COUNT_INVALID_BUDGET')
    if type(max_publics) is not int or not 1<=max_publics<=10000000:
        raise PdbError('PUBLIC_COUNT_INVALID_BUDGET')
    if data is None:
        return {'public_symbols':0,'total_symbol_records':0,'by_section':[],
                'unique_sections':0,'zero_section_publics':0,'symbol_framing':'no_stream'}
    try:
        result=_count_symbol_records(data,1,max_symbols=max_symbols,max_publics=max_publics)
        return dict(result,symbol_framing='packed')
    except PdbError as packed_error:
        try:
            result=_count_symbol_records(data,4,max_symbols=max_symbols,max_publics=max_publics)
            return dict(result,symbol_framing='aligned4')
        except PdbError as aligned_error:
            raise PdbError('Invalid symbol stream (packed: %s; aligned: %s)'%
                           (packed_error,aligned_error)) from aligned_error

def parse_symbols(data):
    """Decode S_PUB32 in packed or 4-byte-aligned CodeView symbol streams.

    PDB producers may include zero-filled alignment bytes between records.
    Prefer strictly packed framing when valid to preserve historical behavior;
    otherwise accept explicitly zero-padded 4-byte framing. Never skip unknown
    nonzero bytes. Record offsets always refer to original stream positions.
    """
    if data is None:return [],0
    try:
        return _parse_symbol_records(data,1)
    except PdbError as packed_error:
        try:
            return _parse_symbol_records(data,4)
        except PdbError as aligned_error:
            raise PdbError('Invalid symbol stream (packed: %s; aligned: %s)' %
                           (packed_error,aligned_error)) from aligned_error

@dataclass(frozen=True)
class Member:
    kind: int
    name: str | None
    type_index: int | None
    offset: int | None
    attributes: int
    details: dict | None = None

def _nested_type_entry(payload, pos):
    """Decode one LF_NESTTYPE, including its required LF_PAD sequence.

    Return the physical type index and declaration name, not a storage field.
    A typedef can legitimately name a simple (primitive) CodeView type.
    """
    if pos % 4:
        raise PdbError('FIELDLIST_NESTTYPE_UNALIGNED')
    if pos + 9 > len(payload):
        raise PdbError('FIELDLIST_TRUNCATED_NESTTYPE')
    reserved, typ = struct.unpack_from('<HI', payload, pos + 2)
    if reserved:
        raise PdbError('FIELDLIST_NESTTYPE_RESERVED_NONZERO')
    end = payload.find(b'\x00', pos + 8)
    if end <= pos + 8:
        raise PdbError('FIELDLIST_NESTTYPE_UNTERMINATED_OR_EMPTY_NAME')
    try:
        name = payload[pos + 8:end].decode('utf-8', 'strict')
    except UnicodeError as exc:
        raise PdbError('FIELDLIST_NESTTYPE_INVALID_NAME') from exc
    if any(ord(c) < 0x20 or ord(c) == 0x7f for c in name):
        raise PdbError('FIELDLIST_NESTTYPE_INVALID_NAME')
    end += 1
    width = (-end) % 4
    padding = bytes(range(0xf0 + width, 0xf0, -1))
    if payload[end:end + width] != padding:
        raise PdbError('FIELDLIST_NESTTYPE_INVALID_PADDING')
    end += width
    if end < len(payload) and payload[end] >= 0xf0:
        raise PdbError('FIELDLIST_NESTTYPE_EXCESS_PADDING')
    return typ, name, end

def parse_fieldlist(payload, *, allow_nested=True):
    """Decode common CodeView member, base, enum and static member records.

    LF_NESTTYPE declarations are non-instance rows (offset=None).
    Legacy writer gates may opt out of the new reader capability.
    Returns (members, complete). Unknown subrecords make complete=False rather
    than silently presenting a partial layout as a full recovered structure.
    """
    members=[];pos=0;complete=True
    while pos<len(payload):
        if payload[pos]>=0xf0:
            pos+=1;continue
        if pos+2>len(payload):complete=False;break
        kind=struct.unpack_from('<H',payload,pos)[0]
        if kind == LF_NESTTYPE and allow_nested:
            try:
                typ, name, end = _nested_type_entry(payload, pos)
            except PdbError:
                complete=False;break
            members.append(Member(kind,name,typ,None,0,
                                  {'non_instance':True,'declaration':'nested_type'}))
            pos=end
            continue
        if kind in (0x150d,0x1400,0x1401,0x1402,0x150e,0x1502,LF_VFUNCTAB,LF_ONEMETHOD,LF_METHOD):
            if kind==LF_VFUNCTAB:
                # LF_VFUNCTAB = leaf, reserved pad0, pointer TypeIndex.
                # There is NO encoded field offset in this member record.
                if pos+8>len(payload):complete=False;break
                reserved,typ=struct.unpack_from('<HI',payload,pos+2)
                if reserved!=0:complete=False;break
                members.append(Member(kind,None,typ,None,0))
                pos+=8
                while pos<len(payload) and payload[pos]>=0xf0:pos+=1
                continue
            if kind==LF_METHOD:
                # Overload set: member count, LF_METHODLIST TypeIndex, name.
                if pos+9>len(payload):complete=False;break
                count,method_list=struct.unpack_from('<HI',payload,pos+2)
                end=payload.find(b'\x00',pos+8)
                if count<2 or end<=pos+8:complete=False;break
                try:name=payload[pos+8:end].decode('utf-8','strict')
                except UnicodeError:complete=False;break
                members.append(Member(kind,name,method_list,None,0,{'overload_count':count}))
                pos=end+1
                while pos<len(payload) and payload[pos]>=0xf0:pos+=1
                continue
            if kind==LF_ONEMETHOD:
                # The slot TypeIndex is a TPI member-function signature, not
                # the class vfptr instance offset. Introducing virtuals have
                # an additional signed vbase displacement before the name.
                if pos+9>len(payload):complete=False;break
                attr,typ=struct.unpack_from('<HI',payload,pos+2)
                mprop=(attr>>2)&7
                if mprop==7 or attr & ~0x03ff:complete=False;break
                introducing=mprop in (4,6)
                name_pos=pos+(12 if introducing else 8)
                if name_pos>=len(payload):complete=False;break
                vbase=None
                if introducing:
                    if pos+13>len(payload):complete=False;break
                    vbase=struct.unpack_from('<i',payload,pos+8)[0]
                end=payload.find(b'\x00',name_pos)
                if end<=name_pos:complete=False;break
                try:
                    name=payload[name_pos:end].decode('utf-8','strict')
                except UnicodeError:
                    complete=False;break
                members.append(Member(kind,name,typ,None,attr,
                       {'introducing_virtual':introducing,'vbase_offset':vbase,
                        'member_property':mprop,'native_layout_certified':False}))
                pos=end+1
                while pos<len(payload) and payload[pos]>=0xf0:pos+=1
                continue
            if kind in (LF_VBCLASS,LF_IVBCLASS):
                if pos+12>len(payload):complete=False;break
                attr,typ,vbptr=struct.unpack_from('<HII',payload,pos+2)
                ptr_off,nextpos=numeric_leaf(payload,pos+12)
                vdisp,endpos=numeric_leaf(payload,nextpos)
                if ptr_off is None or vdisp is None:complete=False;break
                members.append(Member(kind,None,typ,None,attr,
                    {'vbptr_type':vbptr,'vbptr_offset':ptr_off,'vtable_disp_index':vdisp,
                     'base_offset_status':'runtime_virtual_not_encoded'}))
                pos=endpos
                while pos<len(payload) and payload[pos]>=0xf0:pos+=1
                continue
            if kind==0x150d: # LF_MEMBER
                if pos+8>len(payload):complete=False;break
                attr,typ=struct.unpack_from('<HI',payload,pos+2)
                offset,name_pos=numeric_leaf(payload,pos+8)
                name=_cstring(payload,name_pos)
                end=payload.find(b'\x00',name_pos)
            elif kind==0x1400: # LF_BCLASS
                if pos+8>len(payload):complete=False;break
                attr,typ=struct.unpack_from('<HI',payload,pos+2)
                offset,end=numeric_leaf(payload,pos+8)
                name=None;end-=1
            elif kind==0x150e: # LF_STMEMBER
                if pos+8>len(payload):complete=False;break
                attr,typ=struct.unpack_from('<HI',payload,pos+2)
                name_pos=pos+8;name=_cstring(payload,name_pos)
                offset=None;end=payload.find(b'\x00',name_pos)
            else: # LF_ENUMERATE
                if pos+4>len(payload):complete=False;break
                attr=struct.unpack_from('<H',payload,pos+2)[0];typ=None
                offset,name_pos=numeric_leaf(payload,pos+4)
                name=_cstring(payload,name_pos)
                end=payload.find(b'\x00',name_pos)
            if end<0 or (name is None and kind!=0x1400):complete=False;break
            members.append(Member(kind,name,typ,offset,attr))
            pos=end+1
            while pos<len(payload) and payload[pos]>=0xf0:pos+=1
        else:
            complete=False;break
    return members,complete

def parse_methodlist(payload):
    """Strict LF_METHODLIST record body decoder; all padding must be CodeView pad.

    Each entry has attributes (u16), zero reserved (u16), signature TypeIndex
    (u32), and optionally signed vfptr slot offset for introducing virtuals.
    """
    rows=[];pos=0
    while pos<len(payload):
        if payload[pos]>=0xf0:
            if bytes(payload[pos:]) != bytes(range(0xf0+len(payload)-pos,0xf0,-1)):
                raise PdbError('Malformed LF_METHODLIST final padding')
            break
        if pos+8>len(payload):raise PdbError('Truncated LF_METHODLIST entry')
        attr,reserved,idx=struct.unpack_from('<HHI',payload,pos)
        kind=(attr>>2)&7
        if reserved or not (1<=attr&3<=3) or kind not in (0,2,4,6) or attr&~0x03ff:
            raise PdbError('Invalid LF_METHODLIST attributes')
        pos+=8
        slot=None
        if kind in (4,6):
            if pos+4>len(payload):raise PdbError('Truncated LF_METHODLIST virtual slot')
            slot=struct.unpack_from('<i',payload,pos)[0];pos+=4
        rows.append({'attributes':attr,'signature_index':idx,'vftable_offset_bytes':slot})
    if not rows:raise PdbError('Empty LF_METHODLIST')
    return rows

def fieldlist_continuation(payload):
    """Return the LF_INDEX continuation target if the payload ends with one.

    LF_INDEX is 8 bytes: kind 0x1404, reserved u16 (must be 0), target u32.
    It must be 4-byte aligned and the final entry of the fragment.
    """
    if len(payload)<8 or (len(payload)-8)%4:return None
    kind,reserved,target=struct.unpack_from('<HHI',payload,len(payload)-8)
    if kind!=0x1404 or reserved or target<0x1000:return None
    return target
