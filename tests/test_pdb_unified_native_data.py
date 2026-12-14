"""Unified type and scoped data record allocation, before stream assembly."""
from dataclasses import replace
import struct
import pytest
from workbench._pdb_model.allocate_data import allocate_data, S_PUB32, S_LDATA32, S_GDATA32
from workbench._pdb_model.allocate_types import allocate_types
from workbench._pdb_model.admission import prepare_admission
from workbench._pdb_model.model import _encode
from workbench.errors import PdbError
from test_pdb_unified_data import typed_native
from test_pdb_unified_extensions import flat
from test_pdb_unified_admission import stage
from test_pdb_unified_allocation import members, records


def plans(data):
    model = stage(data)
    admission = prepare_admission(model)
    types = allocate_types(model,admission)
    result = allocate_data(model,admission,types)
    assert result == allocate_data(model,admission,types)
    for ident, raw in result.global_records:
        row = result.report['rows'][ident]
        length,kind,idx,offset,segment = struct.unpack_from('<HHIIH',raw)
        assert length+2 == len(raw) and len(raw)%4 == 0
        assert (kind,idx,offset,segment) == (row['record_kind'],row['type_index'] or 0,row['address']['offset'],row['address']['segment'])
        assert raw[14:].split(b'\0')[0].decode() == row['name']
    assert not result.report['authorizes_native_output']
    return model,admission,types,result

@pytest.mark.parametrize('name',['data_v1','data_v2','typed','combined'])
def test_neutral_records(name):
    _,_,types,result = plans(flat(name))
    assert len(result.global_records) == 1 and not result.module_records
    assert not types.report['data_type_indices']
    assert result.report['rows']['InitBytes']['record_kind'] == S_PUB32
    if name in ('typed','combined'):
        assert result.report['rows']['InitBytes']['native_typed_hold'] == 'UNKNOWN_LINKAGE_NO_QUALIFIED_NATIVE_CARRIER'
        assert result.report['native_neutral_companion_count'] == 0

@pytest.mark.parametrize('linkage,kind',[('internal',S_LDATA32),('external',S_GDATA32)])
def test_typed_records(linkage,kind):
    data = typed_native()
    row = data['data_symbols'][0]
    row['linkage'] = linkage
    if linkage == 'external':
        row['scope'] = {'kind':'global','name':None}
    _,_,types,result = plans(data)
    assert types.report['data_type_indices'][row['id']] == 0x77
    assert result.report['rows'][row['id']]['record_kind'] == kind
    assert bool(result.module_records) == (linkage == 'internal')
    if linkage == 'internal':
        assert result.module_records == ((row['module_id'],result.global_records),)

def static_data():
    data = typed_native()
    root = data['data_symbols'][0]
    root.update(name='ExampleRecord::total', linkage='external', scope={'kind':'class','name':'ExampleRecord'}, static_member_id='static_total')
    data['static_members'] = [dict(id='static_total',owner_id='Record',name='total',type=root['type'],extent=8,access='public',evidence=['hypothetical static declaration'])]
    alias = {k:v for k,v in root.items() if k != 'static_member_id'}
    alias.update(id='alias',name='total_alias',scope={'kind':'global','name':None},type=None,alias_of=root['id'])
    data['data_symbols'].append(alias)
    return data

def test_static_and_alias():
    _,_,types,result = plans(static_data())
    field = next(m for m in members(types,'Record') if m.kind == 0x150e)
    decl = result.report['statics']['static_total']
    assert (field.name,field.type_index,field.offset,field.attributes) == ('total',decl['type_index'],None,3)
    assert result.report['rows']['alias']['record_kind'] == S_PUB32
    assert result.report['rows']['InitBytes']['type_index'] == field.type_index
    assert len(result.global_records) == 2

def test_callable_data():
    data = typed_native()
    data['data_symbols'][0]['type'] = {'pointer':{'callable':'DataCallback'}}
    data['callable_types'] = [dict(id='DataCallback',return_type={'builtin':'uint32'},parameters=[],calling_convention='near_c',pointer_width=8,evidence=['hypothetical callable declaration'])]
    _,_,types,result = plans(data)
    idx = result.report['rows']['InitBytes']['type_index']
    assert struct.unpack_from('<II',records(types)[idx].payload) == (types.report['callables']['DataCallback']['type_index'],0x1000c)

def test_pin_rejection():
    model,admission,types,_ = plans(typed_native())
    bad = types.report
    bad['data_type_indices'].clear()
    with pytest.raises(PdbError,match='TPI_PIN'):
        allocate_data(model,admission,replace(types,_report=_encode(bad)))
    with pytest.raises(PdbError,match='TPI_PIN'):
        allocate_data(model,admission,replace(types,tpi_bytes=types.tpi_bytes+b'x'))

@pytest.mark.parametrize('field',['signatures','data_type_indices','static_declarations'])
def test_shared_crosswalk_rejects_missing_identity(field):
    from workbench._pdb_model.allocate_items import allocate_items
    model,admission,types,_ = plans(static_data())
    bad = types.report
    assert bad[field]
    bad[field].clear()
    stale = replace(types,_report=_encode(bad))
    with pytest.raises(PdbError,match='PDB_ITEM_ALLOCATION_TPI_PIN'):
        allocate_items(model,admission,stale,hash_stream_index=13)
    with pytest.raises(PdbError,match='PDB_DATA_ALLOCATION_TPI_PIN'):
        allocate_data(model,admission,stale)
