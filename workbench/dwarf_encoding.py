"""Low-level DWARF4 binary encoding with domain-separated DIE references.

This module accepts native tags, attributes and typed reference keys, not
metadata documents or historical generation profiles.
"""
import struct

from .errors import DwarfMetadataError
from ._dwarf_model.native_identity import require_key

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

def uleb(value):
    if type(value) is not int or value<0:raise DwarfMetadataError('DWARF_ENCODE_ULEB_INVALID')
    out=bytearray()
    while True:
        byte=value&127; value >>=7
        out.append(byte | (128 if value else 0))
        if not value:return bytes(out)

def sleb(value):
    if type(value) is not int:raise DwarfMetadataError('DWARF_ENCODE_SLEB_INVALID')
    out=bytearray()
    while True:
        byte=value&127
        value >>=7
        more=not ((value==0 and (byte&64)==0) or (value==-1 and (byte&64)!=0))
        out.append(byte | (128 if more else 0))
        if not more:return bytes(out)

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
        # Validate identities before mutating the encoder. All references use
        # typed native keys, never a concatenated metadata identifier.
        if ident is not None:
            require_key(ident)
            if ident in self.offsets:raise DwarfMetadataError('DWARF_ENCODE_DUPLICATE_DIE_ID')
        for name,form,value in attrs:
            if form=='ref4':
                require_key(value)
                allowed={'type':('type',),'containing_type':('type',),
                         'specification':('method_decl','function'),'object_pointer':('this',)}
                if value[0] not in allowed.get(name,()):
                    raise DwarfMetadataError('DWARF_NATIVE_REFERENCE_DOMAIN')
        # attrs are ordered (name, form, value); duplicate names prohibited.
        spec=tuple((name,form) for name,form,_ in attrs)
        if len(set(name for name,_,_ in attrs))!=len(attrs):
            raise DwarfMetadataError('DWARF_ENCODE_DUPLICATE_DIE_ATTRIBUTE')
        key=(tag,children,spec)
        if key not in self.abbrevs:
            n=len(self.abbrevs)+1;self.abbrevs[key]=n
            self.abbrev+=uleb(n)+uleb(TAGS[tag])+bytes([1 if children else 0])
            for name,form in spec:self.abbrev+=uleb(ATTR[name])+uleb(FORM[form])
            self.abbrev+=b'\0\0'
        offset=len(self.info)
        if ident is not None:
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
                if not isinstance(value,bytes):raise DwarfMetadataError('DWARF_ENCODE_EXPRLOC_INVALID')
                self.info+=uleb(len(value))+value
            else:raise DwarfMetadataError('DWARF_ENCODE_UNSUPPORTED_DIE_FORM')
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
                raise DwarfMetadataError('DWARF_ENCODE_UNRESOLVED_TYPE_REF: '+str(target))
            struct.pack_into('<I',self.info,location,self.offsets[target])
        struct.pack_into('<IHI B',self.info,0,len(self.info)-4,4,0,4)
        return (bytes(self.abbrev),bytes(self.info),bytes(self.strings),bytes(self.ranges)) if self.ranges else (bytes(self.abbrev),bytes(self.info),bytes(self.strings))
