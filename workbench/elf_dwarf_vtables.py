"""Explicit ARM32 Itanium primary address-point layouts, single leaf owner.

No recovery or ABI inference. Require an original, selected physical table and
zero-addend R_ARM_ABS32 relocations naming the exact original method symbols.
The reconstructed type models only the slots after a two-word null header.
"""
from pathlib import Path
import hashlib
import struct
from .elf_dwarf_metadata import DwarfMetadataError, _evidence, _identifier
from .elf_dwarf_scopes import simple


def fail(code):
    raise DwarfMetadataError('ELF_R06A_'+code)


def plan(document, doc, inv, symbols, internal_symbols, source_path):
    rows=document['vtables']
    if not isinstance(rows,list) or len(rows)>1024:fail('TABLES_INVALID')
    if document['language']!='c++' and rows:fail('CPP_REQUIRED')
    types={t['id']:t for t in doc['types'] if t['state']=='RETAIN_COMPLETE'}
    functions={f['id']:f for f in doc['functions'] if f['state']=='RETAIN_COMPLETE'}
    registry={s['symbol_index']:symbols[s['id']] for s in internal_symbols}
    virtuals={f['id'] for f in functions.values() if f.get('method',{}).get('virtuality')=='virtual'}
    owners={t['id'] for t in types.values() if 'vfptr' in t}
    seen_owners=set();seen_tables=set();seen_methods=set();seen_symbols=set();result=[]
    # Read the pinned data without changing it. Avoid reading the entire source
    # into memory. The outer builder rechecks its complete SHA-256 before return.
    relsecs=[s for s in inv.sections if s['name']=='.rel.dyn']
    if rows and (len(relsecs)!=1 or relsecs[0]['type']!=9 or relsecs[0]['entry_size']!=8 or relsecs[0]['size']%8 or relsecs[0]['size']>64*1024*1024):fail('REL_DYN_UNSUPPORTED')
    relocs={};other_relocs=set()
    with Path(source_path).open('rb') as stream:
        if rows:
            sec=relsecs[0];stream.seek(sec['offset']);raw=stream.read(sec['size'])
            if len(raw)!=sec['size']:fail('REL_DYN_TRUNCATED')
            for addr,info in struct.iter_unpack('<II',raw):
                relocs.setdefault(addr,[]).append((info>>8,info&255))
        if rows:
            # Reject ambiguous alternative allocated relocation encodings. REL
            # PLT rows are allowed elsewhere, but never within table storage.
            for other in inv.sections:
                if not (other['flags']&2) or other['index']==sec['index']:continue
                if other['type'] in (4,19,0x60000001,0x60000002):fail('ALTERNATE_RELOCATION_ENCODING_HELD')
                if other['type']!=9:continue
                if other['name']!='.rel.plt' or other['entry_size']!=8 or other['size']%8 or other['size']>64*1024*1024:fail('ALTERNATE_REL_SECTION_HELD')
                stream.seek(other['offset']);raw=stream.read(other['size'])
                if len(raw)!=other['size']:fail('REL_PLT_TRUNCATED')
                other_relocs.update(a for a,_ in struct.iter_unpack('<II',raw))
        for row in rows:
            if not isinstance(row,dict) or set(row)!={'owner','name','table_type','pointer_type','symbol_id','address_point_offset','slots','evidence'} or not _evidence(row['evidence']):fail('TABLE_CONTRACT_INVALID')
            if not all(_identifier(row[k]) for k in ('owner','table_type','pointer_type','symbol_id')) or not simple(row['name']):fail('TABLE_IDENTITY_INVALID')
            oid=row['owner'];tid=row['table_type'];pid=row['pointer_type'];sid=row['symbol_id']
            if oid in seen_owners or tid in seen_tables or sid in seen_symbols:fail('DUPLICATE_TABLE_IDENTITY')
            owner=types.get(oid,{});table=types.get(tid,{});ptr=types.get(pid,{})
            if owner.get('kind') not in ('class','struct') or owner.get('bases') or owner.get('vfptr',{}).get('offset')!=0:fail('LEAF_PRIMARY_OWNER_REQUIRED')
            if row['name'] in {f['name'] for f in owner['fields']} or row['name'] in {f['name'] for f in functions.values() if f.get('owner')==oid} or row['name'] in {types.get(p['id'],{}).get('name') for p in document['scopes']['types'] if p['parent']=={'kind':'type','id':oid}}:fail('VFPTR_NAME_COLLISION')
            if oid==tid or table.get('kind')!='struct' or table.get('bases') or 'vfptr' in table:fail('TABLE_TYPE_INVALID')
            if ptr.get('kind')!='pointer' or ptr.get('target')!=tid or ptr.get('size')!=4:fail('VFPTR_TYPE_INVALID')
            slots=row['slots'];fields=table['fields'];offset=row['address_point_offset']
            if type(offset) is not int or offset!=8:fail('ADDRESS_POINT_UNSUPPORTED')
            if not isinstance(slots,list) or not slots or len(slots)>1024 or len(slots)!=len(fields) or table['size']!=4*len(slots):fail('TABLE_SIZE_MISMATCH')
            sym=symbols.get(sid,{})
            if sym.get('origin')!='original' or sym.get('table')!='.dynsym' or sym.get('kind')!=1 or not sym.get('name','').startswith('_ZTV') or sym.get('size')!=offset+table['size'] or sym.get('file_offset') is None or sym['address']%4:fail('ORIGINAL_TABLE_SYMBOL_REQUIRED')
            sec=inv.sections[sym['section_index']]
            if sec['type']!=1 or sec['flags']&4:fail('TABLE_STORAGE_UNSUPPORTED')
            stream.seek(sym['file_offset']);data=stream.read(sym['size'])
            if len(data)!=sym['size'] or any(data) or any(sym['address']+i in relocs for i in (0,4)):fail('NONZERO_HEADER_OR_ADDEND_HELD')
            expected_addresses={sym['address']+offset+4*i for i in range(len(slots))}
            if {a for a in relocs if sym['address']<=a<sym['address']+sym['size']}!=expected_addresses or any(sym['address']<=a<sym['address']+sym['size'] for a in other_relocs):fail('TABLE_RELOCATION_COVERAGE_MISMATCH')
            decoded=[]
            for i,slot in enumerate(slots):
                if not isinstance(slot,dict) or set(slot)!={'method','evidence'} or not _identifier(slot['method']) or not _evidence(slot['evidence']):fail('SLOT_CONTRACT_INVALID')
                mid=slot['method'];f=functions.get(mid,{});m=f.get('method',{});field=fields[i]
                if mid in seen_methods or f.get('owner')!=oid or m.get('virtuality')!='virtual' or m.get('vtable_slot')!=i or f.get('declaration_only',False):fail('SLOT_METHOD_MISMATCH')
                if field['offset']!=4*i or 'bit_size' in field or field['access']!='public':fail('SLOT_FIELD_LAYOUT_INVALID')
                fp=types.get(field['type'],{});call=types.get(fp.get('target'),{})
                if fp.get('kind')!='pointer' or fp.get('size')!=4 or call.get('kind')!='subroutine' or call.get('variadic') is not False or call.get('return_type')!=f.get('return_type') or call.get('parameters')!=[m['this_type']]+[p['type'] for p in f['parameters']]:fail('SLOT_SIGNATURE_MISMATCH')
                target=registry.get(f['symbol']['index'],{})
                addr=sym['address']+offset+4*i
                if target.get('origin')!='original' or target.get('table')!='.dynsym' or target.get('table_section_index')!=relsecs[0]['link'] or relocs.get(addr)!=[(target.get('symbol_index'),2)]:fail('SLOT_RELOCATION_MISMATCH')
                seen_methods.add(mid);decoded.append(dict(index=i,offset=4*i,method=mid,field=field['name'],type=field['type'],address=addr,target_raw_value=target['raw_value'],evidence=slot['evidence']))
            seen_owners.add(oid);seen_tables.add(tid);seen_symbols.add(sid)
            result.append(dict(owner=oid,name=row['name'],table_type=tid,pointer_type=pid,symbol_id=sid,address_point=sym['address']+offset,offset=0,slots=decoded,evidence=row['evidence'],table_bytes_sha256=hashlib.sha256(data).hexdigest()))
    if seen_owners!=owners or seen_methods!=virtuals:fail('VIRTUAL_COVERAGE_REQUIRED')
    return result
