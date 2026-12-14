"""Standalone TPI readback and cross-architecture allocation controls."""
from pdb_base_fixture import base_rows, flat_model, feature_model, x86_model
import struct
import pytest
from workbench._pdb_model.allocate_types import allocate_types
from workbench._pdb_model.admission import prepare_admission
from workbench._pdb_model.model import MetadataModel
from workbench import codeview as cv, editing as enc
from workbench.errors import PdbError
from test_pdb_model_prototype import FIX, fragment

from test_pdb_unified_type_graph import udt, field
from test_pdb_unified_admission import stage


def allocate(model):
    admission = prepare_admission(model)
    plan = allocate_types(model, admission)
    assert plan == allocate_types(model, admission)
    assert model.snapshot() == admission.snapshot
    assert plan.report['revision'] == model.revision()
    assert plan.report['authorizes_native_output'] is False
    assert plan.report['record_count'] == len(cv.parse_tpi(plan.tpi_bytes)['records'])
    return plan

def records(plan):
    return {r.index:r for r in cv.parse_tpi(plan.tpi_bytes)['records']}

def named(plan, name):
    return records(plan)[plan.report['identities'][name]['type_index']]

def members(plan, name):
    rows, complete = cv.parse_fieldlist(records(plan)[named(plan, name).field_list].payload)
    assert complete
    return rows

def test_empty_and_report_isolation():
    plan = allocate(MetadataModel(FIX))
    assert len(plan.tpi_bytes) == 56
    assert not plan.report['identities']
    plan.report['identities']['fake'] = 1
    assert not plan.report['identities']
    assert struct.unpack_from('<HH', plan.tpi_bytes, 20) == (0xffff, 0xffff)

@pytest.mark.parametrize('version', [3,4,6,7,8,9,12,13,15,17])
def test_base_features(version):
    model = feature_model(version)
    plan = allocate(model)
    for row in model.snapshot()['types']:
        record = named(plan, row['id'])
        assert record.forward == (row['decision'] == 'EMIT_TRUE_EMPTY_FORWARD')
        if not record.forward:
            assert record.size == row['size']
            assert [(m.name,m.offset,m.attributes) for m in members(plan,row['id']) if m.kind == cv.LF_MEMBER] == [
                (f['name'],f['offset'],enc.native_access_bits(f.get('access','public'))) for f in row['fields']]

def test_recursive_pointers_and_interning():
    expr = {'pointer':{'identity':'A'}}
    a = udt('A',[field('next',expr),field('second',{'identity':'A','indirection':'pointer'},8)],size=16)
    b = udt('B',[field('ptr',expr)])
    first = allocate(stage({'types':[a,b]}))
    second = allocate(stage({'types':[b,a]}))
    assert first == second
    fields = members(first,'A') + members(first,'B')
    assert len({f.type_index for f in fields}) == 1
    pointer = records(first)[fields[0].type_index]
    assert struct.unpack_from('<II',pointer.payload) == (named(first,'A').index,0x1000c)

def test_forward_held_enum_and_exact_aliases():
    forward = dict(udt('Forward',size=None),decision='EMIT_TRUE_EMPTY_FORWARD')
    held = dict(udt('Held',size=None),decision='HOLD')
    e = dict(id='E',name='E',decision='RETAIN_COMPLETE',underlying='cv_uchar',values=[dict(name='Max',value=255),dict(name='Min',value=0)],unique_name='.?AW4E@@',evidence=['synthetic'])
    a = udt('A',[field('p',{'pointer':{'identity':'Forward'}}),field('raw',{'builtin':'cv_64pint32'},8)],size=16)
    plan = allocate(stage({'types':[a,held,forward],'enums':[e]}))
    assert plan.report['identities']['Held']['type_index'] is None
    assert named(plan,'Forward').forward and named(plan,'Forward').field_list == 0
    assert struct.unpack_from('<HHI',named(plan,'E').payload) == (2,0x200,0x20)
    assert b'.?AW4E@@\0' in named(plan,'E').payload
    assert [(m.name,m.offset) for m in members(plan,'E')] == [('Min',0),('Max',255)]
    assert members(plan,'A')[1].type_index == 0x674

def test_bitfield_base_overlay_and_array():
    a = udt('Base',[field('x',{'builtin':'uint32'})],size=4)
    b = udt('Bits',[dict(field('low',{'builtin':'uint32'},4),bitfield={'length':3,'position':0}),dict(field('high',{'builtin':'uint32'},4),bitfield={'length':5,'position':3})],size=8,bases=[dict(identity='Base',offset=0,access='protected')])
    overlay = udt('Overlay',[field('whole',{'builtin':'uint64'}),field('lo',{'builtin':'uint32'}),field('hi',{'builtin':'uint32'},4)],overlap_groups=[dict(members=['whole','lo','hi'],offset=0,size=8,evidence=['synthetic'])])
    arr = udt('Array',[field('a',{'array':{'array':{'builtin':'uint16'},'count':2},'count':3,'index_type':'cv_ulong'})],size=12)
    plan = allocate(stage({'types':[a,b,overlay,arr]}))
    base,low,high = members(plan,'Bits')
    assert (base.kind,base.type_index,base.offset,base.attributes) == (cv.LF_BCLASS,named(plan,'Base').index,0,2)
    assert struct.unpack_from('<IBB',records(plan)[low.type_index].payload) == (0x75,3,0)
    assert struct.unpack_from('<IBB',records(plan)[high.type_index].payload) == (0x75,5,3)
    assert [m.offset for m in members(plan,'Overlay')] == [0,0,4]
    array = records(plan)[members(plan,'Array')[0].type_index]
    child,key = struct.unpack_from('<II',array.payload)
    assert array.kind == enc.LF_ARRAY and key == 0x22 and cv.numeric_leaf(array.payload,8)[0] == 12
    assert cv.numeric_leaf(records(plan)[child].payload,8)[0] == 4

def test_x86_rich_named_types():
    model = x86_model('rich_witness')
    source = model._source
    plan = allocate(model)
    fields = members(plan,'type:Record')
    assert named(plan,'type:Record').size == 16
    assert [(f.name,f.offset) for f in fields] == [('value',0),('next',4),('samples',8)]
    assert struct.unpack_from('<II',records(plan)[fields[1].type_index].payload) == (named(plan,'type:Record').index,0x800a)
    assert cv.numeric_leaf(records(plan)[fields[2].type_index].payload,8)[0] == 8
    assert plan.report['callables']

def test_x86_primitive():
    model = x86_model('witness')
    source = model._source
    assert allocate(model).report['pointer_size'] == 4

def test_pending_features_and_stale_admission():
    model = MetadataModel(FIX)
    admission = prepare_admission(model)
    model.add_metadata(fragment(model,types=[udt('A')]))
    with pytest.raises(PdbError,match='STALE_ADMISSION'):
        allocate_types(model,admission)

def test_qualified_pointer_and_reference_encoding():
    model = feature_model(7)
    plan = allocate(model)
    fields = members(plan,'Qualifiers')
    decoded = records(plan)
    p = decoded[fields[0].type_index]
    m = decoded[fields[1].type_index]
    assert p.kind == enc.LF_POINTER and m.kind == enc.LF_MODIFIER
    inner_mod,attrs = struct.unpack_from('<II',p.payload)
    inner_ptr,flags = struct.unpack_from('<IH',m.payload)
    assert attrs == 0x1000c and flags == 1
    assert struct.unpack_from('<IH',decoded[inner_mod].payload) == (0x74,1)
    assert struct.unpack_from('<II',decoded[inner_ptr].payload) == (0x74,0x1000c)

def test_static_and_abi():
    from test_pdb_unified_data import typed_native
    from test_pdb_unified_abi import assertion
    from test_pdb_unified_extensions import flat
    data = typed_native()
    root = data['data_symbols'][0]
    root.update(name='ExampleRecord::total', linkage='external', scope={'kind':'class','name':'ExampleRecord'}, static_member_id='static_total')
    data['static_members'] = [dict(id='static_total',owner_id='Record',name='total',type=root['type'],extent=8,access='public',evidence=['hypothetical static declaration'])]
    model = stage(data)
    plan = allocate(model)
    assert plan.report['static_declarations']['static_total']['type_index'] == plan.report['data_type_indices'][root['id']]
    assert any(m.kind == 0x150e and m.name == 'total' for m in members(plan,'Record'))
    data = flat('abi')
    data['abi_types'] = [assertion(data['types'][0],'udt_properties',2)]
    model = stage(data)
    plan = allocate(model)
    assert struct.unpack_from('<H', named(plan, 'Record').payload, 2)[0] == 2

def test_x86_pointer_attributes_and_exact_simple_pointer():
    model = x86_model('witness')
    source = model._source
    fields = [field('ptr',{'pointer':{'builtin':'uint32'},'pointer_const':True}),
              field('ref',{'reference':{'modifier':{'builtin':'uint32'},'const':True}},4),
              field('rref',{'reference':{'builtin':'uint32'},'rvalue':True},8),
              field('simple',{'builtin':'cv_32pint32'},12)]
    layout = {'source':'synthetic geometry','size':16,'alignment':4,
              'members':[{'name':f['name'],'offset':f['offset']} for f in fields]}
    model.add_metadata(fragment(model,types=[udt('Pointers',fields,size=16,layout_evidence=layout)]))
    plan = allocate(model)
    ptr,ref,rref,simple = members(plan,'Pointers')
    rec = records(plan)
    assert struct.unpack_from('<II',rec[ptr.type_index].payload) == (0x75,0x840a)
    target,attrs = struct.unpack_from('<II',rec[ref.type_index].payload)
    assert attrs == 0x802a and struct.unpack_from('<IH',rec[target].payload) == (0x75,1)
    assert struct.unpack_from('<II',rec[rref.type_index].payload) == (0x75,0x808a)
    assert simple.type_index == 0x474

def test_empty_enum_and_held_admission():
    e = dict(id='E',name='E',decision='RETAIN_COMPLETE',underlying='uint32',values=[],evidence=['synthetic'])
    plan = allocate(stage({'enums':[e]}))
    assert named(plan,'E').field_list and members(plan,'E') == []
    from test_pdb_unified_symbols import flat
    data = flat()
    data['functions'].append(dict(data['functions'][0],id='Overlap',name='Overlap'))
    model = stage(data)
    with pytest.raises(PdbError,match='ALLOCATION_HELD'):
        allocate_types(model,prepare_admission(model))

def test_flat_base_type_crosswalk():
    model = flat_model(base_rows())
    plan = allocate(model)
    assert named(plan, 'Record').size == model.snapshot()['types'][0]['size']
    assert named(plan, 'State').kind == cv.LF_ENUM
    assert len(plan.report['signatures']) == len(model.snapshot()['functions'])
    assert any(m.type_index == named(plan, 'State').index for m in members(plan, 'Record'))
