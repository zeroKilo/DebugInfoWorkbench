"""Independent, bounded semantic type-graph pass. Never authorizes native output."""
import heapq
from itertools import combinations
from dataclasses import dataclass

from workbench.editing import BUILTINS
from workbench.errors import PdbError

COMPLETE = 'RETAIN_COMPLETE'
FORWARD = 'EMIT_TRUE_EMPTY_FORWARD'
HELD = 'HOLD'
INTEGER = {'int8','uint8','int16','uint16','int32','uint32','int64','uint64',
           'cv_schar','cv_short','cv_long','cv_quad','cv_uchar','cv_ushort','cv_ulong','cv_uquad'}
SIGNED = {'int8','int16','int32','int64','cv_schar','cv_short','cv_long','cv_quad'}
WIDTHS = {k:v[1] for k,v in BUILTINS.items() if not k.startswith('cv_64p') and k != 'bool8'}
WIDTHS.update(bool=1, void=0)
ACCESS = ('public','protected','private')

def fail(code, path):
    raise PdbError(f'PDB_TYPE_VALIDATION_{code}: {path}')

def keys(row, required, optional, path):
    if type(row) is not dict or not set(required) <= row.keys() or not row.keys() <= set(required) | set(optional):
        fail('KEYS', path)

def text(value, path):
    if type(value) is not str or not value.strip() or '\0' in value:
        fail('STRING', path)
    return value

def number(value, low, high, path):
    if type(value) is not int or not low <= value <= high:
        fail('INTEGER', path)
    return value

def rows(value, path):
    if type(value) is not list:
        fail('ROWS', path)
    return value

def evidence(value, path):
    if not rows(value,path):
        fail('EVIDENCE',path)
    for item in value:
        text(item,path)

@dataclass(frozen=True)
class Shape:
    width: int | None
    dependencies: frozenset = frozenset()
    references: frozenset = frozenset()
    category: str = 'value'

class TypeResolver:
    def __init__(self, pointer_size, identities, callables, opaque):
        self.pointer_size = pointer_size
        self.identities = identities
        self.callables = callables
        self.opaque = opaque
        self.widths = dict(WIDTHS)
        if pointer_size == 8:
            self.widths.update({k:v[1] for k,v in BUILTINS.items() if k.startswith('cv_64p')})
        else:
            self.widths.update({'cv_32p'+k:4 for k in ('void','int32','uint32','float32','uint8')})

    def resolve(self, expr, path, *, context='field', indirect=False, depth=0):
        if depth > 16 or type(expr) is not dict:
            fail('EXPRESSION',path)
        ops = expr.keys() & {'pointer','reference','modifier','array','callable'}
        if len(ops)>1:
            fail('EXPRESSION',path)
        if ops:
            op, = ops
            if op == 'callable':
                keys(expr,('callable',),(),path)
                cid=text(expr[op],path)
                if cid not in self.callables or not indirect or depth != 1 or context not in ('field','parameter'):
                    fail('CALLABLE_POINTER_ONLY',path)
                return Shape(None,references=frozenset({cid}),category='callable')
            child=expr[op]
            if op in ('pointer','reference'):
                keys(expr,(op,),('rvalue',) if op=='reference' else ('pointer_const',) if self.pointer_size==4 else (),path)
                if any(type(expr[k]) is not bool for k in expr if k!=op):
                    fail('QUALIFIER',path)
                result=self.resolve(child,path+'.'+op,context=context,indirect=True,depth=depth+1)
                if result.category=='reference' or (op=='reference' and result.category in ('void','callable')):
                    fail('INDIRECTION',path)
                if result.category=='callable' and 'pointer_const' in expr:
                    fail('CALLABLE_POINTER_ATTRIBUTES',path)
                return Shape(self.pointer_size,result.dependencies,result.references,op)
            if op=='modifier':
                keys(expr,('modifier',),('const','volatile'),path)
                flags=[expr.get(k,False) for k in ('const','volatile')]
                if any(type(x) is not bool for x in flags) or not any(flags):
                    fail('QUALIFIER',path)
                result=self.resolve(child,path+'.modifier',context=context,indirect=indirect,depth=depth+1)
                if result.category in ('reference','callable') or (result.category=='void' and not (self.pointer_size==8 and indirect and context in ('parameter','return'))):
                    fail('QUALIFIER_TARGET',path)
                return result
            keys(expr,('array','count'),('stride','index_type'),path)
            if context not in ('field','array_element'):
                fail('ARRAY_CONTEXT',path)
            count=number(expr['count'],1,65535,path)
            index=text(expr.get('index_type','uint32'),path)
            if index not in {'uint32','uint64','cv_schar','cv_short','cv_long','cv_quad','cv_uchar','cv_ushort','cv_ulong','cv_uquad'}:
                fail('ARRAY_INDEX',path)
            item=self.resolve(child,path+'.array',context='array_element',depth=depth+1)
            if not item.width or item.category in ('reference','callable'):
                fail('ARRAY_ELEMENT',path)
            if 'stride' in expr and number(expr['stride'],1,1<<24,path)!=item.width:
                fail('ARRAY_STRIDE',path)
            return Shape(number(item.width*count,1,1<<24,path),item.dependencies,item.references,'array')
        keys(expr,(),('builtin','identity','indirection','array_count'),path)
        if ('builtin' in expr)==('identity' in expr):
            fail('EXPRESSION',path)
        mode=expr.get('indirection','value')
        if mode not in ('value','pointer'):
            fail('INDIRECTION',path)
        if 'array_count' in expr and (context!='field' or depth):
            fail('ARRAY_CONTEXT',path)
        count=number(expr.get('array_count',1),1,65535,path)
        if 'builtin' in expr:
            name=text(expr['builtin'],path)
            if name not in self.widths:
                fail('BUILTIN',path)
            width=self.widths[name]
            if name=='void' and (count!=1 or not (indirect or context=='return' and mode=='value')):
                fail('VOID',path)
            result=Shape(width,category='void' if name=='void' else 'pointer' if name.startswith(('cv_64p','cv_32p')) else 'value')
        else:
            ident=text(expr['identity'],path)
            if ident not in self.identities:
                fail('UNKNOWN_IDENTITY',path)
            decision,width=self.identities[ident]
            if decision==HELD:
                fail('HELD_IDENTITY',path)
            if decision!=COMPLETE and not (indirect or mode=='pointer'):
                if depth==0 and set(expr)=={'identity'} and context in ('parameter','return') and ident in self.opaque:
                    return Shape(self.opaque[ident],references=frozenset({ident}))
                fail('INCOMPLETE_VALUE',path)
            result=Shape(width, frozenset({ident}) if not indirect and mode=='value' else frozenset(),frozenset({ident}))
        if mode=='pointer':
            result=Shape(self.pointer_size,references=result.references,category='pointer')
        if 'array_count' in expr:
            if not result.width or result.category=='reference':
                fail('ARRAY_ELEMENT',path)
            return Shape(number(result.width*count,1,1<<24,path),result.dependencies,result.references,'array')
        return result

def dependency_order(graph):
    """Stable topological order, iterative even for very deep value graphs."""
    reverse={i:[] for i in graph}
    counts={i:len(deps) for i,deps in graph.items()}
    for ident,deps in graph.items():
        for dep in deps:
            reverse[dep].append(ident)
    queue=[i for i,n in counts.items() if n==0]
    heapq.heapify(queue)
    order=[]
    while queue:
        ident=heapq.heappop(queue)
        order.append(ident)
        for parent in reverse[ident]:
            counts[parent]-=1
            if counts[parent]==0:
                heapq.heappush(queue,parent)
    if len(order)!=len(graph):
        fail('BY_VALUE_CYCLE',min(i for i,n in counts.items() if n))
    return order

def overlay_spans(plain, groups, path):
    """Collapse only connected, explicitly evidenced nested storage views."""
    if len(groups)>16:
        fail('OVERLAY_BUDGET',path)
    used=set(); spans=[]
    for group in groups:
        keys(group,('members','offset','size','evidence'),(),path)
        evidence(group['evidence'],path)
        names=[text(n,path) for n in rows(group['members'],path)]
        if not 2<=len(names)<=16 or len(set(names))!=len(names) or used.intersection(names) or not set(names)<=plain.keys():
            fail('OVERLAY_MEMBERS',path)
        start=number(group['offset'],0,1<<24,path)
        size=number(group['size'],1,1<<24,path)
        if (start,start+size)!=(min(plain[n][0] for n in names),max(plain[n][1] for n in names)):
            fail('OVERLAY_ENVELOPE',path)
        adjacency={n:set() for n in names}
        for a,b in combinations(names,2):
            x,y=plain[a]; u,v=plain[b]
            if x<v and u<y:
                if not ((x<=u and v<=y) or (u<=x and y<=v)):
                    fail('OVERLAY_PARTIAL',path)
                adjacency[a].add(b); adjacency[b].add(a)
        seen=set(); queue=[names[0]]
        while queue:
            n=queue.pop()
            if n not in seen:
                seen.add(n); queue.extend(adjacency[n]-seen)
        if len(seen)!=len(names):
            fail('OVERLAY_DISCONNECTED',path)
        used.update(names); spans.append((start,start+size))
    return spans+[span for n,span in plain.items() if n not in used]

def validate_type_graph(model):
    """Check a source-pinned snapshot, without old preflights or allocation.

    Unsupported semantic features are rejected; successful result covers only
    type geometry and signature expressions, never full metadata admission.
    """
    doc=model.snapshot()
    ptr=model.source['pointer_size']
    identities={}; names=set(); unique=set(); graph={}; layouts={}; signatures={}; opaque={}
    udt_ids={r['id'] for r in doc.get('types',[])}
    for family in ('types','enums'):
        for row in doc.get(family,[]):
            ident=row['id']; path=family+'.'+ident
            if family=='types':
                keys(row,('id','name','kind','decision','size','fields','evidence'),('bases','layout_evidence','overlap_groups'),path)
            else:
                keys(row,('id','name','decision','underlying','values','evidence'),('unique_name','opaque_underlying_evidence'),path)
            name=text(row['name'],path).casefold()
            if name in names:
                fail('DUPLICATE_NAME',path)
            names.add(name); evidence(row['evidence'],path)
            decision=row['decision']
            if decision not in (COMPLETE,FORWARD,HELD):
                fail('DECISION',path)
            if family=='types':
                if row['kind'] not in ('struct','class','union'):
                    fail('KIND',path)
                fields=rows(row['fields'],path); bases=rows(row.get('bases',[]),path)
                if len(bases)>8:
                    fail('BASE_COUNT',path)
                if ptr==4 and (bases or row.get('overlap_groups')):
                    fail('DEFERRED_LAYOUT_FEATURE',path)
                if decision==COMPLETE:
                    width=number(row['size'],1,1<<24,path)
                else:
                    if row['size'] is not None or fields or bases or 'layout_evidence' in row or 'overlap_groups' in row:
                        fail('INCOMPLETE_LAYOUT',path)
                    width=None
            else:
                base=text(row['underlying'],path)
                if base not in INTEGER:
                    fail('ENUM_UNDERLYING',path)
                width=WIDTHS[base] if decision==COMPLETE else None
                if 'opaque_underlying_evidence' in row:
                    assertion=row['opaque_underlying_evidence']
                    keys(assertion,('underlying','width','references'),(),path)
                    evidence(assertion['references'],path)
                    if ptr!=8 or decision!=FORWARD or assertion['underlying']!=base or number(assertion['width'],1,8,path)!=WIDTHS[base]:
                        fail('OPAQUE_ENUM_EVIDENCE',path)
                    opaque[ident]=WIDTHS[base]
                if 'unique_name' in row:
                    u=text(row['unique_name'],path).casefold()
                    if u in unique:
                        fail('DUPLICATE_UNIQUE_NAME',path)
                    unique.add(u)
                values=rows(row['values'],path); seen=set()
                if decision!=COMPLETE and values:
                    fail('INCOMPLETE_LAYOUT',path)
                bits=WIDTHS[base]*8; signed=base in SIGNED
                for item in values:
                    keys(item,('name','value'),(),path)
                    n=text(item['name'],path)
                    if n in seen:
                        fail('DUPLICATE_ENUMERATOR',path)
                    seen.add(n)
                    number(item['value'],-(1<<(bits-1)) if signed else 0,(1<<(bits-int(signed)))-1,path)
            identities[ident]=(decision,width)
            if decision==COMPLETE:
                graph[ident]=set()
    if unique & names:
        fail('UNIQUE_NAME_CONFLICT','enums')
    callables={r['id']:r for r in doc.get('callable_types',[])}
    resolver=TypeResolver(ptr,identities,callables,opaque)
    for row in doc.get('types',[]):
        if row['decision']!=COMPLETE:
            continue
        ident=row['id']; path='types.'+ident; size=row['size']; spans=[]; members={}; refs=set(); plain={}; masks={}
        base_ids=set()
        for base in row.get('bases',[]):
            keys(base,('identity','offset','access'),(),path)
            bid=text(base['identity'],path)
            if bid in base_ids or bid not in udt_ids or row['kind']=='union' or base['access'] not in ACCESS:
                fail('BASE',path)
            base_ids.add(bid)
            result=resolver.resolve({'identity':bid},path)
            offset=number(base['offset'],0,size-1,path)
            spans.append((offset,offset+result.width)); graph[ident].update(result.dependencies); refs.update(result.references)
        for field in row['fields']:
            keys(field,('name','offset','type'),('access','slot_evidence','bitfield'),path)
            name=text(field['name'],path); field_path=path+'.'+name
            if name in members or field.get('access','public') not in ACCESS:
                fail('FIELD',field_path)
            if 'bitfield' in field and (ptr==4 or row['kind']=='union'):
                fail('BITFIELD_TARGET',field_path)
            result=resolver.resolve(field['type'],field_path)
            offset=number(field['offset'],0,size-1,field_path)
            if not result.width:
                fail('FIELD_WIDTH',field_path)
            if offset+result.width>size:
                fail('FIELD_OUTSIDE_LAYOUT',field_path)
            is_callable=bool(result.references & callables.keys())
            if is_callable:
                if ptr!=8 or row['kind']=='union' or offset%ptr or 'bitfield' in field:
                    fail('CALLABLE_SLOT',field_path)
                evidence(field.get('slot_evidence'),field_path)
            elif 'slot_evidence' in field:
                fail('CALLABLE_SLOT_EVIDENCE',field_path)
            if row['kind']=='union' and offset!=0:
                fail('UNION_OFFSET',field_path)
            slot=(offset,offset+result.width)
            members[name]={'offset':offset,'width':result.width}
            if 'bitfield' in field:
                expr=field['type']; bits=field['bitfield']
                if set(expr)!={'builtin'} or expr['builtin'] not in INTEGER or expr['builtin'].startswith('cv_'):
                    fail('BITFIELD_TYPE',field_path)
                keys(bits,('length','position'),(),field_path)
                width=result.width*8
                length=number(bits['length'],1,width,field_path)
                position=number(bits['position'],0,width-1,field_path)
                if position+length>width:
                    fail('BITFIELD_RANGE',field_path)
                mask=((1<<length)-1)<<position
                if masks.get(slot,0)&mask:
                    fail('BITFIELD_OVERLAP',field_path)
                masks[slot]=masks.get(slot,0)|mask
                members[name]['bitfield']=dict(bits)
            else:
                plain[name]=slot
            graph[ident].update(result.dependencies); refs.update(result.references)
        spans.extend(masks)
        groups=rows(row.get('overlap_groups',[]),path)
        if groups and row['kind']=='union':
            fail('OVERLAY_UNION',path)
        spans.extend(overlay_spans(plain,groups,path))
        if any(end>size for _,end in spans):
            fail('BASE_OUTSIDE_LAYOUT',path)
        if row['kind']=='union':
            if not spans or max(end for _,end in spans)!=size:
                fail('UNION_ENVELOPE',path)
        else:
            end=0
            for start,stop in sorted(spans):
                if start<end:
                    fail('FIELD_OVERLAP',path)
                end=stop
        if ptr==4 or 'layout_evidence' in row:
            ev=row.get('layout_evidence')
            keys(ev,('source','size','alignment','members'),(),path)
            text(ev['source'],path)
            alignment=number(ev['alignment'],1,16,path)
            if alignment not in (1,2,4,8,16) or size%alignment or type(ev['size']) is not int or ev['size']!=size or ev['members']!=[{'name':f['name'],'offset':f['offset']} for f in row['fields']]:
                fail('LAYOUT_EVIDENCE',path)
        layouts[ident]={'size':size,'fields':members,'references':sorted(refs)}
    for family in ('functions','callable_types'):
        for row in doc.get(family,[]):
            path=family+'.'+row['id']
            if family=='callable_types':
                keys(row,('id','return_type','parameters','calling_convention','pointer_width','evidence'),(),path)
                evidence(row['evidence'],path)
                if type(row['pointer_width']) is not int or row['pointer_width']!=ptr:
                    fail('CALLABLE_WIDTH',path)
                if row['calling_convention'] not in (('near_c',) if ptr==8 else ('cdecl','stdcall','fastcall')):
                    fail('CALL_CONVENTION',path)
            if not {'return_type','parameters'}<=row.keys():
                fail('SIGNATURE',path)
            if family=='functions':
                direct_opaque=lambda expr: type(expr) is dict and set(expr)=={'identity'} and type(expr['identity']) is str and expr['identity'] in opaque
                if ('method' in row and direct_opaque(row['return_type'])) or (row.get('variadic') and any(direct_opaque(e) for e in [row['return_type'],*rows(row['parameters'],path)])):
                    fail('OPAQUE_SIGNATURE',path)
            result=resolver.resolve(row['return_type'],path+'.return',context='return')
            args=[resolver.resolve(arg,path+f'.arg[{i}]',context='parameter') for i,arg in enumerate(rows(row['parameters'],path))]
            if family=='callable_types' and (result.references.union(*(a.references for a in args)) & (callables.keys() | opaque.keys())):
                fail('CALLABLE_DEPENDENCY_UNQUALIFIED',path)
            if any(not a.width for a in args):
                fail('ARGUMENT_WIDTH',path)
            signatures[row['id']]={'return_width':result.width,'parameter_widths':[a.width for a in args],
                                  'references':sorted(result.references.union(*(a.references for a in args)))}
    model._check_source()
    return {'status':'TYPE_GRAPH_CHECKED_ONLY','authorizes_native_output':False,'source_sha256':doc['source_sha256'],
            'revision':doc['manifest']['payload_sha256'],'pointer_size':ptr,'type_dependency_order':dependency_order(graph),
            'storage_dependencies':{i:sorted(d) for i,d in sorted(graph.items())},'layouts':layouts,'signatures':signatures,
            'pending':['complete native expression role restrictions','callable allocation edges','method and function admission','source address validation','IPI and extension admission','native allocation and serialization']}
