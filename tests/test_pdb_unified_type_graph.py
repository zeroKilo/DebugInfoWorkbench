"""Semantic graph tests independent of historical admission at validation time."""
from pdb_base_fixture import base_rows, flat_model, x86_model
import pytest
from workbench._pdb_model.model import MetadataModel
from workbench._pdb_model.validate_types import validate_type_graph, dependency_order
from workbench.errors import PdbError
from test_pdb_model_prototype import FIX, fragment

def udt(ident, fields=(), size=8, **extra):
    return dict(id=ident,name=ident,kind='struct',decision='RETAIN_COMPLETE',size=size,fields=list(fields),evidence=['synthetic geometry'],**extra)

def field(name, expr, offset=0):
    return dict(name=name,type=expr,offset=offset)

def validate(**rows):
    model=MetadataModel(FIX)
    model.add_metadata(fragment(model,**rows))
    before=model.snapshot()
    result=validate_type_graph(model)
    assert model.snapshot()==before and result['revision']==model.revision()
    assert result['authorizes_native_output'] is False
    return result

def test_x86_rich_widths():
    model = x86_model('rich_witness')
    dll = model._source
    report=validate_type_graph(model)
    assert report['pointer_size']==4
    assert report['layouts']['type:Record']['fields']=={'value':{'offset':0,'width':4},'next':{'offset':4,'width':4},'samples':{'offset':8,'width':8}}
    assert report['storage_dependencies']['type:Record']==[]
    assert report['signatures']['call_it']['parameter_widths']==[4,4,4]
    assert report['signatures']['Record::read']['parameter_widths']==[4]

def test_recursive_pointers_and_deterministic_order():
    a=udt('A',[field('next',{'pointer':{'identity':'B'}})])
    b=udt('B',[field('back',{'identity':'A'})])
    c=udt('C',[field('other',{'identity':'B'})])
    report=validate(types=[c,b,a])
    assert report==validate(types=[a,b,c])
    assert report['type_dependency_order']==['A','B','C']
    assert report['storage_dependencies']=={'A':[],'B':['A'],'C':['B']}
    assert report['layouts']['A']['references']==['B']

def test_deep_graph_nonrecursive():
    graph={str(i):{str(i-1)} if i else set() for i in range(5000)}
    assert dependency_order(graph)==list(map(str,range(5000)))

@pytest.mark.parametrize('expr,reason',[
    ({'identity':'Missing'},'UNKNOWN_IDENTITY'),({'builtin':'cv_32pvoid'},'BUILTIN'),
    ({'builtin':'void'},'VOID'),({'array':{'builtin':'uint32'},'count':2,'stride':8},'ARRAY_STRIDE'),
    ({'pointer':{'reference':{'builtin':'uint32'}}},'INDIRECTION'),
    ({'modifier':{'builtin':'uint32'},'const':1},'QUALIFIER'),
    ({'array':{'reference':{'builtin':'uint32'}},'count':1},'ARRAY_ELEMENT'),
    ({'pointer':{'identity':'Missing'}},'UNKNOWN_IDENTITY'),
    ({'identity':'A'},'BY_VALUE_CYCLE'),({'array':{'identity':'A'},'count':1},'BY_VALUE_CYCLE'),
    ({'builtin':'uint64','array_count':2},'FIELD_OUTSIDE_LAYOUT'),
])
def test_type_rejections(expr, reason):
    with pytest.raises(PdbError,match=reason):
        validate(types=[udt('A',[field('bad',expr)])])

@pytest.mark.parametrize('decision,reason',[('HOLD','HELD_IDENTITY'),('EMIT_TRUE_EMPTY_FORWARD','INCOMPLETE_VALUE')])
def test_incomplete_values(decision, reason):
    t=udt('T',size=None); t['decision']=decision
    with pytest.raises(PdbError,match=reason):
        validate(types=[t,udt('A',[field('v',{'identity':'T'})])])
    if decision=='EMIT_TRUE_EMPTY_FORWARD':
        assert validate(types=[t,udt('A',[field('p',{'pointer':{'identity':'T'}})])])['storage_dependencies']=={'A':[]}
    else:
        with pytest.raises(PdbError,match=reason):
            validate(types=[t,udt('A',[field('p',{'pointer':{'identity':'T'}})])])

def test_two_node_cycle_and_layout_overlap():
    with pytest.raises(PdbError,match='BY_VALUE_CYCLE'):
        validate(types=[udt('A',[field('b',{'identity':'B'})]),udt('B',[field('a',{'identity':'A'})])])
    with pytest.raises(PdbError,match='FIELD_OVERLAP'):
        validate(types=[udt('A',[field('a',{'builtin':'uint64'}),field('b',{'builtin':'uint32'},4)])])

def test_enum_range_and_deferred_features():
    e=dict(id='E',name='E',decision='RETAIN_COMPLETE',underlying='int8',values=[{'name':'bad','value':128}],evidence=['synthetic'])
    with pytest.raises(PdbError,match='INTEGER'):
        validate(enums=[e])
    doc=base_rows("overlay-callable")
    overlay=next(r for r in doc['types'] if r['id']=='Overlay')
    overlay['overlap_groups'][0]['size']=7
    with pytest.raises(PdbError,match='OVERLAY_ENVELOPE'):
        validate(types=[overlay])

def test_source_drift(tmp_path):
    source=tmp_path/'source.exe'; source.write_bytes(FIX.read_bytes())
    model=MetadataModel(source)
    source.write_bytes(source.read_bytes()+b'\0')
    with pytest.raises(PdbError,match='SOURCE_DRIFT'):
        validate_type_graph(model)

def test_verified_bitfields():
    a=field('a',{'builtin':'uint32'}); a['bitfield']={'position':0,'length':3}
    b=field('b',{'builtin':'uint32'}); b['bitfield']={'position':3,'length':4}
    assert validate(types=[udt('Bits',[a,b],size=4)])['layouts']['Bits']['fields']['b']['bitfield']==b['bitfield']
    b['bitfield']['position']=2
    with pytest.raises(PdbError,match='BITFIELD_OVERLAP'):
        validate(types=[udt('Bits',[a,b],size=4)])
    with pytest.raises(PdbError,match='FIELD_OVERLAP'):
        validate(types=[udt('Bits',[a,field('plain',{'builtin':'uint32'})],size=4)])

def test_opaque_width_not_storage():
    e=dict(id='E',name='E',decision='EMIT_TRUE_EMPTY_FORWARD',underlying='uint32',values=[],evidence=['synthetic'],opaque_underlying_evidence={'underlying':'uint32','width':4,'references':['synthetic width']})
    f=dict(id='F',return_type={'identity':'E'},parameters=[{'identity':'E'}])
    result=validate(enums=[e],functions=[f])
    assert result['signatures']['F']['return_width']==4
    assert result['type_dependency_order']==[]
    with pytest.raises(PdbError,match='INCOMPLETE_VALUE'):
        validate(enums=[e],types=[udt('A',[field('bad',{'identity':'E'})])])
    f['method']={}
    with pytest.raises(PdbError,match='OPAQUE_SIGNATURE'):
        validate(enums=[e],functions=[f])

def test_flat_base_dependency_geometry():
    report = validate_type_graph(flat_model(base_rows()))
    assert report['type_dependency_order'] == ['State', 'Record']
    assert report['layouts']['Record']['fields']['state']['width'] == 1
    assert report['signatures']['Main']['return_width'] == 4
