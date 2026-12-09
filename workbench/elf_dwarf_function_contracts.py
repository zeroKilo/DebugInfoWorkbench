"""R03D: explicitly evidenced free-function prototype and namespace contracts."""
from .elf_dwarf_metadata import DwarfMetadataError, _evidence, _identifier
from .elf_dwarf_scopes import simple


def fail(code):
    raise DwarfMetadataError('ELF_R03D_'+code)


def plan(document, doc, *, methods=False, forward_static_entry_ids=frozenset()):
    rows=document['function_contracts']
    functions={f['id']:f for f in doc['functions'] if f['state']!='HOLD'}
    if not isinstance(rows,list) or len(rows)!=len(functions):fail('FUNCTION_CONTRACT_COVERAGE')
    result={}
    types={t['id']:t for t in doc['types']}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','namespace','prototype','evidence'} or not _identifier(row['id']) or not _evidence(row['evidence']):fail('FUNCTION_CONTRACT_INVALID')
        k=row['id'];p=row['namespace'];mode=row['prototype'];f=functions.get(k)
        if f is None or k in result:fail('FUNCTION_CONTRACT_ID_INVALID')
        if p is not None and (not _identifier(p) or document['language']!='c++' or not simple(f['name'])):fail('FUNCTION_NAMESPACE_INVALID')
        if mode not in ('fixed','variadic','unprototyped'):fail('PROTOTYPE_KIND_INVALID')
        if 'return_type' not in f:fail('RETURN_TYPE_EVIDENCE_REQUIRED')
        if len(f['parameters'])>1024:fail('PARAMETER_CAPACITY')
        if mode=='unprototyped' and (document['language']!='c11' or f['parameters']):fail('UNPROTOTYPED_C_ONLY_NO_PARAMETERS')
        if mode=='variadic' and not f['parameters'] and document['language']=='c11':fail('C_VARIADIC_FIXED_PARAMETER_REQUIRED')
        owner=f.get('owner')
        if owner is not None:
            if not methods or document['language']!='c++' or p is not None or mode!='fixed':fail('METHOD_CONTRACT_UNSUPPORTED')
            if not simple(f['name']):fail('METHOD_NAME_INVALID')
            m=f['method'];t=types[owner];forward=t['state']=='EMIT_TRUE_EMPTY_FORWARD'
            if any(x.get('name')=='this' for x in f['parameters']):fail('EXPLICIT_THIS_PARAMETER_FORBIDDEN')
            if forward and (f.get('declaration_only',False) or (m['kind']!='instance' and not (m['kind']=='static' and k in forward_static_entry_ids))):fail('FORWARD_METHOD_REQUIRES_INSTANCE_DEFINITION')
            if not f.get('declaration_only',False) and f['symbol']['name']==f['name']:fail('METHOD_LINKAGE_REQUIRED')
            result[k]=dict(namespace=p,prototype=mode,owner=owner,receiver_only=forward)
        else:result[k]=dict(namespace=p,prototype=mode)
    return result
