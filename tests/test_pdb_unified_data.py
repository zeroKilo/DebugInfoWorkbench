"""Flat storage and typed-address contract controls; no new native generation."""
from pdb_base_fixture import extension_model, frozen_reports, json_value
from pdb_base_fixture import extension_model, x86_model
import hashlib

import pytest
from workbench._pdb_model.model import _encode
from workbench._pdb_model.validate_extensions import validate_extensions
from workbench.errors import PdbError
from test_pdb_unified_extensions import flat, check
from test_pdb_model_prototype import fragment

def pin(row):
    return hashlib.sha256(_encode(row)).hexdigest()

@pytest.mark.parametrize('name', ['data_v1','data_v2','typed','combined'])
def test_data_equivalence(name):
    old = frozen_reports()['reports'][name]['data']
    result = validate_extensions(extension_model(name))
    assert json_value(result['data']['rows']) == old['rows']
    assert json_value(result['data']['statics']) == old['statics']
    assert result['data']['root_count'] == 1
    assert not result['authorizes_native_output']
    if name in ('typed','combined'):
        item = result['typed_addresses']['InitBytes']
        assert item['native_typed_hold'] == 'UNKNOWN_LINKAGE_NO_QUALIFIED_NATIVE_CARRIER'
        assert json_value(item['address']) == old['rows']['InitBytes']['address']

@pytest.mark.parametrize('change,reason', [
    ({'type':{'builtin':'uint64'}}, 'UNKNOWN_LINKAGE_HELD'),
    ({'module_id':'mod'}, 'UNKNOWN_LINKAGE_HELD'),
    ({'static_member_id':'missing'}, 'UNKNOWN_LINKAGE_HELD'),
    ({'linkage':'external'}, 'LINKAGE_OR_MODULE'),
    ({'scope':{'kind':'file','name':None}}, 'SCOPE_NAME'),
    ({'scope':{'kind':'global','name':'A'}}, 'SCOPE_NAME'),
    ({'scope':{'kind':'function','name':'A'}}, 'SCOPE_HELD'),
    ({'name':'A::x'}, 'SCOPE_NAME'),
    ({'name':'x'*513}, 'NAME_BUDGET'),
    ({'rva':True}, 'INTEGER'),
    ({'extent':0}, 'INTEGER'),
    ({'extent':0xffffffff}, 'RANGE_OVERFLOW'),
    ({'evidence':[]}, 'EVIDENCE'),
    ({'storage_id':''}, 'STRING'),
    ({'alias_of':'missing'}, 'ALIAS_RELATIONSHIP'),
])
def test_object_rejection(change, reason):
    data = flat('data_v2')
    data['data_symbols'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def typed_native():
    data = flat('data_v1')
    data['data_symbols'][0]['type'] = {'builtin':'uint64'}
    return data

@pytest.mark.parametrize('expr,reason', [({'builtin':'uint32'},'EXTENT_MISMATCH'),
    ({'reference':{'builtin':'uint64'}},'REFERENCE_OBJECT_HELD'),
    ({'builtin':'void'},'VOID'), ({'identity':'unknown'},'UNKNOWN_IDENTITY')])
def test_storage_expression(expr, reason):
    data = typed_native()
    data['data_symbols'][0]['type'] = expr
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_static_and_alias():
    data = typed_native()
    root = data['data_symbols'][0]
    root.update(name='ExampleRecord::total', linkage='external', scope={'kind':'class','name':'ExampleRecord'}, static_member_id='static_total')
    data['static_members'] = [dict(id='static_total',owner_id='Record',name='total',type=root['type'],extent=8,access='public',evidence=['hypothetical static declaration'])]
    alias = {k:v for k,v in root.items() if k != 'static_member_id'}
    alias.update(id='alias', name='total_alias', scope={'kind':'global','name':None}, type=None, alias_of=root['id'])
    data['data_symbols'].append(alias)
    report = check(data)['data']
    assert report['root_count'] == report['alias_count'] == report['static_definition_count'] == 1
    assert report['rows']['alias']['address'] == report['rows'][root['id']]['address']
    assert report['statics']['static_total']['extent'] == 8
    for change, reason in [({'name':'value'},'STATIC_NAME_COLLISION'),({'owner_id':'missing'},'STATIC_OWNER_INCOMPLETE'),({'extent':4},'STATIC_EXTENT_MISMATCH'),({'access':'unknown'},'STATIC_ACCESS')]:
        decl = data['static_members'][0]; previous = dict(decl); decl.update(change)
        with pytest.raises(PdbError, match=reason):
            check(data)
        decl.clear(); decl.update(previous)
    root.pop('static_member_id')
    with pytest.raises(PdbError, match='STATIC_DEFINITION_LINK_REQUIRED'):
        check(data)

@pytest.mark.parametrize('change,reason',[({'alias_of':None},'DUPLICATE_STORAGE_ID'),
    ({'rva':8193,'extent':4},'ALIAS_RELATIONSHIP'),({'extent':4},'ALIAS_RELATIONSHIP'),
    ({'type':{'builtin':'uint64'}},'ALIAS_MUST_BE_NAMED_ONLY'),
    ({'linkage':'external'},'ALIAS_LINKAGE_MISMATCH')])
def test_alias_rejection(change, reason):
    data = typed_native()
    root = data['data_symbols'][0]
    alias = dict(root,id='alias',name='alias',type=None,alias_of=root['id'])
    if change.get('linkage') == 'external':
        alias['scope'] = {'kind':'global','name':None}
    alias.update(change)
    data['data_symbols'].append(alias)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_overlap_and_section_controls():
    data = flat('data_v2')
    root = data['data_symbols'][0]
    other = dict(root,id='other',storage_id='other',name='other',rva=root['rva']+1,extent=4)
    data['data_symbols'].append(other)
    with pytest.raises(PdbError, match='OVERLAPPING_OBJECTS'):
        check(data)
    data['data_symbols'].pop()
    data['data_sections'].clear()
    with pytest.raises(PdbError, match='SECTION_NOT_ADMITTED'):
        check(data)

def test_namespace_scope():
    data = typed_native()
    root = data['data_symbols'][0]
    root.update(name="Example::`anonymous namespace'::item",scope={'kind':'namespace','name':"Example::`anonymous namespace'"})
    assert check(data)['data']['root_count'] == 1
    root['linkage'] = 'external'
    with pytest.raises(PdbError, match='ANONYMOUS_NAMESPACE_EXTERNAL'):
        check(data)

@pytest.mark.parametrize('change,reason',[({'row_sha256':'0'*64},'ROW_PIN_DRIFT'),
    ({'identity_kind':'original'},'NEUTRAL_ROOT_REQUIRED'),
    ({'type':{'builtin':'uint32'}},'EXTENT_MISMATCH'),
    ({'type':{'reference':{'builtin':'uint64'}}},'REFERENCE_OBJECT_HELD'),
    ({'evidence':['same','same']},'DUPLICATE_EVIDENCE'),({'id':'missing'},'IDENTITY')])
def test_typed_address_rejection(change, reason):
    data = flat('typed')
    data['typed_addresses'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_typed_address_no_inferred_linkage():
    data = flat('typed')
    row = data['data_symbols'][0]
    row.update(linkage='external',module_id='mod')
    data['typed_addresses'][0]['row_sha256'] = pin(row)
    with pytest.raises(PdbError, match='NEUTRAL_ROOT_REQUIRED'):
        check(data)

def test_data_callable_edges():
    data = typed_native()
    root = data['data_symbols'][0]
    root['type'] = {'pointer':{'callable':'DataCallback'}}
    data['callable_types'] = [dict(id='DataCallback',return_type={'builtin':'uint32'},parameters=[],calling_convention='near_c',pointer_width=8,evidence=['hypothetical callable declaration'])]
    result = check(data)['data']
    assert result['callable_users']['DataCallback'] == [root['id']]
    assert result['rows'][root['id']]['extent'] == 8

def test_public_collision():
    data = flat('data_v2')
    row = data['data_symbols'][0]
    public = dict(id='collision',name='other_label',rva=row['rva']+1,flags=0,evidence=['hypothetical public'])
    data['publics'].append(public)
    with pytest.raises(PdbError, match='LEGACY_PUBLIC_STORAGE_COLLISION'):
        check(data)
    public.update(name=row['name'],rva=data['functions'][0]['rva'])
    with pytest.raises(PdbError, match='LEGACY_PUBLIC_NAME_COLLISION'):
        check(data)

def test_directory_and_point_geometry():
    data = flat('data_v2')
    row = data['data_symbols'][0]
    row['extent'] = None
    loc = check(data)['data']['rows'][row['id']]['address']
    assert not loc['extent_known'] and loc['file_bytes'] is None
    row['extent'] = 9
    with pytest.raises(PdbError, match='DIRECTORY_OVERLAP'):
        check(data)

def test_x86_extension_boundaries():
    model = x86_model('witness')
    dll = model._source
    model.add_metadata(fragment(model,data_sections=[{'segment':1,'evidence':['control']}]))
    with pytest.raises(PdbError, match='X86_DATA_UNQUALIFIED'):
        validate_extensions(model)
    model = x86_model()
    model.add_metadata(fragment(model,abi_functions=[{'id':model.snapshot()['functions'][0]['id']}]))
    with pytest.raises(PdbError, match='X86_ABI_UNQUALIFIED'):
        validate_extensions(model)
