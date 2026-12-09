"""V8-R03 experimental fresh detached ELF32/ARM DWARF-v4 writer.

This deliberately supports only the validated R02 subset; complex ABI forms
are rejected until R04. It does not copy compiler DWARF or modify source ELF.
"""
import hashlib
import json
import struct
from pathlib import Path

from .compiler_identity import checked_producer
from .elf import inspect
from .elf_dwarf_metadata import _schema_for, preflight, DwarfMetadataError, SCHEMA_R04A, SCHEMA_R04B, SCHEMA_R04C, SCHEMA_R04C2, SCHEMA_R05B, SCHEMA_R06B, PROFILE_R04C

# DWARF v4 tags/attributes/forms. All references use within-CU DW_FORM_ref4.
TAGS = {'array':0x01,'class':0x02,'enum':0x04,'param':0x05,'member':0x0d,
        'pointer':0x0f,'reference':0x10,'cu':0x11,'struct':0x13,
        'typedef':0x16,'union':0x17,'subrange':0x21,'base':0x24,
        'enumerator':0x28,'function':0x2e,'inheritance':0x1c, 'const':0x26, 'subroutine':0x15,
        'template_type_parameter':0x2f,'template_value_parameter':0x30,'variable':0x34,'namespace':0x39,'unspecified_parameters':0x18,'volatile':0x35,'restrict':0x37,'rvalue_reference':0x42}
ATTR={'location':0x02,'name':0x03,'byte_size':0x0b,'low_pc':0x11,'high_pc':0x12,
      'language':0x13,'const_value':0x1c,'prototyped':0x27,'count':0x37,
      'data_member_location':0x38,'declaration':0x3c,'encoding':0x3e,
      'external':0x3f,'type':0x49,'linkage_name':0x6e, 'accessibility':0x32,
      'bit_size':0x0d,'data_bit_offset':0x6b, 'artificial':0x34,
      'specification':0x47,'object_pointer':0x64,'enum_class':0x6d, 'producer':0x25,
      'virtuality':0x4c,'vtable_elem_location':0x4d,'containing_type':0x1d,'entry_pc':0x52,'ranges':0x55}
FORM={'addr':0x01,'data1':0x0b,'data2':0x05,'data4':0x06,'strp':0x0e,
      'sdata':0x0d,'udata':0x0f,'ref4':0x13,'flag_present':0x19,'exprloc':0x18,'sec_offset':0x17}
ATE={'boolean':0x02,'float':0x04,'signed':0x05,'unsigned':0x07,'char':0x06,'signed_char':0x06,'unsigned_char':0x08,'utf':0x10,'complex_float':0x03}
DW_ACCESS={'public':1,'protected':2,'private':3}
# Exact producer value independently qualified by the R11G Windows IDA 7.7 test.
# This identifies a compatibility output profile; Workbench authorship remains
# documented in its generated audit report and release manifest.
CLANG_IDA_PRODUCER = (
    'clang version 17.0.0 (https://github.com/swiftlang/llvm-project.git '
    '10999b6d034fe318f3d56c83bddb6572593a8bb0)'
)


def uleb(value):
    if type(value) is not int or value<0:raise DwarfMetadataError('DWARF_R03_ULEB_INVALID')
    out=bytearray()
    while True:
        byte=value&127; value >>=7
        out.append(byte | (128 if value else 0))
        if not value:return bytes(out)


def sleb(value):
    if type(value) is not int:raise DwarfMetadataError('DWARF_R03_SLEB_INVALID')
    out=bytearray()
    while True:
        byte=value&127
        value >>=7
        more=not ((value==0 and (byte&64)==0) or (value==-1 and (byte&64)!=0))
        out.append(byte | (128 if more else 0))
        if not more:return bytes(out)


def _align(n,a):return (n+a-1)//a*a

class _Dwarf:
    def __init__(self):
        self.info=bytearray(b'\0'*11) # DWARF32 CU header
        self.abbrev=bytearray()
        self.abbrevs={}
        self.offsets={}
        self.refs=[]
        self.strings=bytearray(b'\0')
        self.str_offsets={'':0}
        self.ranges=bytearray()

    def string(self,s):
        if s not in self.str_offsets:
            self.str_offsets[s]=len(self.strings)
            self.strings+=s.encode('utf-8')+b'\0'
        return self.str_offsets[s]

    def die(self,tag,attrs,children=False,ident=None):
        # attrs are ordered (name, form, value); duplicate names prohibited.
        spec=tuple((name,form) for name,form,_ in attrs)
        if len(set(name for name,_,_ in attrs))!=len(attrs):
            raise DwarfMetadataError('DWARF_R03_DUPLICATE_DIE_ATTRIBUTE')
        key=(tag,children,spec)
        if key not in self.abbrevs:
            n=len(self.abbrevs)+1;self.abbrevs[key]=n
            self.abbrev+=uleb(n)+uleb(TAGS[tag])+bytes([1 if children else 0])
            for name,form in spec:self.abbrev+=uleb(ATTR[name])+uleb(FORM[form])
            self.abbrev+=b'\0\0'
        offset=len(self.info)
        if ident is not None:
            if ident in self.offsets:raise DwarfMetadataError('DWARF_R03_DUPLICATE_DIE_ID')
            self.offsets[ident]=offset
        self.info+=uleb(self.abbrevs[key])
        for name,form,value in attrs:
            if form=='flag_present':continue
            if form=='strp':self.info+=struct.pack('<I',self.string(value))
            elif form=='ref4':
                self.refs.append((len(self.info),value));self.info+=b'\0'*4
            elif form in ('addr','data4','sec_offset'):self.info+=struct.pack('<I',value)
            elif form=='data2':self.info+=struct.pack('<H',value)
            elif form=='data1':self.info+=struct.pack('<B',value)
            elif form=='udata':self.info+=uleb(value)
            elif form=='sdata':self.info+=sleb(value)
            elif form=='exprloc':
                if not isinstance(value,bytes):raise DwarfMetadataError('DWARF_R04C_EXPRLOC_INVALID')
                self.info+=uleb(len(value))+value
            else:raise DwarfMetadataError('DWARF_R03_UNSUPPORTED_DIE_FORM')
        return offset

    def range_list(self, intervals):
        # With no CU low_pc the DWARF4 .debug_ranges base is zero and all
        # pairs are absolute target VMAs; (0,0) terminates this list.
        offset=len(self.ranges)
        for start,end in intervals:
            self.ranges+=struct.pack('<II',start,end)
        self.ranges+=b'\0'*8
        return offset

    def end(self):self.info.append(0)

    def finish(self):
        self.abbrev.append(0)
        for location,target in self.refs:
            if target not in self.offsets:
                raise DwarfMetadataError('DWARF_R03_UNRESOLVED_TYPE_REF: '+str(target))
            struct.pack_into('<I',self.info,location,self.offsets[target])
        struct.pack_into('<IHI B',self.info,0,len(self.info)-4,4,0,4)
        return (bytes(self.abbrev),bytes(self.info),bytes(self.strings),bytes(self.ranges)) if self.ranges else (bytes(self.abbrev),bytes(self.info),bytes(self.strings))


def _compile_dwarf(doc,inventory, *, language=0x0004, callables=False, extended_types=False, scopes=None, producer=None, entry_identities=(), cu_metadata=None, typed_entry_ids=frozenset(),anonymous_aggregates=False,structured_templates=False):
    # Single CU is deliberately bounded: R02's unit labels are not source
    # file identities and cannot justify fabricated compiler/source paths.
    units=doc['units']
    if len(units)!=1:
        raise DwarfMetadataError('DWARF_R03_SINGLE_UNIT_ONLY')
    known={t['id']:t for t in doc['types']}
    capability = _schema_for(doc['schema'])
    r05b = capability.has('r05b')
    r04c2 = capability.has('r04c2')
    r04c = capability.has('r04c')
    r04a = capability.has('r04a')
    r04b = capability.has('r04b')
    d=_Dwarf()
    objects=scopes.get('objects') if scopes else None
    has_children=any(t['state']!='HOLD' for t in doc['types']) or any(
        f['state']!='HOLD' for f in doc['functions']) or bool(scopes and scopes['namespace_count']) or bool(objects) or bool(entry_identities)
    producer = checked_producer(producer)
    cu_attrs=[('producer','strp',producer)] if producer is not None else []
    cu_attrs.append(('language','data2',language))
    if cu_metadata is not None:
        if cu_metadata.get('synthetic_name') is not None:
            cu_attrs.append(('name','strp',cu_metadata['synthetic_name']))
        if cu_metadata['ranges']:
            cu_attrs.append(('ranges','sec_offset',d.range_list(cu_metadata['ranges'])))
    d.die('cu',cu_attrs,children=has_children)
    counts={'base_types':0,'enums':0,'native_types':0,'forwards':0,
            'other_types':0,'typed_functions':0,'declaration_functions':0,
            'parameters':0,'fields':0,'enumerators':0}
    if r04a:counts['inheritance_bases']=0
    if r04b:counts['bitfields']=0
    if r04c:counts.update({'method_declarations':0,'method_definitions':0,'const_types':0})
    if r04c2:counts.update({'virtual_methods':0,'verified_vfptrs':0})
    if callables:counts.update({'callable_types':0,'callable_parameters':0,'variadic_callable_types':0,'extended_qualifiers':0,'void_pointers':0,'rvalue_references':0})
    if extended_types:counts.update({'multidimensional_arrays':0,'array_subranges':0,'void_wrappers':0})
    if objects is not None:counts['typed_objects']=0
    typed_vptrs=scopes.get('typed_vptrs',{}) if scopes else {}
    if typed_vptrs:counts['typed_vptrs']=0
    method_groups={}
    method_contracts={m['id']:m for m in scopes.get('method_identities',[])} if scopes else {}
    if method_contracts:counts['receiver_only_methods']=0
    if r04c:
        for fn in doc['functions']:
            if fn.get('state')=='RETAIN_COMPLETE' and fn.get('owner') and not method_contracts.get(fn['id'],{}).get('receiver_only'):
                method_groups.setdefault(fn['owner'],[]).append(fn)
    def template_args(t):
        spec=t.get('template') if structured_templates else None
        if spec is None:return
        for arg in spec['arguments']:
            attrs=[('name','strp',arg['name']),('type','ref4',arg['type'])]
            if arg['kind']=='value':
                ref=known[arg['type']]
                if ref['kind']=='enum':ref=known[ref['underlying']]
                signed=ref['encoding'] in ('signed','signed_char')
                attrs.append(('const_value','sdata' if signed else 'udata',arg['value']))
                d.die('template_value_parameter',attrs)
            else:d.die('template_type_parameter',attrs)
            counts['template_parameters']+=1
    if structured_templates:counts['template_parameters']=0
    def emit_type(t):
        kind=t['kind'];state=t['state'];tid=t['id']
        if state=='HOLD':return
        nested=scopes['children'].get(('type',tid),[]) if scopes else []
        access_attrs=[('accessibility','data1',DW_ACCESS[scopes['access'][tid]])] if scopes and tid in scopes['access'] else []
        if state=='EMIT_TRUE_EMPTY_FORWARD':
            if kind not in ('struct','class','union','enum'):
                raise DwarfMetadataError('DWARF_R03_INVALID_FORWARD_KIND')
            if structured_templates and 'template' in t:
                d.die(kind,[('name','strp',scopes['names'][('type',tid)]),('declaration','flag_present',True)]+access_attrs,children=True,ident=tid)
                template_args(t);d.end()
            else:d.die(kind,[('name','strp',t['name']),('declaration','flag_present',True)]+access_attrs,ident=tid)
            counts['forwards']+=1
            return
        attrs=[]
        if kind in ('base','enum','struct','class','union','typedef'):
            if anonymous_aggregates and t.get('anonymous') is True and kind in ('struct','class','union'):
                pass  # anonymous DIE: deliberately omit DW_AT_name
            else:
                if not isinstance(t.get('name'),str) or not t['name'].strip():
                    raise DwarfMetadataError('DWARF_R03_NAMED_TYPE_REQUIRED: '+tid)
                attrs.append(('name','strp',scopes['names'][('type',tid)] if structured_templates and 'template' in t else t['name']))
        if kind in ('base','enum','struct','class','union','array','pointer','reference','rvalue_reference'):
            attrs.append(('byte_size','data4',t['size']))
        attrs+=access_attrs
        if kind=='base':
            attrs.append(('encoding','data1',ATE[t['encoding']]))
            d.die(kind,attrs,ident=tid);counts['base_types']+=1
        elif kind=='enum':
            attrs.append(('type','ref4',t['underlying']))
            if r05b and t['enum_class']:
                attrs.append(('enum_class','flag_present',True))
            d.die(kind,attrs,children=True,ident=tid)
            signed=known[t['underlying']]['encoding'] in ('signed','signed_char') if r05b else known[t['underlying']]['encoding']=='signed'
            for e in t['enumerators']:
                d.die('enumerator',[('name','strp',e['name']),
                                    ('const_value','sdata' if signed else 'udata',e['value'])])
                counts['enumerators']+=1
            d.end();counts['enums']+=1
        elif kind in ('struct','class','union'):
            bases=t.get('bases',[]) if r04a else []
            methods=method_groups.get(tid,[]) if r04c else []
            if r04c2 and 'vfptr' in t:counts['verified_vfptrs']+=1
            vp=typed_vptrs.get(tid)
            if vp:attrs.append(('containing_type','ref4',tid))
            d.die(kind,attrs,children=bool(t['fields'] or bases or methods or nested or vp or (structured_templates and 'template' in t)),ident=tid)
            template_args(t)
            if vp:
                d.die('member',[('name','strp',vp['name']),('type','ref4',vp['pointer_type']),('data_member_location','data4',vp['offset']),('artificial','flag_present',True)])
                counts['typed_vptrs']+=1
            for base in bases:
                d.die('inheritance',[('type','ref4',base['type']),
                    ('data_member_location','data4',base['offset']),
                    ('accessibility','data1',DW_ACCESS[base['access']])])
                counts['inheritance_bases']+=1
            for f in t['fields']:
                fattrs=([('name','strp',f['name'])] if 'name' in f else []) + [('type','ref4',f['type']),
                        ('data_member_location','data4',f['offset'])]
                if r04b and 'bit_size' in f:
                    # DW_AT_data_bit_offset is absolute from the aggregate start.
                    # DWARF4 permits this in place of legacy big-endian-relative
                    # DW_AT_bit_offset; an ordinary member location is omitted.
                    fattrs=[('name','strp',f['name']),('type','ref4',f['type']),
                            ('bit_size','data4',f['bit_size']),
                            ('data_bit_offset','data4',f['data_bit_offset'])]
                    counts['bitfields']+=1
                if r04a:fattrs.append(('accessibility','data1',DW_ACCESS[f['access']]))
                d.die('member',fattrs)
                counts['fields']+=1
            if r04c:
                for method in methods:
                    m=method['method']
                    # Class-scoped declaration: the source-verified explicit this
                    # pointer is not a user-supplied C++ parameter.
                    sym=None
                    if not method.get('declaration_only',False):
                        sym=symbols[(method['symbol']['table'],method['symbol']['index'])]
                    ma=[('name','strp',method['name'])]
                    if sym and sym['name']!=method['name']:ma.append(('linkage_name','strp',sym['name']))
                    if method.get('return_type') is not None:ma.append(('type','ref4',method['return_type']))
                    if r04c2 and m.get('virtuality')=='virtual':
                        ma.extend([('virtuality','data1',1),
                                   ('vtable_elem_location','exprloc',bytes([0x10])+uleb(m['vtable_slot'])),
                                   ('containing_type','ref4',tid)])
                        counts['virtual_methods']+=1
                    ma.extend([('declaration','flag_present',True),('prototyped','flag_present',True),
                               ('accessibility','data1',DW_ACCESS[m['access']])])
                    if sym and sym['binding'] in (1,2):ma.append(('external','flag_present',True))
                    artificial=m['kind']=='instance'
                    d.die('function',ma,children=bool(method['parameters'] or artificial),
                          ident='method_decl:'+method['id'])
                    if artificial:
                        d.die('param',[('type','ref4',m['this_type']),('artificial','flag_present',True)])
                    for param in method['parameters']:
                        pa=[]
                        if 'name' in param:pa.append(('name','strp',param['name']))
                        pa.append(('type','ref4',param['type']))
                        d.die('param',pa)
                    if method['parameters'] or artificial:d.end()
                    counts['method_declarations']+=1
            for k in nested:emit_type(known[k[1]])
            if t['fields'] or bases or methods or nested or vp or (structured_templates and 'template' in t):d.end()
            counts['native_types']+=1
        elif callables and kind=='subroutine':
            attrs.append(('prototyped','flag_present',True))
            if t['return_type'] is not None:attrs.append(('type','ref4',t['return_type']))
            children=bool(t['parameters'] or t['variadic'])
            d.die(kind,attrs,children=children,ident=tid)
            for param in t['parameters']:
                d.die('param',[('type','ref4',param)])
                counts['callable_parameters']+=1
            if t['variadic']:
                d.die('unspecified_parameters',[]);counts['variadic_callable_types']+=1
            if children:d.end()
            counts['callable_types']+=1
        elif kind in ('pointer','reference','typedef','const') or (callables and kind in ('volatile','restrict','rvalue_reference')):
            if callables and kind=='pointer' and t['target'] is None:
                d.die(kind,attrs,ident=tid);counts['void_pointers']+=1
            elif extended_types and t['target'] is None and kind in ('const','volatile','typedef'):
                d.die(kind,attrs,ident=tid);counts['void_wrappers']+=1
            else:d.die(kind,attrs+[('type','ref4',t['target'])],ident=tid)
            if callables and kind in ('const','volatile','restrict'):counts['extended_qualifiers']+=1
            if callables and kind=='rvalue_reference':counts['rvalue_references']+=1
            counts['other_types']+=1
            if kind=='const' and r04c:counts['const_types']+=1
        elif kind=='array':
            d.die(kind,attrs+[('type','ref4',t['element'])],children=True,ident=tid)
            if extended_types:
                dims=t['dimensions'] if 'dimensions' in t else [t['count']]
                if len(dims)>1:counts['multidimensional_arrays']+=1
                for count in dims:
                    sub=[('count','udata',count)]
                    if 'index_type' in t:sub.append(('type','ref4',t['index_type']))
                    d.die('subrange',sub);counts['array_subranges']+=1
            else:d.die('subrange',[('count','udata',t['count'])])
            d.end();counts['other_types']+=1
        else:raise DwarfMetadataError('DWARF_R03_KIND_NOT_IMPLEMENTED: '+kind)

    symbols={(s['table'],s['symbol_index']):s for s in inventory.symbols}
    contracts=scopes.get('function_contracts') if scopes is not None else None
    if contracts is not None:counts.update(fixed_functions=0,variadic_functions=0,unprototyped_functions=0)
    def code_attrs(fn,s):
        if fn['id'] in typed_entry_ids:
            if s['size']!=0:raise DwarfMetadataError('DWARF_TYPED_ENTRY_NONZERO_EXTENT')
            return [('entry_pc','addr',s['code_address'])]
        if not s['size']:raise DwarfMetadataError('DWARF_TYPED_ENTRY_NOT_AUTHORIZED')
        return [('low_pc','addr',s['code_address']),('high_pc','data4',s['size'])]

    def emit_free(fn):
        mode=contracts[fn['id']]['prototype'] if contracts is not None else 'fixed'
        attrs=[('name','strp',fn['name'])]
        if mode!='unprototyped':attrs.append(('prototyped','flag_present',True))
        if contracts is not None:counts[mode+'_functions']+=1
        rt=fn.get('return_type')
        if rt is not None:attrs.append(('type','ref4',rt))
        if fn.get('declaration_only',False):
            attrs.append(('declaration','flag_present',True))
            counts['declaration_functions']+=1
        else:
            s=symbols[(fn['symbol']['table'],fn['symbol']['index'])]
            attrs.extend(code_attrs(fn,s))
            if s['name']!=fn['name']:attrs.append(('linkage_name','strp',s['name']))
            if s['binding'] in (1,2):attrs.append(('external','flag_present',True))
            counts['typed_functions']+=1
        d.die('function',attrs,children=bool(fn['parameters'] or mode=='variadic'),ident='function:'+fn['id'])
        for param in fn['parameters']:
            pattrs=[]
            if 'name' in param:pattrs.append(('name','strp',param['name']))
            pattrs.append(('type','ref4',param['type']))
            d.die('param',pattrs)
            counts['parameters']+=1
        if mode=='variadic':d.die('unspecified_parameters',[])
        if fn['parameters'] or mode=='variadic':d.end()

    def emit_object(o):
        attrs=[('name','strp',o['name']),('type','ref4',o['type']),('location','exprloc',b'\x03'+struct.pack('<I',o['address']))]
        if o['linkage_name']!=o['name']:attrs.append(('linkage_name','strp',o['linkage_name']))
        if o['external']:attrs.append(('external','flag_present',True))
        d.die('variable',attrs);counts['typed_objects']+=1

    if scopes is None:
        for t in doc['types']:emit_type(t)
    else:
        def emit_scope(key):
            if key[0]=='type':emit_type(known[key[1]]);return
            if key[0]=='function':emit_free(scopes['functions'][key[1]]);return
            if key[0]=='object':emit_object(scopes['object_by_id'][key[1]]);return
            children=scopes['children'].get(key,[])
            d.die('namespace',[('name','strp',scopes['names'][key])],children=bool(children))
            for child in children:emit_scope(child)
            if children:d.end()
        for t in doc['types']:
            if ('type',t['id']) not in scopes['parents']:emit_type(t)
        for key in scopes['children'].get(None,[]):emit_scope(key)
        counts.update(namespaces=scopes['namespace_count'],scoped_nominal_types=scopes['nominal_count'],nested_types=len(scopes['access']))

    for fn in doc['functions']:
        if fn['state']=='HOLD':continue
        if fn.get('owner') is not None:
            if not r04c:raise DwarfMetadataError('DWARF_R03_METHOD_OWNER_REQUIRES_R04')
            if fn.get('declaration_only',False):continue
            m=fn['method']
            s=symbols[(fn['symbol']['table'],fn['symbol']['index'])]
            thisparam='this:'+fn['id']
            attrs=code_attrs(fn,s)+[('specification','ref4','method_decl:'+fn['id'])]
            identity=method_contracts.get(fn['id'],{})
            if identity.get('receiver_only'):
                attrs=[('name','strp',identity['qualified_name']),('linkage_name','strp',s['name']),('prototyped','flag_present',True)]+code_attrs(fn,s)
                if fn.get('return_type') is not None:attrs.append(('type','ref4',fn['return_type']))
                if s['binding'] in (1,2):attrs.append(('external','flag_present',True))
                counts['receiver_only_methods']+=1
            if m['kind']=='instance':attrs.append(('object_pointer','ref4',thisparam))
            d.die('function',attrs,children=bool(fn['parameters'] or m['kind']=='instance'),
                  ident='method_def:'+fn['id'])
            if m['kind']=='instance':
                d.die('param',[('name','strp','this'),('type','ref4',m['this_type']),
                               ('artificial','flag_present',True)],ident=thisparam)
                counts['parameters']+=1
            for param in fn['parameters']:
                pa=[]
                if 'name' in param:pa.append(('name','strp',param['name']))
                pa.append(('type','ref4',param['type']))
                d.die('param',pa);counts['parameters']+=1
            if fn['parameters'] or m['kind']=='instance':d.end()
            counts['method_definitions']+=1
            if fn['id'] in method_contracts:
                counts['typed_functions']+=1
                counts['fixed_functions']+=1
            continue
        if contracts is not None and contracts[fn['id']]['namespace'] is not None:continue
        emit_free(fn)
    # Entry identities are explicitly NON-CERTIFYING: omitted DW_AT_type may be
    # interpreted as void in some readers; there is no prototype assertion.
    # No fabricated positive extent, DW_AT_prototyped or formal parameters.
    if entry_identities:
        counts['recovered_entry_DIEs']=0
        counts['identity_only_without_prototype']=0
        for e in entry_identities:
            symbol=e['symbol']
            attrs=[('name','strp',symbol['name']),
                   (e['address_attribute'],'addr',symbol['code_address'])]
            if symbol['binding'] in (1,2):attrs.append(('external','flag_present',True))
            d.die('function',attrs,ident='identity_only:'+symbol['id'])
            counts['recovered_entry_DIEs']+=1
            counts['identity_only_without_prototype']+=1
    if has_children:d.end()
    return d.finish(),counts


def _pack_elf(inventory,doc,debug, *, selected_symbols=None, note_payloads=None):
    abbrev,info,debugstr=debug[:3]
    # Source alloc section identity/addresses are reproduced as NOBITS.
    # R02D alone may supply a validated source GNU build-ID identity note.
    # No executable/data bytes are copied and no source binary is modified.
    note_payloads=note_payloads or {}
    sections=[{'name':'','type':0,'flags':0,'addr':0,'align':0,'data':b'','size':0,'link':0,'info':0,'entsize':0}]
    original_to_output={}
    for s in inventory.sections:
        if s['index']>0 and s['flags']&2:  # SHF_ALLOC
            original_to_output[s['index']]=len(sections)
            payload=note_payloads.get(s['index'])
            if payload is not None and (s['name']!='.note.gnu.build-id' or s['type']!=7 or len(payload)!=s['size']):
                raise DwarfMetadataError('DWARF_INVALID_BUILD_ID_PAYLOAD')
            sections.append({'name':s['name'],'type':7 if payload is not None else 8,'flags':s['flags'],'addr':s['address'],
                             'align':max(1,s['alignment']),'data':payload if payload is not None else b'','size':s['size'],
                             'link':0,'info':0,'entsize':0})
    def add(name,typ,data,alignment=1,flags=0,link=0,info=0,entsize=0):
        idx=len(sections)
        sections.append({'name':name,'type':typ,'flags':flags,'addr':0,'align':alignment,
                         'data':data,'size':len(data),'link':link,'info':info,'entsize':entsize})
        return idx
    add('.debug_abbrev',1,abbrev)
    add('.debug_info',1,info)
    add('.debug_str',1,debugstr)
    if len(debug)==4:add('.debug_ranges',1,debug[3],4)
    # Selected physical public names AND source-bound typed procedure names
    # are preserved, without merging source symbol identities by name alone.
    if selected_symbols is None:
        keys={(x['symbol']['table'],x['symbol']['index']) for x in doc['publics']}
        keys|={(x['symbol']['table'],x['symbol']['index']) for x in doc['functions']
               if x['state']=='RETAIN_COMPLETE' and not x.get('declaration_only',False)}
        by_key={(s['table'],s['symbol_index']):s for s in inventory.symbols}
        chosen=[by_key[x] for x in sorted(keys)]
        # ELF requires all local symbols precede global/weak (sh_info is first nonlocal).
        chosen.sort(key=lambda s:(s['binding']!=0,s['table'],s['symbol_index']))
    else:
        # R02 supplies a validated, deterministically ordered identity registry.
        chosen=selected_symbols
    symstrings=bytearray(b'\0');stridx={'':0}
    symbytes=bytearray(b'\0'*16)
    local_count=1
    for s in chosen:
        idx=original_to_output.get(s['section_index'])
        if idx is None:
            raise DwarfMetadataError('DWARF_R03_PUBLIC_NONALLOC_SECTION')
        sec=inventory.sections[s['section_index']]
        addr=s['code_address'] if s['kind']==2 else s['raw_value']
        if not (sec['address']<=addr<sec['address']+sec['size']):
            raise DwarfMetadataError('DWARF_R03_PUBLIC_ADDRESS_OUTSIDE_SECTION')
        if s['size'] and addr+s['size']>sec['address']+sec['size']:
            raise DwarfMetadataError('DWARF_R03_PUBLIC_RANGE_OUTSIDE_SECTION')
        if s['name'] not in stridx:
            stridx[s['name']]=len(symstrings);symstrings+=s['name'].encode('utf8')+b'\0'
        symbytes+=struct.pack('<IIIBBH',stridx[s['name']],s['raw_value'],s['size'],
                              (s['binding']<<4)|s['kind'],s['raw_other'],idx)
        if s['binding']==0:local_count+=1
    strtab_index=add('.strtab',3,bytes(symstrings))
    add('.symtab',2,bytes(symbytes),4,link=strtab_index,info=local_count,entsize=16)
    shstr=bytearray(b'\0');name_offsets=[]
    for s in sections:
        name_offsets.append(len(shstr) if s['name'] else 0)
        if s['name']:shstr+=s['name'].encode('utf8')+b'\0'
    shstr_name_off=len(shstr);shstr+=b'.shstrtab\0'
    shidx=add('.shstrtab',3,bytes(shstr))
    name_offsets.append(shstr_name_off)
    blob=bytearray(b'\0'*52)
    for i,s in enumerate(sections):
        if i==0:continue
        if s['type']==8:
            s['offset']=len(blob)
            continue
        off=_align(len(blob),max(1,s['align']))
        blob+=b'\0'*(off-len(blob));s['offset']=off;blob+=s['data']
    shoff=_align(len(blob),4);blob+=b'\0'*(shoff-len(blob))
    for i,s in enumerate(sections):
        blob+=struct.pack('<10I',name_offsets[i],s['type'],s['flags'],s['addr'],
                          s.get('offset',0),s['size'],s['link'],s['info'],s['align'],s['entsize'])
    blob[:16]=b'\x7fELF'+bytes([1,1,1,0])+bytes(8)
    struct.pack_into('<HHIIIIIHHHHHH',blob,16,3,40,1,0,0,shoff,
                     inventory.abi_flags,52,32,0,40,len(sections),shidx)
    return bytes(blob),len(chosen),len(original_to_output)


def build(document,source_path, *, producer=None):
    """Build a source-pinned standalone .so.debug byte array and audit report.

    Fails closed on metadata errors; no ELF/PDB source writes or donor copying.
    The emitted companion has no implicit build-id/debuglink association.
    """
    report=preflight(document,source_path)
    if report['issues']:
        raise DwarfMetadataError('DWARF_R03_PREFLIGHT_REJECTED: '+
                                 report['issues'][0]['code']+' '+report['issues'][0]['path'])
    inv=inspect(source_path,expected_sha256=report['source_sha256'])
    debug,counts=_compile_dwarf(document,inv,producer=producer)
    data,npublic,noriginal=_pack_elf(inv,document,debug)
    result={
        'status':('EXPERIMENTAL_DWARF_V4_R06B_WRITTEN' if document['schema']==SCHEMA_R06B else
                  'EXPERIMENTAL_DWARF_V4_R05B_WRITTEN' if document['schema']==SCHEMA_R05B else
                  'EXPERIMENTAL_DWARF_V4_R04C2_WRITTEN' if document['schema']==SCHEMA_R04C2 else
                  'EXPERIMENTAL_DWARF_V4_R04C_WRITTEN' if document['schema']==SCHEMA_R04C else
                  'EXPERIMENTAL_DWARF_V4_R04B_WRITTEN' if document['schema']==SCHEMA_R04B else
                  'EXPERIMENTAL_DWARF_V4_R04A_WRITTEN' if document['schema']==SCHEMA_R04A else
                  'EXPERIMENTAL_DWARF_V4_WRITTEN'),
        'profile':report['profile'],'schema':report['schema'],
        'source_sha256':inv.sha256,'metadata_sha256':report['metadata_sha256'],
        'companion_sha256':hashlib.sha256(data).hexdigest(),
        'companion_bytes':len(data),'counts':counts,
        'physical_symbols_written':npublic,'original_alloc_sections_mapped':noriginal,
        'held_types_not_emitted':report['held_type_ids'],
        'forward_types_emitted':report['forward_type_ids'],
        'auto_attachment_available':False,
        'notes':['Original ELF unmodified','No original build-id or debuglink created',
                 'Separate debug companion requires explicit manual association',
                 'No fabricated source line, local, or compilation file paths',
                 ('R06B requires source-pinned forward-kind evidence and preserves the exact original compiler DIE kind'
                   if document['schema']==SCHEMA_R06B else
                  'R05B adds explicit scoped-enum identity and exact DWARF base-type encoding; v1-v5 remain unchanged'
                   if document['schema']==SCHEMA_R05B else
                   'R04C2 adds source-verified introducing virtual slots; vptr layout evidence is audited, not a fabricated DWARF field'
                   if document['schema']==SCHEMA_R04C2 else
                   'R04C adds compiler-pinned C++ method declarations, ownership and const this; virtual methods held'
                   if document['schema']==SCHEMA_R04C else
                   'R04B adds compiler-pinned bitfield widths/bit positions; method ownership held'
                   if document['schema']==SCHEMA_R04B else
                   'R04A adds explicit nonvirtual bases and field/base access; bitfields and methods held'
                   if document['schema']==SCHEMA_R04A else
                   'R04 holds inheritance, bitfields, and member function ownership')],
    }
    if producer is not None:
        result['dwarf_producer']=checked_producer(producer)
        result['actual_generator']='PDB Workbench '+__import__('workbench').__version__
    return data,result
