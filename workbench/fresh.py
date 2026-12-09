"""Fresh, standalone candidate-only CodeView TPI graph construction.

This module is an IR/serializer stage, NOT a hash-indexed PDB editor. It
reuses the strictly validated hashless type encoders but starts at 0x1000 with
no inherited records. The generated TPI data is standalone: no DBI/IPI/name
hash streams, symbol relinking or importer certification is implied.
"""
from dataclasses import dataclass
from pathlib import Path
import struct
from . import codeview, types, editing
from .errors import PdbError

@dataclass(frozen=True)
class GraphResult:
    tpi_bytes: bytes
    indices: dict
    forward_only: tuple
    record_count: int
    candidate_only: bool = True

    def write_tpi(self, path):
        """Write a raw TPI stream, never silently treat it as a complete PDB."""
        Path(path).write_bytes(self.tpi_bytes)

class FreshTypeGraph:
    """Incrementally author generic CodeView records from externally verified IR.

    Call reserve() to allocate forward type IDs before defining cyclic pointer
    graphs. Use pointer() for incomplete types; direct by-value incomplete
    members are rejected by the normal layout validator. Calls are ordered;
    identical call sequences produce byte-identical streams.
    """
    def __init__(self):
        e=editing.Editor.__new__(editing.Editor)
        header=bytearray(struct.pack('<5I',20040203,56,0x1000,0x1000,0)+bytes(36))
        struct.pack_into('<HH',header,20,0xffff,0xffff)
        e.source=None
        e.original_stream=bytes(header)
        e.indexed_metadata=None
        e.header={'first_index':0x1000,'end_index':0x1000}
        e.records=[];e.original_record_bytes={};e.by_index={};e.by_name={}
        e.appends=[];e.replacements={};e.operations=[];e.completed_staged=set()
        e.direct_links=[];e._symbol_data=None;e._symbol_stream_idx=None
        e._original_count=0;e._first_index=0x1000
        self._editor=e
        self._reserved={}
        self._forward_only=set()

    def reserve(self,name,*,kind='struct'):
        """Create explicitly incomplete UDT; only pointer/reference use allowed."""
        index=self._editor.add_forward(name,kind=kind)
        self._reserved[name]=kind
        self._forward_only.add(name)
        return index

    def define(self,name,size,fields=(),*,bases=(),kind='struct',allow_gaps=False,overlap_pairs=None,udt_properties=0,property_evidence=()):
        """Define a complete class/structure with verified storage details."""
        if name in self._reserved:
            if self._reserved[name]!=kind:
                raise PdbError('Reserved kind does not match completed type kind')
            if kind not in ('struct','class','union'):
                raise PdbError('Completing this kind of forward is unsupported')
            index=self._editor.complete_forward(name,size,fields,bases=bases,allow_gaps=allow_gaps,overlap_pairs=overlap_pairs,udt_properties=udt_properties,property_evidence=property_evidence)
            self._forward_only.discard(name)
            return index
        return self._editor.add_structure(name,size,fields,bases=bases,kind=kind,allow_gaps=allow_gaps,overlap_pairs=overlap_pairs,udt_properties=udt_properties,property_evidence=property_evidence)

    def enum(self,name,values,*,underlying='int32',unique_name=None,exact_cv=False,explicit_empty_fieldlist=False):
        return self._editor.add_enum(name,values,underlying=underlying,
                                     unique_name=unique_name,exact_cv=exact_cv,explicit_empty_fieldlist=explicit_empty_fieldlist)

    def enum_forward(self,name,*,underlying='int32',unique_name=None,exact_cv=False):
        return self._editor.add_enum_forward(name,underlying=underlying,
                                             unique_name=unique_name,exact_cv=exact_cv)

    def pointer(self,pointee,*,const=False):
        return self._editor.add_pointer(pointee,const=const)

    def callable_pointer(self, signature_index):
        """Create a strict near64 pointer to an LF_PROCEDURE signature."""
        return self._editor.add_callable_pointer(signature_index, pointer_width=8)

    def modifier(self,target,*,const=False,volatile=False):
        return self._editor.add_modifier(target,const=const,volatile=volatile)

    def reference(self,referent,*,const=False,rvalue=False):
        return self._editor.add_reference(referent,const=const,rvalue=rvalue)

    def array(self,element,count,*,index_type='uint32'):
        return self._editor.add_array(element,count,index_type=index_type)

    def procedure(self,return_type,parameters=(),*,owner=None,this_const=False,
                  is_static=False,allow_fresh_forward_owner=False,evidence=(), _static_member=False,
                  _forward_static_member=False,function_options=0,option_evidence=(),variadic=False,variadic_evidence=()):
        return self._editor.add_procedure_type(
            return_type,parameters,owner=owner,this_const=this_const,
            is_static=is_static,evidence=evidence,
            _allow_staged_forward=allow_fresh_forward_owner, _fresh_static_member=_static_member,
            _forward_static_member=_forward_static_member,function_options=function_options,option_evidence=option_evidence,
            variadic=variadic,variadic_evidence=variadic_evidence)

    def declare_methods(self, owner_index, methods):
        """Attach individually evidenced nonvirtual LF_ONEMETHOD entries.

        Fresh-graph-only operation: replaces the staged complete UDT record at
        its fixed TypeIndex and appends a new field list.  Does not guess
        methods from symbol names, does not encode overloads or virtual ABI.
        """
        from . import procedures
        ed = self._editor
        if type(owner_index) is not int or owner_index not in ed.by_index:
            raise PdbError('FRESH_METHOD_OWNER_MISSING')
        owner = ed.by_index[owner_index]
        if owner.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE) or owner.forward:
            raise PdbError('FRESH_METHOD_OWNER_NOT_COMPLETE')
        if owner.index < ed.header['end_index']:
            raise PdbError('FRESH_METHOD_EXISTING_PDB_MUTATION_FORBIDDEN')
        if not methods or len(methods) > 65535:
            raise PdbError('FRESH_METHOD_COUNT_INVALID')
        members = []
        original_raw = b''
        if owner.field_list:
            original = ed.by_index.get(owner.field_list)
            if original is None or original.kind != editing.LF_FIELDLIST:
                raise PdbError('FRESH_METHOD_EXISTING_FIELDLIST_INVALID')
            members, complete = codeview.parse_fieldlist(original.payload, allow_nested=False)
            if not complete:
                raise PdbError('FRESH_METHOD_EXISTING_FIELDLIST_UNSUPPORTED')
            original_raw = original.payload
        old_count = struct.unpack_from('<H',owner.payload)[0]
        if old_count != len(members) or old_count + len(methods) > 65535:
            raise PdbError('FRESH_METHOD_CLASS_COUNT_MISMATCH')
        existing_names = {m.name for m in members if m.name}
        new_names=set(); raw_entries=[original_raw] if original_raw else []
        for row in methods:
            if type(row) is not dict or set(row) != {'name','signature_index','access','is_static'}:
                raise PdbError('FRESH_METHOD_DECLARATION_KEYS')
            name,idx,access,is_static = (row['name'], row['signature_index'],
                                         row['access'], row['is_static'])
            editing._text(name)
            if name in existing_names or name in new_names:
                raise PdbError('FRESH_METHOD_DUPLICATE_OR_OVERLOAD')
            if type(is_static) is not bool or type(idx) is not int:
                raise PdbError('FRESH_METHOD_INVALID_SIGNATURE')
            leaf=ed.by_index.get(idx)
            expected=procedures.LF_PROCEDURE if is_static else procedures.LF_MFUNCTION
            if leaf is None or leaf.kind != expected:
                raise PdbError('FRESH_METHOD_SIGNATURE_KIND_MISMATCH')
            decoded=procedures.decode_type(idx, ed.by_index,allow_function_options=True)
            if not is_static and decoded.owner_type != owner_index:
                raise PdbError('FRESH_METHOD_SIGNATURE_OWNER_MISMATCH')
            if is_static and decoded.member:
                raise PdbError('FRESH_METHOD_STATIC_KIND_MISMATCH')
            attr=editing.native_access_bits(access) | ((2<<2) if is_static else 0)
            raw_entries.append(struct.pack('<HHI',codeview.LF_ONEMETHOD,attr,idx)
                               + editing._text(name))
            new_names.add(name)
        # Compute all serialized records before mutating the staged class.
        new_fields=editing._fieldlist(raw_entries)
        new_fields_index=ed.next_index
        updated_class=editing._structure(owner.name,owner.size,new_fields_index,
              old_count+len(methods),owner.kind,options=struct.unpack_from('<H',owner.payload,2)[0])
        ed._add(new_fields)
        ed.appends[owner_index-ed.header['end_index']]=updated_class
        new_owner=codeview.decode_type(owner_index,owner.kind,updated_class[4:])
        ed.by_index[owner_index]=new_owner
        ed.by_name[owner.name]=[new_owner]
        ed.operations.append({'action':'fresh_declare_methods','owner_index':owner_index,
                              'fieldlist_index':new_fields_index,
                              'declarations':sorted(new_names)})
        return new_fields_index

    def declare_rich_methods(self, owner_index, methods, *, _static_member=False):
        """G2.4: opt-in overload groups and introducing virtual declarations.

        Complete class, verified LF_MFUNCTION owners and explicit slots only.
        Does not create VFTable shapes, infer override slots or edit old PDBs.
        """
        from . import procedures
        ed=self._editor
        if type(owner_index) is not int or owner_index not in ed.by_index:
            raise PdbError('FRESH_G24_METHOD_OWNER_MISSING')
        owner=ed.by_index[owner_index]
        if owner.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE) or owner.forward:
            raise PdbError('FRESH_G24_METHOD_OWNER_INCOMPLETE')
        if owner.index < ed.header['end_index']:
            raise PdbError('FRESH_G24_EXISTING_PDB_MUTATION')
        if not methods or len(methods)>1024:
            raise PdbError('FRESH_G24_METHOD_COUNT')
        prev=[];original_raw=b''
        if owner.field_list:
            old=ed.by_index.get(owner.field_list)
            if old is None or old.kind!=editing.LF_FIELDLIST:
                raise PdbError('FRESH_G24_BAD_EXISTING_FIELDLIST')
            prev,ok=codeview.parse_fieldlist(old.payload, allow_nested=False)
            if not ok:raise PdbError('FRESH_G24_BAD_EXISTING_FIELDLIST')
            original_raw=old.payload
        old_count=struct.unpack_from('<H',owner.payload)[0]
        if old_count!=len(prev):raise PdbError('FRESH_G24_CLASS_COUNT_MISMATCH')
        existing={m.name for m in prev if m.name}
        groups={}
        for row in methods:
            if type(row) is not dict or set(row)!={'name','signature_index','access','is_static','method_kind','vftable_offset_bytes'}:
                raise PdbError('FRESH_G24_DECLARATION_KEYS')
            name=row['name'];editing._text(name)
            if name in existing:raise PdbError('FRESH_G24_DATA_MEMBER_COLLISION')
            sig=row['signature_index'];static=row['is_static'];kind=row['method_kind'];slot=row['vftable_offset_bytes']
            if type(sig) is not int or type(static) is not bool or kind not in ('vanilla','introducing_virtual','pure_introducing_virtual'):
                raise PdbError('FRESH_G24_METHOD_INVALID')
            leaf=ed.by_index.get(sig)
            if leaf is None or leaf.kind!=(procedures.LF_PROCEDURE if static and not _static_member else procedures.LF_MFUNCTION):
                raise PdbError('FRESH_G24_METHOD_SIGNATURE_KIND')
            decoded=procedures.decode_type(sig,ed.by_index,allow_static_member=_static_member,allow_function_options=True,allow_variadic=True)
            if not static and decoded.owner_type!=owner_index:
                raise PdbError('FRESH_G24_METHOD_SIGNATURE_OWNER')
            if static and ((not _static_member and decoded.member) or
                           (_static_member and (not decoded.member or decoded.owner_type!=owner_index or decoded.this_type is not None))):
                raise PdbError('FRESH_G24_STATIC_SIGNATURE')
            if not static and decoded.this_type is None:
                raise PdbError('FRESH_G24_INSTANCE_RECEIVER')
            virtual=kind!='vanilla'
            if virtual and (decoded.function_options or decoded.variadic):
                raise PdbError('FRESH_G24_VIRTUAL_FUNCTION_OPTIONS_HELD')
            if virtual:
                if static or type(slot) is not int or not 0<=slot<=65528 or slot%8:
                    raise PdbError('FRESH_G24_VIRTUAL_SLOT')
            elif slot is not None:
                raise PdbError('FRESH_G24_UNEXPECTED_VIRTUAL_SLOT')
            access=editing.native_access_bits(row['access'])
            mprop=2 if static else 4 if kind=='introducing_virtual' else 6 if kind=='pure_introducing_virtual' else 0
            attr=access|(mprop<<2)
            groups.setdefault(name,[]).append((sig,attr,slot))
        if old_count+len(groups)>65535:
            raise PdbError('FRESH_G24_CLASS_COUNT_OVERFLOW')
        # Validate everything before changing records. All methods in an
        # overload set retain their own exact signature, access and virtual kind.
        encoded=[];methodlist_records=[]
        next_idx=ed.next_index
        for name in sorted(groups):
            entries=sorted(groups[name],key=lambda t:(t[0],t[1],-1 if t[2] is None else t[2]))
            if len({entry[0] for entry in entries})!=len(entries):
                raise PdbError('FRESH_G24_DUPLICATE_SIGNATURE')
            if len(entries)==1:
                sig,attr,slot=entries[0]
                encoded.append(struct.pack('<HHI',codeview.LF_ONEMETHOD,attr,sig)+
                               (struct.pack('<i',slot) if slot is not None else b'')+
                               editing._text(name))
            else:
                if len(entries)>128:raise PdbError('FRESH_G24_OVERLOAD_BUDGET')
                raw=b''.join(struct.pack('<HHI',attr,0,sig)+
                        (struct.pack('<i',slot) if slot is not None else b'')
                        for sig,attr,slot in entries)
                methodlist_records.append(editing.encode_record(codeview.LF_METHODLIST,raw))
                encoded.append(struct.pack('<HHI',codeview.LF_METHOD,len(entries),next_idx)+editing._text(name))
                next_idx+=1
        new_field=editing._fieldlist(([original_raw] if original_raw else [])+encoded)
        # Commit after all size/shape checks; no exception may partially author.
        for record in methodlist_records:ed._add(record)
        field_idx=ed.next_index
        if field_idx!=next_idx:raise PdbError('FRESH_G24_METHOD_INDEX_MISMATCH')
        updated=editing._structure(owner.name,owner.size,field_idx,
                      old_count+len(groups),owner.kind,options=struct.unpack_from('<H',owner.payload,2)[0])
        ed._add(new_field)
        ed.appends[owner_index-ed.header['end_index']]=updated
        new_owner=codeview.decode_type(owner_index,owner.kind,updated[4:])
        ed.by_index[owner_index]=new_owner
        ed.by_name[owner.name]=[new_owner]
        ed.operations.append({'action':'fresh_declare_rich_methods','owner_index':owner_index,
                'fieldlist_index':field_idx,'overload_groups':sum(len(g)>1 for g in groups.values()),
                'declared_signatures':len(methods),'group_count':len(groups)})
        return field_idx

    def build(self):
        """Produce validated standalone TPI bytes and semantic name -> index map.

        All complete entries are caller-supplied; this does not independently
        validate source/target layout correctness or certify procedures.
        """
        data=self._editor.build_tpi()
        result=codeview.parse_tpi(data)
        expected=len(self._editor.appends)
        if result['first_index']!=0x1000 or len(result['records'])!=expected:
            raise PdbError('Fresh TPI readback count/index mismatch')
        for record in result['records']:
            original=self._editor.by_index.get(record.index)
            if record!=original:
                raise PdbError('Fresh TPI CodeView record readback differs at 0x%x'%record.index)
        idx=types.TypeIndex(result['records'])
        for item in result['records']:
            if item.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_ENUM,codeview.LF_UNION):
                if item.field_list:
                    members,complete=idx.members(item, allow_nested=False)
                    if not complete:
                        raise PdbError('Fresh type contains unsupported fieldlist: 0x%x'%item.index)
        # Every named complete/forward UDT identity is unique by the editor's
        # collision guard. Internal records (fieldlists, pointers) have no name.
        names={name:rows[0].index for name,rows in sorted(self._editor.by_name.items())}
        return GraphResult(data,names,tuple(sorted(self._forward_only)),expected)

    @property
    def operations(self):
        return tuple(self._editor.operations)
