"""V12 R004-R006: opt-in x86 (i386) CodeView type-graph serializer.

This is a *standalone TPI candidate* builder, not a complete PE32 PDB writer.
The existing x64 FreshTypeGraph and all frozen V11 APIs remain unchanged.
The low-level leaves reproduce independently observed Clang/LLD x86 geometry.
Full metadata admission, indexed TPI/IPI, G3 module streams and saved PDB
assembly are separate later acceptance gates.
"""
import struct

from . import codeview, editing, fresh, procedures
from .errors import PdbError
from .pe_target_profile import WINDOWS_X86


CV_NEAR32 = WINDOWS_X86.cv_near_pointer_kind  # 0x0a
CV_SIZE32 = WINDOWS_X86.pointer_size          # 4
CV_CDECL = 0x00
CV_FASTCALL = 0x04
CV_STDCALL = 0x07
CV_THISCALL = 0x0b
CALLS_X86 = {CV_CDECL, CV_FASTCALL, CV_STDCALL, CV_THISCALL}
_X86_SIMPLE_POINTERS = frozenset(0x0400 | x for x in (0x03,0x74,0x75,0x40,0x69))
_X86_PRIMITIVES = (frozenset(v[0] for k,v in editing.BUILTINS.items()
                             if not k.startswith('cv_64p')) | {3} | _X86_SIMPLE_POINTERS)



def _fail(reason):
    raise PdbError('FRESH_X86_' + reason)


def pointer_attributes(*, mode=0, const=False):
    """LF_POINTER bit geometry: kind=near32, length=4, optional reference mode.

    CV_ptrattr_t: [4:0] kind, [7:5] mode, [10] const, [18:13] size.
    No far/huge pointers, CV modifiers, address-space or based pointers.
    """
    if type(mode) is not int or mode not in (0, editing.CV_PTR_MODE_REF, editing.CV_PTR_MODE_RVREF):
        _fail('POINTER_MODE_UNSUPPORTED')
    if type(const) is not bool or (mode != 0 and const):
        _fail('POINTER_QUALIFIER_INVALID')
    return (CV_SIZE32 << 13) | CV_NEAR32 | (mode << 5) | (0x400 if const else 0)


def _valid_index(index):
    if type(index) is not int or not 0 <= index <= 0xffffffff:
        _fail('TYPE_INDEX_INVALID')
    return index


def pointer_record(referent_index, *, mode=0, const=False):
    """Create native LF_POINTER in the same record framing as the x64 writer."""
    _valid_index(referent_index)
    if referent_index<0x1000 and referent_index not in _X86_PRIMITIVES:
        _fail('POINTER_PRIMITIVE_UNSUPPORTED')
    return editing.encode_record(editing.LF_POINTER, struct.pack('<II',referent_index,
                                  pointer_attributes(mode=mode,const=const)))


def read_pointer(record, *, accepted_modes=(0, 1, 4)):
    """Strict decoding of an x86 pointer/referent from an actual TPI record."""
    if record.kind != editing.LF_POINTER or len(record.payload) != 8:
        _fail('POINTER_LEAF_INVALID')
    ref, attr = struct.unpack('<II', record.payload)
    mode=(attr >> 5) & 7
    is_const=bool(attr & 0x400)
    if (mode not in accepted_modes or
        attr != pointer_attributes(mode=mode, const=is_const if mode==0 else False)):
        _fail('POINTER_ATTRIBUTES_UNSUPPORTED')
    return ref, mode, is_const


def simple_near32_pointer(builtin):
    """Bounded native CV simple TypeIndex for primitive 32-bit pointers.

    CodeView pointer mode 0x0400 selects a 4-byte near pointer. No UDTs or
    source ABI assumptions are expressed by these primitive indexes.
    """
    simple = {'void':0x0003, 'int32':0x0074, 'uint32':0x0075,
              'float32':0x0040, 'uint8':0x0069}
    if type(builtin) is not str or builtin not in simple:
        _fail('SIMPLE_POINTER_UNSUPPORTED')
    return 0x0400 | simple[builtin]


class X86FreshTypeGraph(fresh.FreshTypeGraph):
    """Isolated PE32/i386 TPI graph. No inherited x64 procedure-type APIs."""
    target = WINDOWS_X86

    def pointer(self, pointee, *, const=False):
        if pointee == 'void':
            idx = 3
        else:
            idx,_ = self._editor._resolve(pointee,allow_forward=True)
        raw=pointer_record(idx,const=const)
        result=self._editor._add(raw)
        self._editor.operations.append({'action':'x86_pointer','index':result,'referent':idx,
                                        'pointer_width':4,'status':'TPI_CANDIDATE_ONLY'})
        return result

    def reference(self, referent, *, const=False, rvalue=False):
        if type(const) is not bool or type(rvalue) is not bool:
            _fail('REFERENCE_QUALIFIER_INVALID')
        idx,_=self._editor._resolve(referent,allow_forward=True)
        if idx == 3:
            _fail('VOID_REFERENCE_UNSUPPORTED')
        if const:
            idx=self.modifier(idx,const=True)
        mode=editing.CV_PTR_MODE_RVREF if rvalue else editing.CV_PTR_MODE_REF
        result=self._editor._add(pointer_record(idx,mode=mode))
        self._editor.operations.append({'action':'x86_reference','index':result,
                                        'referent':idx,'rvalue':rvalue,'const':const,
                                        'status':'TPI_CANDIDATE_ONLY'})
        return result

    def callable_pointer(self, signature_index):
        """Only an already-validated x86 procedure/method may be pointed to."""
        self.read_signature(signature_index)
        result=self._editor._add(pointer_record(signature_index))
        self._editor.operations.append({'action':'x86_callable_pointer','index':result,
                                        'signature_index':signature_index,
                                        'pointer_width':4,'status':'TPI_CANDIDATE_ONLY'})
        return result

    def _resolve_signature_value(self, value, *, return_value=False):
        if return_value and value == 'void':
            return 3
        if value == 'void':
            _fail('VOID_ARGUMENT_UNSUPPORTED')
        idx,_ = self._editor._resolve(value,allow_forward=False)
        if idx<0x1000 and idx not in _X86_PRIMITIVES:
            _fail('PRIMITIVE_ABI_UNSUPPORTED')
        if idx >= 0x1000:
            rec=self._editor.by_index[idx]
            # A UDT forward must not be passed by value (use an x86 pointer).
            if rec.forward:
                _fail('BYVALUE_FORWARD_UNSUPPORTED')
        return idx

    def procedure(self, return_type, parameters=(), *, owner=None, this_const=False,
                  is_static=False, calling_convention=None, this_adjust=0,
                  evidence=(), **unsupported):
        """Author verified x86 near-C/stdcall/fastcall or nonstatic thiscall.

        Owner is the implicit receiver, not an extra LF_ARGLIST argument.
        Explicit preencoded near32 pointer/reference TypeIndices are allowed.
        This is native CV encoding, not a calling-location or PDB certificate.
        """
        if unsupported:
            _fail('SIGNATURE_OPTIONS_UNSUPPORTED')
        if evidence is None or isinstance(evidence,(str,bytes)):
            _fail('EVIDENCE_REQUIRED')
        try:
            refs=tuple(evidence)
        except TypeError:
            _fail('EVIDENCE_REQUIRED')
        if not refs or any(type(x) is not str or not x.strip() for x in refs):
            _fail('EVIDENCE_REQUIRED')
        if type(this_const) is not bool or type(is_static) is not bool:
            _fail('MEMBER_FLAGS_INVALID')
        if is_static and (owner is None or this_const):
            _fail('STATIC_METHOD_OWNER_OR_RECEIVER_INVALID')
        if owner is None and this_const:
            _fail('RECEIVER_WITHOUT_OWNER')
        member=owner is not None
        conv = (CV_CDECL if is_static else CV_THISCALL if member else CV_CDECL) if calling_convention is None else calling_convention
        expected=(CV_CDECL,) if is_static else (CV_THISCALL,) if member else (CV_CDECL,CV_STDCALL,CV_FASTCALL)
        if type(conv) is not int or conv not in expected:
            _fail('CALL_CONVENTION_UNSUPPORTED')
        if type(this_adjust) is not int or this_adjust != 0:
            _fail('THIS_ADJUST_UNVERIFIED')
        if type(parameters) not in (tuple,list) or len(parameters) > 65535:
            _fail('ARGUMENT_LIST_UNSUPPORTED')
        ret=self._resolve_signature_value(return_type,return_value=True)
        args=[self._resolve_signature_value(x) for x in parameters]
        own=None
        if member:
            own,_=self._editor._resolve(owner,allow_forward=True)
            owner_record=self._editor.by_index.get(own)
            if owner_record is None or owner_record.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE):
                _fail('METHOD_OWNER_INVALID')
        # Complete all validation before creating any LF_* candidate record.
        this_type=None
        if member and not is_static:
            ptr_target=self.modifier(own,const=True) if this_const else own
            # clang-cl i686 emitted 0x840a for the implicit this pointer,
            # including non-const methods (pointer-level const is not T const).
            this_type=self.pointer(ptr_target,const=True)
        arg_index=self._editor._add(editing.encode_record(procedures.LF_ARGLIST,
                  struct.pack('<I',len(args)) + b''.join(struct.pack('<I',x) for x in args)))
        if member:
            leaf=procedures.LF_MFUNCTION
            body=struct.pack('<IIIBBHIi',ret,own,this_type or 0,conv,0,len(args),arg_index,0)
        else:
            leaf=procedures.LF_PROCEDURE
            body=struct.pack('<IBBHI',ret,conv,0,len(args),arg_index)
        index=self._editor._add(editing.encode_record(leaf,body))
        self._editor.operations.append({'action':'x86_procedure','index':index,
                           'argument_list':arg_index,'owner':own,'calling_convention':conv,
                           'argument_count':len(args),'is_static':is_static,'evidence':sorted(set(refs)),
                           'status':'TPI_CANDIDATE_ONLY'})
        self.read_signature(index)
        return index

    def read_signature(self, index):
        """Strict x86-specific readback; legacy x64 decoder remains untouched."""
        if type(index) is not int:
            _fail('SIGNATURE_INDEX_INVALID')
        rec=self._editor.by_index.get(index)
        if rec is None or rec.kind not in (procedures.LF_PROCEDURE,procedures.LF_MFUNCTION):
            _fail('SIGNATURE_RECORD_MISSING')
        is_member=rec.kind==procedures.LF_MFUNCTION
        if is_member:
            if len(rec.payload)!=24:_fail('SIGNATURE_PAYLOAD_INVALID')
            ret, owner, this, conv, flags, argc, args, adjust=struct.unpack('<IIIBBHIi',rec.payload)
            if adjust != 0 or ((this == 0 and conv != CV_CDECL) or
                               (this != 0 and conv != CV_THISCALL)):
                _fail('MEMBER_ABI_UNSUPPORTED')
        else:
            if len(rec.payload)!=12:_fail('SIGNATURE_PAYLOAD_INVALID')
            ret,conv,flags,argc,args=struct.unpack('<IBBHI',rec.payload)
            owner=this=None
            if conv not in (CV_CDECL,CV_STDCALL,CV_FASTCALL):
                _fail('CALL_CONVENTION_UNSUPPORTED')
        if flags != 0:
            _fail('SIGNATURE_FLAGS_UNSUPPORTED')
        arg=self._editor.by_index.get(args)
        if arg is None or arg.kind!=procedures.LF_ARGLIST or len(arg.payload)!=4+4*argc:
            _fail('ARGLIST_INVALID')
        actual=struct.unpack_from('<I',arg.payload)[0]
        if actual!=argc:_fail('ARGUMENT_COUNT_MISMATCH')
        params=struct.unpack_from('<%dI'%argc,arg.payload,4) if argc else ()
        for typ in (ret,*params):
            if typ<0x1000 and typ not in _X86_PRIMITIVES:
                _fail('PRIMITIVE_ABI_UNSUPPORTED')
            if typ>=0x1000 and typ not in self._editor.by_index:
                _fail('DANGLING_TYPE_INDEX')
        if is_member:
            owner_rec=self._editor.by_index.get(owner)
            if owner_rec is None or owner_rec.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE):
                _fail('METHOD_OWNER_MISSING')
            if this:
                th=self._editor.by_index.get(this)
                if th is None:
                    _fail('METHOD_THIS_POINTER_MISSING')
                pointee,mode,qual=read_pointer(th,accepted_modes=(0,))
                # x86 clang-cl emits a const *pointer* to its implicit receiver;
                # receiver constness itself is encoded in LF_MODIFIER.
                if not qual:_fail('THIS_POINTER_QUALIFIER_UNSUPPORTED')
                if pointee!=owner:
                    mod=self._editor.by_index.get(pointee)
                    if mod is None or mod.kind!=editing.LF_MODIFIER or len(mod.payload)!=8:
                        _fail('RECEIVER_OWNER_MISMATCH')
                    target, attrs=struct.unpack_from('<IH',mod.payload)
                    if target!=owner or attrs!=1:
                        _fail('RECEIVER_OWNER_MISMATCH')
        return {'index':index,'return_type':ret,'parameters':tuple(params),
                'calling_convention':conv,'owner_type':owner,'this_type':this,
                'is_static':is_member and this == 0,
                'argument_list_index':args,'is_member':is_member}

    def define_verified_x86(self, name, size, fields, *, kind='struct',
                            alignment, evidence, bases=(), allow_gaps=False):
        """Qualify physical member offsets/sizes using caller-supplied compiler evidence.

        The producer evidence is not independently inferred from a type name;
        it must enumerate *all* explicit source members. Ordinary alignment
        padding is permitted only with allow_gaps=True, never fabricated.
        """
        if type(evidence) is not dict or set(evidence) != {'source','size','alignment','members'}:
            _fail('LAYOUT_EVIDENCE_SHAPE')
        if type(evidence['source']) is not str or not evidence['source'].strip():
            _fail('LAYOUT_SOURCE_MISSING')
        if (type(size) is not int or type(alignment) is not int or
            alignment not in (1,2,4,8,16) or
            evidence['size'] != size or evidence['alignment'] != alignment or
            size <= 0 or size % alignment):
            _fail('LAYOUT_GEOMETRY_MISMATCH')
        if kind not in ('struct','class','union'):
            _fail('LAYOUT_KIND_UNSUPPORTED')
        if bases:
            _fail('BASE_LAYOUT_EVIDENCE_PENDING')
        if type(fields) not in (tuple,list) or not fields:
            _fail('LAYOUT_FIELDS_MISSING')
        # The evidence must contain physical members, not compiler-inserted
        # method declarations, inherited synthetic vftables or assumed gaps.
        observed=[{'name': f.name,'offset':f.offset} for f in fields
                  if isinstance(f,editing.Field)]
        if len(observed)!=len(fields) or evidence['members']!=observed:
            _fail('LAYOUT_MEMBER_EVIDENCE_MISMATCH')
        for f in fields:
            idx,width=self._editor._resolve(f.type)
            if idx<0x1000 and idx not in _X86_PRIMITIVES:
                _fail('LAYOUT_PRIMITIVE_ABI_UNSUPPORTED')
            if width is None or (f.size is not None and f.size != width):
                _fail('LAYOUT_FIELD_WIDTH_MISMATCH')
            if f.offset < 0 or f.offset + width > size:
                _fail('LAYOUT_FIELD_BOUNDS')
            if kind=='union' and f.offset!=0:
                _fail('LAYOUT_UNION_OFFSET')
        return self.define(name,size,fields,bases=bases,kind=kind,
                           allow_gaps=allow_gaps)

    def build(self):
        result=super().build()
        records={row.index:row for row in codeview.parse_tpi(result.tpi_bytes)['records']}
        for row in records.values():
            if row.kind==editing.LF_POINTER:
                referent,_,_=read_pointer(row)
                if referent<0x1000 and referent not in _X86_PRIMITIVES:
                    _fail('POINTER_PRIMITIVE_UNSUPPORTED')
                if referent>=0x1000 and referent not in records:
                    _fail('POINTER_TARGET_MISSING')
            elif row.kind in (procedures.LF_MFUNCTION,procedures.LF_PROCEDURE):
                self.read_signature(row.index)
            elif row.kind==editing.LF_FIELDLIST:
                members,complete=codeview.parse_fieldlist(row.payload, allow_nested=False)
                if not complete:_fail('FIELDLIST_RECORD_UNSUPPORTED')
                for field in members:
                    if field.type_index is not None:
                        if field.type_index<0x1000 and field.type_index not in _X86_PRIMITIVES:
                            _fail('FIELD_PRIMITIVE_UNSUPPORTED')
                        if field.type_index>=0x1000 and field.type_index not in records:
                            _fail('FIELD_TARGET_UNRESOLVED')
        return result

    def declare_methods(self,*args,**kwargs):
        _fail('METHOD_DECLARATION_IPI_PENDING')

    def declare_rich_methods(self,*args,**kwargs):
        _fail('METHOD_DECLARATION_IPI_PENDING')
