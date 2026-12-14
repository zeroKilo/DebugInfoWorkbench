"""Shared signature records: compare native semantic graphs, not index numbers."""
from pdb_base_fixture import feature_model, extension_model, x86_model
import copy
import struct
import pytest
from workbench import codeview as cv, procedures as proc
from test_pdb_unified_allocation import allocate, records, members, named
from test_pdb_unified_admission import stage
from test_pdb_unified_symbols import method_data, flat
from test_pdb_unified_extensions import flat as extension_flat
from pdb_base_fixture import NAMES
from test_pdb_unified_abi import assertion


@pytest.mark.parametrize('name',NAMES)
def test_extension_signatures(name):
    model = extension_model(name)
    result = allocate(model)
    for fid,item in result.report['signatures'].items():
        assert item['type_index'] in records(result)
    if name == 'ipi_v3':
        sig = result.report['signatures']['Main']
        assert sig['leaf'] == proc.LF_MFUNCTION and sig['receiver_index'] == 0
        assert named(result,'Forward').forward and sig['owner_index'] == named(result,'Forward').index

def overloaded_data():
    data = method_data(10)
    first = data['functions'][0]
    first['parameters'] = [{'builtin':'uint32'}]
    second = copy.deepcopy(first)
    second.update(id='Second',name='second',rva=first['rva']+first['length'],length=1)
    second['method']['this_const'] = False
    second['method']['declaration'].update(method_kind='pure_introducing_virtual',vftable_offset_bytes=8,access='protected')
    data['functions'].append(second)
    return data

def test_overload_methodlist_and_shared_arguments():
    data = overloaded_data()
    model = stage(data)
    result = allocate(model)
    signatures = result.report['signatures']
    assert signatures['Main']['arglist_index'] == signatures['Second']['arglist_index']
    assert signatures['Main']['type_index'] != signatures['Second']['type_index']
    method, = [m for m in members(result,'Virtual') if m.kind == cv.LF_METHOD]
    rows = cv.parse_methodlist(records(result)[method.type_index].payload)
    assert method.details['overload_count'] == 2
    assert {r['attributes'] for r in rows} == {19,26}
    assert {r['vftable_offset_bytes'] for r in rows} == {0,8}
    assert {r['signature_index'] for r in rows} == {s['type_index'] for s in signatures.values()}
    data['functions'].reverse()
    assert result == allocate(stage(data))

def test_signature_deduplication():
    data = flat()
    first = data['functions'][0]
    data['functions'].append(dict(first,id='Second',name='second',rva=first['rva']+first['length'],length=1))
    result = allocate(stage(data))
    assert result.report['signatures']['Main'] == result.report['signatures']['Second']
    assert sum(r.kind == proc.LF_PROCEDURE for r in records(result).values()) == 1
    assert sum(r.kind == proc.LF_ARGLIST for r in records(result).values()) == 1

def abi_data(option):
    data = extension_flat('abi')
    main = next(r for r in data['functions'] if r['id'] == 'Main')
    if option == 1:
        main['return_type'] = {'identity':'Record'}
    else:
        main.update(name='ExampleRecord::ExampleRecord',return_type={'builtin':'void'},
                    method={'owner_identity':'Record','is_static':False,'this_const':False,'this_adjust':0,'calling_convention':'near_c'})
        item = next(r for r in data['ipi_items'] if r['function_id'] == 'Main')
        item.update(kind='instance',name='ExampleRecord',owner_identity='Record')
    data['abi_functions'] = [assertion(main,'function_options',option)]
    data['abi_types'] = [assertion(data['types'][0],'udt_properties',2)]
    return data

@pytest.mark.parametrize('option',[1,2])
def test_nonzero_abi_bits(option):
    result = allocate(stage(abi_data(option)))
    sig = result.report['signatures']['Main']
    assert sig['function_options'] == option
    raw = records(result)[sig['type_index']].payload
    assert raw[13 if option == 2 else 5] == option
    assert struct.unpack_from('<H',named(result,'Record').payload,2)[0] == 2

def test_variadic_sentinel():
    model = feature_model(17)
    result = allocate(model)
    sig = result.report['signatures']['Main']
    assert sig['variadic'] and len(sig['argument_indices']) == 1
    assert struct.unpack('<III',records(result)[sig['arglist_index']].payload) == (2,sig['argument_indices'][0],0)

@pytest.mark.parametrize('convention,code',[('stdcall',7),('fastcall',4)])
def test_x86_calling_convention_encoding(convention, code):
    model = x86_model('witness')
    source = model._source
    data = {k:v for k,v in model.snapshot().items() if isinstance(v,list)}
    data.pop('parameter_names',None)
    data.pop('parameter_sources',None)
    data['functions'][0]['calling_convention'] = convention
    data['functions'][0]['signature_evidence'] = ['hypothetical calling convention control']
    plan = allocate(stage(data,source))
    sig = plan.report['signatures']['add_one']
    assert struct.unpack('<IBBHI',records(plan)[sig['type_index']].payload)[1] == code

def test_static_base_owner_is_preserved_in_native_signature():
    data = method_data()
    row = data['functions'][0]
    row['method'].update(is_static=True,this_const=False)
    result = allocate(stage(data))
    sig = result.report['signatures']['Main']
    assert sig['leaf'] == proc.LF_MFUNCTION and sig['receiver_index'] == 0
    assert sig['owner_index'] == named(result,'Record').index
    method, = [m for m in members(result,'Record') if m.kind == cv.LF_ONEMETHOD]
    assert method.type_index == sig['type_index'] and method.attributes == 11

@pytest.mark.parametrize('version,owner,attrs,slot', [(5,'Record',3,None),(10,'Virtual',19,0)])
def test_single_method_native_declaration(version,owner,attrs,slot):
    result = allocate(feature_model(version))
    method, = [m for m in members(result,owner) if m.kind == cv.LF_ONEMETHOD]
    assert method.type_index == result.report['signatures']['Main']['type_index']
    assert method.attributes == attrs and method.details['vbase_offset'] == slot
