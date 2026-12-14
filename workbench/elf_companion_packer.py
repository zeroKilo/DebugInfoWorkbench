"""Low-level detached ELF32/ARM packing, independent of metadata profiles."""
import struct

from .errors import DwarfMetadataError

def _align(n, a):
    return (n + a - 1) // a * a

def pack_elf(inventory, debug, *, selected_symbols, note_payloads=None):
    """Pack qualified native sections and ordered physical symbols into ELF32."""
    if len(debug) not in (0, 3, 4):
        raise DwarfMetadataError('ELF_PACK_DEBUG_SECTION_COUNT')
    chosen = selected_symbols
    # Source alloc section identity/addresses are reproduced as NOBITS.
    # An admitted source GNU Build-ID note may be materialized.
    # No executable/data bytes are copied and no source binary is modified.
    note_payloads=note_payloads or {}
    alloc = [s for s in inventory.sections if s['index'] and s['flags'] & 2]
    names = [s['name'] for s in alloc]
    reserved = {'.symtab', '.strtab', '.shstrtab', '.debug_abbrev', '.debug_info', '.debug_str', '.debug_ranges'}
    if len(names) != len(set(names)) or set(names) & reserved or '' in names:
        raise DwarfMetadataError('ELF_PACK_SECTION_NAME_COLLISION')
    if set(note_payloads) - {s['index'] for s in alloc}:
        raise DwarfMetadataError('ELF_PACK_UNKNOWN_NOTE_SECTION')
    if any(a['binding'] != 0 and b['binding'] == 0 for a,b in zip(chosen, chosen[1:])):
        raise DwarfMetadataError('ELF_PACK_SYMBOL_ORDER')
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
    if debug:
        for name, payload in zip(('.debug_abbrev', '.debug_info', '.debug_str'), debug[:3]):
            add(name, 1, payload)
    if len(debug)==4:add('.debug_ranges',1,debug[3],4)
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
