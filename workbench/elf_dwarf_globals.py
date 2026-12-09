"""Exact fixed-address global object definitions for reconstructed metadata v9."""
from .elf_dwarf_metadata import DwarfMetadataError, _identifier, _evidence
from .elf_dwarf_scopes import simple


def fail(code):
    raise DwarfMetadataError('ELF_R04B_'+code)


def plan(document, doc, inv, symbols, scopes):
    rows=document['objects']
    if not isinstance(rows,list) or len(rows)>262144:fail('OBJECT_COLLECTION_INVALID')
    types={t['id']:t for t in doc['types']}
    occupied={(p,name) for k,name in scopes['names'].items() for p in (scopes['parents'][k],)}
    for k,p in scopes['parents'].items():
        if k[0]=='type':
            t=types[k[1]]
            if t['kind']=='enum' and t['state']=='RETAIN_COMPLETE' and not t['enum_class']:
                occupied.update((p,e['name']) for e in t['enumerators'])
    for f in scopes['function_identities']:
        if f.get('owner') is None:
            p=None if f['namespace'] is None else ('namespace',f['namespace'])
            occupied.add((p,scopes['functions'][f['id']]['name']))
    ids=set();used=set();linkages={s['name'] for s in symbols.values() if s['kind']==2};out=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','name','type','namespace','symbol','evidence'}:fail('OBJECT_FIELDS_INVALID')
        if not _identifier(row['id']) or not simple(row['name']) or not _evidence(row['evidence']):fail('OBJECT_ID_NAME_EVIDENCE_INVALID')
        if row['id'] in ids:fail('DUPLICATE_OBJECT_ID')
        ids.add(row['id']);ns=row['namespace']
        if ns is not None and (not isinstance(ns,str) or ('namespace',ns) not in scopes['parents']):fail('OBJECT_NAMESPACE_UNKNOWN')
        p=None if ns is None else ('namespace',ns)
        key=p,row['name']
        if key in occupied:fail('OBJECT_SCOPE_COLLISION')
        occupied.add(key)
        ref=row['symbol']
        if not isinstance(ref,dict) or set(ref)!={'id','name','raw_value'} or not isinstance(ref['id'],str):fail('OBJECT_SYMBOL_REFERENCE_INVALID')
        s=symbols.get(ref['id'])
        if s is None:fail('OBJECT_SYMBOL_NOT_SELECTED')
        if ref['name']!=s['name'] or type(ref['raw_value']) is not int or ref['raw_value']!=s['raw_value']:fail('OBJECT_SYMBOL_IDENTITY_MISMATCH')
        if s['kind']!=1 or s['origin']=='alias' or not s['extent_known'] or not s['size']:fail('OBJECT_REQUIRES_KNOWN_STORAGE')
        if s['id'] in used:fail('DUPLICATE_OBJECT_SYMBOL')
        if s['name'] in linkages:fail('OBJECT_LINKAGE_COLLISION')
        used.add(s['id']);linkages.add(s['name'])
        sec=inv.sections[s['section_index']]
        if sec['flags']&0x400 or sec['type'] not in (1,8):fail('OBJECT_STORAGE_KIND_HELD')
        t=types.get(row['type']) if isinstance(row['type'],str) else None
        if not t or t['state']!='RETAIN_COMPLETE' or not t.get('size'):fail('OBJECT_TYPE_STORAGE_REQUIRED')
        if t['size']!=s['size']:fail('OBJECT_SIZE_MISMATCH')
        leaf=t
        while leaf['kind'] in ('typedef','const','volatile','restrict'):
            leaf=types[leaf['target']]
        if leaf['kind'] in ('reference','rvalue_reference','subroutine'):fail('OBJECT_TYPE_KIND_HELD')
        names=[row['name']];q=p
        while q is not None:names.insert(0,scopes['names'][q]);q=scopes['parents'][q]
        o=dict(id=row['id'],name=row['name'],qualified_name='::'.join(names),type=row['type'],namespace=ns,symbol_id=s['id'],linkage_name=s['name'],address=s['address'],size=s['size'],external=s['binding'] in (1,2),section=s['section_name'],file_offset=s['file_offset'],evidence=row['evidence'])
        out.append(o)
        scopes['children'].setdefault(p,[]).append(('object',o['id']))
    ranges=sorted((o['address'],o['address']+o['size']) for o in out)
    if any(a[1]>b[0] for a,b in zip(ranges,ranges[1:])):fail('OBJECT_STORAGE_OVERLAP_HELD')
    scopes['object_by_id']={o['id']:o for o in out}
    return out
