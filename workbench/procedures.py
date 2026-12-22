"""Conservative CodeView procedure-type inspection and direct-record association.

Covers only LF_ARGLIST, LF_PROCEDURE, LF_MFUNCTION and existing S_GPROC32 /
S_LPROC32 records. Never confuses S_PUB32 or S_PROCREF with typed functions.
"""
from dataclasses import dataclass
import struct
from .errors import PdbError
from . import codeview

LF_ARGLIST = 0x1201
LF_PROCEDURE = 0x1008
LF_MFUNCTION = 0x1009
S_LPROC32 = 0x110f
S_GPROC32 = 0x1110
CV_CALL_NEAR_C = 0x00
CV_FUNC_CXX_RETURN_UDT = 0x01
CV_FUNC_CONSTRUCTOR = 0x02

@dataclass(frozen=True)
class Prototype:
    type_index: int
    member: bool
    return_type: int
    parameters: tuple
    call: int
    owner_type: int | None
    this_type: int | None
    this_adjust: int
    receiver_const: bool = False
    owner_forward: bool = False
    function_options: int = 0
    variadic: bool = False

@dataclass(frozen=True)
class DirectProcedure:
    name: str
    segment: int
    offset: int
    type_index: int
    record_start: int
    type_field_offset: int
    kind: int


LF_MODIFIER=0x1001
LF_POINTER=0x1002
PTR_NEAR64=0x0c
PTR_SIZE64=8
PTR_MODE_LVALUE=1
PTR_MODE_RVALUE=4

@dataclass(frozen=True)
class ReferenceType:
    type_index: int
    referent_type: int
    is_const: bool
    rvalue: bool
    is_volatile: bool = False


def decode_modifier(type_index,type_map):
    """Return (unmodified type, const, volatile) for a supported LF_MODIFIER.

    This is a strict interpretation of newly authored, x64 candidate leaves.
    """
    rec=type_map.get(type_index)
    if rec is None or rec.kind!=LF_MODIFIER:
        raise PdbError('Not an LF_MODIFIER type: 0x%x'%type_index)
    if len(rec.payload)!=8 or rec.payload[6:]!=b'\xf2\xf1':
        raise PdbError('Malformed LF_MODIFIER record')
    target,flags=struct.unpack_from('<IH',rec.payload)
    if not flags or flags & ~3:
        raise PdbError('Unsupported LF_MODIFIER attributes')
    if target>=0x1000 and target not in type_map:
        raise PdbError('Dangling LF_MODIFIER referent')
    return target,bool(flags&1),bool(flags&2)

def decode_reference(type_index,type_map):
    """Decode an explicit CodeView LF_POINTER T&/T&& (or return None).

    A const-qualified T& must have LF_POINTER -> LF_MODIFIER(const) -> T.
    Pointer-level const alone is not equivalent and is rejected for a ref.
    """
    record=type_map.get(type_index)
    if record is None or record.kind!=LF_POINTER:
        return None
    if len(record.payload)!=8:
        raise PdbError('Malformed LF_POINTER record')
    referent,attr=struct.unpack_from('<II',record.payload)
    mode=(attr>>5)&7
    if mode not in (PTR_MODE_LVALUE,PTR_MODE_RVALUE):return None
    if (attr&31)!=PTR_NEAR64 or ((attr>>13)&0x3f)!=PTR_SIZE64 or (attr & ~0x7ffff):
        raise PdbError('Unsupported reference pointer representation')
    if attr & (0x400|0x200|0x800|0x1000):
        raise PdbError('Reference pointer has unsupported pointer-level qualifiers')
    if referent>=0x1000 and referent not in type_map:
        raise PdbError('Dangling reference referent')
    const=False;volatile=False
    if referent>=0x1000 and type_map[referent].kind==LF_MODIFIER:
        referent,const,volatile=decode_modifier(referent,type_map)
    if referent==3:
        raise PdbError('Reference to void is unsupported')
    return ReferenceType(type_index,referent,const,mode==PTR_MODE_RVALUE,volatile)

def _checked_forward_owner(index, type_map, *, verified_unique=False):
    """Validate one *named* LF_CLASS/LF_STRUCTURE forward, not its ABI/layout.

    Real Clang/LLD member-function records may use a forward UDT for their
    owning type.  Do not require its complete class layout merely to decode
    the LF_MFUNCTION signature.  Do require an unambiguous owner *index* and
    a well-formed name/forward-property encoding.
    """
    from . import codeview
    rec = type_map[index]
    if rec.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE):
        raise PdbError('Unsupported forward method owner kind')
    p = rec.payload
    if len(p) < 19:
        raise PdbError('Malformed forward method owner')
    properties, fields, derived, vshape = struct.unpack_from('<HIII', p, 2)
    if properties not in (0x80, 0x280) or fields or derived or vshape:
        raise PdbError('Unsupported forward method owner properties')
    size, name_at = codeview.numeric_leaf(p, 16)
    if size != 0 or name_at >= len(p):
        raise PdbError('Malformed forward method owner size/name')
    def name_at_offset(at):
        end = p.find(b'\0', at)
        if end == -1 or end == at:
            raise PdbError('Unnamed or malformed forward method owner')
        try:
            text = p[at:end].decode('utf-8', 'strict')
        except UnicodeDecodeError as exc:
            raise PdbError('Malformed forward method owner name') from exc
        if not text.strip() or '\ufffd' in text:
            raise PdbError('Unnamed or malformed forward method owner')
        return text, end + 1
    name, end = name_at_offset(name_at)
    if name != rec.name:
        raise PdbError('Inconsistent forward method owner name')
    unique = None
    if properties & 0x200:
        unique, end = name_at_offset(end)
    if any((b < 0xf0 for b in p[end:])):
        raise PdbError('Unexpected forward method owner trailing bytes')
    for other in (() if verified_unique else type_map.values()):
        if other.index == index or not other.forward or other.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE):
            continue
        if other.name == name:
            # A same-name *complete* record is normal CodeView. Two named
            # forwards, however, cannot be disambiguated by display name.
            raise PdbError('Ambiguous duplicate forward method owner identity')
    return True

def _check_function_options(options, type_map, *, member, return_type, owner,
                            receiver_const, is_static, adjustment):
    """Strict shape contract for the new standalone x64 near-C profile.

    This checks record geometry, not the truth of caller ABI evidence.
    Receiver-only constructors and aggregate returns may use checked empty
    forward owners. Static aggregate returns require LF_MFUNCTION; other
    bits and static constructor combinations stay held.
    """
    if type(options) is not int or options not in (0, CV_FUNC_CXX_RETURN_UDT, CV_FUNC_CONSTRUCTOR):
        raise PdbError('Unsupported explicit CodeView function options')
    if options == 0:
        return
    if (is_static and (not member or options != CV_FUNC_CXX_RETURN_UDT)) or adjustment != 0:
        raise PdbError('Unsupported static or adjusted function options')
    if member:
        rec=type_map.get(owner)
        if rec is None or rec.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE):
            raise PdbError('Function options require class or structure owner')
        if rec.forward:
            # Both callers have already validated the exact forward owner and
            # receiver identity. Reject even a nonzero declared member count.
            if struct.unpack_from('<H', rec.payload)[0] or any(c in rec.name for c in '<>'):
                raise PdbError('Unsupported forward constructor or aggregate owner')
    if options == CV_FUNC_CONSTRUCTOR:
        if not member or receiver_const or return_type != 3:
            raise PdbError('Constructor requires nonconst instance owner and void return')
    else:
        rec=type_map.get(return_type)
        if (rec is None or rec.forward or rec.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE)
                or type(rec.size) is not int or rec.size <= 0):
            raise PdbError('CxxReturnUdt requires complete class or structure return type')

def decode_type(index, type_map, *, verified_unique_forward=False, allow_static_member=False,
                allow_forward_static_member=False, allow_function_options=False, allow_variadic=False,
                readonly_profile=False):
    """Validate and decode a fully encoded procedure type and argument list."""
    rec=type_map.get(index)
    if rec is None or rec.kind not in (LF_PROCEDURE,LF_MFUNCTION):
        raise PdbError('Not an LF_PROCEDURE/LF_MFUNCTION type: 0x%x'%index)
    b=rec.payload
    member=rec.kind==LF_MFUNCTION
    if member:
        if len(b)!=24: raise PdbError('Malformed LF_MFUNCTION body')
        ret,owner,this,cc,attributes,count,args,adjust=struct.unpack('<IIIBBHIi',b)
    else:
        if len(b)!=12:raise PdbError('Malformed LF_PROCEDURE body')
        ret,cc,attributes,count,args=struct.unpack('<IBBHI',b)
        owner=this=None;adjust=0
    if readonly_profile:
        # Read-only producer observation (module audit): the x86 family uses
        # near C/fast/std/sys and thiscall; attributes are opaque flags here.
        if cc not in (0x00,0x04,0x07,0x0b,0x0c):
            raise PdbError('Unsupported procedure attributes/calling convention')
    elif cc!=CV_CALL_NEAR_C or (attributes!=0 and not allow_function_options):
        raise PdbError('Unsupported procedure attributes/calling convention')
    argrec=type_map.get(args)
    if argrec is None or argrec.kind!=LF_ARGLIST or len(argrec.payload)<4:
        raise PdbError('Missing LF_ARGLIST')
    num=struct.unpack_from('<I',argrec.payload)[0]
    length_ok = len(argrec.payload)==4+num*4
    params=struct.unpack_from('<%dI'%num,argrec.payload,4) if num and length_ok else ()
    variadic = bool(params and params[-1] == 0)
    if readonly_profile and length_ok and num == count+1 and variadic:
        count = num  # producer encoding: count excludes the variadic marker
    if num!=count or not length_ok:
        raise PdbError('Argument count/length mismatch')
    if readonly_profile:
        if ret == 0 or (0 in params and (not variadic or not 1<=len(params)<=4098 or 0 in params[:-1])):
            raise PdbError('Unsupported or malformed variadic argument marker')
    elif ret == 0 or (0 in params and (not allow_variadic or not variadic or not 2<=len(params)<=4097 or 0 in params[:-1] or attributes)):
        raise PdbError('Unsupported or malformed variadic argument marker')
    if variadic:
        params = params[:-1]
    for typ in (ret, *params, *((owner,this) if member else ())):
        if typ>=0x1000 and typ not in type_map:
            raise PdbError('Dangling procedure type reference: 0x%x'%typ)
        if typ>=0x1000 and not readonly_profile:
            decode_reference(typ,type_map)
    for typ in (ret, *params):
        cursor=typ; visited=set()
        while cursor>=0x1000 and type_map[cursor].kind==LF_MODIFIER:
            if cursor in visited:
                raise PdbError('Cyclic LF_MODIFIER chain')
            visited.add(cursor)
            cursor,_,_=decode_modifier(cursor,type_map)
        if cursor==3 and (typ!=ret or typ!=3 or 3 in params):
            raise PdbError('Void by-value parameter or qualified void return')
    receiver_const=False
    owner_forward=False
    if member:
        owner_record=type_map.get(owner)
        if owner_record is None:
            raise PdbError('Missing method owner')
        owner_forward=bool(owner_record.forward)
        if owner_forward and not readonly_profile:
            _checked_forward_owner(owner,type_map, verified_unique=verified_unique_forward)
        if this == 0 and readonly_profile:
            return Prototype(index,True,ret,tuple(params),cc,owner,None,0,False,owner_forward,attributes,variadic)
        if this == 0 and allow_static_member:
            if (owner_forward and not allow_forward_static_member or
                    owner_record.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE) or adjust != 0):
                raise PdbError("Invalid static member owner/adjustment")
            _check_function_options(attributes,type_map,member=True,return_type=ret,owner=owner,
                                    receiver_const=False,is_static=True,adjustment=adjust)
            return Prototype(index,True,ret,tuple(params),cc,owner,None,0,False,owner_forward,attributes,variadic)
        th=type_map.get(this)
        if th is None or th.kind!=LF_POINTER or len(th.payload)!=8:
            raise PdbError('Method this-type must be LF_POINTER')
        pointee,attr=struct.unpack_from('<II',th.payload)
        if not readonly_profile and ((attr&31)!=PTR_NEAR64 or (attr>>5)&7 or ((attr>>13)&0x3f)!=PTR_SIZE64):
            raise PdbError('Unsupported method this-pointer representation')
        if owner_forward and not readonly_profile:
            # Accept the real compiler's 0x1040c (pointer const bit) AND the
            # writer's 0x1000c.  That bit does *not* mean a const receiver:
            # LF_MODIFIER(const Owner) is required for that classification.
            # Other pointer qualifiers, modes and reserved bits are held.
            if attr not in (0x1000c,0x1040c):
                raise PdbError('Unsupported forward method receiver pointer attributes')
        if pointee>=0x1000 and type_map.get(pointee) and type_map[pointee].kind==LF_MODIFIER:
            pointee,receiver_const,volatile=decode_modifier(pointee,type_map)
            if volatile:raise PdbError('Volatile member receiver unsupported')
        if pointee!=owner:
            raise PdbError('Method this pointer does not reference owner')
    if not readonly_profile:
        _check_function_options(attributes,type_map,member=member,return_type=ret,owner=owner,
                                receiver_const=receiver_const,is_static=False,adjustment=adjust)
    return Prototype(index,member,ret,tuple(params),cc,owner,this,adjust,receiver_const,owner_forward,attributes,variadic)

def _raw_spans(data, alignment):
    pos=0;result=[]
    while pos<len(data):
        if pos+4>len(data):raise PdbError('Truncated symbol framing')
        length,kind=struct.unpack_from('<HH',data,pos)
        end=pos+length+2
        if length<2 or end>len(data):raise PdbError('Invalid symbol record framing')
        result.append((pos,end,kind))
        if alignment==4:
            aligned=(end+3)&~3
            if aligned>len(data):
                if end==len(data):break
                raise PdbError('Truncated record padding')
            if any(data[end:aligned]):raise PdbError('Nonzero symbol padding')
            pos=aligned
        else:pos=end
    return result

def direct_records(data):
    """Return existing inline S_[GL]PROC32 records; no inferred PROCREF resolution."""
    if data is None:return []
    try:spans=_raw_spans(data,1)
    except PdbError:
        spans=_raw_spans(data,4)
    records=[]
    for pos,end,kind in spans:
        if kind not in (S_GPROC32,S_LPROC32):continue
        body=data[pos+4:end]
        if len(body)<36:raise PdbError('Truncated S_[GL]PROC32')
        typ,offset,seg=struct.unpack_from('<IIH',body,24)
        if not seg:raise PdbError('Zero segment in direct procedure')
        name_start=35
        terminator=body.find(b'\0',name_start)
        if terminator<0:raise PdbError('Unterminated direct procedure name')
        name=body[name_start:terminator].decode('utf-8','replace')
        records.append(DirectProcedure(name,seg,offset,typ,pos,pos+4+24,kind))
    return records

def patch_direct_type(stream, identity, new_index):
    """Patch exactly one existing, explicitly untyped S_[GL]PROC32 type slot."""
    name,segment,offset=identity
    matches=[r for r in direct_records(stream) if
             (r.name,r.segment,r.offset)==(name,segment,offset)]
    if len(matches)!=1:
        raise PdbError('Expected exactly one direct S_[GL]PROC32 record; S_PUB32/S_PROCREF cannot be attached')
    rec=matches[0]
    if rec.type_index!=0:
        raise PdbError('Refusing to overwrite an existing procedure type association')
    updated=bytearray(stream)
    struct.pack_into('<I',updated,rec.type_field_offset,new_index)
    return bytes(updated),rec
