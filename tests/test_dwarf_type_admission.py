"""E04B1 canonical type plans: storage, dependency and layout checks."""
from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference
from workbench._dwarf_model.refinement import COMPLETE, FORWARD, HOLD
from workbench._dwarf_model.type_admission import admit_declarations, validate_types
from test_dwarf_model_prototype import make

E = ['Synthetic type contract; not a claim about original program layout.']

def ref(k):
    return reference('types', k)

def row(ident, kind, **fields):
    return dict(id=ident, kind=kind, state=COMPLETE, evidence=E, **fields)

def scalar(ident='i', **fields):
    return row(ident, 'base', **(dict(name=ident, encoding='signed', size=4) | fields))

def field(name='member', ident='i', offset=0, **extra):
    return dict(name=name, type=ref(ident), offset=offset, evidence=E, **extra)

def struct(ident='s', fields=None, **extra):
    return row(ident, 'struct', **(dict(name=ident, size=4, layout_evidence='SOURCE_VERIFIED', fields=[field()] if fields is None else fields) | extra))

def model(*rows):
    m = make()
    m.add_metadata(m.fragment(units=[{'id':'cu','name':'unit'}], types=list(rows)))
    return m

def reject(rows, code):
    m = model(*rows)
    before = m.snapshot()
    with pytest.raises(DwarfModelError, match=code):
        admit_declarations(m)
    assert m.snapshot() == before

def test_recursive_nominal_pointer_and_order(monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    s = struct(fields=[field('next', 'p')])
    p = row('p', 'pointer', size=4, target=ref('s'))
    a, b = model(s,p), model(p,s)
    plan = admit_declarations(a)
    assert plan == admit_declarations(b) == admit_declarations(a)
    assert plan.types.order == ('p','s')
    assert plan.symbols.revision == plan.types.revision == a.revision()
    with pytest.raises(FrozenInstanceError):
        plan.types.order = ()

def test_forward_pointer_and_void_wrapper():
    f = dict(row('f','class',name='Forward'),state=FORWARD)
    h = dict(row('h','class'),state=HOLD)
    p = row('p','pointer',size=4,target=ref('f'))
    v = row('v','typedef',name='Void',target=None)
    m = model(f,h,p,v)
    plan = admit_declarations(m).types
    assert plan.forwards == ('f',) and plan.held == ('h',)
    assert dict(plan.sizes) == {'p':4,'v':None}

def test_tampered_snapshot():
    s = model(scalar()).snapshot()
    s['types'][0]['size'] = 1
    with pytest.raises(DwarfModelError, match='SNAPSHOT_DIGEST'):
        validate_types(s)

@pytest.mark.parametrize('bad,code', [
    (dict(size=True), 'SIZE'), (dict(size=0), 'SIZE'), (dict(encoding='float',size=1), 'BASE_ENCODING_SIZE'),
    (dict(encoding=[]), 'BASE_ENCODING_SIZE'), (dict(name=''), 'NAME'), (dict(name='bad\nname'), 'NAME'),
    (dict(evidence=[]), 'EVIDENCE'), (dict(extra=1), 'FIELDS'), (dict(state='invalid'), 'STATE')])
def test_scalar_rejection(bad,code):
    reject([scalar() | bad], 'TYPE_ADMISSION_'+code)

@pytest.mark.parametrize('kind', ['pointer','reference','rvalue_reference'])
def test_indirect_size(kind):
    reject([scalar(),row('p',kind,size=8,target=ref('i'))], 'INDIRECT_SIZE')

@pytest.mark.parametrize('rows,code', [
    ([struct(fields=[field(ident='s')])], 'BY_VALUE_CYCLE'),
    ([struct('a',[field(ident='b')]),struct('b',[field(ident='a')])], 'BY_VALUE_CYCLE'),
    ([row('p','pointer',size=4,target=ref('p'))], 'UNANCHORED_CYCLE'),
    ([row('a','typedef',name='A',size=4,target=ref('b')),row('b','pointer',size=4,target=ref('a'))], 'UNANCHORED_CYCLE'),
    ([row('f','struct',name='F') | {'state':FORWARD},struct(fields=[field(ident='f')])], 'INCOMPLETE_STORAGE'),
    ([row('f','struct') | {'state':HOLD},row('p','pointer',size=4,target=ref('f'))], 'TARGET_UNAVAILABLE'),
    ([scalar(),row('w','const',size=8,target=ref('i'))], 'WRAPPER_SIZE'),
    ([scalar(),row('w','restrict',size=4,target=ref('i'))], 'RESTRICT_TARGET'),
    ([row('p','reference',size=4,target=None)], 'REFERENCE_REQUIRED'),
    ([row('f','struct',name='F',size=4) | {'state':FORWARD}], 'FORWARD_PAYLOAD'),
    ([row('p','pointer',size=4)], 'REFERENCE_REQUIRED'),
])
def test_graph_rejection(rows,code):
    reject(rows, code)

@pytest.mark.parametrize('value', [-129,128,True])
def test_enum_range(value):
    en = row('enum','enum',name='E',size=1,underlying=ref('i'),enumerators=[{'name':'X','value':value}])
    reject([scalar(size=1),en], 'ENUM_VALUE')

def test_enum_and_array():
    en = row('enum','enum',name='E',size=1,underlying=ref('i'),enumerators=[{'name':'X','value':-128},{'name':'Y','value':127}])
    a = row('a','array',size=6,dimensions=[2,3],element=ref('enum'),index_type=ref('i'))
    assert dict(admit_declarations(model(a,en,scalar(size=1))).types.sizes)['a'] == 6

@pytest.mark.parametrize('change,code', [(dict(dimensions=[2,0]),'ARRAY_DIMENSIONS'),(dict(size=12),'ARRAY_SIZE'),
    (dict(count=2),'ARRAY_DIMENSIONS'),(dict(dimensions=[129],size=129),'ARRAY_INDEX_RANGE')])
def test_array_rejection(change,code):
    a = row('a','array',size=4,dimensions=[2,2],element=ref('i'),index_type=ref('i'))
    reject([scalar(size=1),a | change],code)

@pytest.mark.parametrize('change,code', [
    (dict(fields=[field(offset=1)]),'MEMBER_BOUNDS'),
    (dict(fields=[field('a'),field('b')]),'LAYOUT_OVERLAP'),
    (dict(fields=[field('a'),field('a',offset=4)],size=8),'MEMBER_NAME'),
    (dict(fields=[field(access=[])]),'MEMBER_CONTRACT'),
    (dict(layout_evidence='unverified'),'LAYOUT_EVIDENCE'),
    (dict(fields=[field(bit_size=33,data_bit_offset=0)]),'BITFIELD_CONTRACT'),
    (dict(fields=[field(bit_size=2,data_bit_offset=0),field('b',bit_size=2,data_bit_offset=1)]),'LAYOUT_OVERLAP'),
    (dict(fields=[field(bit_size=1,data_bit_offset=8,packed_bitfield=True)]),'BITFIELD_PACKED_OFFSET'),
    (dict(fields=[field()],vfptr={'offset':0,'size':4,'evidence':E}),'LAYOUT_OVERLAP'),
    (dict(fields=[field()],vfptr={'offset':2,'size':4,'evidence':E}),'VFPTR_GEOMETRY'),
])
def test_layout_rejection(change,code):
    reject([scalar(),struct() | change],code)

def test_packed_bits_and_union():
    packed = struct('packed',[field('a',offset=0,bit_size=5,data_bit_offset=0,packed_bitfield=True),
                              field('b',offset=0,bit_size=7,data_bit_offset=5,packed_bitfield=True)])
    overlay = struct('u',[field('a'),field('b')]) | {'kind':'union'}
    plan = admit_declarations(model(scalar(),packed,overlay))
    assert dict(plan.types.sizes)['u'] == 4
    reject([scalar(),overlay | {'fields':[field(offset=1)],'size':8}],'MEMBER_BOUNDS')

def test_explicit_base_tail_reuse():
    base = struct('base',[field()],size=8)
    entry = dict(type=ref('base'),offset=0,access='public',virtual=False,evidence=E,
                 overlap_layout={'kind':'tail_padding','occupied_size':4,'evidence':E})
    derived = struct('derived',[field(offset=4)],size=8,bases=[entry])
    assert dict(admit_declarations(model(scalar(),base,derived)).types.sizes)['derived'] == 8
    wrong = deepcopy(derived)
    wrong['bases'][0]['overlap_layout']['occupied_size'] = 3
    reject([scalar(),base,wrong], 'BASE_OVERLAP_GEOMETRY')

def test_template_bounds_and_identity():
    t = struct('box',[]) | {'template':{'arguments':[{'kind':'value','name':'N','value':127,'type':ref('i'),'evidence':E}],'evidence':E}}
    assert admit_declarations(model(scalar(size=1),t)).types.order
    bad = deepcopy(t)
    bad['template']['arguments'][0]['value'] = 128
    reject([scalar(size=1),bad],'TEMPLATE_VALUE_RANGE')

@pytest.mark.parametrize('length',[2048,10000])
def test_deep_transparent_chain(length):
    rows = [scalar()]
    for i in range(length):
        rows.append(row(f'w{i}','typedef',name=f'W{i}',size=4,target=ref(rows[-1]['id'])))
    plan = admit_declarations(model(*reversed(rows))).types
    assert len(plan.order) == length + 1 and plan.order[-1] == f'w{length-1}'

def test_duplicate_sealed_type_ids():
    from hashlib import sha256
    from workbench.metadata_primitives import canonical_utf8
    s = model(scalar()).snapshot()
    s['types'].append(deepcopy(s['types'][0]))
    s['manifest']['payload_sha256'] = sha256(canonical_utf8({k:v for k,v in s.items() if k != 'manifest'})).hexdigest()
    with pytest.raises(DwarfModelError, match='DUPLICATE_ID'):
        validate_types(s)

def test_callable_pointer():
    callable_type = row('fn','subroutine',return_type=ref('i'),parameters=[ref('i')],variadic=True)
    ptr = row('p','pointer',size=4,target=ref('fn'))
    plan = admit_declarations(model(scalar(),callable_type,ptr)).types
    assert dict(plan.sizes) == {'fn':None,'i':4,'p':4}

def test_array_signature_rejected():
    a = row('a','array',size=4,count=1,element=ref('i'))
    f = row('f','subroutine',return_type=None,parameters=[ref('a')],variadic=False)
    reject([scalar(),a,f],'SIGNATURE_TYPE')

def test_variadic_requires_fixed_parameter():
    reject([row('f','subroutine',return_type=None,parameters=[],variadic=True)],'CALLABLE')

def test_nominal_recursion_via_array_rejected():
    a = row('a','array',size=4,count=1,element=ref('s'))
    reject([a,struct(fields=[field(ident='a')])],'BY_VALUE_CYCLE')
