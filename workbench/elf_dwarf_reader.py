"""Independent read-only ELF32 ARM/DWARF32 v4 physical graph reader.

No writer, metadata planner or external program dependency. Unknown attributes
and tags are preserved numerically; unknown forms fail closed. No expression
interpretation or source/companion association is inferred here.
"""
import hashlib
import struct
from pathlib import Path
from .errors import WorkbenchError

MAX_BYTES = 512 * 1024 * 1024
MAX_DIES = 1_000_000
MAX_DEPTH = 128
MAX_ABBREVIATIONS = 65536
MAX_ATTRIBUTES = 128
MAX_TOTAL_ATTRIBUTES = 4_000_000
MAX_DECODED_PAYLOAD = 64 * 1024 * 1024
MAX_STRING = 65536
MAX_BLOCK = 1024 * 1024

class DwarfReadError(WorkbenchError):
    pass

def _need(ok, code):
    if not ok:
        raise DwarfReadError('DWARF_READ_' + code)

# Independent DWARF v4 constants, not imported from the emission backend.
TAGS = {0x01:'array_type',0x02:'class_type',0x04:'enumeration_type',0x05:'formal_parameter',
        0x0b:'lexical_block',0x0d:'member',0x0f:'pointer_type',0x10:'reference_type',
        0x11:'compile_unit',0x13:'structure_type',0x15:'subroutine_type',0x16:'typedef',
        0x17:'union_type',0x18:'unspecified_parameters',0x1c:'inheritance',0x1d:'inlined_subroutine',
        0x21:'subrange_type',0x24:'base_type',0x26:'const_type',0x28:'enumerator',0x2f:'template_type_parameter',0x30:'template_value_parameter',
        0x2e:'subprogram',0x34:'variable',0x35:'volatile_type',0x37:'restrict_type',
        0x39:'namespace',0x3b:'unspecified_type',0x42:'rvalue_reference_type'}
ATTRS={0x02:'location',0x03:'name',0x0b:'byte_size',0x0c:'bit_offset',0x0d:'bit_size',
       0x10:'stmt_list',0x11:'low_pc',0x12:'high_pc',0x13:'language',0x1b:'comp_dir',
       0x1c:'const_value',0x1d:'containing_type',0x25:'producer',0x27:'prototyped',
       0x2f:'upper_bound',0x31:'abstract_origin',0x32:'accessibility',0x33:'address_class',
       0x34:'artificial',0x36:'calling_convention',0x37:'count',0x38:'data_member_location',
       0x39:'decl_column',0x3a:'decl_file',0x3b:'decl_line',0x3c:'declaration',0x3e:'encoding',
       0x3f:'external',0x40:'frame_base',0x47:'specification',0x49:'type',0x4c:'virtuality',
       0x4d:'vtable_elem_location',0x52:'entry_pc',0x55:'ranges',0x64:'object_pointer',0x6b:'data_bit_offset',
       0x6d:'enum_class',0x6e:'linkage_name',0x22:'lower_bound',0x01:'sibling'}
FORMS={1:'addr',3:'block2',4:'block4',5:'data2',6:'data4',7:'data8',8:'string',9:'block',
       10:'block1',11:'data1',12:'flag',13:'sdata',14:'strp',15:'udata',16:'ref_addr',
       17:'ref1',18:'ref2',19:'ref4',20:'ref8',21:'ref_udata',23:'sec_offset',24:'exprloc',25:'flag_present'}

class _Cursor:
    def __init__(self, data, start=0, end=None):
        self.data=data; self.pos=start; self.end=len(data) if end is None else end
        _need(0<=start<=self.end<=len(data),'CURSOR_BOUNDS')

    def take(self,n):
        _need(0<=n<=self.end-self.pos,'TRUNCATED'); p=self.pos;self.pos+=n
        return self.data[p:p+n]

    def uint(self,n):return int.from_bytes(self.take(n),'little')

    def leb(self,signed=False):
        value=0
        for i in range(10):
            b=self.uint(1);value|=(b&127)<<(7*i)
            if b<128:
                if signed and b&64:value-=1<<(7*(i+1))
                _need(-(1<<63)<=value<(1<<63) if signed else 0<=value<(1<<64),'LEB_OVERFLOW')
                return value
        raise DwarfReadError('DWARF_READ_LEB_OVERFLOW')

    def string(self):
        e=self.data.find(b'\0',self.pos,min(self.end,self.pos+MAX_STRING+1))
        _need(e>=0,'STRING_UNTERMINATED_OR_LIMIT')
        raw=self.take(e-self.pos);self.take(1)
        try:return raw.decode('utf-8')
        except UnicodeDecodeError as exc:raise DwarfReadError('DWARF_READ_STRING_UTF8') from exc

def _sections(raw):
    _need(len(raw)>=52 and raw[:7]==b'\x7fELF\x01\x01\x01','UNSUPPORTED_ELF_IDENT')
    et,machine,ver,entry,phoff,shoff,flags,ehsize,phents,phnum,shents,shnum,shstr=struct.unpack_from('<HHIIIIIHHHHHH',raw,16)
    _need(et==3 and machine==40 and ver==1 and flags>>24==5,'UNSUPPORTED_ELF_TARGET')
    _need(ehsize==52 and shents==40 and 0<shnum<=4096 and 0<shstr<shnum,'SECTION_HEADER')
    _need(52<=shoff<=len(raw) and shnum*40<=len(raw)-shoff,'SECTION_BOUNDS')
    headers=[struct.unpack_from('<10I',raw,shoff+i*40) for i in range(shnum)]
    def contents(h):
        off,n=h[4:6];_need(off<=len(raw) and n<=len(raw)-off,'SECTION_BOUNDS');return raw[off:off+n]
    _need(headers[shstr][1]==3,'SECTION_STRING_TABLE'); names=contents(headers[shstr]); found={}; indices=set(); intervals=[]; other_debug=[]
    for i,h in enumerate(headers):
        _need(h[0]<len(names),'SECTION_NAME_OFFSET'); name=_Cursor(names,h[0]).string()
        if name.startswith('.zdebug_') or (name.startswith('.debug_') and h[2]&0x800):
            raise DwarfReadError('DWARF_READ_UNSUPPORTED_COMPRESSED_DEBUG')
        if name in ('.debug_types','.debug_info.dwo','.debug_abbrev.dwo','.debug_str.dwo'):
            raise DwarfReadError('DWARF_READ_UNSUPPORTED_SPLIT_OR_TYPE_UNIT')
        if name.startswith('.debug_') and name not in ('.debug_info','.debug_abbrev','.debug_str'):
            other_debug.append(name)
        if name in ('.debug_info','.debug_abbrev','.debug_str'):
            _need(name not in found and h[1]==1,'DEBUG_SECTION_KIND_OR_DUPLICATE')
            _need(h[4]>=52 and (h[4]+h[5]<=shoff or h[4]>=shoff+shnum*40),'DEBUG_SECTION_HEADER_OVERLAP')
            found[name]=contents(h);indices.add(i);intervals.append((h[4],h[4]+h[5]))
    intervals.sort();_need(all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:])),'DEBUG_SECTION_OVERLAP')
    _need(not any(h[1] in (4,9) and h[7] in indices for h in headers),'UNSUPPORTED_DEBUG_RELOCATIONS')
    _need(bool(found.get('.debug_info')) and bool(found.get('.debug_abbrev')),'DEBUG_SECTIONS_MISSING')
    return found,sorted(other_debug)

def _abbrevs(data,offset):
    c=_Cursor(data,offset); result={}
    while True:
        code=c.leb()
        if not code:return result
        _need(code not in result and len(result)<MAX_ABBREVIATIONS,'ABBREV_DUPLICATE_OR_LIMIT')
        tag=c.leb(); children=c.uint(1); _need(tag>0 and children in (0,1),'ABBREV_HEADER')
        attrs=[];seen=set()
        while True:
            attr,form=c.leb(),c.leb()
            if attr==form==0:break
            _need(attr>0 and form in FORMS,'UNSUPPORTED_FORM')
            _need(attr not in seen and len(attrs)<MAX_ATTRIBUTES,'ABBREV_ATTRIBUTE_DUPLICATE_OR_LIMIT')
            seen.add(attr);attrs.append((attr,form))
        result[code]=(tag,bool(children),attrs)

def _value(c,form,strings,unit):
    if form==8:return ('string',c.string())
    if form==14:
        off=c.uint(4);_need(off<len(strings),'STRING_OFFSET');return ('string',_Cursor(strings,off).string())
    if form in (3,4,9,10,24):
        n=c.leb() if form in (9,24) else c.uint({3:2,4:4,10:1}[form]);_need(n<=MAX_BLOCK,'BLOCK_LIMIT')
        return ('expression' if form==24 else 'block',c.take(n).hex())
    if form in (16,17,18,19,20,21):
        v=c.leb() if form==21 else c.uint({16:4,17:1,18:2,19:4,20:8}[form])
        return ('reference',v if form==16 else unit+v)
    if form==25:return ('flag',True)
    if form==12:
        v=c.uint(1);_need(v in (0,1),'FLAG_VALUE');return ('flag',bool(v))
    if form in (13,15):return ('constant',c.leb(form==13))
    return ('address' if form==1 else 'section_offset' if form==23 else 'constant',c.uint({1:4,5:2,6:4,7:8,11:1,23:4}[form]))

def decode_sections(info,abbrev,strings=b'',*,max_dies=MAX_DIES):
    """Decode physical DIE graph; offsets are absolute in .debug_info."""
    _need(type(max_dies) is int and 0<max_dies<=MAX_DIES,'DIE_LIMIT_INVALID')
    _need(len(info)+len(abbrev)+len(strings)<=MAX_BYTES,'SECTION_RESOURCE_LIMIT')
    units=[];dies=[];cache={};by_offset={};p=0;unknown_tags=set();unknown_attrs=set();total_attrs=0;decoded_payload=0
    while p<len(info):
        c=_Cursor(info,p); length=c.uint(4)
        _need(7<=length<0xfffffff0 and length<=len(info)-c.pos,'UNSUPPORTED_OR_INVALID_UNIT_LENGTH')
        c.end=c.pos+length; version=c.uint(2); ao=c.uint(4); addrsize=c.uint(1)
        _need(version==4 and addrsize==4,'UNSUPPORTED_UNIT_VERSION_OR_ADDRESS_SIZE')
        _need(ao<len(abbrev),'ABBREV_OFFSET');_need(len(units)<65536,'UNIT_LIMIT')
        if ao not in cache:cache[ao]=_abbrevs(abbrev,ao)
        table=cache[ao];stack=[];root=None
        while c.pos<c.end:
            pos=c.pos;code=c.leb()
            if not code:
                _need(bool(stack),'UNEXPECTED_NULL_DIE');stack.pop();continue
            _need(root is None or bool(stack),'MULTIPLE_UNIT_ROOTS')
            _need(code in table,'UNKNOWN_ABBREV');tag,children,spec=table[code]
            _need(len(dies)<max_dies and len(stack)<MAX_DEPTH,'DIE_OR_DEPTH_LIMIT')
            if root is None:_need(tag==0x11,'UNSUPPORTED_UNIT_ROOT');root=pos
            else:_need(tag!=0x11,'NESTED_UNIT_ROOT')
            if tag not in TAGS:unknown_tags.add(tag)
            attrs=[];total_attrs+=len(spec)
            _need(total_attrs<=MAX_TOTAL_ATTRIBUTES,'TOTAL_ATTRIBUTE_LIMIT')
            for a,f in spec:
                value_offset=c.pos;kind,v=_value(c,f,strings,p)
                if isinstance(v,str):
                    decoded_payload+=len(v.encode('utf-8'))
                    _need(decoded_payload<=MAX_DECODED_PAYLOAD,'DECODED_PAYLOAD_LIMIT')
                if a not in ATTRS:unknown_attrs.add(a)
                attr={'code':a,'name':ATTRS.get(a,f'unknown_0x{a:x}'),'form':FORMS[f],'kind':kind,'value':v,'value_offset':value_offset,'end_offset':c.pos}
                if f==14:attr['string_offset']=int.from_bytes(info[value_offset:c.pos],'little')
                if kind=='reference':attr['raw_reference']=v if f==16 else v-p
                attrs.append(attr)
            d={'offset':pos,'unit_offset':p,'parent_offset':stack[-1] if stack else None,'tag_code':tag,'tag':TAGS.get(tag,f'unknown_0x{tag:x}'),'attributes':attrs,'record_end_offset':c.pos}
            dies.append(d);by_offset[pos]=d
            if children:stack.append(pos)
        _need(root is not None and not stack,'INCOMPLETE_UNIT_TREE')
        units.append({'offset':p,'end_offset':c.end,'root_offset':root,'version':version,'address_size':addrsize,'abbrev_offset':ao});p=c.end
    _need(bool(units),'EMPTY_INFO')
    refs=0
    for d in dies:
        for a in d['attributes']:
            if a['kind']=='reference':
                target=by_offset.get(a['value']);_need(target is not None,'UNRESOLVED_REFERENCE')
                _need(a['form']=='ref_addr' or target['unit_offset']==d['unit_offset'],'CROSS_UNIT_LOCAL_REFERENCE')
                refs+=1
    return {'schema':'workbench.elf_dwarf.physical_graph.v1','status':'DECODED_PHYSICAL_GRAPH','units':units,'dies':dies,'counts':{'units':len(units),'dies':len(dies),'references':refs},'held':{'unknown_tag_codes':sorted(unknown_tags),'unknown_attribute_codes':sorted(unknown_attrs),'expression_semantics':'NOT_INTERPRETED','source_association':'NOT_VERIFIED'}}

def read(path,*,expected_sha256=None,max_dies=MAX_DIES):
    """Read original or detached ELF without modification, pin input identity."""
    with Path(path).open('rb') as f:
        raw=f.read(MAX_BYTES+1)
    _need(len(raw)<=MAX_BYTES,'FILE_LIMIT');digest=hashlib.sha256(raw).hexdigest()
    _need(expected_sha256 is None or expected_sha256==digest,'SHA256_MISMATCH')
    s,other=_sections(raw);out=decode_sections(s['.debug_info'],s['.debug_abbrev'],s.get('.debug_str',b''),max_dies=max_dies)
    out['held']['unread_debug_sections']=other
    out['file']={'sha256':digest,'size':len(raw),'sections':{k:{'size':len(v),'sha256':hashlib.sha256(v).hexdigest()} for k,v in sorted(s.items())}}
    return out
