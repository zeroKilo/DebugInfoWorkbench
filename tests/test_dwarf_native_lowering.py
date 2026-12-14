"""Independent physical readback of canonical native lowering."""
from dataclasses import FrozenInstanceError
from pathlib import Path
from struct import pack
import json

import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference
from workbench._dwarf_model.model import MetadataModel
from workbench._dwarf_model.native_lowering import lower_dwarf
from workbench._dwarf_model.refinement import FORWARD, HOLD
from workbench.elf_dwarf_reader import decode_sections
from test_dwarf_type_admission import scalar, row, struct, field, ref, E
from test_dwarf_semantic_admission import model, namespace, placement, fn, contract, method, method_types
from test_dwarf_source_admission import make
from dwarf_canonical_fixtures import catalog as frozen, SOURCE

FIXTURE = Path(__file__).parent / 'fixtures/elf_arm32_virtuals'

def attrs(die):
    return {a['name']:a['value'] for a in die['attributes']}

def decode(result):
    a,i,s,*_ = result.sections
    graph=decode_sections(i,a,s)
    offsets=dict(result.offsets)
    by_offset={d['offset']:d for d in graph['dies']}
    for node in result.plan.nodes:
        d=by_offset[offsets[node.key]]
        assert d['parent_offset']==(offsets[node.parent] if node.parent else None)
    return {k:by_offset[v] for k,v in offsets.items()}, graph['dies']

def children(dies, parent):
    return [d for d in dies if d['parent_offset']==parent['offset']]

def test_direct_lowering_no_legacy_calls():
    s=struct('n',[field('next','p')]); p=row('p','pointer',size=4,target=ref('n'))
    opts=dict(functions=[fn(return_type=ref('p'))])
    a,b=model(s,p,**opts),model(p,s,**opts)
    before=a.snapshot()
    r=lower_dwarf(a)
    assert r==lower_dwarf(b)==lower_dwarf(a) and a.snapshot()==before
    lookup,dies=decode(r)
    assert attrs(lookup['type','p'])['type']==lookup['type','n']['offset']
    assert attrs(children(dies,lookup['type','n'])[0])['type']==lookup['type','p']['offset']
    assert attrs(lookup['function','f'])['type']==lookup['type','p']['offset']
    with pytest.raises(FrozenInstanceError):
        r.sections=()

def test_same_name_domains_and_held():
    m=model(scalar('function:f'), row('h','struct',name='Held') | {'state':HOLD},
            row('forward','struct',name='Forward') | {'state':FORWARD},
            functions=[fn(return_type=ref('function:f'))])
    r=lower_dwarf(m); d,_=decode(r)
    assert ('type','h') not in d
    assert attrs(d['type','forward'])=={'name':'Forward','declaration':True}
    assert attrs(d['function','f'])['type']==d['type','function:f']['offset']

def test_explicit_cu_and_producer():
    d,_=decode(lower_dwarf(model(scalar(),language='c11'),producer='Declared producer'))
    assert attrs(d['cu','root'])=={'language':0x1d,'producer':'Declared producer'}

@pytest.mark.parametrize('bad',['','bad\0text',1])
def test_bad_producer(bad):
    from workbench.errors import DwarfMetadataError
    with pytest.raises(DwarfMetadataError,match='PRODUCER_INVALID'):
        lower_dwarf(model(scalar()),producer=bad)

def test_symbol_only_has_no_debug_sections():
    r=lower_dwarf(MetadataModel(SOURCE,language='c++'))
    assert not r.sections and not r.offsets

def test_arrays_keep_dimension_order():
    r=lower_dwarf(model(scalar(),row('array','array',element=ref('i'),dimensions=[2,3],size=24,index_type=ref('i'))))
    d,all_dies=decode(r)
    subs=children(all_dies,d['type','array'])
    assert [attrs(x)['count'] for x in subs]==[2,3]
    assert all(attrs(x)['type']==d['type','i']['offset'] for x in subs)

@pytest.mark.parametrize('prototype',['fixed','variadic','unprototyped'])
def test_prototype_modes(prototype):
    params=[] if prototype=='unprototyped' else [{'name':'arg','type':ref('i')}]
    d,all_dies=decode(lower_dwarf(model(scalar(),language='c11',functions=[fn(parameters=params)],function_contracts=[contract(prototype=prototype)])))
    f=d['function','f']; a=attrs(f)
    assert ('prototyped' in a)==(prototype!='unprototyped')
    assert [x['tag'] for x in children(all_dies,f)]==({'fixed':['formal_parameter'],'variadic':['formal_parameter','unspecified_parameters'],'unprototyped':[]}[prototype])

def test_variadic_method_decl():
    r=lower_dwarf(model(*method_types(),functions=[method() | {'parameters':[]}],function_contracts=[contract(prototype='variadic')]))
    d,dies=decode(r)
    c=children(dies,d['method_decl','f'])
    assert [x['tag'] for x in c]==['formal_parameter','unspecified_parameters']
    assert attrs(c[0])['artificial'] is True

def test_nested_type_and_namespace():
    m=model(struct('outer',fields=[]),struct('inner',fields=[]),namespaces=[namespace()],type_placements=[placement('outer',reference('namespaces','ns')),placement('inner',ref('outer'),'private')])
    d,_=decode(lower_dwarf(m))
    assert d['type','inner']['parent_offset']==d['type','outer']['offset']
    assert attrs(d['type','inner'])['accessibility']==3
    assert d['type','outer']['parent_offset']==d['namespace','ns']['offset']

@pytest.mark.parametrize('case',['typed_entry','anonymous_struct','anonymous_union','template_signed','template_unsigned','combined'])
def test_experimental_native(case):
    s=frozen("experimental_"+case)
    r=lower_dwarf(make(s,source=SOURCE)); d,dies=decode(r)
    for t in s.get('typed_entry_only',[]):
        f=d['function',t['function_id']]; a=attrs(f)
        assert 'entry_pc' in a and 'high_pc' not in a and 'low_pc' not in a
        assert all('location' not in attrs(p) for p in children(dies,f))
    if ('type','inner') in d:
        inner=d['type','inner']; assert 'name' not in attrs(inner)
        parent=d['type','owner'] if ('type','owner') in d else next(v for k,v in d.items() if attrs(v).get('name')=='DocOwner')
        assert any('name' not in attrs(x) and attrs(x).get('type')==inner['offset'] for x in children(dies,parent))
    if ('type','box') in d:
        args=[x for x in children(dies,d['type','box']) if x['tag'].startswith('template_')]
        assert [x['tag'] for x in args]==['template_type_parameter','template_value_parameter']
        assert attrs(args[1])['const_value']==(4294967295 if case=='template_unsigned' else -1)

@pytest.mark.parametrize('attribute',['low_pc','entry_pc'])
def test_identity_only(attribute):
    result=lower_dwarf(make(frozen('entries_'+attribute),source=SOURCE)); d,_=decode(result)
    for key,die in d.items():
        if key[0]=='entry_recovered':
            a=attrs(die); assert attribute in a and not {'high_pc','type','prototyped'} & a.keys()
    assert 'name' not in attrs(d['cu','root'])

def test_cu_range_bytes():
    s=frozen("ranged")
    result=lower_dwarf(make(s,source=SOURCE)); d,_=decode(result)
    ranges=result.plan.admission.semantics.unit[2]
    assert result.sections[3]==b''.join(pack('<II',a,b) for a,b in ranges)+b'\0'*8
    assert attrs(d['cu','root'])['ranges']==0
    assert attrs(d['cu','root'])['name']=='reconstructed://test'

def test_full_virtual_table_native():
    s=json.loads((FIXTURE/'v10_r06b.json').read_text())
    result=lower_dwarf(make(s,source=FIXTURE/'virtuals.stripped.so')); d,dies=decode(result)
    for n in result.plan.nodes:
        if n.key[0]=='method_def':
            a=attrs(d[n.key]); refs=dict(n.references)
            assert a['specification']==d[refs['specification']]['offset']
            assert a['object_pointer']==d[refs['object_pointer']]['offset']
            assert children(dies,d[n.key])[0]['offset']==a['object_pointer']
    owner=d['type','t_virtual']
    assert attrs(owner)['containing_type']==owner['offset']
    assert any(attrs(x).get('artificial') for x in children(dies,owner) if x['tag']=='member')
    assert any(k[0]=='object' and attrs(v)['location'].startswith('03') for k,v in d.items())

def test_large_bit_offset_uses_leb():
    offset=0x20000000
    m=model(scalar(),struct(size=offset+4,fields=[field(offset=offset,bit_size=1,data_bit_offset=offset*8)]))
    d,dies=decode(lower_dwarf(m))
    a=attrs(children(dies,d['type','s'])[0])
    assert a['data_bit_offset']==0x100000000

def test_model_drift_during_encode(monkeypatch):
    from workbench._dwarf_model.native_lowering import _Lowering
    m=model(scalar())
    original=_Lowering.encode
    def changed(self):
        out=original(self)
        m.add_metadata(m.fragment(types=[scalar('other')]))
        return out
    monkeypatch.setattr(_Lowering,'encode',changed)
    with pytest.raises(DwarfModelError,match='NATIVE_LOWERING_REVISION_DRIFT'):
        lower_dwarf(m)
