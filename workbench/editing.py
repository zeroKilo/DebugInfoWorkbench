"""Conservative, composable, candidate-only CodeView TPI editing.

Same-index complete UDT repair is opt-in, tightly bounded and externally evidenced.
No type-index relocation or general namespace replacement is supported.
"""
from dataclasses import dataclass, replace
from pathlib import Path
import struct
import re
from . import codeview, msf, types
from .errors import PdbError

LF_BITFIELD=0x1205
LF_FIELDLIST=0x1203
LF_MODIFIER=0x1001
LF_POINTER=0x1002
CV_PTR_MODE_REF=1
CV_PTR_MODE_RVREF=4
LF_ARRAY=0x1503
LF_ENUMERATE=0x1502
LF_PAD_BASE=0xf0
UINT32_MAX=0xffffffff
# Minimal, unambiguous CodeView primitive types. Additional types can be supplied
# by type index; unsupported primitive sizes cannot be claimed complete.
BUILTINS={
    'int8':(0x0068,1),'uint8':(0x0069,1),'char':(0x0070,1),
    'int16':(0x0072,2),'uint16':(0x0073,2),
    'int32':(0x0074,4),'uint32':(0x0075,4),
    'int64':(0x0076,8),'uint64':(0x0077,8),
    'float32':(0x0040,4),'float64':(0x0041,8),
    'bool8':(0x0030,1),
    # Explicit CodeView fundamental integral aliases used by Clang/MSVC.
    'cv_schar':(0x0010,1),'cv_short':(0x0011,2),
    'cv_long':(0x0012,4),'cv_quad':(0x0013,8),
    'cv_uchar':(0x0020,1),'cv_ushort':(0x0021,2),
    'cv_ulong':(0x0022,4),'cv_uquad':(0x0023,8),
    # Exact native wchar_t (T_WCHAR); never rewrite legacy uint16 or ushort.
    'cv_wchar':(0x0071,2),
    # G7.2 callable-signature return primitive; v14 high-level admission only.
    'cv_64pvoid':(0x0603,8),
    # G7.4 exact near64 simple-pointer leaf identities; opt-in admission in v15.
    'cv_64puchar':(0x0620,8), 'cv_64pushort':(0x0621,8),
    'cv_64pfloat32':(0x0640,8), 'cv_64pint32':(0x0674,8),
}
# Numeric C++ layouts must carry user-provided evidence. We check storage only.
@dataclass(frozen=True)
class Field:
    name: str
    type: int | str
    offset: int
    size: int | None = None
    access: str = 'public'

@dataclass(frozen=True)
class BitField:
    """Compiler-evidenced LF_BITFIELD storage; position is inside a storage unit."""
    name: str
    underlying_type: int | str
    storage_offset: int
    bit_length: int
    bit_position: int
    access: str = 'public'

@dataclass(frozen=True)
class VFuncTab:
    """Non-instance LF_VFUNCTAB (0x1409) field-list entry for a class vfptr.

    `pointer_type` is an existing LF_POINTER type index (or a name) whose referent
    is a complete struct/class (e.g. a caller-authored slot UDT) or an LF_VTSHAPE.
    The entry has no offset and occupies no instance storage.
    """
    pointer_type: int | str

@dataclass(frozen=True)
class VirtualMethod:
    """Non-instance LF_ONEMETHOD field-list entry for a class virtual method.

    `signature` is an existing LF_MFUNCTION type index. `slot_offset` is the
    CodeView vbaseoff (vftable slot byte offset) emitted only for introducing
    virtual methods (mprop 4 or 6); it must be None otherwise. `attributes`
    is the raw CodeView method attribute mask (access bits 0-1, mprop bits 2-4,
    extra bits 5-9); None selects public virtual (0x7), or public introducing
    virtual (0x13) when slot_offset is given.
    """
    name: str
    signature: int | str
    slot_offset: int | None = None
    attributes: int | None = None

@dataclass(frozen=True)
class Reference:
    """Unambiguous procedure argument/return T& or T&& specification.

    const qualifies the *referent* (via LF_MODIFIER), not the reference itself.
    This is a CodeView type request, never a source/ABI certification.
    """
    target: int | str
    const: bool = False
    rvalue: bool = False

@dataclass(frozen=True)
class Base:
    type: int | str
    offset: int = 0
    size: int | None = None
    access: str = 'public'


# CV_fldattr_t access bits; no other method, virtual, pseudo or inherited flags
# may be inferred from these native field declarations.
_NATIVE_ACCESS_BITS = {'private': 1, 'protected': 2, 'public': 3}

def native_access_bits(access):
    """Strict public access grammar; bool/numeric/unknown CV attributes fail closed."""
    if type(access) is not str or access not in _NATIVE_ACCESS_BITS:
        raise PdbError('Unsupported native CodeView access attribute')
    return _NATIVE_ACCESS_BITS[access]

def _text(s):
    if not isinstance(s,str) or not s or '\x00' in s or len(s.encode('utf-8'))>4096:
        raise PdbError('Invalid CodeView name')
    return s.encode('utf-8')+b'\x00'

def numeric(n):
    """Encode a CodeView LF_NUMERIC, handling positive/negative 64-bit values."""
    if isinstance(n,bool) or not isinstance(n,int):raise PdbError('Numeric leaf must be an integer')
    if 0<=n<0x8000:return struct.pack('<H',n)
    if -0x80<=n<0:return struct.pack('<Hb',0x8000,n)
    if -0x8000<=n<0:return struct.pack('<Hh',0x8001,n)
    if -0x80000000<=n<0:return struct.pack('<Hi',0x8003,n)
    if -2**63<=n<0:return struct.pack('<Hq',0x8009,n)
    if n<=0xffff:return struct.pack('<HH',0x8002,n)
    if n<=UINT32_MAX:return struct.pack('<HI',0x8004,n)
    if n<=2**64-1:return struct.pack('<HQ',0x800a,n)
    raise PdbError('Numeric leaf out of supported range')

def _pad(size):
    need=(-size)%4
    return bytes(range(0xf0+need,0xf0,-1))

def encode_record(kind,payload):
    if not isinstance(payload,bytes):raise PdbError('Record payload must be bytes')
    raw=struct.pack('<H',kind)+payload
    raw+=_pad(len(raw)+2)
    if len(raw)>0xffff:raise PdbError('CodeView record exceeds 16-bit size')
    return struct.pack('<H',len(raw))+raw

def _fieldlist(entries):
    payload=b''
    for record in entries:
        payload+=record+_pad(len(payload)+len(record))
    return encode_record(LF_FIELDLIST,payload)

def _fresh_udt_properties(editor, kind, value, evidence):
    """Bounded explicit property admission, never an inferred ABI certification."""
    if type(value) is not int or value not in (0, 0x0002):
        raise PdbError('Unsupported explicit UDT property mask')
    if not isinstance(evidence, (tuple, list)) or any(
            not isinstance(ref, str) or not ref.strip() for ref in evidence):
        raise PdbError('Invalid UDT property evidence references')
    if value or evidence:
        if (editor.source is not None or editor.original_record_bytes or
                editor.header['end_index'] != 0x1000):
            raise PdbError('Explicit UDT properties require isolated fresh graph')
        if kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE):
            raise PdbError('Explicit UDT properties require class or structure')
        if not evidence:
            raise PdbError('Explicit UDT properties require evidence')
    return value

def _structure(name,size,field_index,count,kind=codeview.LF_STRUCTURE,forward=False,unique_name=None,options=0):
    if kind not in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION):
        raise PdbError('Unsupported structure kind')
    if size<0 or count<0 or count>65535:raise PdbError('Invalid native size or field count')
    if (type(options) is not int or options not in (0,0x200,0x2,0x202) or
            (options & 2 and (forward or kind == codeview.LF_UNION))):
        raise PdbError('Unsupported CodeView UDT completion options')
    if bool(options&0x200)!=bool(unique_name):
        raise PdbError('Unique UDT option requires original unique name')
    prop=options | (0x80 if forward else 0)
    suffix=_text(name)+(_text(unique_name) if unique_name else b'')
    if kind==codeview.LF_UNION:
        payload=struct.pack('<HHI',count,prop,field_index)+numeric(size)+suffix
    else:
        payload=struct.pack('<HHIII',count,prop,field_index,0,0)+numeric(size)+suffix
    return encode_record(kind,payload)

def _enum(name,underlying,field_idx,count,forward=False,*,unique_name=None,options=0):
    if options not in (0,0x200) or bool(options&0x200)!=bool(unique_name):
        raise PdbError('Unsupported enum properties/unique name')
    prop=options | (0x80 if forward else 0)
    return encode_record(codeview.LF_ENUM,struct.pack('<HHII',count,prop,underlying,field_idx)+_text(name)+(_text(unique_name) if unique_name else b''))

def _checked_enum_entries(values,idx,size):
    if len(values)>65535:raise PdbError('Too many enum values')
    seen=set();encoded=[]
    for item in values:
        if not isinstance(item,(list,tuple)) or len(item)!=2:
            raise PdbError('Enum entries must be (name, value)')
        label,value=item;_text(label)
        if label in seen:raise PdbError('Duplicate enumerator: '+label)
        seen.add(label)
        if not isinstance(value,int) or isinstance(value,bool):raise PdbError('Enum value must be integer')
        signed=idx in (0x0068,0x0070,0x0072,0x0074,0x0076,
                       0x0010,0x0011,0x0012,0x0013)
        minimum=-(1<<(size*8-1)) if signed else 0
        maximum=(1<<(size*8-1))-1 if signed else (1<<(size*8))-1
        if not minimum<=value<=maximum:raise PdbError('Enum value exceeds underlying width')
        encoded.append(struct.pack('<HH',LF_ENUMERATE,3)+numeric(value)+_text(label))
    return encoded

class Editor:
    """Append externally verified CodeView definitions to supported TPI streams.

    Operations don't edit the input PDB. Validation prevents accidental type
    overwrites, unsupported TPI hash layouts, missing type references, and native-size
    overlaps/gaps (unless gaps are explicitly allowed).
    """
    def __init__(self,source):
        from .pdb import PDB
        self.source=Path(source)
        with PDB(source) as db:
            self.original_stream=db.msf.read_stream(2)
            self.header=db.tpi()
            self.records=list(self.header['records'])
            self.block_size=db.msf.block_size
        if not self.original_stream or len(self.original_stream)<56:raise PdbError('TPI stream unavailable')
        self.indexed_metadata=None
        hs,aux=struct.unpack_from('<HH',self.original_stream,20)
        if hs!=0xffff or aux!=0xffff:
            if hs==0xffff:raise PdbError('Unsupported auxiliary-only indexed TPI')
            from . import indexed_tpi
            try:
                with PDB(source) as db:
                    self._indexed_hash_stream=db.msf.read_stream(hs)
                    self.indexed_metadata=indexed_tpi.inspect(self.original_stream,self._indexed_hash_stream)
            except PdbError as exc:
                raise PdbError('TPI hash/index streams present but unsupported: '+str(exc)) from exc
        if self.header['first_index']!=0x1000:
            raise PdbError('Unsupported TPI index base')
        self.original_record_bytes={}
        pos=struct.unpack_from('<I',self.original_stream,4)[0]
        for r in self.records:
            length=struct.unpack_from('<H',self.original_stream,pos)[0]+2
            self.original_record_bytes[r.index]=self.original_stream[pos:pos+length]
            pos+=length
        if pos!=len(self.original_stream):raise PdbError('Unexpected TPI record data beyond declared bounds')
        self.by_index={r.index:r for r in self.records}
        self.by_name={}
        for r in self.records:
            if r.name:self.by_name.setdefault(r.name,[]).append(r)
        self.appends=[];self.replacements={};self.operations=[];self.completed_staged=set()
        self.direct_links=[];self._symbol_data=None;self._symbol_stream_idx=None
        self.module_links=[];self._module_data={};self._module_symbol_bytes={};self._module_insertions={}
        self._dbi_data=None
        self.public_links=[];self._public_updates={};self._assessed_public=None
        self._original_count=len(self.records)
        self._first_index=self.header['first_index']

    @property
    def next_index(self):return self.header['end_index']+len(self.appends)

    def _add(self,encoded):
        idx=self.next_index
        kind=struct.unpack_from('<H',encoded,2)[0]
        r=codeview.decode_type(idx,kind,encoded[4:])
        self.appends.append(encoded)
        self.by_index[idx]=r
        if r.name:self.by_name.setdefault(r.name,[]).append(r)
        return idx

    def _unique(self,name):
        _text(name)
        if self.by_name.get(name):raise PdbError('Type name already exists: '+name)

    def _resolve(self,value,*,allow_forward=False):
        if isinstance(value,bool):raise PdbError('Invalid type index')
        if isinstance(value,str):
            if value in BUILTINS:return BUILTINS[value][0],BUILTINS[value][1]
            found=[r for r in self.by_name.get(value,[]) if allow_forward or not r.forward]
            if len(found)!=1:raise PdbError('Type name requires exactly one complete definition: '+value)
            return self._resolve(found[0].index,allow_forward=allow_forward)
        if not isinstance(value,int) or value<0 or value>UINT32_MAX:raise PdbError('Invalid type index')
        if value<0x1000:
            sizes={v[0]:v[1] for v in BUILTINS.values()}
            return value,sizes.get(value)
        if value not in self.by_index:raise PdbError('Undefined user-defined type index 0x%x'%value)
        r=self.by_index[value]
        if r.kind not in (LF_MODIFIER,LF_POINTER,LF_ARRAY,codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION,codeview.LF_ENUM,codeview.LF_INTERFACE):
            raise PdbError('Not a value-type CodeView record: 0x%x'%value)
        if r.kind==codeview.LF_ENUM and len(r.payload)>=8:
            underlying=struct.unpack_from('<I',r.payload,4)[0]
            return value,{v[0]:v[1] for v in BUILTINS.values()}.get(underlying)
        if r.kind==LF_MODIFIER:
            if len(r.payload)!=8:
                raise PdbError('Malformed LF_MODIFIER record')
            underlying,flags=struct.unpack_from('<IH',r.payload)
            if flags & ~3 or not flags:
                raise PdbError('Unsupported LF_MODIFIER qualifiers')
            _,width=self._resolve(underlying,allow_forward=allow_forward)
            return value,width
        if r.kind==LF_POINTER and len(r.payload)>=8:
            attr=struct.unpack_from('<I',r.payload,4)[0]
            return value,(attr>>13)&0x3f
        if r.kind==LF_ARRAY and len(r.payload)>=10:
            size,_=codeview.numeric_leaf(r.payload,8)
            return value,size
        if r.forward and not allow_forward:raise PdbError('Cannot embed incomplete forward type by value')
        return value,r.size

    def _is_cv_void(self, idx):
        seen=set()
        while idx >= 0x1000 and idx not in seen:
            seen.add(idx)
            record=self.by_index.get(idx)
            if record is None or record.kind != LF_MODIFIER:
                return False
            idx=struct.unpack_from('<I',record.payload)[0]
        return idx == 3

    def add_pointer(self,pointee,*,const=False):
        """Append a Windows x64 (8-byte) LF_POINTER record; returns new TPI index.

        Besides value types, an LF_VTSHAPE index is accepted as the referent.
        """
        if (isinstance(pointee,int) and not isinstance(pointee,bool) and
                pointee in self.by_index and self.by_index[pointee].kind==codeview.LF_VTSHAPE):
            idx=pointee
        else:
            idx,_=self._resolve(pointee,allow_forward=True)
        attr=0x1000c | (0x400 if const else 0)
        result=self._add(encode_record(LF_POINTER,struct.pack('<II',idx,attr)))
        self.operations.append({'action':'add_pointer','index':result,'to':idx})
        return result

    def add_vtshape(self,slots):
        """Append an LF_VTSHAPE (0x000a) record from generic slot kinds.

        slots is a sequence of slot-kind integers: 0 near, 1 far, 2 near32,
        3 far32, 4 unused, 5 near64. A single integer means that many near64
        slots. Descriptors are packed two per byte, first slot in the high nibble.
        """
        if isinstance(slots,bool):
            raise PdbError('VTSHAPE slots must be integers 0..5')
        if isinstance(slots,int):
            slots=[5]*slots
        if isinstance(slots,(str,bytes)):
            raise PdbError('VTSHAPE slots must be integers 0..5')
        try:
            slots=list(slots)
        except TypeError:
            raise PdbError('VTSHAPE slots must be integers 0..5')
        if not slots:
            raise PdbError('VTSHAPE requires at least one slot')
        for s in slots:
            if type(s) is not int or not 0<=s<=5:
                raise PdbError('VTSHAPE slot kind must be 0..5')
        payload=struct.pack('<H',len(slots))
        for i in range(0,len(slots),2):
            payload+=bytes([(slots[i]<<4)|(slots[i+1] if i+1<len(slots) else 0)])
        result=self._add(encode_record(codeview.LF_VTSHAPE,payload))
        self.operations.append({'action':'add_vtshape','index':result,'slots':list(slots)})
        return result

    def add_callable_pointer(self, signature_index: int, *, pointer_width: int = 8) -> int:
        """Append a canonical x64 near64 pointer to a validated callable signature.

        Unlike add_pointer(), the target is LF_PROCEDURE/LF_MFUNCTION rather
        than a storage/value type.  Fully inspect the existing signature and its
        type references before staging any record; no ABI/source certification.
        """
        from . import procedures
        if type(pointer_width) is not int or pointer_width != 8:
            raise PdbError('Only 8-byte x64 callable pointers are supported')
        if type(signature_index) is not int or not 0x1000 <= signature_index <= UINT32_MAX:
            raise PdbError('Callable pointer requires an existing procedure TypeIndex')
        signature = self.by_index.get(signature_index)
        if signature is None or signature.kind not in (procedures.LF_PROCEDURE,
                                                       procedures.LF_MFUNCTION):
            raise PdbError('Callable pointer target must be LF_PROCEDURE/LF_MFUNCTION')
        # This decoder checks the exact procedure/argument-list record shape,
        # calling convention, owner/receiver relationship, and all referenced
        # user-defined TypeIndices.  Fail before _add() on an unsupported graph.
        decoded = procedures.decode_type(signature_index, self.by_index)
        if decoded.member:
            owner = self.by_index.get(decoded.owner_type)
            if owner is None or owner.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE):
                raise PdbError('Callable method owner must be a class/structure')
        supported_primitives = {index for index, _ in BUILTINS.values()}
        if decoded.return_type < 0x1000 and decoded.return_type not in supported_primitives | {3}:
            raise PdbError('Unsupported callable return primitive')
        if any(t < 0x1000 and t not in supported_primitives for t in decoded.parameters):
            raise PdbError('Unsupported callable parameter primitive')
        result = self._add(encode_record(LF_POINTER, struct.pack('<II', signature_index, 0x1000c)))
        self.operations.append({'action':'add_callable_pointer', 'index':result,
                                'signature_index':signature_index, 'pointer_width':8,
                                'status':'CANDIDATE_ONLY'})
        return result

    def add_modifier(self, target, *, const=False, volatile=False, _fresh_void=False):
        """Build LF_MODIFIER for qualifiers of the referenced/pointed-to type.

        Unlike add_pointer(const=True), `const` here qualifies target T itself.
        Incomplete UDTs are acceptable only via another indirection layer.
        """
        if not isinstance(const,bool) or not isinstance(volatile,bool) or not (const or volatile):
            raise PdbError('LF_MODIFIER requires supported const/volatile qualifiers')
        idx,_=self._resolve(target,allow_forward=True)
        if idx==3 and not (_fresh_void and self.source is None and not self.original_record_bytes and self.header['end_index']==0x1000):
            raise PdbError('Cannot qualify void with this bounded API')
        flags=(1 if const else 0)|(2 if volatile else 0)
        result=self._add(encode_record(LF_MODIFIER,struct.pack('<IH',idx,flags)))
        self.operations.append({'action':'add_modifier','index':result,'to':idx,'flags':flags})
        return result

    def add_reference(self, referent, *, const=False, rvalue=False):
        """Create an x64 LF_POINTER in lvalue/rvalue reference mode.

        For const T&, const qualifies T through LF_MODIFIER, NOT the reference
        pointer attributes. Supports pointers to incomplete named UDTs.
        """
        if not isinstance(const,bool) or not isinstance(rvalue,bool):
            raise PdbError('Invalid reference qualifiers')
        idx,_=self._resolve(referent,allow_forward=True)
        if self._is_cv_void(idx):raise PdbError('Reference to void is unsupported')
        if const:idx=self.add_modifier(idx,const=True)
        mode=CV_PTR_MODE_RVREF if rvalue else CV_PTR_MODE_REF
        result=self._add(encode_record(LF_POINTER,struct.pack('<II',idx,0x1000c|(mode<<5))))
        self.operations.append({'action':'add_reference','index':result,'referent':idx,
                                'const':const,'rvalue':rvalue})
        return result

    def _plan_signature_type(self, value):
        """Resolve a signature type before mutating the editor's candidate graph."""
        if isinstance(value,Reference):
            if not isinstance(value.const,bool) or not isinstance(value.rvalue,bool):
                raise PdbError('Invalid reference qualifiers')
            base,_=self._resolve(value.target,allow_forward=True)
            if base==3:raise PdbError('Reference to void is unsupported')
            return ('reference',base,value.const,value.rvalue)
        if isinstance(value,str):
            text=value.strip()
            if text.endswith('&'):
                rvalue=text.endswith('&&')
                base=text[:-(2 if rvalue else 1)].strip()
                const=False
                if base.startswith('const '):
                    const=True;base=base[6:].strip()
                if base.endswith(' const'):
                    if const:raise PdbError('Duplicate const referent qualifier')
                    const=True;base=base[:-6].strip()
                if not base or base.endswith(('*','&')) or base.startswith(('volatile ',)) or base.endswith(' volatile'):
                    raise PdbError('Unsupported reference declaration: '+text)
                idx,_=self._resolve(base,allow_forward=True)
                if self._is_cv_void(idx):raise PdbError('Reference to void is unsupported')
                return ('reference',idx,const,rvalue)
        idx,_=self._resolve(value)
        return ('plain',idx)

    def _emit_signature_type(self,plan):
        if plan[0]=='plain':return plan[1]
        return self.add_reference(plan[1],const=plan[2],rvalue=plan[3])

    def add_array(self,element,count,*,index_type='uint32'):
        """Append LF_ARRAY with a known element width and byte count."""
        idx,width=self._resolve(element)
        # The generic legacy editor may accept an explicitly sized enum-forward
        # field under independent layout evidence. A *new array element* has
        # no such exemption: enum/UDT forwards are never array storage.
        cursor=idx
        seen=set()
        while cursor>=0x1000 and cursor in self.by_index and cursor not in seen:
            seen.add(cursor)
            record=self.by_index[cursor]
            if record.forward:
                raise PdbError('Cannot embed incomplete forward type as an array element')
            if record.kind==LF_MODIFIER:
                cursor=struct.unpack_from('<I',record.payload)[0]
            else:
                break
        key,_=self._resolve(index_type)
        if width is None or width<=0:raise PdbError('Unknown array element width')
        if not isinstance(count,int) or isinstance(count,bool) or count<=0:raise PdbError('Array element count must be positive')
        if width*count>2**64-1:raise PdbError('Array total width exceeds 64 bits')
        new_idx=self._add(encode_record(LF_ARRAY,struct.pack('<II',idx,key)+numeric(width*count)+b'\x00'))
        self.operations.append({'action':'add_array','index':new_idx,'element':idx,'count':count,'size':width*count})
        return new_idx

    def add_forward(self,name,*,kind='struct'):
        self._unique(name)
        kinds={'struct':codeview.LF_STRUCTURE,'class':codeview.LF_CLASS,'union':codeview.LF_UNION,'enum':codeview.LF_ENUM}
        if kind not in kinds:raise PdbError('Unsupported forward type kind')
        if kind=='enum':raw=_enum(name,BUILTINS['int32'][0],0,0,True)
        else:raw=_structure(name,0,0,0,kinds[kind],True)
        idx=self._add(raw)
        self.operations.append({'action':'add_forward','name':name,'index':idx})
        return idx

    def _prepare_fields(self,fields,bases,size,allow_gaps,base_index=None,overlap_pairs=None):
        """Pure preflight; returns serialized entries, layout and pending bitfield leaves."""
        from .layout import Span,check_spans
        fields=list(fields);bases=list(bases)
        seen=set();items=[];spans=[];storage={};new_types=[]
        next_idx=self.next_index if base_index is None else base_index
        integral={x[0]:x[1] for k,x in BUILTINS.items() if k.startswith(('int','uint','cv_')) or k=='char'}
        for base in bases:
            if not isinstance(base,Base):raise PdbError('Bases must be Base instances')
            idx,actual=self._resolve(base.type)
            if idx<0x1000 or self.by_index[idx].kind not in (codeview.LF_STRUCTURE,codeview.LF_CLASS):
                raise PdbError('Base must reference a complete struct or class')
            if actual is None and base.size is None:raise PdbError('Unknown base width; supply size explicitly')
            width=base.size if base.size is not None else actual
            if actual is not None and width!=actual:raise PdbError('Base width contradicts resolved type')
            if not isinstance(base.offset,int) or base.offset<0 or width<=0:raise PdbError('Invalid base offset/size')
            items.append(struct.pack('<HHI',codeview.LF_BCLASS,native_access_bits(base.access),idx)+numeric(base.offset))
            spans.append(Span('base 0x%x'%idx,base.offset,width))
        vfunctab=False
        for field in fields:
            if isinstance(field,VirtualMethod):
                from . import procedures
                _text(field.name)
                if field.name in seen:raise PdbError('Duplicate member name: '+field.name)
                seen.add(field.name)
                if type(field.signature) is not int:
                    raise PdbError('VirtualMethod signature must be an LF_MFUNCTION type index')
                method=self.by_index.get(field.signature)
                if method is None or method.kind!=procedures.LF_MFUNCTION:
                    raise PdbError('VirtualMethod signature must reference an LF_MFUNCTION')
                attr=field.attributes
                if attr is None:
                    attr=0x13 if field.slot_offset is not None else 0x7
                if type(attr) is not int or attr<0 or attr>0x3ff:
                    raise PdbError('Invalid method attribute mask')
                mprop=(attr>>2)&7
                if mprop==7:
                    raise PdbError('Invalid method attribute mask')
                if mprop in (4,6):
                    if type(field.slot_offset) is not int or not -0x80000000<=field.slot_offset<=0x7fffffff:
                        raise PdbError('Introducing virtual method requires a signed 32-bit slot_offset')
                elif field.slot_offset is not None:
                    raise PdbError('slot_offset requires an introducing virtual method attribute')
                raw=struct.pack('<HHI',codeview.LF_ONEMETHOD,attr,field.signature)
                if mprop in (4,6):raw+=struct.pack('<i',field.slot_offset)
                items.append(raw+_text(field.name))
                continue
            if isinstance(field,VFuncTab):
                if vfunctab:raise PdbError('Duplicate LF_VFUNCTAB member')
                value=field.pointer_type
                if isinstance(value,int) and not isinstance(value,bool) and value in self.by_index:
                    idx=value
                else:
                    idx,_=self._resolve(value)
                ptr=self.by_index.get(idx)
                if ptr is None or ptr.kind!=LF_POINTER or len(ptr.payload)!=8:
                    raise PdbError('LF_VFUNCTAB requires an LF_POINTER type')
                target=self.by_index.get(struct.unpack_from('<I',ptr.payload)[0])
                if target is None or not (target.kind==codeview.LF_VTSHAPE or
                        (target.kind in (codeview.LF_STRUCTURE,codeview.LF_CLASS) and not target.forward)):
                    raise PdbError('LF_VFUNCTAB pointer must reference a complete struct/class or LF_VTSHAPE')
                items.append(struct.pack('<HHI',codeview.LF_VFUNCTAB,0,idx))
                vfunctab=True
                continue
            if not isinstance(field,(Field,BitField)):raise PdbError('Members must be Field or BitField instances')
            _text(field.name)
            native_access_bits(field.access)
            if field.name in seen:raise PdbError('Duplicate member name: '+field.name)
            seen.add(field.name)
            if isinstance(field,BitField):
                idx,width=self._resolve(field.underlying_type)
                if idx not in integral or width!=integral[idx]:
                    raise PdbError('Bitfield underlying must be supported integral primitive (not unknown enum)')
                off,length,pos=field.storage_offset,field.bit_length,field.bit_position
                if any(type(x)!=int for x in (off,length,pos)) or off<0 or length<=0 or length>width*8 or pos<0 or pos+length>width*8:
                    raise PdbError('Invalid bitfield storage, width or position')
                if off+width>size:raise PdbError('Bitfield storage outside containing UDT')
                key=(off,width)
                for (prev_off,prev_width) in storage:
                    if key!=(prev_off,prev_width) and off<prev_off+prev_width and prev_off<off+width:
                        raise PdbError('Partially overlapping bitfield storage units')
                mask=((1<<length)-1)<<pos
                if storage.get(key,0)&mask:raise PdbError('Overlapping bitfield masks')
                if key not in storage:spans.append(Span('bitfield-storage@%d'%off,off,width))
                storage[key]=storage.get(key,0)|mask
                bit_index=next_idx+len(new_types)
                new_types.append(encode_record(LF_BITFIELD,struct.pack('<IBB',idx,length,pos)))
                items.append(struct.pack('<HHI',codeview.LF_MEMBER,native_access_bits(field.access),bit_index)+numeric(off)+_text(field.name))
            else:
                if type(field.offset)!=int or field.offset<0:raise PdbError('Invalid member offset')
                idx,actual=self._resolve(field.type)
                if actual is None and field.size is None:raise PdbError('Member size not known; provide explicit size evidence')
                width=field.size if field.size is not None else actual
                if type(width)!=int or width<=0:raise PdbError('Invalid member size')
                if actual is not None and width!=actual:raise PdbError('Member width contradicts resolved type')
                items.append(struct.pack('<HHI',codeview.LF_MEMBER,native_access_bits(field.access),idx)+numeric(field.offset)+_text(field.name))
                spans.append(Span(field.name,field.offset,width))
        approved = frozenset(overlap_pairs or ())
        if approved:
            known = {f.name for f in fields if isinstance(f,Field)}
            if any(not isinstance(pair,frozenset) or len(pair)!=2 or not pair <= known
                   for pair in approved):
                raise PdbError('Invalid or unknown direct-member overlay pair')
            for i,left in enumerate(spans):
                for right in spans[i+1:]:
                    if left.offset < right.offset+right.size and right.offset < left.offset+left.size:
                        if frozenset((left.name,right.name)) not in approved:
                            raise PdbError('Undeclared direct-member/base/bitfield overlap')
        report=check_spans(size,spans,allow_overlaps=bool(approved))
        if not report['within_bounds'] or (report['overlaps'] and not approved):
            raise PdbError('Member/base ranges overlap or extend beyond structure bounds: '+str(report))
        if report['gaps'] and not allow_gaps:
            raise PdbError('Uncovered layout ranges; provide all storage or set allow_gaps=True with evidence')
        report['bitfields']=len(new_types)
        return items,report,new_types

    def _fields(self,fields,bases,size,allow_gaps,overlap_pairs=None):
        items,report,new_types=self._prepare_fields(fields,bases,size,allow_gaps,overlap_pairs=overlap_pairs)
        for raw in new_types:self._add(raw)
        return items,report

    def _union_fields(self,fields,size):
        """Conservative LF_UNION: zero-offset ordinary arms, full max-width envelope.

        No bitfields, zero-size/empty arms, bases, or tail-only storage guesses.
        The union is authoritative only for the caller-supplied native evidence.
        """
        fields=list(fields)
        if not fields:raise PdbError('Union requires at least one evidenced arm')
        entries=[];seen=set();maximum=0
        for field in fields:
            if not isinstance(field,Field):
                raise PdbError('Union currently admits ordinary LF_MEMBER fields only')
            _text(field.name)
            if field.name in seen or type(field.offset) is not int or field.offset!=0:
                raise PdbError('Duplicate union arm or nonzero union offset')
            seen.add(field.name)
            idx,actual=self._resolve(field.type)
            width=field.size if field.size is not None else actual
            if type(width) is not int or width<=0 or (actual is not None and actual!=width):
                raise PdbError('Invalid or unsupported union arm width')
            if width>size:raise PdbError('Union arm exceeds declared native size')
            maximum=max(maximum,width)
            entries.append(struct.pack('<HHI',codeview.LF_MEMBER,native_access_bits(field.access),idx)+numeric(0)+_text(field.name))
        if maximum!=size:raise PdbError('Union size not covered by any admitted arm')
        return entries,{'within_bounds':True,'gaps':[],'overlaps':'intentional_union','bitfields':0}

    def add_structure(self,name,size,fields=(),*,bases=(),kind='struct',allow_gaps=False,overlap_pairs=None,udt_properties=0,property_evidence=()):
        self._unique(name)
        kinds={'struct':codeview.LF_STRUCTURE,'class':codeview.LF_CLASS,'union':codeview.LF_UNION}
        if kind not in kinds:raise PdbError('Unknown type kind')
        if kind=='union' and bases:raise PdbError('Union cannot have base classes')
        options=_fresh_udt_properties(self,kinds[kind],udt_properties,property_evidence)
        if not isinstance(size,int) or isinstance(size,bool) or size<=0:raise PdbError('Complete structures must have a positive native size')
        entries,report=(self._union_fields(fields,size) if kind=='union' else self._fields(fields,bases,size,allow_gaps,overlap_pairs))
        fidx=self._add(_fieldlist(entries)) if entries else 0
        idx=self._add(_structure(name,size,fidx,len(entries),kinds[kind],options=options))
        self.operations.append({'action':'add_structure','name':name,'index':idx,'field_list':fidx,'layout':report,'allow_gaps':allow_gaps})
        if property_evidence:
            self.operations[-1].update(udt_properties=options,property_evidence=sorted(set(property_evidence)))
        return idx

    def complete_forward(self,name,size,fields=(),*,bases=(),allow_gaps=False,overlap_pairs=None,udt_properties=0,property_evidence=()):
        if not isinstance(size,int) or isinstance(size,bool) or size<=0:
            raise PdbError('Complete structures must have a positive native size')
        matches=self.by_name.get(name,[])
        if len(matches)!=1 or not matches[0].forward or matches[0].index in self.replacements or matches[0].index in self.completed_staged:
            raise PdbError('Exactly one unmodified forward declaration required: '+name)
        existing=matches[0]
        explicit=_fresh_udt_properties(self,existing.kind,udt_properties,property_evidence)
        unique_name=None;options=0
        if self.indexed_metadata is not None and existing.index<self.header['end_index']:
            props=struct.unpack_from('<H',existing.payload,2)[0]
            if props not in (0x80,0x280):
                raise PdbError('Indexed forward completion with unsupported CodeView properties')
            options=props&~0x80
            if options:
                _,name_pos=codeview.numeric_leaf(existing.payload,16)
                name_end=existing.payload.find(b'\0',name_pos)
                unique_end=existing.payload.find(b'\0',name_end+1)
                if name_end<0 or unique_end<=name_end+1:
                    raise PdbError('Missing unique name in indexed forward declaration')
                unique_name=existing.payload[name_end+1:unique_end].decode('utf-8','strict')
        if existing.kind not in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION):
            raise PdbError('Only class/struct/union forwards supported')
        if existing.kind==codeview.LF_UNION:
            if bases:raise PdbError('Union cannot have base classes')
            entries,report=self._union_fields(fields,size)
        else:
            entries,report=self._fields(fields,bases,size,allow_gaps,overlap_pairs)
        fidx=self._add(_fieldlist(entries)) if entries else 0
        raw=_structure(name,size,fidx,len(entries),existing.kind,unique_name=unique_name,options=options|explicit)
        if existing.index>=self.header['end_index']:
            self.appends[existing.index-self.header['end_index']]=raw
            self.completed_staged.add(existing.index)
        else:
            self.replacements[existing.index]=raw
        self.by_index[existing.index]=codeview.decode_type(existing.index,existing.kind,raw[4:])
        self.by_name[name]=[self.by_index[existing.index]]
        self.operations.append({'action':'complete_forward','name':name,'index':existing.index,'field_list':fidx,'layout':report,'allow_gaps':allow_gaps})
        if property_evidence:
            self.operations[-1].update(udt_properties=explicit,property_evidence=sorted(set(property_evidence)))
        return existing.index

    @staticmethod
    def _enum_primitive(underlying, exact_cv):
        legacy = {'int8','uint8','int16','uint16','int32','uint32','int64','uint64'}
        cv = {'cv_schar','cv_uchar','cv_short','cv_ushort',
              'cv_long','cv_ulong','cv_quad','cv_uquad'}
        if type(underlying) is not str or underlying not in (legacy | (cv if exact_cv else set())):
            raise PdbError('Unsupported enum underlying primitive')
        return BUILTINS[underlying]

    def add_enum_forward(self,name,*,underlying='int32',unique_name=None,exact_cv=False):
        """Create an exact empty LF_ENUM, optionally preserving its decorated identity."""
        self._unique(name)
        idx,size=self._enum_primitive(underlying,exact_cv)
        if not exact_cv and unique_name is not None:
            raise PdbError('Enum unique names require exact_cv opt-in')
        if unique_name is not None:
            _text(unique_name)
        new_idx=self._add(_enum(name,idx,0,0,forward=True,unique_name=unique_name,
                                options=0x200 if unique_name is not None else 0))
        self.operations.append({'action':'add_enum_forward','name':name,
                                'index':new_idx,'underlying':idx,
                                'unique_name':unique_name})
        return new_idx

    def add_enum(self,name,values,*,underlying='int32',unique_name=None,exact_cv=False,explicit_empty_fieldlist=False):
        self._unique(name)
        idx,size=self._enum_primitive(underlying,exact_cv)
        if not exact_cv and unique_name is not None:
            raise PdbError('Enum unique names require exact_cv opt-in')
        if unique_name is not None:
            _text(unique_name)
        encoded=_checked_enum_entries(list(values),idx,size)
        fidx=self._add(_fieldlist(encoded)) if encoded or explicit_empty_fieldlist else 0
        new_idx=self._add(_enum(name,idx,fidx,len(encoded),unique_name=unique_name,
                                options=0x200 if unique_name is not None else 0))
        self.operations.append({'action':'add_enum','name':name,'index':new_idx,
                                'field_list':fidx,'count':len(encoded),
                                'unique_name':unique_name})
        return new_idx

    def complete_enum_forward(self, name, enumerators, underlying, evidence):
        """Complete exactly one existing LF_ENUM forward in place, candidate-only.

        Requires independent source-declaration and enumerator evidence. The
        original underlying primitive and its width/sign must match exactly.
        Existing index references are never relocated or rewritten.
        """
        from . import enum_diagnostics
        _text(name)
        if not isinstance(evidence,dict) or set(('source','enumerators'))-set(evidence) or any(
                not isinstance(evidence[k],str) or not evidence[k].strip() for k in ('source','enumerators')):
            raise PdbError('Enum completion requires source and enumerators evidence references')
        matches=self.by_name.get(name,())
        if len(matches)!=1 or matches[0].kind!=codeview.LF_ENUM or not matches[0].forward:
            raise PdbError('Exactly one existing incomplete LF_ENUM is required: '+name)
        original=matches[0]
        if original.index in self.replacements or original.index in self.completed_staged:
            raise PdbError('Enum forward already completed: '+name)
        properties=enum_diagnostics.decode_enum_header(original)
        if properties['properties'] not in (0x80,0x280) or properties['count'] or properties['field_list']:
            raise PdbError('Unsupported enum-forward properties or nonempty original definition')
        underlying_idx,width=self._resolve(underlying)
        supported={x[0]:x[1] for k,x in BUILTINS.items() if k.startswith(('int','uint','cv_')) or k=='char'}
        if underlying_idx not in supported or width!=supported[underlying_idx] or underlying_idx!=properties['underlying']:
            raise PdbError('Enum underlying type, signedness or width not verified against original forward')
        options=properties['properties']&0x200
        if options and not properties['unique_name']:
            raise PdbError('Invalid enum unique name')
        # Resolve and validate every enumerator before allocating any type index.
        entries=_checked_enum_entries(list(enumerators),underlying_idx,width)
        if not entries:raise PdbError('Enum completion requires explicit nonempty enumerators')
        if original.index>=self.header['end_index']:
            # A forward authored in this transaction can also be completed in place.
            if original.index<self.header['end_index'] or original.index-self.header['end_index']>=len(self.appends):
                raise PdbError('Missing staged forward declaration')
        # Precompute both records before any staged mutation (fail-closed).
        encoded_fields=_fieldlist(entries)
        fidx=self.next_index
        raw=_enum(name,underlying_idx,fidx,len(entries),unique_name=properties['unique_name'],options=options)
        self._add(encoded_fields)
        if original.index>=self.header['end_index']:
            self.appends[original.index-self.header['end_index']]=raw
            self.completed_staged.add(original.index)
        else:
            self.replacements[original.index]=raw
        completed=codeview.decode_type(original.index,codeview.LF_ENUM,raw[4:])
        self.by_index[original.index]=completed
        self.by_name[name]=[completed]
        self.operations.append({'action':'complete_enum_forward','name':name,'index':original.index,
                                'field_list':fidx,'underlying':underlying_idx,'count':len(entries),
                                'evidence':{k:evidence[k] for k in sorted(evidence)},
                                'status':'CANDIDATE_ONLY'})
        return original.index

    def complete_enum_unknown_underlying_forward(self,name,enumerators,underlying,*,evidence,owners):
        """Opt-in T_VOID -> evidenced primitive enum repair at ORIGINAL type index.

        `owners` must enumerate every direct by-value owner, including exact
        observed offset and containing size. Nested/unsupported uses are held.
        """
        from . import enum_diagnostics,repair
        repair.require_evidence(evidence,('source','enumerators','abi'))
        if type(evidence.get('enumerator_count'))!=int or evidence['enumerator_count']!=len(enumerators):
            raise PdbError('partial_or_unverified_enumerator_inventory')
        _text(name)
        matches=self.by_name.get(name,())
        if len(matches)!=1 or matches[0].kind!=codeview.LF_ENUM or not matches[0].forward:
            raise PdbError('unique_existing_enum_forward_required')
        old=matches[0]
        if old.index in self.replacements or old.index in self.completed_staged:
            raise PdbError('enum_forward_already_staged')
        header=enum_diagnostics.decode_enum_header(old)
        if header['underlying']!=0x0003 or header['properties'] not in (0x80,0x280) or header['count'] or header['field_list']:
            raise PdbError('not_supported_unknown_underlying_enum_forward')
        idx,width=self._resolve(underlying)
        integral={x[0]:x[1] for k,x in BUILTINS.items() if k.startswith(('int','uint','cv_')) or k=='char'}
        if idx not in integral or width!=integral[idx]:raise PdbError('exact_integral_primitive_required')
        if evidence.get('underlying_cv_index')!=idx or evidence.get('underlying_width')!=width:
            raise PdbError('underlying_width_or_signedness_not_proven')
        encoded=_checked_enum_entries(list(enumerators),idx,width)
        if not encoded:raise PdbError('enum_requires_complete_nonempty_inventory')
        proof=repair.dependency_users(list(self.by_index.values()),old.index)
        checked=repair.exact_owner_proof(proof['by_value_users'],owners,width)
        # Ensure the old enum index never gets relocated, and the indexed hash
        # writer understands this stream before allocating any new records.
        fields=_fieldlist(encoded);field_idx=self.next_index
        replacement=_enum(name,idx,field_idx,len(encoded),unique_name=header['unique_name'],options=header['properties']&0x200)
        self._add(fields)
        if old.index>=self.header['end_index']:
            self.appends[old.index-self.header['end_index']]=replacement
            self.completed_staged.add(old.index)
        else:self.replacements[old.index]=replacement
        completed=codeview.decode_type(old.index,old.kind,replacement[4:])
        self.by_index[old.index]=completed;self.by_name[name]=[completed]
        self.operations.append({'action':'repair_enum_unknown_underlying','index':old.index,
            'name':name,'old_underlying':0x0003,'new_underlying':idx,
            'field_list':field_idx,'owners':checked,'count':len(encoded),'evidence':dict(sorted(evidence.items())),
            'status':'CANDIDATE_ONLY'})
        return old.index

    def _check_same_layout_vfptr_repair(self,record,entries,layout):
        """Admit only a layout-identical vfptr re-expression for replace_complete."""
        old=self.by_index.get(record.field_list)
        if old is None or old.kind!=LF_FIELDLIST:
            raise PdbError('same_layout_vfptr_repair_requires_original_fieldlist')
        old_members,ok=codeview.parse_fieldlist(old.payload,allow_nested=False)
        if not ok:
            raise PdbError('same_layout_vfptr_repair_original_fieldlist_unparsed')
        if entries:
            new_members,ok=codeview.parse_fieldlist(_fieldlist(entries)[4:],allow_nested=False)
            if not ok:
                raise PdbError('same_layout_vfptr_repair_new_fieldlist_unparsed')
        else:
            new_members=[]
        layout_kinds=(codeview.LF_MEMBER,codeview.LF_BCLASS,codeview.LF_VBCLASS,codeview.LF_IVBCLASS)
        def signature(m):
            return (m.kind,m.name,m.offset,m.type_index,m.attributes)
        old_layout=[signature(m) for m in old_members if m.kind in layout_kinds]
        new_layout=[signature(m) for m in new_members if m.kind in layout_kinds]
        removed=[];i=0
        for item in old_layout:
            if i<len(new_layout) and new_layout[i]==item:
                i+=1
            else:
                removed.append(item)
        if i!=len(new_layout) or len(removed)!=1:
            raise PdbError('same_layout_vfptr_repair_layout_changed')
        kind,removed_name,removed_offset,removed_type,removed_attrs=removed[0]
        if kind!=codeview.LF_MEMBER:
            raise PdbError('same_layout_vfptr_repair_removed_member_not_data_field')
        pointer=self.by_index.get(removed_type)
        if pointer is None or pointer.kind!=LF_POINTER:
            raise PdbError('same_layout_vfptr_repair_removed_field_not_pointer')
        if not any(m.kind==codeview.LF_VFUNCTAB for m in new_members):
            raise PdbError('same_layout_vfptr_repair_requires_vfunctab')
        if not any(m.kind==codeview.LF_ONEMETHOD for m in new_members):
            raise PdbError('same_layout_vfptr_repair_requires_onemethod')
        if not layout.get('within_bounds',False) or layout.get('overlaps'):
            raise PdbError('same_layout_vfptr_repair_layout_invalid')
        _,width=self._resolve(removed_type)
        if width is None:
            raise PdbError('same_layout_vfptr_repair_pointer_width_unknown')
        if layout.get('gaps')!=[{'offset':removed_offset,'size':width}]:
            raise PdbError('same_layout_vfptr_repair_coverage_changed')
        bound=None
        for m in new_members:
            if m.kind!=codeview.LF_VFUNCTAB:
                continue
            ptr=self.by_index.get(m.type_index)
            if ptr is None or ptr.kind!=LF_POINTER:
                continue
            target=self.by_index.get(struct.unpack_from('<I',ptr.payload)[0])
            if target is not None and target.kind==codeview.LF_VTSHAPE:
                bound=struct.unpack_from('<H',target.payload)[0]*8
        if bound is not None:
            for m in new_members:
                if m.kind!=codeview.LF_ONEMETHOD:
                    continue
                vbase=(m.details or {}).get('vbase_offset')
                if vbase is not None and not 0<=vbase<bound:
                    raise PdbError('same_layout_vfptr_repair_slot_offset_out_of_range')

    def assess_type_repair_batch(self,plan):
        """Fail-closed pure assessment of bounded same-index UDT repair/downgrade."""
        from . import repair,enum_diagnostics
        if not isinstance(plan,(list,tuple)) or not plan:return {'status':'held','holds':[{'reason':'empty_repair_plan'}]}
        holds=[];staged=[];affected=[];next_index=self.next_index
        try:
            old_records=list(self.by_index.values())
            for item in plan:
                if not isinstance(item,dict):raise PdbError('invalid_repair_plan_row')
                name=item.get('name');mode=item.get('action');repair.require_evidence(item.get('evidence'),('source','abi'))
                _text(name)
                matches=[r for r in self.by_name.get(name,()) if r.kind in (codeview.LF_STRUCTURE,codeview.LF_CLASS) and not r.forward]
                chosen_index=item.get('type_index')
                if chosen_index is None:
                    if len(matches)!=1:raise PdbError('unique_complete_type_identity_required:'+str(name))
                    r=matches[0]
                else:
                    if type(chosen_index)!=int or chosen_index<0x1000:
                        raise PdbError('invalid_exact_repair_type_index')
                    r=self.by_index.get(chosen_index)
                    if r not in matches:raise PdbError('repair_index_name_or_complete_identity_mismatch')
                    if len(matches)>1:
                        if not item['evidence'].get('identity'):
                            raise PdbError('duplicate_complete_definitions_require_identity_evidence')
                        if 'unique_name' not in item:
                            raise PdbError('duplicate_complete_definitions_require_unique_name')
                if r.index in self.replacements or r.index in self.completed_staged:
                    raise PdbError('existing_type_already_staged')
                if any(x['index']==r.index for x in staged):raise PdbError('duplicate_repair_target:'+name)
                if mode not in ('replace_complete','downgrade_forward'):raise PdbError('unsupported_repair_action')
                same_layout=item.get('same_layout_vfptr_repair',False)
                if type(same_layout) is not bool:raise PdbError('invalid_same_layout_vfptr_repair_flag')
                if same_layout and mode!='replace_complete':raise PdbError('same_layout_vfptr_repair_requires_replace_complete')
                old_props=struct.unpack_from('<H',r.payload,2)[0]
                if old_props not in (0,0x200):raise PdbError('unsupported_existing_udt_properties')
                unique=None
                if old_props&0x200:
                    _,pos=codeview.numeric_leaf(r.payload,16)
                    end=r.payload.find(b'\x00',pos)
                    unique_end=r.payload.find(b'\x00',end+1)
                    if end<0 or unique_end<=end+1:raise PdbError('malformed_udt_unique_identity')
                    unique=r.payload[end+1:unique_end].decode('utf-8','strict')
                if 'unique_name' in item and item['unique_name']!=unique:
                    raise PdbError('repair_unique_name_mismatch')
                if len(matches)>1:
                    # A bare record index plus a caller assertion does not
                    # disambiguate two complete UDTs lacking unique identities.
                    if not unique:
                        raise PdbError('duplicate_complete_definitions_without_unique_identity')
                    identities=[]
                    for candidate in matches:
                        options=struct.unpack_from('<H',candidate.payload,2)[0]
                        if not options&0x200:continue
                        _,start=codeview.numeric_leaf(candidate.payload,16)
                        end=candidate.payload.find(b'\x00',start)
                        finish=candidate.payload.find(b'\x00',end+1)
                        if end<0 or finish<=end+1:
                            raise PdbError('malformed_udt_unique_identity')
                        identities.append(candidate.payload[end+1:finish].decode('utf-8','strict'))
                    if identities.count(unique)!=1:
                        raise PdbError('duplicate_complete_unique_identity_not_distinct')
                refs=repair.dependency_users(old_records,r.index,allow_nested_by_value=same_layout)
                if mode=='downgrade_forward':
                    # IPI can carry indirect source/type associations. Without a
                    # verified cross-stream reference scan we cannot downgrade.
                    from .pdb import PDB
                    with PDB(self.source) as original:
                        try:ipi_count=len(original.ipi()['records'])
                        except Exception:raise PdbError('unreadable_ipi_blocks_downgrade')
                    if ipi_count:raise PdbError('nonempty_ipi_cross_stream_graph_not_supported')
                    if refs['by_value_users']:
                        raise PdbError('unsafe_by_value_downgrade:'+str(refs['by_value_users']))
                    raw=_structure(name,0,0,0,r.kind,forward=True,unique_name=unique,options=old_props)
                    staged.append({'index':r.index,'name':name,'action':mode,'raw':raw,'extras':[],
                                   'affected':refs,'evidence':dict(sorted(item['evidence'].items()))})
                else:
                    if type(item.get('size'))!=int or item['size']!=r.size:
                        raise PdbError('same_index_repair_requires_original_size')
                    allow_gaps=bool(item.get('allow_gaps',False))
                    if same_layout:allow_gaps=True
                    elif allow_gaps and not item['evidence'].get('gap_source'):
                        raise PdbError('unverified_layout_gaps')
                    entries,layout,extra=self._prepare_fields(item.get('fields',()),item.get('bases',()),r.size,allow_gaps,next_index)
                    if same_layout:self._check_same_layout_vfptr_repair(r,entries,layout)
                    field_idx=next_index+len(extra) if entries else 0
                    raw=_structure(name,r.size,field_idx,len(entries),r.kind,unique_name=unique,options=old_props)
                    staged.append({'index':r.index,'name':name,'action':mode,'raw':raw,
                                   'extras':extra+([_fieldlist(entries)] if entries else []),
                                   'affected':refs,'layout':layout,'evidence':dict(sorted(item['evidence'].items()))})
                    next_index+=len(extra)+(1 if entries else 0)
                affected.append(r.index)
        except (PdbError,ValueError,TypeError,UnicodeError,struct.error) as exc:
            holds.append({'reason':str(exc),'row':len(staged)})
        return {'status':'ready' if not holds else 'held','holds':holds,
                'affected_indices':sorted(affected),'changed_streams':[2]+([self.indexed_metadata['hash_stream_index']] if self.indexed_metadata else []),
                'rows':staged if not holds else [],'candidate_only':True,
                'general_namespace_relocation':False}

    def apply_type_repair_batch(self,plan):
        """Stage all repairs atomically after validating every requested row."""
        assessment=self.assess_type_repair_batch(plan)
        if assessment['status']!='ready':raise PdbError('type_repair_batch_held:'+str(assessment['holds']))
        for row in assessment['rows']:
            for raw in row['extras']:self._add(raw)
            idx=row['index'];raw=row['raw']
            self.replacements[idx]=raw
            r=codeview.decode_type(idx,struct.unpack_from('<H',raw,2)[0],raw[4:])
            self.by_index[idx]=r
            self.by_name[r.name]=[r if previous.index==idx else previous
                                  for previous in self.by_name[r.name]]
            self.operations.append({'action':row['action'],'name':row['name'],'index':idx,
                                    'evidence':row['evidence'],'affected':row['affected'],
                                    'status':'CANDIDATE_ONLY'})
        return {'status':'staged_candidate_only','count':len(assessment['rows']),
                'affected_indices':assessment['affected_indices']}

    def _resolve_method_owner(self, owner, *, is_static=False, allow_staged_forward=False,
                              allow_forward_static=False):
        """Resolve an existing method owner without relaxing value-type rules.

        Forward LF_CLASS/LF_STRUCTURE owners are permitted *only* as the owner
        of a nonstatic LF_MFUNCTION's near64 this-pointer. The forward must
        already exist physically in the source TPI and have unambiguous,
        well-formed identity. Newly staged forwards require an internal, fresh-graph-only opt-in;
        original-PDB editing remains source-only. Forward by-value and
        forward static owners remain unsupported.
        """
        from . import procedures
        if isinstance(owner, str):
            _text(owner)
            if owner in BUILTINS:
                raise PdbError('Procedure owner must be class/structure')
            original=self.by_name.get(owner, [])
            completed=[r for r in original if not r.forward]
            if completed:
                if len(completed)!=1:
                    raise PdbError('Ambiguous complete method owner identity: '+owner)
                idx=completed[0].index
            else:
                forward=[r for r in original if r.forward]
                if len(forward)!=1:
                    raise PdbError('Forward method owner name must be unique: '+owner)
                idx=forward[0].index
        else:
            if type(owner) is not int or owner < 0x1000 or owner > UINT32_MAX:
                raise PdbError('Invalid method owner TypeIndex')
            idx=owner
        record=self.by_index.get(idx)
        if record is None or record.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE):
            raise PdbError('Procedure owner must be a class/structure')
        if record.forward:
            if is_static and not allow_forward_static:
                raise PdbError('Forward method owner requires a nonstatic this receiver')
            if is_static and not (allow_staged_forward and self.source is None and
                                  self.header['end_index'] == 0x1000 and
                                  not self.original_record_bytes and
                                  getattr(self,'_unique_forward_owner_verified',False)):
                raise PdbError('Forward static member requires an isolated verified fresh graph')
            # A newly staged forward may be used only inside the isolated
            # fresh-TPI graph (no original producer or inherited records).
            # Existing-PDB editing retains its original source-only rule.
            isolated_fresh = (self.source is None and
                              self.header['end_index'] == 0x1000 and
                              not self.original_record_bytes)
            if (idx >= self.header['end_index'] or idx not in self.original_record_bytes) and not (allow_staged_forward and isolated_fresh):
                raise PdbError('Forward method owner must exist in original source TPI')
            # Exact original leaf, name, props, zero field/derived/vshape and
            # duplicate-forward checks are shared with the strict decoder.
            procedures._checked_forward_owner(idx, self.by_index,
                verified_unique=bool(getattr(self,'_unique_forward_owner_verified',False) and isolated_fresh))
        else:
            self._resolve(idx)  # Keep historic complete-owner admission.
        return idx

    def add_procedure_type(self, return_type, parameters=(), *, owner=None, this_const=False,
                           is_static=False, evidence=(), _allow_staged_forward=False,
                           _fresh_static_member=False, _forward_static_member=False,
                           function_options=0, option_evidence=(), variadic=False, variadic_evidence=()):
        """Append a typed procedure/method signature without claiming certification.

        Evidence references are caller supplied, and are never independently
        certified by this serializer. This is candidate-only, strict x64 near-C.
        An existing, uniquely named original LF_CLASS/LF_STRUCTURE forward may
        be a receiver-only nonstatic owner (not a by-value or static owner).
        For direct symbol association see link_direct_procedure(); S_PUB32 and
        S_PROCREF do not themselves carry a writable procedure type index.
        """
        from . import procedures
        if isinstance(evidence,(str,bytes)):
            raise PdbError('Evidence must be a collection of references, not a string')
        refs=tuple(evidence)
        if not refs or any(not isinstance(x,str) or not x.strip() for x in refs):
            raise PdbError('Procedure candidate requires nonempty external evidence references')
        if type(function_options) is not int or function_options not in (0,1,2):
            raise PdbError('Unsupported explicit CodeView function options')
        if not isinstance(option_evidence,(list,tuple)) or any(
                not isinstance(ref,str) or not ref.strip() for ref in option_evidence):
            raise PdbError('Invalid function option evidence references')
        if function_options or option_evidence:
            if self.source is not None or self.original_record_bytes or self.header['end_index'] != 0x1000:
                raise PdbError('Explicit function options require isolated fresh graph')
            if not option_evidence:
                raise PdbError('Explicit function options require evidence')
        if type(variadic) is not bool or not isinstance(variadic_evidence,(list,tuple)):
            raise PdbError('Invalid variadic flags/evidence')
        if variadic or variadic_evidence:
            if (not variadic or not variadic_evidence or any(not isinstance(x,str) or not x.strip() for x in variadic_evidence)
                    or function_options or self.source is not None or self.original_record_bytes or self.header['end_index'] != 0x1000):
                raise PdbError('Variadic signature requires isolated fresh graph and explicit evidence')
        if not isinstance(this_const,bool) or not isinstance(is_static,bool):
            raise PdbError('Invalid procedure flags')
        if owner is None and (this_const or is_static):
            raise PdbError('Receiver qualifier needs an owner')
        if is_static and this_const:
            raise PdbError('Static function cannot have const receiver')
        if _forward_static_member and not _fresh_static_member:
            raise PdbError('Forward static owner requires fresh static member encoding')
        if _fresh_static_member and (self.source is not None or self.original_record_bytes or self.header['end_index'] != 0x1000):
            raise PdbError("Static member extension is fresh-graph-only")
        ret_plan=('plain',0x0003) if return_type=='void' else self._plan_signature_type(return_type)
        if isinstance(parameters,(str,bytes)):
            raise PdbError('Parameters must be a sequence of types')
        params=list(parameters)
        if variadic and not 1<=len(params)<=4096:
            raise PdbError('Variadic signature requires bounded fixed prefix')
        if len(params)>65535:raise PdbError('Procedure has too many parameters')
        allowed_primitives={x[0] for x in BUILTINS.values()}
        plans=[self._plan_signature_type(x) for x in params]
        if ret_plan[0]=='plain' and ret_plan[1]<0x1000 and ret_plan[1] not in allowed_primitives|{3}:
            raise PdbError('Unsupported primitive return type')
        if any(x[0]=='plain' and x[1]<0x1000 and x[1] not in allowed_primitives for x in plans):
            raise PdbError('Unsupported primitive parameter type')
        if (ret_plan[0]=='plain' and ret_plan[1]!=3 and self._is_cv_void(ret_plan[1]) or
                any(x[0]=='plain' and self._is_cv_void(x[1]) for x in plans)):
            raise PdbError('Qualified void by value is unsupported')
        owner_idx=None
        if owner is not None:
            owner_idx=self._resolve_method_owner(owner,is_static=is_static,
                                                 allow_staged_forward=_allow_staged_forward,
                                                 allow_forward_static=_forward_static_member)
        if function_options:
            if ret_plan[0] != 'plain':
                raise PdbError('Explicit function options require non-reference return type')
            procedures._check_function_options(function_options,self.by_index,
                member=owner is not None and (not is_static or _fresh_static_member),return_type=ret_plan[1],owner=owner_idx,
                receiver_const=this_const,is_static=is_static,adjustment=0)
        # All source identities are verified before appending any generated types.
        ret=self._emit_signature_type(ret_plan)
        resolved=[self._emit_signature_type(x) for x in plans]
        if variadic:
            resolved.append(0)  # T_NOTYPE sentinel, not a source parameter
        arg=self._add(encode_record(procedures.LF_ARGLIST,struct.pack('<I',len(resolved))+
                                     b''.join(struct.pack('<I',x) for x in resolved)))
        if owner is not None and is_static and _fresh_static_member:
            body=struct.pack('<IIIBBHIi',ret,owner_idx,0,0,function_options,len(resolved),arg,0)
            kind=procedures.LF_MFUNCTION
        elif owner is not None and not is_static:
            this_target=self.add_modifier(owner_idx,const=True) if this_const else owner_idx
            this_idx=self.add_pointer(this_target)
            body=struct.pack('<IIIBBHIi',ret,owner_idx,this_idx,0,function_options,len(resolved),arg,0)
            kind=procedures.LF_MFUNCTION
        else:
            body=struct.pack('<IBBHI',ret,0,function_options,len(resolved),arg)
            kind=procedures.LF_PROCEDURE
        index=self._add(encode_record(kind,body))
        if owner_idx is not None and self.by_index[owner_idx].forward:
            # A producer-independent decoder checks that this exact staged
            # LF_MFUNCTION is a legal near64 receiver reference to its owner.
            decoded=procedures.decode_type(index,self.by_index,
                verified_unique_forward=bool(getattr(self,'_unique_forward_owner_verified',False) and self.source is None),
                allow_static_member=_fresh_static_member,
                allow_forward_static_member=_forward_static_member,
                allow_function_options=bool(function_options), allow_variadic=variadic)
            if (not decoded.member or not decoded.owner_forward or
                decoded.owner_type!=owner_idx or decoded.receiver_const!=this_const or
                (decoded.this_type is None) != is_static):
                raise PdbError('Forward method signature failed strict readback')
        self.operations.append({'action':'add_procedure_type','index':index,
                                'arguments':arg,'member':kind==procedures.LF_MFUNCTION,
                                'evidence':sorted(set(refs)), 'status':'CANDIDATE_ONLY'})
        if variadic:
            self.operations[-1].update(variadic=True,variadic_evidence=sorted(set(variadic_evidence)))
        if option_evidence:
            self.operations[-1].update(function_options=function_options,option_evidence=sorted(set(option_evidence)))
        return index

    def link_direct_procedure(self, name, segment, offset, procedure_index):
        """Link an existing *untyped* inline S_GPROC32/S_LPROC32, fail closed otherwise.

        Does not support S_PROCREF or manufacture function boundaries. Never
        links public records by name, as S_PUB32 carries no procedure type slot.
        """
        from . import procedures
        if procedure_index not in self.by_index or self.by_index[procedure_index].kind not in (
                procedures.LF_PROCEDURE,procedures.LF_MFUNCTION):
            raise PdbError('Link target is not a newly authored CodeView procedure type')
        if procedure_index < self.header['end_index']:
            raise PdbError('Existing procedure types cannot be overwritten or reassigned')
        if not isinstance(segment,int) or not 0<segment<=65535 or not isinstance(offset,int) or not 0<=offset<=0xffffffff:
            raise PdbError('Invalid procedure location')
        if not isinstance(name,str) or not name:raise PdbError('Invalid procedure name')
        from .pdb import PDB
        if self._symbol_data is None:
            with PDB(self.source) as orig:
                self._symbol_stream_idx=orig.dbi()['symbol_stream']
                self._symbol_data=orig.msf.read_stream(self._symbol_stream_idx)
        identity=(name,segment,offset)
        if any(x['identity']==identity for x in self.direct_links):
            raise PdbError('Procedure record already staged for editing')
        next_stream,record=procedures.patch_direct_type(self._symbol_data,identity,procedure_index)
        self._symbol_data=next_stream
        self.direct_links.append({'identity':identity,'type_index':procedure_index,
                                  'field_offset':record.type_field_offset})
        self.operations.append({'action':'link_direct_procedure','name':name,'section':segment,
                                'offset':offset,'index':procedure_index})
        return procedure_index

    def assess_procedure_association(self, name, segment, offset, procedure_index, *, evidence=(), targeted_public=False):
        """Read-only triage of an exact S_PROCREF-backed existing procedure.

        No name-only associations, inferred extents, or signature certifications.
        """
        from . import procedures, module_symbols
        identity=(name,segment,offset)
        if not isinstance(name,str) or not name or type(segment) is not int or type(offset) is not int or not 0<segment<=65535 or not 0<=offset<=0xffffffff:
            return {'status':'unsupported','reason':'invalid_identity'}
        if (procedure_index not in self.by_index or
                self.by_index[procedure_index].kind not in (procedures.LF_PROCEDURE,procedures.LF_MFUNCTION) or
                procedure_index < self.header['end_index']):
            return {'status':'unsupported','reason':'not_a_newly_authored_procedure_type'}
        if isinstance(evidence,(str,bytes)) or not evidence or any(not isinstance(x,str) or not x.strip() for x in evidence):
            return {'status':'held_missing_evidence','reason':'external_prototype_and_location_evidence_required'}
        from .pdb import PDB
        if type(targeted_public) is not bool:
            return {'status':'unsupported','reason':'targeted_public_must_be_boolean'}
        try:
            with PDB(self.source) as db:
                if targeted_public:
                    # Producer streams often contain private S_PROCREFs without S_PUB32.
                    # Validate all reference records but require a public identity for
                    # exactly the selected backing procedure, never all references.
                    refs=module_symbols.references(db,require_public=False)
                    publics={(p.name,p.segment,p.offset) for p in db.publics()}
                    if identity not in publics:
                        return {'status':'unsupported','reason':'target_has_no_exact_public_identity'}
                    matches=[r for r in refs if (r.name,r.section,r.offset)==identity]
                else:
                    matches=module_symbols.association_candidates(db,identity)
        except PdbError as exc:
            return {'status':'unsupported','reason':str(exc)}
        if not matches:
            return {'status':'held_missing_evidence','reason':'no_exact_module_backed_procedure'}
        if len(matches)!=1:
            return {'status':'ambiguous','reason':'multiple_exact_module_references','count':len(matches)}
        ref=matches[0]
        if ref.type_index:
            return {'status':'unsupported','reason':'backing_procedure_already_typed','original_type':ref.type_index}
        if any(x['module_stream']==ref.module_stream and x['field_offset']==ref.type_field_offset for x in self.module_links):
            return {'status':'unsupported','reason':'backing_procedure_already_staged'}
        return {'status':'ready_to_link','reference':ref}

    def associate_verified_procedure(self,name,segment,offset,procedure_index,*,evidence=(),targeted_public=False,
                                     this_register=None,this_offset=None):
        """Stage one type-slot patch through an exact existing S_PROCREF.

        The caller owns evidence and native-ABI certification. The workbench
        performs structural validation only, never authorizes promotion.
        For a newly authored non-static member LF_MFUNCTION the caller may supply
        the verified `this` local location (this_register, this_offset, e.g. the
        MSVC x64 zero-argument control register 0x14f/RSP at offset 8). Then an
        S_REGREL32 "this" child with the LF_MFUNCTION this type is inserted before
        the procedure's S_END, and the module stream, S_PROCREF module offsets and
        the DBI module cbSyms are shifted together and authorized in module_links.
        Without this_register the previous type-slot-only behavior is unchanged.
        """
        from . import module_symbols, procedures
        if this_register is None and this_offset is not None:
            raise PdbError('this_offset requires this_register')
        if this_register is not None:
            if type(this_register) is not int or not 0<=this_register<=0xffff:
                raise PdbError('Invalid this-local register')
            if this_offset is not None and (type(this_offset) is not int or
                                            not -0x80000000<=this_offset<=0x7fffffff):
                raise PdbError('Invalid this-local offset')
            if this_offset is None:this_offset=0
        status=self.assess_procedure_association(name,segment,offset,procedure_index,evidence=evidence,targeted_public=targeted_public)
        if status['status']!='ready_to_link':
            raise PdbError('%s: %s'%(status['status'],status['reason']))
        ref=status['reference']
        record=self.by_index.get(procedure_index)
        this_type=0
        if record is not None and record.kind==procedures.LF_MFUNCTION and len(record.payload)==24:
            this_type=struct.unpack_from('<I',record.payload,8)[0]
        if this_register is not None and not this_type:
            raise PdbError('this_register requires a newly authored non-static member LF_MFUNCTION')
        stream_idx=ref.module_stream
        from .pdb import PDB
        if stream_idx not in self._module_data:
            with PDB(self.source) as db:
                self._module_data[stream_idx]=db.msf.read_stream(stream_idx)
        if stream_idx not in self._module_symbol_bytes:
            with PDB(self.source) as db:
                module_row=next((m for m in module_symbols.modules(db) if m.stream==stream_idx),None)
            if module_row is None:
                raise PdbError('module_stream_not_in_dbi')
            self._module_symbol_bytes[stream_idx]=module_row.symbol_bytes
        insertions=self._module_insertions.get(stream_idx,())
        shift=sum(delta for point,delta in insertions if point<=ref.module_offset)
        current_ref=replace(ref,module_offset=ref.module_offset+shift,type_field_offset=ref.type_field_offset+shift)
        patched=module_symbols.patch_module_type(self._module_data[stream_idx],current_ref,procedure_index)
        item={'identity':(name,segment,offset),'type_index':procedure_index,
              'module_stream':stream_idx,'field_offset':ref.type_field_offset,
              'module_index':ref.module_index,'module_offset':ref.module_offset,
              'reference_offset':ref.reference_offset,'original_type':ref.type_index}
        if this_register is not None:
            current_symbol_bytes=self._module_symbol_bytes[stream_idx]
            patched,delta=module_symbols.insert_this_local(
                patched,current_symbol_bytes,current_ref.module_offset,type_index=this_type,
                register=this_register,offset=this_offset,name='this')
            current_end=ref.record_end+shift
            if self._symbol_data is None:
                with PDB(self.source) as db:
                    self._symbol_stream_idx=db.dbi()['symbol_stream']
                    self._symbol_data=db.msf.read_stream(self._symbol_stream_idx)
            self._symbol_data=module_symbols.adjust_procref_module_offsets(
                self._symbol_data,current_end,delta,module_index=ref.module_index)
            if self._dbi_data is None:
                with PDB(self.source) as db:
                    self._dbi_data=db.msf.read_stream(3)
            self._dbi_data=module_symbols.adjust_dbi_module_cbuf_syms(self._dbi_data,ref.module_index,delta)
            self._module_symbol_bytes[stream_idx]=current_symbol_bytes+delta
            self._module_insertions.setdefault(stream_idx,[]).append((ref.record_end,delta))
            item['this_local']={'type_index':this_type,'register':this_register,'offset':this_offset,'name':'this'}
        self._module_data[stream_idx]=patched
        self.module_links.append(item)
        operation={'action':'associate_verified_procedure','identity':item['identity'],
                   'index':procedure_index,'module_stream':stream_idx,
                   'status':'CANDIDATE_ONLY','evidence':sorted(set(evidence))}
        if this_register is not None:operation['this_local']=item['this_local']
        self.operations.append(operation)
        result={'status':'linked','candidate_only':True,'module_stream':stream_idx,
                'type_index':procedure_index,'identity':item['identity']}
        if this_register is not None:result['this_local']=item['this_local']
        return result

    def assess_public_procedure_association(self,name,segment,offset,procedure_index,*,
                                             length=None,module_index=None,evidence=None):
        """Read-only preflight for one public-only association."""
        result=self.assess_public_procedure_batch([dict(name=name,segment=segment,offset=offset,
            procedure_index=procedure_index,length=length,module_index=module_index,evidence=evidence)])
        row=result['rows'][0]
        if row['status']=='ready_to_link':
            return {'status':'ready_to_link','module_index':module_index,
                    'module_stream':row['module_stream'],'identity':(name,segment,offset)}
        return {'status':row['status'],'reason':row['reason']}

    def associate_public_procedure(self,name,segment,offset,procedure_index,*,length,module_index,evidence):
        """Backwards-compatible one-row association; remains candidate-only."""
        result=self.associate_public_procedure_batch([dict(name=name,segment=segment,offset=offset,
            procedure_index=procedure_index,length=length,module_index=module_index,evidence=evidence)])
        return {'status':'linked_candidate_only','identity':(name,segment,offset),
                'module_index':module_index,'type_index':procedure_index,'candidate_only':True}

    def assess_public_procedure_batch(self,requests):
        """Read-only all-row preflight, including staged cross-row range conflicts.

        Output rows are in canonical order (segment, offset, name, module_index).
        No rows are silently omitted, and no source or editor changes occur.
        """
        from . import procedures,public_procedures
        from .pdb import PDB
        if not isinstance(requests,(list,tuple)) or not requests:
            return {'status':'unsupported','reason':'empty_or_invalid_batch','rows':[]}
        if self.public_links or self.module_links or self.direct_links:
            return {'status':'unsupported','reason':'conflicting_staged_procedure_associations',
                    'rows':[{'row':i,'status':'unsupported','reason':'conflicting_staged_procedure_associations'} for i in range(len(requests))]}
        normalized=[]
        for i,row in enumerate(requests):
            if not isinstance(row,dict):
                normalized.append((i,{},None))
            else:
                normalized.append((i,row,(row.get('name'),row.get('segment'),row.get('offset'))))
        def sortkey(entry):
            i,r,identity=entry
            if identity is None:return (1,0,0,'',0,i)
            name,segment,offset=identity
            return (0,segment if type(segment)==int else -1,offset if type(offset)==int else -1,
                    name if isinstance(name,str) else '',r.get('module_index') if type(r.get('module_index'))==int else -1,i)
        normalized.sort(key=sortkey)
        result=[]
        with PDB(self.source) as db:
            cache={}
            for i,row,identity in normalized:
                if identity is None:
                    result.append({'row':i,'status':'unsupported','reason':'invalid_batch_row'});continue
                typ=row.get('procedure_index')
                if (type(typ)!=int or typ not in self.by_index or
                        self.by_index[typ].kind not in (procedures.LF_PROCEDURE,procedures.LF_MFUNCTION) or
                        typ<self.header['end_index']):
                    status={'status':'unsupported','reason':'not_a_newly_authored_procedure_type'}
                else:
                    status=public_procedures.prepare(db,identity,typ,row.get('length'),row.get('module_index'),row.get('evidence'),cache=cache)
                entry={'row':i,'identity':identity,'status':status['status']}
                if status['status']=='ready_to_link':
                    entry['module_stream']=status['module'].stream
                else:entry['reason']=status['reason']
                result.append(entry)
        # Cross-batch conflicts, including overlaps across module boundaries.
        for j,a in enumerate(result):
            if a['status'] not in ('ready_to_link','ambiguous'):continue
            ai=a['row'];ar=requests[ai]
            aid=a['identity'];aend=aid[2]+ar['length']
            for b in result[j+1:]:
                if b['status'] not in ('ready_to_link','ambiguous'):continue
                bi=b['row'];br=requests[bi];bid=b['identity'];bend=bid[2]+br['length']
                if aid==bid:
                    a.update(status='ambiguous',reason='duplicate_batch_public_identity')
                    b.update(status='ambiguous',reason='duplicate_batch_public_identity')
                elif aid[1]==bid[1] and aid[2]<bend and bid[2]<aend:
                    a.update(status='ambiguous',reason='overlapping_batch_procedure_ranges')
                    b.update(status='ambiguous',reason='overlapping_batch_procedure_ranges')
        all_ready=all(r['status']=='ready_to_link' for r in result)
        return {'status':'ready_to_link' if all_ready else 'held',
                'rows':result,'ready_count':sum(r['status']=='ready_to_link' for r in result),
                'held_count':sum(r['status']!='ready_to_link' for r in result)}

    def associate_public_procedure_batch(self,requests):
        """Atomically stage N individually evidenced public-only associations."""
        from . import public_procedures
        from .pdb import PDB
        assessment=self.assess_public_procedure_batch(requests)
        if assessment['status']!='ready_to_link':
            failures=[(x['row'],x['status'],x.get('reason','unknown')) for x in assessment['rows'] if x['status']!='ready_to_link']
            raise PdbError('Batch assessment failed (no rows staged): '+str(failures or assessment.get('reason')))
        rows=[]
        with PDB(self.source) as db:
            cache={}
            for r in assessment['rows']:
                row=requests[r['row']]
                identity=r['identity'];typ=row['procedure_index']
                prepared=public_procedures.prepare(db,identity,typ,row['length'],row['module_index'],row['evidence'],cache=cache)
                if prepared['status']!='ready_to_link':raise PdbError('Public evidence changed during batch preparation')
                rows.append((identity,typ,row['length'],row['module_index'],prepared))
        # Do not mutate the editor until the complete multi-stream build succeeds.
        updates,links=public_procedures.build_batch(rows[0][4],rows)
        operations=[{'action':'associate_public_procedure','identity':link['identity'],
            'module_index':link['module_index'],'length':link['length'],'index':link['type_index'],
            'evidence':dict(sorted(requests[next(r['row'] for r in assessment['rows'] if r['identity']==link['identity'])]['evidence'].items())),
            'status':'CANDIDATE_ONLY'} for link in links]
        self._public_updates=updates
        self.public_links=links
        self.operations.extend(operations)
        return {'status':'linked_candidate_only','count':len(links),'candidate_only':True,
                'identities':[x['identity'] for x in links]}

    def build_tpi(self):
        offset=struct.unpack_from('<I',self.original_stream,4)[0]
        first=self.header['first_index'];end=self.header['end_index']
        rows=[]
        for r in self.records:
            raw=self.replacements.get(r.index,self.original_record_bytes[r.index])
            rows.append(raw)
        rows.extend(self.appends)
        if self.indexed_metadata is not None:
            from .indexed_tpi import build
            return build(self.original_stream, self._indexed_hash_stream,rows,self.replacements.keys())[0]
        blob=b''.join(rows)
        header=bytearray(self.original_stream[:offset])
        struct.pack_into('<I',header,12,end+len(self.appends))
        struct.pack_into('<I',header,16,len(blob))
        return bytes(header)+blob

    def save(self,output):
        """Write candidate, verify untouched streams, original indices and new records."""
        from .validation import validate_type_candidate, validate_procedure_candidate, validate_public_procedure_candidate, validate_public_procedure_batch_candidate
        output=Path(output)
        if output.resolve()==self.source.resolve():raise PdbError('Never overwrite input PDB')
        tpi=self.build_tpi()
        replacements={2:tpi}
        if self.indexed_metadata is not None:
            from . import indexed_tpi
            rows=[self.replacements.get(r.index,self.original_record_bytes[r.index]) for r in self.records]+self.appends
            checked_tpi,hash_stream=indexed_tpi.build(self.original_stream,self._indexed_hash_stream,rows,self.replacements.keys())
            if checked_tpi!=tpi:raise PdbError('Indexed TPI build differs from planned candidate')
            replacements[self.indexed_metadata['hash_stream_index']]=hash_stream
        if self.direct_links or self._symbol_data is not None:
            replacements[self._symbol_stream_idx]=self._symbol_data
        if self._dbi_data is not None:
            if 3 in replacements:raise PdbError('Conflicting stream edits')
            replacements[3]=self._dbi_data
        for stream_index,data in self._module_data.items():
            if stream_index in replacements:raise PdbError('Conflicting stream edits')
            replacements[stream_index]=data
        if self._public_updates:
            if any(k in replacements for k in self._public_updates):raise PdbError('Conflicting staged PDB stream edits')
            replacements.update(self._public_updates)
        repairs={op['index']:op['action'] for op in self.operations if op['action'] in
                 ('repair_enum_unknown_underlying','replace_complete','downgrade_forward')}
        all_replacement_actions={op['index']:op['action'] for op in self.operations if op['action'] in
                                 ('repair_enum_unknown_underlying','replace_complete','downgrade_forward',
                                  'complete_forward','complete_enum_forward') and op['index'] in self.replacements}
        try:
            msf.clone_with_replacements(self.source,output,replacements)
            report=validate_public_procedure_batch_candidate(self.source,output,self.public_links,
                       allowed_repairs=all_replacement_actions) if self.public_links else (validate_procedure_candidate(self.source,output,allow_changed_indices=set(self.replacements),
                                                 direct_links=self.direct_links,module_links=self.module_links,
                                                 allowed_repairs=repairs) if (self.direct_links or self.module_links) else (
                validate_type_candidate(self.source,output,allow_changed_indices=set(self.replacements),
                                        allowed_repairs=repairs)))
            if not report['passed']:raise PdbError('Candidate validation failed: '+str(report['errors']))
            report['info']['completed_staged_forwards']=len(self.completed_staged)
            report['info']['explicit_same_index_repairs']=sorted(repairs)
            with __import__('workbench.pdb',fromlist=['PDB']).PDB(output) as readback:
                type_map={r.index:r for r in readback.tpi()['records']}
                for idx,raw in self.replacements.items():
                    got=type_map[idx]
                    if got.kind!=struct.unpack_from('<H',raw,2)[0] or got.payload!=raw[4:]:
                        raise PdbError('Candidate repair record did not independently read back: 0x%x'%idx)
            names={r.name for r in self._records_in_candidate(output) if r.name}
            for op in self.operations:
                if op['action'] in ('add_structure','add_enum','add_forward','complete_forward','complete_enum_forward') and op.get('name') and op['name'] not in names:
                    raise PdbError('Candidate missing added type '+op['name'])
        except Exception:
            output.unlink(missing_ok=True)
            raise
        return report

    def _records_in_candidate(self,path):
        from .pdb import PDB
        with PDB(path) as obj:return obj.tpi()['records']

def edit(source):return Editor(source)
