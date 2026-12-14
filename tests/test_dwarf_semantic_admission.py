"""E04C canonical scope/function/object/CU admission; no emission."""
from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference
from workbench._dwarf_model.model import MetadataModel
from workbench._dwarf_model.refinement import COMPLETE, FORWARD
from workbench._dwarf_model.semantic_admission import admit_semantics
from test_dwarf_model_prototype import SOURCE
from test_dwarf_source_admission import make as from_snapshot
from test_dwarf_type_admission import scalar, row, struct, field, ref, E
from dwarf_canonical_fixtures import catalog as frozen, SOURCE as RECON_SOURCE


def namespace(ident='ns', name='N', parent=None):
    return dict(id=ident, name=name, parent=parent, evidence=E)

def placement(ident, parent=None, access=None):
    return dict(id=ident, parent=parent, access=access, evidence=E)

def fn(ident='f', name='f', **kwargs):
    return dict(id=ident, name=name, state=COMPLETE, unit=reference('units','cu'),
                declaration_only=True, evidence=E, parameters=[], return_type=None) | kwargs

def contract(ident='f', **kwargs):
    return dict(id=ident, namespace=None, prototype='fixed', evidence=E) | kwargs

def model(*types, language='c++', **families):
    m = MetadataModel(SOURCE, language=language)
    m.add_metadata(m.fragment(units=[dict(id='cu',name='unit')], types=list(types), **families))
    return m

def rejects(m, code):
    before = m.snapshot()
    with pytest.raises(DwarfModelError, match=code):
        admit_semantics(m)
    assert m.snapshot() == before

def test_scope_domains_and_determinism(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    types = [scalar(),struct('ns'),struct('nested',fields=[])]
    opts = dict(namespaces=[namespace()],type_placements=[placement('ns',reference('namespaces','ns')),placement('nested',ref('ns'),'private')],functions=[fn()],function_contracts=[contract(namespace=reference('namespaces','ns'))])
    a = model(*types, **opts)
    b = model(*reversed(types), **{k:list(reversed(v)) for k,v in opts.items()})
    p = admit_semantics(a)
    assert p == admit_semantics(b) == admit_semantics(a)
    assert p.scopes == ((('namespaces','ns'),None,'N',None),(('types','ns'),('namespaces','ns'),'ns',None),(('types','nested'),('types','ns'),'nested','private'))
    assert p.revision == a.revision()
    with pytest.raises(FrozenInstanceError):
        p.scopes = ()

def test_deep_scope_graph():
    n = 3000
    rows = [namespace(str(i),'N'+str(i),reference('namespaces',str(i-1)) if i else None) for i in range(n)]
    p = admit_semantics(model(namespaces=rows))
    assert len(p.scopes)==n and p.scopes[-1][0]==('namespaces',str(n-1))

def test_namespace_cycle():
    rejects(model(namespaces=[namespace('a','A',reference('namespaces','b')),namespace('b','B',reference('namespaces','a'))]),'SCOPE_CYCLE')

def test_type_cycle():
    rejects(model(struct('a',fields=[]),struct('b',fields=[]),type_placements=[placement('a',ref('b'),'public'),placement('b',ref('a'),'public')]),'SCOPE_CYCLE')

@pytest.mark.parametrize('bad,code',[(dict(name=''),'NAMESPACE'),(dict(name='A::B'),'NAMESPACE'),(dict(evidence=[]),'NAMESPACE'),(dict(extra=True),'NAMESPACE')])
def test_namespace_contract(bad,code):
    rejects(model(namespaces=[namespace()|bad]),code)

def test_c_namespace_rejected():
    rejects(model(language='c11',namespaces=[namespace()]),'NAMESPACE')

def test_c_tag_name_separate_from_typedef():
    s=struct('s',fields=[],name='Node')
    t=row('alias','typedef',name='Node',size=4,target=ref('s'))
    assert len(admit_semantics(model(s,t,language='c11')).scopes)==2

@pytest.mark.parametrize('types,placements,code',[
    ([struct('a',fields=[]),struct('b',fields=[],name='a')],[],'NAME_COLLISION'),
    ([struct('a',fields=[]),scalar()], [placement('i')],'PLACEMENT'),
    ([struct('a',fields=[]),struct('b',fields=[])],[placement('a',ref('b'))],'NESTED_OWNER'),
    ([struct('a',fields=[]),row('b','class',name='B')|{'state':FORWARD}],[placement('a',ref('b'),'public')],'NESTED_OWNER'),
    ([struct('a',fields=[])],[placement('a',None,'public')],'PLACEMENT_ACCESS'),
])
def test_placement(types,placements,code):
    rejects(model(*types,type_placements=placements),code)

def test_nested_member_collision():
    rejects(model(scalar(),struct('owner',fields=[field('child')]),struct('child',fields=[]),type_placements=[placement('child',ref('owner'),'public')]),'NAME_COLLISION')

def test_unscoped_enum_collision():
    en=row('enum','enum',name='Mode',size=4,underlying=ref('i'),enumerators=[{'name':'f','value':1}])
    rejects(model(scalar(),en,functions=[fn()]),'FUNCTION_NAME_COLLISION')

def test_anonymous_injected_collision():
    child=row('child','struct',anonymous=True,anonymous_evidence=E,size=4,layout_evidence='SOURCE_VERIFIED',fields=[field('x')])
    parent=struct('parent',size=8,fields=[dict(type=ref('child'),offset=0,evidence=E,anonymous_member=True),field('x',offset=4)])
    rejects(model(scalar(),child,parent),'NAME_COLLISION')

def test_template_specializations():
    def template(ident,value):
        return struct(ident,fields=[],name='Box',template=dict(evidence=E,arguments=[dict(kind='value',name='N',type=ref('i'),evidence=E,value=value)]))
    assert len(admit_semantics(model(scalar(),template('a',1),template('b',2))).scopes)==2
    rejects(model(scalar(),template('a',1),template('b',1)),'TEMPLATE_COLLISION')
    rejects(model(scalar(),template('a',1),namespaces=[namespace(name='Box')]),'NAME_COLLISION')

@pytest.mark.parametrize('bad,code',[(dict(evidence=[]),'FUNCTION_EVIDENCE'),(dict(name=''),'FUNCTION_FIELDS'),(dict(declaration_only=1),'REFERENCE_SHAPE'),(dict(extra=1),'FUNCTION_FIELDS'),(dict(parameters=None),'REFERENCE_CONTAINER:parameters'),(dict(parameters=[{}]),'PARAMETER_FIELDS'),(dict(parameters=[dict(type=ref('i'),name='x'),dict(type=ref('i'),name='x')]),'PARAMETER_NAME')])
def test_function_fields(bad,code):
    rejects(model(scalar(),functions=[fn()|bad]),code)

@pytest.mark.parametrize('bad,language,code',[(dict(prototype='unknown'),'c++','PROTOTYPE'),(dict(prototype='unprototyped'),'c++','UNPROTOTYPED'),(dict(prototype='variadic'),'c11','VARIADIC'),(dict(evidence=[]),'c++','FUNCTION_CONTRACT')])
def test_prototype(bad,language,code):
    rejects(model(language=language,functions=[fn()],function_contracts=[contract()|bad]),code)

def test_explicit_c_unprototyped():
    p=admit_semantics(model(language='c11',functions=[fn()],function_contracts=[contract(prototype='unprototyped')]))
    assert p.functions[0][2]=='unprototyped'

def test_array_parameter_requires_adjustment():
    a=row('a','array',element=ref('i'),count=2,size=8)
    rejects(model(scalar(),a,functions=[fn(parameters=[{'type':ref('a')}])]),'SIGNATURE_TYPE')

def test_forward_by_value_function_rejected():
    s=row('s','class',name='S')|{'state':FORWARD}
    rejects(model(s,functions=[fn(return_type=ref('s'))]),'INCOMPLETE_STORAGE')

def test_overloads():
    i=scalar(); p=row('p','pointer',target=ref('i'),size=4)
    a=fn('a',parameters=[{'type':ref('i')}]); b=fn('b',parameters=[{'type':ref('p')}])
    assert len(admit_semantics(model(i,p,functions=[a,b])).functions)==2
    rejects(model(i,p,language='c11',functions=[a,b]),'DUPLICATE_SIGNATURE')

def test_typedef_and_top_cv_do_not_create_overloads():
    t=row('alias','typedef',name='Alias',target=ref('i'),size=4)
    cv=row('cv','const',target=ref('alias'),size=4)
    a=fn('a',parameters=[{'type':ref('i')}]); b=fn('b',parameters=[{'type':ref('cv')}],return_type=ref('i'))
    rejects(model(scalar(),t,cv,functions=[a,b]),'DUPLICATE_SIGNATURE')

def test_pointee_const_creates_distinct_overload():
    cv=row('cv','const',target=ref('i'),size=4)
    a=row('a','pointer',target=ref('i'),size=4); b=row('b','pointer',target=ref('cv'),size=4)
    assert len(admit_semantics(model(scalar(),cv,a,b,functions=[fn('a',parameters=[{'type':ref('a')}]),fn('b',parameters=[{'type':ref('b')}])])).functions)==2

def test_deep_overload_signature():
    rows=[scalar()]
    for i in range(3000):
        rows.append(row('p'+str(i),'pointer',target=ref(rows[-1]['id']),size=4))
    assert len(admit_semantics(model(*rows,functions=[fn(parameters=[{'type':ref(rows[-1]['id'])}])])).functions)==1

def method(ident='f',**kwargs):
    return fn(ident,name='value',owner=ref('s'),method=dict(kind='instance',const=False,access='public',this_type=ref('p'),evidence=E)|kwargs)

def method_types(virtual=False):
    s=struct('s',fields=[],**({'vfptr':dict(offset=0,size=4,evidence=E)} if virtual else {}))
    return [s,row('p','pointer',target=ref('s'),size=4),row('c','const',target=ref('s'),size=4),row('cp','pointer',target=ref('c'),size=4)]

@pytest.mark.parametrize('bad,code',[(dict(const=True),'THIS_CONST'),(dict(this_type=ref('cp')),'THIS_OWNER'),(dict(this_type=ref('s')),'THIS_POINTER'),(dict(kind='static'),'STATIC_RECEIVER'),(dict(access='unknown'),'METHOD_CONTRACT'),(dict(vtable_slot=0),'VIRTUAL_SLOT')])
def test_method_receiver(bad,code):
    rejects(model(*method_types(),functions=[method(**bad)]),code)

def test_const_method_overload():
    assert len(admit_semantics(model(*method_types(),functions=[method('a'),method('b',const=True,this_type=ref('cp'))])).functions)==2

def test_duplicate_virtual_slot():
    a=method('a',virtuality='virtual',vtable_slot=0,slot_evidence=E)
    b=method('b',virtuality='virtual',vtable_slot=0,slot_evidence=E)|{'name':'other'}
    rejects(model(*method_types(True),functions=[a,b]),'DUPLICATE_VIRTUAL_SLOT')

def test_static_instance_overload_collision():
    a=method('a'); b=method('b'); b['method'].pop('this_type'); b['method']['kind']='static'
    rejects(model(*method_types(),functions=[a,b]),'STATIC_OVERLOAD_COLLISION')

def test_object_size_and_name():
    s=frozen("scoped_objects")
    m=from_snapshot(s,source=RECON_SOURCE)
    assert len(admit_semantics(m).objects)==2
    bad=deepcopy(s); bad['types'].append(scalar('small',size=1)); bad['objects'][0]['type']=ref('small')
    rejects(from_snapshot(bad,source=RECON_SOURCE),'OBJECT_SIZE')
    bad=deepcopy(s); bad['objects'][1]['name']=bad['objects'][0]['name']
    rejects(from_snapshot(bad,source=RECON_SOURCE),'OBJECT_NAME_COLLISION')

def test_cu_range_binding_and_coverage():
    s=frozen("ranged")
    m=from_snapshot(s,source=RECON_SOURCE)
    assert len(admit_semantics(m).unit[2])==3
    bad=deepcopy(s); bad['options'][0]['value']['ranges'][0]['end']-=1
    rejects(from_snapshot(bad,source=RECON_SOURCE),'CU_RANGE_BINDING')
    bad=deepcopy(s); bad['options'][0]['value']['ranges'].pop()
    rejects(from_snapshot(bad,source=RECON_SOURCE),'CU_RANGE_COVERAGE')

def test_unknown_entry_extents_preserved():
    s=frozen("experimental_typed_entry")
    p=admit_semantics(from_snapshot(s,source=RECON_SOURCE))
    assert len(p.functions)==3
    assert sum(r['effective_size'] is None for r in p.declarations.symbols.symbol_rows().values())==2

def test_qualifier_order_does_not_create_overloads():
    c=row('c','const',target=ref('i'),size=4)
    v=row('v','volatile',target=ref('i'),size=4)
    cv=row('cv','const',target=ref('v'),size=4)
    vc=row('vc','volatile',target=ref('c'),size=4)
    a=row('a','pointer',target=ref('cv'),size=4)
    b=row('b','pointer',target=ref('vc'),size=4)
    rejects(model(scalar(),c,v,cv,vc,a,b,functions=[fn('a',parameters=[{'type':ref('a')}]),fn('b',parameters=[{'type':ref('b')}])]),'DUPLICATE_SIGNATURE')

def test_source_drift_during_semantic_admission(monkeypatch,tmp_path):
    from workbench._dwarf_model import semantic_admission as module
    source=tmp_path/'source.so'
    source.write_bytes(SOURCE.read_bytes())
    m=MetadataModel(source,language='c++')
    m.add_metadata(m.fragment(units=[{'id':'cu','name':'unit'}]))
    original=module._unit
    def drift(*args):
        result=original(*args)
        source.write_bytes(source.read_bytes()+b'x')
        return result
    monkeypatch.setattr(module,'_unit',drift)
    with pytest.raises(DwarfModelError,match='SOURCE_DRIFT'):
        admit_semantics(m)

def test_revision_drift_during_semantic_admission(monkeypatch):
    from workbench._dwarf_model import semantic_admission as module
    m=model(scalar())
    original=module._unit
    def drift(*args):
        result=original(*args)
        m.add_metadata(m.fragment(types=[scalar('later')]))
        return result
    monkeypatch.setattr(module,'_unit',drift)
    with pytest.raises(DwarfModelError,match='REVISION_DRIFT'):
        admit_semantics(m)

def test_cpp_type_in_c_unit():
    s=struct('s',fields=[])|{'kind':'class'}
    rejects(model(s,language='c11'),'C_TYPE_SCOPE')
