"""Read-only program facts projected from independently decoded DWARF v4.

Only explicit identity links, simple PC intervals and single DW_OP_addr locations
are interpreted. No symbol association, ABI inference or location-list evaluation.
"""
from collections import Counter
from .elf_dwarf_catalog import _project as project_types, _graph_index, TYPES, AGGREGATES, SCOPE_TAGS
from .elf_dwarf_reader import read

MAX_LINK_DEPTH = 64


def project(graph):
    index = _graph_index(graph)
    catalog = project_types(graph, index)
    dies = graph['dies']
    by, children, attrs = index

    def scope(d):
        offsets, labels = [], []
        p = d['parent_offset']
        while p is not None and by[p]['tag'] != 'compile_unit':
            offsets.append(p)
            a = attrs[p].get('name')
            labels.append(a['value'] if by[p]['tag'] in SCOPE_TAGS and a and a['kind'] == 'string' and a['value'] else None)
            p = by[p]['parent_offset']
        return offsets[::-1], labels[::-1]

    def row(d):
        off = d['offset']; direct = attrs[off]; issues = []
        out = dict(die_offset=off, unit_offset=d['unit_offset'], parent_offset=d['parent_offset'], tag=d['tag'], issues=issues)
        chain = [off]; seen = {off}; state = 'DIRECT'
        links = ('specification', 'abstract_origin')
        while True:
            aa = attrs[chain[-1]]; present = [k for k in links if k in aa]
            if not present:
                break
            if len(present) != 1:
                state = 'HELD_MULTIPLE_LINKS'; break
            a = aa[present[0]]; target = a['value']
            if a['kind'] != 'reference' or target not in by or by[target]['tag'] != d['tag']:
                state = 'HELD_LINK_TARGET'; break
            if target in seen:
                state = 'HELD_LINK_CYCLE'; break
            if len(chain) >= MAX_LINK_DEPTH:
                state = 'HELD_LINK_DEPTH'; break
            chain.append(target); seen.add(target); state = 'RESOLVED'
        valid = not state.startswith('HELD')
        if not valid:
            issues.append({'field':'identity_links','reason':state})
        out.update(identity_chain=chain, identity_state=state,
                   identity_links={k:dict(direct[k]) for k in links if k in direct})
        sources = {}; used = set(links); out['fact_sources'] = sources

        def fact(key, kind, *, inherit=False, nonnegative=False):
            for src in (chain if inherit and valid else [off]):
                a = attrs[src].get(key)
                if a is None:
                    continue
                if src == off: used.add(key)
                if a['kind'] != kind or (nonnegative and a['value'] < 0):
                    issues.append({'field':key,'reason':'UNSUPPORTED_ATTRIBUTE_VALUE','source_offset':src,'attribute':dict(a)})
                    return None
                sources[key] = src
                return a['value']
            return None

        for key in ('name','linkage_name'):
            out[key] = fact(key,'string',inherit=True)
        for key in ('external','artificial','prototyped'):
            out[key] = fact(key,'flag',inherit=True)
        out['declaration'] = fact('declaration','flag')  # never inherited
        for key in ('accessibility','virtuality','calling_convention'):
            out[key] = fact(key,'constant',inherit=True,nonnegative=True)
        ref = fact('type','reference',inherit=True)
        if ref is not None:
            out['type_state'] = 'RESOLVED' if by[ref]['tag'] in TYPES else 'HELD_TARGET'
        elif d['tag']=='subprogram' and valid and not any('type' in attrs[s] for s in chain):
            out['type_state'] = 'IMPLICIT_VOID'
        else:
            out['type_state'] = 'UNKNOWN'
        out['type_ref'] = ref
        physical,_ = scope(d); logical,labels = scope(by[chain[-1]]) if valid else (physical,[])
        out.update(physical_scope_offsets=physical, scope_offsets=logical if valid else None,
                   qualified_name='::'.join(labels+[out['name']]) if valid and out['name'] and all(labels) else None)
        parent = by[chain[-1]]['parent_offset'] if valid else None
        out['owner_type_ref'] = parent if parent is not None and by[parent]['tag'] in AGGREGATES else None
        # Location is always on the physical DIE, never copied from an origin.
        loc = direct.get('location'); out['location_attribute'] = dict(loc) if loc else None
        out['fixed_address'] = None
        out['location_state'] = 'ABSENT' if loc is None else 'HELD_LOCATION'
        if loc is not None:
            used.add('location')
            if loc['kind'] in ('expression','block'):
                raw = bytes.fromhex(loc['value'])
                if len(raw)==5 and raw[0]==3:
                    out['fixed_address'] = int.from_bytes(raw[1:],'little'); out['location_state']='DW_OP_ADDR'
        out['unprojected_attribute_codes'] = [a['code'] for a in d['attributes'] if a['name'] not in used]
        return out

    functions=[]; variables=[]; local_variables=[]; held_variables=[]
    for d in dies:
        tag=d['tag']; off=d['offset']; aa=attrs[off]
        if tag not in ('subprogram','variable'):
            continue
        r=row(d)
        if tag=='variable':
            logical = r['scope_offsets']
            # A static local remains a local even with DW_OP_addr. Class-scope
            # variables remain distinct from ordinary global namespace objects.
            scopes = r['physical_scope_offsets'] + (logical or [])
            if any(by[p]['tag'] in ('subprogram','lexical_block','inlined_subroutine') for p in scopes):
                r['storage_scope']='LOCAL'; local_variables.append(r)
            elif logical is None or any(by[p]['tag'] not in SCOPE_TAGS for p in scopes):
                r['storage_scope']='HELD_SCOPE'; held_variables.append(r)
            else:
                r['storage_scope']='CLASS' if r['owner_type_ref'] is not None else 'GLOBAL'
                variables.append(r)
            continue
        direct=children[off]; params=[row(ch) for ch in direct if ch['tag']=='formal_parameter']
        markers=[ch['offset'] for ch in direct if ch['tag']=='unspecified_parameters']
        order=[ch['offset'] for ch in direct if ch['tag'] in ('formal_parameter','unspecified_parameters')]
        r.update(parameters=params,parameter_order=order,unspecified_parameter_offsets=markers,
                 parameter_state='PHYSICAL_CHILDREN_ONLY',child_offsets=[ch['offset'] for ch in direct])
        if r['identity_state']=='RESOLVED' and any(any(ch['tag'] in ('formal_parameter','unspecified_parameters') for ch in children[s]) for s in r['identity_chain'][1:]) and not order:
            r['parameter_state']='HELD_INHERITED_PARAMETERS'
        r['prototype_state'] = 'EXPLICIT_PROTOTYPED' if r['prototyped'] is True else 'EXPLICIT_UNPROTOTYPED' if r['prototyped'] is False else 'NOT_RECORDED'
        obj=aa.get('object_pointer'); r['object_pointer_ref']=obj['value'] if obj and obj['kind']=='reference' else None
        r['object_pointer_state']='ABSENT' if obj is None else 'HELD_TARGET'
        if r['object_pointer_ref'] in {p['die_offset'] for p in params}:
            r['object_pointer_state']='DIRECT_PARAMETER'
        lo,hi,rs=(aa.get(k) for k in ('low_pc','high_pc','ranges'))
        r['range_attributes']={k:dict(aa[k]) for k in ('low_pc','high_pc','ranges') if k in aa}
        r['code_range']=None; r['range_state']='ABSENT'
        if rs is not None: r['range_state']='HELD_RANGE_LIST'
        elif lo is not None or hi is not None:
            r['range_state']='HELD_PC_INTERVAL'
            if lo and hi and lo['kind']=='address' and hi['kind'] in ('address','constant'):
                start=lo['value']; end=hi['value'] if hi['kind']=='address' else start+hi['value']
                if 0<=start<end<=2**32:
                    r['code_range']={'start':start,'end_exclusive':end,'size':end-start,'high_pc_kind':hi['kind']}
                    r['range_state']='EXPLICIT_INTERVAL'
        r['record_state']='DECLARATION' if r['declaration'] is True else 'RANGE_DESCRIBED' if r['code_range'] else 'DEFINITION_STATE_UNKNOWN'
        if r['declaration'] is True and r['code_range'] is not None:
            r['issues'].append({'field':'code_range','reason':'DECLARATION_WITH_INTERVAL'})
        # Keep original expression, including inherited virtual slot, but do not
        # interpret it as a byte/slot index without the ABI contract.
        r['vtable_location_attribute']=None; r['vtable_location_source']=None
        for s in (r['identity_chain'] if r['identity_state']=='RESOLVED' else [off]):
            if 'vtable_elem_location' in attrs[s]:
                r['vtable_location_attribute']=dict(attrs[s]['vtable_elem_location']); r['vtable_location_source']=s; break
        handled={'object_pointer','low_pc','high_pc','ranges','vtable_elem_location'}
        r['unprojected_attribute_codes']=[a['code'] for a in d['attributes'] if a['name'] not in handled and a['code'] in r['unprojected_attribute_codes']]
        functions.append(r)
    counts=Counter(catalog['counts']);counts.update(functions=len(functions),variables=len(variables),local_variables=len(local_variables),held_variables=len(held_variables),function_parameters=sum(len(f['parameters']) for f in functions),code_intervals=sum(f['code_range'] is not None for f in functions),fixed_global_addresses=sum(v['fixed_address'] is not None and v['storage_scope']=='GLOBAL' for v in variables))
    catalog.update(schema='workbench.elf_dwarf.program_catalog.v1',status='PROJECTED_PROGRAM_FACTS',functions=functions,variables=variables,local_variables=local_variables,held_variables=held_variables,counts=dict(sorted(counts.items())))
    catalog['held'].update(function_and_global_catalog='PROJECTED_SUBSET',specification_origin_resolution='BOUNDED_EXPLICIT_LINKS',expression_semantics='SINGLE_DW_OP_ADDR_ONLY',symbol_association='NOT_VERIFIED',location_lists='NOT_EVALUATED',range_lists='NOT_EVALUATED',parameter_inheritance='NOT_PERFORMED',inlined_instances='NOT_PROJECTED')
    return catalog


def read_catalog(path, *, expected_sha256=None, max_dies=1_000_000):
    return project(read(path,expected_sha256=expected_sha256,max_dies=max_dies))
