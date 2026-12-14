"""Native IPI and name-only locals from the shared admitted type crosswalk."""
from pdb_base_fixture import extension_model, x86_model
from dataclasses import replace
import struct
import pytest
from workbench._pdb_model.allocate_items import allocate_items, LF_FUNC_ID, LF_MFUNC_ID, LF_STRING_ID, S_LOCAL
from workbench._pdb_model.allocate_types import allocate_types
from workbench._pdb_model.admission import prepare_admission
from workbench._pdb_model.model import MetadataModel, _encode
from workbench import indexed_tpi
from workbench.errors import PdbError
from pdb_base_fixture import NAMES, SOURCE
from test_pdb_unified_extensions import flat
from test_pdb_unified_admission import stage
from test_pdb_model_prototype import fragment


def plans(model):
    admission = prepare_admission(model)
    types = allocate_types(model,admission)
    items = allocate_items(model,admission,types,hash_stream_index=13)
    assert items == allocate_items(model,admission,types,hash_stream_index=13)
    report = items.report
    assert report['revision'] == model.revision() and not report['authorizes_native_output']
    assert report['tpi_sha256'] == types.report['tpi_sha256']
    if report['record_count']:
        rows = indexed_tpi.inspect(items.ipi_bytes,items.hash_bytes)['records']
        for scope, idx in report['scope_indices'].items():
            raw = rows[idx-0x1000]
            assert struct.unpack_from('<HI',raw,2) == (LF_STRING_ID,0)
            assert raw[8:].split(b'\0')[0].decode() == scope
        for fid, item in report['items'].items():
            raw = rows[item['item_index']-0x1000]
            assert struct.unpack_from('<HII',raw,2) == (item['leaf'],item['parent_index'],types.report['signatures'][fid]['type_index'])
            assert raw[12:].split(b'\0')[0].decode() == item['name']
    else:
        assert len(items.ipi_bytes) == 56 and items.hash_bytes == b''
    for fid, blob in items.parameter_records:
        pos = 0
        for row in report['parameters'][fid]:
            length, kind, idx, flags = struct.unpack_from('<HHIH',blob,pos)
            assert (kind,idx,flags) == (S_LOCAL,types.report['signatures'][fid]['argument_indices'][row['index']],1)
            assert row['record_offset'] == pos
            assert blob[pos+10:pos+length+2].split(b'\0')[0].decode() == row['name']
            pos += length+2
        assert pos == len(blob)
    return admission,types,items

@pytest.mark.parametrize('name',NAMES)
def test_extension_items(name):
    model = extension_model(name)
    admission,_,items = plans(model)
    assert set(items.report['items']) == set(admission.report['ipi']['items'])
    assert items.report['holds'] == admission.report['ipi']['holds']
    assert items.report['parameter_count'] == admission.report['parameters']['count']

@pytest.mark.parametrize('fixture',['witness','rich_witness'])
def test_x86_items(fixture):
    model = x86_model(fixture)
    _,_,items = plans(model)
    if fixture == 'rich_witness':
        assert len(items.report['items']) == 2 and len(items.report['holds']) == 1
        assert all(r['leaf'] == LF_MFUNC_ID for r in items.report['items'].values())
    else:
        assert items.report['parameter_count'] == 1

def test_namespaces_and_order():
    data = flat('parameters')
    for row in data['ipi_items']:
        if row['kind'] == 'free':
            row['scope'] = 'Outer::Inner'
    model = stage(data)
    _,_,items = plans(model)
    assert items.report['scope_indices'] == {'Outer::Inner':0x1000}
    assert all(r['parent_index'] == 0x1000 for r in items.report['items'].values() if r['leaf'] == LF_FUNC_ID)
    _,_,reordered = plans(stage({k:list(reversed(v)) for k,v in reversed(list(data.items()))}))
    assert items == reordered

def test_empty_and_report_isolation():
    _,_,items = plans(MetadataModel(SOURCE))
    assert not items.report['items'] and not items.parameter_records
    assert items.report['hash_stream_index'] is None
    items.report['holds']['fake'] = 1
    assert not items.report['holds']

@pytest.mark.parametrize('index',[0,4,65535,True])
def test_hash_role_rejection(index):
    model = stage(flat('ipi_v1'))
    admission,types,_ = plans(model)
    with pytest.raises(PdbError,match='HASH_STREAM_INDEX'):
        allocate_items(model,admission,types,hash_stream_index=index)

def test_pin_rejection():
    model = stage(flat('parameters'))
    admission,types,_ = plans(model)
    with pytest.raises(PdbError,match='TPI_PIN'):
        allocate_items(model,admission,replace(types,tpi_bytes=types.tpi_bytes+b'x'),hash_stream_index=13)
    bad = types.report
    bad['revision'] = '0'*64
    with pytest.raises(PdbError,match='TPI_PIN'):
        allocate_items(model,admission,replace(types,_report=_encode(bad)),hash_stream_index=13)
    model.add_metadata(fragment(model,types=[{'id':'Other','name':'Other','kind':'struct','decision':'EMIT_TRUE_EMPTY_FORWARD','size':None,'fields':[],'evidence':['control']}]))
    with pytest.raises(PdbError,match='STALE_ADMISSION'):
        allocate_items(model,admission,types,hash_stream_index=13)
