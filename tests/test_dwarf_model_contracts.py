"""E02C canonical reference and symbol contract tests (no native admission)."""
import copy
import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference as ref
from workbench._dwarf_model.references import overlay_id, row_references
from workbench._dwarf_model.projection import partition_row
from workbench._dwarf_model.refinement import HOLD, FORWARD, COMPLETE
from test_dwarf_model_prototype import make, check_snapshot

def seed(m, **rows):
    m.add_metadata(m.fragment(**rows))
    return m

def recovered(ident='same', **changes):
    return dict({'id':ident,'kind':'function','isa':'thumb','address':0x1000,
                 'raw_value':0x1001,'size':4,'section_index':1}, **changes)

def physical(**changes):
    return dict(recovered('original:1:42'), table_section_index=1, symbol_index=42, **changes)

def check_error(m, code):
    old = check_snapshot(m)
    with pytest.raises(DwarfModelError, match=code):
        m.check_contracts(require_resolved=True)
    assert check_snapshot(m) == old

def test_incremental_edges_and_domain_collision():
    m = seed(make(), functions=[{'id':'same','unit':ref('units','cu'), 'return_type':ref('types','same')}])
    missing = m.check_contracts()
    assert [r['site'] for r in missing] == ['unit','return_type']
    check_error(m,'REFERENCE_UNRESOLVED')
    seed(m, units=[{'id':'cu'}],types=[{'id':'same'}])
    assert m.check_contracts(require_resolved=True) == []

@pytest.mark.parametrize('family,row,site,target', [
    ('types',{'target':ref('types','x')},'target',('types','x')),
    ('types',{'underlying':ref('types','x')},'underlying',('types','x')),
    ('types',{'element':ref('types','x')},'element',('types','x')),
    ('types',{'index_type':ref('types','x')},'index_type',('types','x')),
    ('types',{'return_type':ref('types','x')},'return_type',('types','x')),
    ('types',{'fields':[{'type':ref('types','x')}]},'fields[0].type',('types','x')),
    ('types',{'bases':[{'type':ref('types','x')}]},'bases[0].type',('types','x')),
    ('types',{'parameters':[ref('types','x')]},'parameters[0]',('types','x')),
    ('types',{'template':{'arguments':[{'type':ref('types','x')}]}},'template.arguments[0].type',('types','x')),
    ('functions',{'parameters':[{'type':ref('types','x')}]},'parameters[0].type',('types','x')),
    ('functions',{'method':{'this_type':ref('types','x')}},'method.this_type',('types','x')),
    ('functions',{'owner':ref('types','x')},'owner',('types','x')),
    ('functions',{'symbol':ref('recovered_symbols','x')},'symbol',('recovered_symbols','x')),
    ('publics',{'symbol':ref('aliases','x')},'symbol',('aliases','x')),
    ('namespaces',{'parent':ref('namespaces','x')},'parent',('namespaces','x')),
    ('type_placements',{'id':'x'},'id',('types','x')),
    ('type_placements',{'id':'y','parent':ref('namespaces','x')},'parent',('namespaces','x')),
    ('function_contracts',{'id':'x'},'id',('functions','x')),
    ('function_contracts',{'id':'y','namespace':ref('namespaces','x')},'namespace',('namespaces','x')),
    ('objects',{'type':ref('types','x')},'type',('types','x')),
    ('objects',{'namespace':ref('namespaces','x')},'namespace',('namespaces','x')),
    ('objects',{'symbol':ref('recovered_symbols','x')},'symbol',('recovered_symbols','x')),
    ('vtables',{'owner':'x'},'owner',('types','x')),
    ('vtables',{'owner':'y','slots':[{'method':ref('functions','x')}]},'slots[0].method',('functions','x')),
    ('vtables',{'owner':'y','table_type':ref('types','x')},'table_type',('types','x')),
    ('vtables',{'owner':'y','pointer_type':ref('types','x')},'pointer_type',('types','x')),
    ('full_vtables',{'owner':'y','full_type':ref('types','x')},'full_type',('types','x')),
    ('full_vtables',{'owner':'y','object_id':ref('objects','x')},'object_id',('objects','x')),
    ('typed_entry_only',{'function_id':'x'},'function_id',('functions','x')),
    ('typed_entry_only',{'function_id':'y','symbol_id':ref('recovered_symbols','x')},'symbol_id',('recovered_symbols','x')),
    ('extent_supplements',{'symbol_id':'original:1:42'},'symbol_id',('original_symbols','original:1:42')),
])
def test_reference_sites(family,row,site,target):
    assert (site,target) in list(row_references(family,row))

@pytest.mark.parametrize('row,code', [
    ({'id':'t','target':'x'},'REFERENCE_SHAPE'),
    ({'id':'t','element':ref('functions','x')},'REFERENCE_DOMAIN'),
    ({'id':'t','fields':[1]},'REFERENCE_CONTAINER'),
    ({'id':'t','template':[]},'REFERENCE_CONTAINER'),
    ({'id':'t','parameters':{}},'REFERENCE_CONTAINER'),
    ({'id':'t','bases':[{'type':None}]},'REFERENCE_SHAPE'),
])
def test_reject_bad_reference_shapes(row,code):
    check_error(seed(make(),types=[row]),code)

@pytest.mark.parametrize('changes,code', [
    ({'raw_value':0x1000},'SYMBOL_ISA_GEOMETRY'),
    ({'address':0x1001},'SYMBOL_ISA_GEOMETRY'),
    ({'isa':'arm'},'SYMBOL_ISA_GEOMETRY'),
    ({'size':3},'SYMBOL_ISA_GEOMETRY'),
    ({'size':0},'SYMBOL_EXTENT'),
    ({'size':True},'SYMBOL_EXTENT'),
    ({'address':0xfffffffe,'raw_value':0xffffffff},'SYMBOL_EXTENT'),
    ({'section_index':0},'SYMBOL_GEOMETRY'),
    ({'kind':'object'},'SYMBOL_ISA_GEOMETRY'),
])
def test_recovered_geometry(changes,code):
    m=seed(make(),recovered_symbols=[recovered(**changes)])
    check_error(m,code)

def test_raw_data_odd_address_and_unknown_extent():
    m=seed(make(),recovered_symbols=[recovered('data',kind='object',isa='data',address=0x1001,raw_value=0x1001,size=1),recovered('entry',size=None)])
    assert m.check_contracts(require_resolved=True)==[]

def test_physical_id_and_cross_domain_overlay():
    p=physical(); ident=p['id']; a=ref('original_symbols',ident); b=ref('recovered_symbols',ident)
    assert overlay_id(a)!=overlay_id(b)
    m=seed(make(),original_symbols=[p],recovered_symbols=[recovered(ident)],entry_identities=[{'symbol_id':overlay_id(r),'symbol_ref':r} for r in (a,b)])
    assert m.check_contracts(require_resolved=True)==[]
    assert len(overlay_id(ref('recovered_symbols','a'*160))) <= 160

def test_original_zero_extent_and_wrong_physical_id():
    p=physical(); p['size']=0
    assert seed(make(),original_symbols=[p]).check_contracts(require_resolved=True)==[]
    p['symbol_index']=43
    check_error(seed(make(),original_symbols=[p]),'PHYSICAL_SYMBOL_IDENTITY')

@pytest.mark.parametrize('ident',['bad','original:01:2','original:0:1','original:1:4294967296','original:1:٢'])
def test_bad_original_reference_even_if_unresolved(ident):
    check_error(seed(make(),publics=[{'id':'p','symbol':ref('original_symbols',ident)}]),'PHYSICAL_SYMBOL_IDENTITY')

def test_alias_geometry_and_cycles():
    m=seed(make(),recovered_symbols=[recovered()],aliases=[{'id':'same','target_id':ref('recovered_symbols','same'),'raw_value':0x1001,'size':4}])
    assert m.check_contracts(require_resolved=True)==[]
    seed(m,aliases=[{'id':'bad','target_id':ref('aliases','same'),'raw_value':0x1001,'size':8}])
    check_error(m,'ALIAS_TARGET_GEOMETRY')
    m=seed(make(),aliases=[{'id':k,'target_id':ref('aliases',v),'raw_value':0x1001,'size':4} for k,v in [('a','b'),('b','a')]])
    check_error(m,'ALIAS_CYCLE')

def test_bad_entry_overlay():
    m=seed(make(),entry_identities=[{'symbol_id':'same','symbol_ref':ref('original_symbols','original:1:42')}])
    check_error(m,'ENTRY_OVERLAY_IDENTITY')

def test_reference_contracts_without_feature_selection():
    row={'id':'t','kind':'const','target':ref('types','u')}
    assert seed(make(),types=[row,{'id':'u'}]).check_contracts(require_resolved=True)==[]
    assert seed(make(),types=[{'id':'c','encoding':'signed_char'}]).check_contracts(require_resolved=True)==[]
    rows={'types':[{'id':'t','state':FORWARD}], 'functions':[{'id':'f','owner':ref('types','t'),'method':{}}]}
    assert seed(make(),**rows).check_contracts(require_resolved=True)==[]

@pytest.mark.parametrize('state,removed',[(HOLD,set()),(FORWARD,{'hold_reason'}),(COMPLETE,{'hold_reason','forward_kind_evidence'})])
def test_partition_roundtrip(state,removed):
    row={'id':'t','state':state,'hold_reason':'earlier gap','forward_kind_evidence':['declaration'],'evidence':['a','b'],'fields':[{'type':ref('types','t')}]}
    original=copy.deepcopy(row)
    candidate, provenance=partition_row('types',row)
    assert set(provenance)==removed and not set(candidate)&set(provenance)
    assert {**candidate,**provenance}==row==original
    candidate['fields'][0]['type']['id']='other'
    assert row==original

@pytest.mark.parametrize('row,feature', [
    ({'id':'t','kind':'subroutine'},'callables'),
    ({'id':'t','kind':'volatile'},'extended_types'),
    ({'id':'t','enum_class':False},'exact_enums'),
    ({'id':'t','state':FORWARD,'forward_kind_evidence':['source']},'verified_forward_kinds'),
    ({'id':'t','fields':[{'access':'public'}]},'access_bases'),
    ({'id':'t','fields':[{'bit_size':1}]},'bitfields'),
    ({'id':'t','anonymous':True},'anonymous_aggregates'),
    ({'id':'t','template':{'arguments':[]}},'structured_templates'),
])
def test_feature_shapes_stage_without_gate(row,feature):
    assert seed(make(),types=[row]).check_contracts(require_resolved=True)==[]

def test_refinement_projection_from_actual_model():
    m=make(); a={'id':'t','state':HOLD,'kind':'struct','name':'Node','hold_reason':'incomplete','evidence':['a']}
    seed(m,types=[a]); b=dict(a,state=FORWARD,evidence=['a','b'],forward_kind_evidence=['nominal'])
    for row in (b,dict(b,state=COMPLETE,evidence=['a','b','c'],size=4,fields=[{'type':ref('types','t')}])):
        m.refine([{'family':'types','id':'t','expected_sha256':m.row_digest('types','t'),'row':row}],expected_revision=m.revision())
    old=check_snapshot(m); assert m.check_contracts(require_resolved=True)==[]
    native, provenance=partition_row('types',old['types'][0]); assert provenance=={'hold_reason':'incomplete','forward_kind_evidence':['nominal']}
    assert {**native,**provenance}==old['types'][0] and check_snapshot(m)==old

def test_reference_order_independent():
    a={'id':'a','target':ref('types','z')}; b={'id':'b','element':ref('types','y')}
    m,n=make(),make();seed(m,types=[a,b]);seed(n,types=[b]);seed(n,types=[a])
    assert m.check_contracts()==n.check_contracts() and m.revision()==n.revision()

def test_check_source_drift(tmp_path):
    from test_dwarf_model_prototype import SOURCE
    from workbench._dwarf_model.model import MetadataModel
    path=tmp_path/'source.so';path.write_bytes(SOURCE.read_bytes());m=MetadataModel(path,language='c++')
    path.write_bytes(path.read_bytes()+b'x')
    with pytest.raises(DwarfModelError,match='SOURCE_DRIFT'):m.check_contracts()

def test_no_writer_or_old_admission(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    assert seed(make(),types=[{'id':'t','target':ref('types','t')}]).check_contracts(require_resolved=True)==[]

def test_original_fixture_rows_keep_distinct_physical_identities():
    from workbench.elf import inspect
    from workbench._dwarf_model.contract import original_symbol_reference
    from test_dwarf_model_prototype import SOURCE
    symbols=[s for s in inspect(SOURCE).symbols if s['defined'] and s['kind'] in (1,2)]
    rows=[]
    for s in symbols:
        ident=original_symbol_reference(s['table_section_index'],s['symbol_index'])['id']
        rows.append(dict(id=ident,table_section_index=s['table_section_index'],symbol_index=s['symbol_index'],name=s['name'],kind='function' if s['kind']==2 else 'object',isa=('thumb' if s['thumb'] else 'arm') if s['kind']==2 else 'data',raw_value=s['raw_value'],address=s['code_address'],size=s['size'],section_index=s['section_index']))
    assert len(rows)==12 and len({r['id'] for r in rows})==12
    assert len({(r['name'],r['address']) for r in rows})==6
    m=seed(make(),original_symbols=rows,publics=[{'id':str(i),'symbol':ref('original_symbols',r['id'])} for i,r in enumerate(rows)])
    assert m.check_contracts(require_resolved=True)==[]
