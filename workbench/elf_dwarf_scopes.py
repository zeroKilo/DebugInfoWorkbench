"""Explicit, bounded nominal C++ scope admission for reconstructed DWARF."""
import re
from .elf_dwarf_metadata import DwarfMetadataError, _identifier, _evidence

NOMINAL={'struct','class','union','enum','typedef'}
AGGREGATE={'struct','class','union'}

def fail(code):
    raise DwarfMetadataError('ELF_R03C_'+code)

def simple(name):
    return isinstance(name,str) and len(name)<=4096 and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',name) is not None

def plan(document, doc, *, function_contracts=None):
    if document['language']!='c++' and function_contracts is None:fail('CPP_REQUIRED')
    raw=document['scopes']
    if not isinstance(raw,dict) or set(raw)!={'namespaces','types'}:fail('SCOPE_FIELDS_INVALID')
    ns,placements=raw['namespaces'],raw['types']
    if not isinstance(ns,list) or not isinstance(placements,list) or len(ns)>10000 or len(placements)>100000:fail('SCOPE_CAPACITY_INVALID')
    if document['language']!='c++' and (ns or any(not isinstance(p,dict) or p.get('parent') is not None for p in placements)):fail('C_SCOPE_HELD')
    types={t['id']:t for t in doc['types'] if t['state']!='HOLD'}
    nominal={k:t for k,t in types.items() if t['kind'] in NOMINAL}
    parents={};names={};access={};ns_ids=[]
    template_enabled=document.get('schema')=='workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3'
    # Derive display strings from admitted typed identities and explicit scopes.
    # Only run after the entire placement graph has been collected and checked.
    # Keep the DIE's own name local; qualify only references in argument spellings.
    def bounded_spelling(text):
        if len(text.encode('utf-8'))>65536:fail('TEMPLATE_SPELLING_LIMIT')
        return text

    def type_spelling(tid,trail=()):
        if tid in trail or len(trail)>32:fail('TEMPLATE_TYPE_RECURSION')
        t=types.get(tid)
        if t is None or t.get('state')=='HOLD':fail('TEMPLATE_ARGUMENT_TYPE_UNAVAILABLE')
        kind=t['kind'];path=trail+(tid,)
        if kind=='base':
            if not isinstance(t.get('name'),str):fail('TEMPLATE_ARGUMENT_SPELLING_UNAVAILABLE')
            return bounded_spelling(t['name'])
        if kind in NOMINAL:
            if t.get('anonymous'):fail('ANONYMOUS_TEMPLATE_ARGUMENT_UNSUPPORTED')
            if not isinstance(t.get('name'),str):fail('TEMPLATE_ARGUMENT_SPELLING_UNAVAILABLE')
            leaf=template_spelling(tid,path) if 'template' in t else t['name']
            parent=parents[('type',tid)]
            if parent is not None and parent[0]=='type':
                return bounded_spelling(type_spelling(parent[1],path)+'::'+leaf)
            parts=[leaf]
            while parent is not None:
                parts.append(names[parent]);parent=parents[parent]
            return bounded_spelling('::'.join(reversed(parts)))
        if kind in ('pointer','reference','rvalue_reference'):
            target='void' if t.get('target') is None else type_spelling(t['target'],path)
            return bounded_spelling(target+{'pointer':'*','reference':'&','rvalue_reference':'&&'}[kind])
        if kind in ('const','volatile'):
            target=type_spelling(t['target'],path)
            # CV on the pointer itself is not CV on its pointee. Do not unwrap
            # a nominal typedef here: its declared spelling is intentional.
            leaf=types[t['target']]
            while leaf['kind'] in ('const','volatile'):leaf=types[leaf['target']]
            return bounded_spelling(target+' '+kind if leaf['kind']=='pointer' else kind+' '+target)
        fail('TEMPLATE_ARGUMENT_TYPE_UNSUPPORTED')

    def template_spelling(tid,trail):
        t=types[tid];spec=t['template'];parts=[];length=len(t['name'].encode('utf-8'))+2
        for a in spec['arguments']:
            part=type_spelling(a['type'],trail) if a['kind']=='type' else str(a['value'])
            length+=len(part.encode('utf-8'))+(2 if parts else 0)
            if length>65536:fail('TEMPLATE_SPELLING_LIMIT')
            parts.append(part)
        return t['name']+'<'+', '.join(parts)+'>'

    def specialization_key(tid):
        t=types[tid];args=[]
        for a in t['template']['arguments']:
            arg_type=a['type'];seen=set()
            while types[arg_type]['kind']=='typedef':
                if arg_type in seen:fail('TEMPLATE_TYPE_RECURSION')
                seen.add(arg_type);arg_type=types[arg_type]['target']
            args.append((a['kind'],arg_type,a.get('value')))
        return t['name'],tuple(args)
    for n in ns:
        if not isinstance(n,dict) or set(n)!={'id','name','parent','evidence'} or not _identifier(n['id']) or not simple(n['name']) or not _evidence(n['evidence']):fail('NAMESPACE_INVALID')
        key=('namespace',n['id'])
        if key in parents:fail('DUPLICATE_NAMESPACE_ID')
        p=n['parent']
        if p is not None and not _identifier(p):fail('NAMESPACE_PARENT_INVALID')
        parents[key]=None if p is None else ('namespace',p);names[key]=n['name'];ns_ids.append(n['id'])
    for row in placements:
        if not isinstance(row,dict) or set(row)!={'id','parent','access','evidence'} or not _identifier(row['id']) or not _evidence(row['evidence']):fail('TYPE_PLACEMENT_INVALID')
        k=row['id'];t=nominal.get(k);key=('type',k)
        # In the explicitly experimental typed-entry profile only, permit a source-spelled
        # qualified or one-argument template class name at the CU level. No invented
        # scope, template argument DIE, or incomplete owner is asserted.
        special = (document.get('schema') in ('workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v1','workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v2','workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3')
                   and t is not None and t.get('kind') == 'class' and t.get('state') == 'RETAIN_COMPLETE'
                   and row['parent'] is None and row['access'] is None
                   and isinstance(t.get('name'),str)
                   and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*(?:::[A-Za-z_][A-Za-z_0-9]*|<[A-Za-z_][A-Za-z_0-9]*>)',t['name']) is not None)
        anonymous = document.get('schema') in ('workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v2','workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3') and t is not None and t.get('anonymous') is True
        if t is None or key in parents or not (simple(t.get('name')) or special or anonymous):fail('NOMINAL_TYPE_ID_INVALID')
        p=row['parent'];a=row['access']
        if p is not None:
            if not isinstance(p,dict) or set(p)!={'kind','id'} or p['kind'] not in ('namespace','type') or not _identifier(p['id']):fail('TYPE_PARENT_INVALID')
            p=(p['kind'],p['id'])
        if p is not None and p[0]=='type':
            owner=nominal.get(p[1])
            if not owner or owner['kind'] not in AGGREGATE or owner['state']!='RETAIN_COMPLETE':fail('NESTED_OWNER_NOT_COMPLETE')
            if a not in ('public','protected','private'):fail('NESTED_ACCESS_REQUIRED')
            access[k]=a
        elif a is not None:fail('NAMESPACE_ACCESS_INVALID')
        parents[key]=p
        if not anonymous:names[key]=t['name']
    if {k[1] for k in parents if k[0]=='type'}!=set(nominal):fail('NOMINAL_PLACEMENT_REQUIRED')
    for k,p in parents.items():
        if p is not None and p not in parents:fail('UNKNOWN_SCOPE_PARENT')
        seen={k};depth=0
        while p is not None:
            if p in seen:fail('SCOPE_CYCLE')
            if p not in parents:fail('UNKNOWN_SCOPE_PARENT')
            seen.add(p);depth+=1
            if depth>32:fail('SCOPE_DEPTH_LIMIT')
            p=parents[p]
    if template_enabled:
        seen_specializations=set()
        for k,t in nominal.items():
            if 'template' not in t:continue
            key=(parents[('type',k)],specialization_key(k))
            if key in seen_specializations:fail('DUPLICATE_TEMPLATE_SPECIALIZATION')
            seen_specializations.add(key)
        for k,t in nominal.items():
            if 'template' in t:names[('type',k)]=template_spelling(k,(k,))
    # Strict subset: no colliding C++ tag/ordinary names, no implicit merging.
    occupied=set()
    def reserve(parent,name):
        k=(parent,name)
        if k in occupied:fail('SCOPE_NAME_COLLISION')
        occupied.add(k)
    for k,p in parents.items():
        if k in names:reserve(p,names[k])
    for k,t in nominal.items():
        if t['state']!='RETAIN_COMPLETE':continue
        key=('type',k)
        if t['kind'] in AGGREGATE:
            for f in t['fields']:
                if 'name' in f:reserve(key,f['name'])
        if t['kind']=='enum':
            for e in t['enumerators']:
                if not simple(e['name']):fail('ENUMERATOR_NAME_INVALID')
                reserve(key if t['enum_class'] else parents[key],e['name'])
    # Anonymous aggregate members inject their named descendants into the containing
    # C++ scope. This is a collision check, never a flattened DWARF representation.
    def injected(tid,trail=()):
        if tid in trail or len(trail)>32:fail('ANONYMOUS_MEMBER_CYCLE')
        t=types[tid];result=[]
        for field in t.get('fields',[]):
            if field.get('anonymous_member') is True:
                child=types.get(field.get('type'))
                if child is None or child.get('anonymous') is not True:fail('UNNAMED_MEMBER_TARGET_INVALID')
                result.extend(injected(field['type'],trail+(tid,)))
            elif 'name' in field:result.append(field['name'])
        return result
    if document.get('schema') in ('workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v2','workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3'):
        for tid,t in nominal.items():
            if t['state']=='RETAIN_COMPLETE' and t['kind'] in AGGREGATE:
                key=('type',tid)
                for field in t['fields']:
                    if field.get('anonymous_member') is True:
                        for name in injected(field['type']):reserve(key,name)
    functions={};function_identities=[];method_identities=[];overloads=set();linkages=set()
    # Canonicalize the bounded supported signature forms for overload collision
    # checks; nominal identities remain distinct and top-level CV is ignored.
    def parameter_key(k,top=True,depth=0):
        if depth>64:fail('FUNCTION_TYPE_DEPTH_LIMIT')
        t=types[k];kind=t['kind']
        if kind=='typedef' or (top and kind in ('const','volatile','restrict')):
            return parameter_key(t['target'],top,depth+1) if t['target'] is not None else ('void',)
        if kind=='base':return (kind,t['name'],t['encoding'],t['size'])
        if kind in ('pointer','reference','rvalue_reference','const','volatile','restrict'):
            return(kind,parameter_key(t['target'],False,depth+1) if t['target'] is not None else ('void',))
        if kind=='array':return(kind,tuple(t.get('dimensions',[t.get('count')])),parameter_key(t['element'],False,depth+1))
        if kind=='subroutine':return(kind,parameter_key(t['return_type'],True,depth+1) if t['return_type'] is not None else ('void',),tuple(parameter_key(p,True,depth+1) for p in t['parameters']),t['variadic'])
        return(kind,k)
    for f in doc['functions']:
        if f['state']=='HOLD':continue
        if function_contracts is None:
            if '::' in f['name'] or (f['name'] and (None,f['name']) in occupied):fail('FUNCTION_SCOPE_HELD_OR_COLLISION')
            continue
        contract=function_contracts[f['id']];ns_id=contract['namespace'];p=None if ns_id is None else ('namespace',ns_id)
        owner=contract.get('owner')
        if owner is not None:p=('type',owner)
        if p is not None and p not in parents:fail('FUNCTION_NAMESPACE_UNKNOWN')
        if '::' in f['name'] or (p,f['name']) in occupied:fail('FUNCTION_SCOPE_HELD_OR_COLLISION')
        sig=(p,f['name'])
        if document['language']=='c++':sig+=(tuple(parameter_key(x['type']) for x in f['parameters']),contract['prototype']=='variadic')
        if owner is not None:sig+=(f['method']['const'],)
        if sig in overloads:fail('DUPLICATE_FUNCTION_SIGNATURE')
        overloads.add(sig)
        if not f.get('declaration_only',False):
            linkage=f['symbol']['name']
            if linkage in linkages:fail('DUPLICATE_FUNCTION_LINKAGE')
            linkages.add(linkage)
        functions[f['id']]=f
        parts=[f['name']];q=p
        while q is not None:
            if q not in names:fail('FUNCTION_ANONYMOUS_SCOPE_UNSUPPORTED')
            parts.append(names[q]);q=parents[q]
        identity=dict(id=f['id'],qualified_name='::'.join(reversed(parts)),namespace=ns_id,prototype=contract['prototype'])
        if owner is not None:
            identity.update(owner=owner,receiver_only=contract['receiver_only'],method_kind=f['method']['kind'],this_type=f['method'].get('this_type'),access=f['method']['access'],emission='receiver_only' if contract['receiver_only'] else 'class_declaration')
            method_identities.append(identity)
        function_identities.append(identity)
    identities=[]
    for key,parent in parents.items():
        parts=[names[key]] if key in names else [];p=parent;is_anonymous=key not in names
        while p is not None:
            if p not in names:is_anonymous=True
            else:parts.append(names[p])
            p=parents[p]
        identities.append({'kind':key[0],'id':key[1],'qualified_name':None if is_anonymous else '::'.join(reversed(parts)),
                           'parent':None if parent is None else {'kind':parent[0],'id':parent[1]},
                           'access':access.get(key[1]) if key[0]=='type' else None})
    children={}
    for k in parents:children.setdefault(parents[k],[]).append(k)
    if function_contracts is not None:
        for k,contract in function_contracts.items():
            if contract['namespace'] is not None:children.setdefault(('namespace',contract['namespace']),[]).append(('function',k))
    return {'function_contracts':function_contracts,'functions':functions,'function_identities':function_identities,'method_identities':method_identities,'children':children,'names':names,'access':access,'parents':parents,'namespace_count':len(ns_ids),'nominal_count':len(nominal),'identities':identities}
