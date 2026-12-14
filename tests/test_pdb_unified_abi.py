"""Source-row-bound ABI option checks; synthetic nonzero controls only."""
from pdb_base_fixture import extension_model, frozen_reports, json_value
import pytest
from workbench._pdb_model.validate_extensions import validate_extensions
from workbench.errors import PdbError
from test_pdb_unified_extensions import flat, check
from test_pdb_unified_data import pin

def assertion(row, key, value):
    digest = pin(row)
    return {'id':row['id'],key:value,'row_sha256':digest,
            'observations':[{'reference':'hypothetical exact option observation','observed_value':value,'row_sha256':digest}]}

@pytest.mark.parametrize('name',['abi','combined'])
def test_abi_equivalence(name):
    new = validate_extensions(extension_model(name))['abi']
    assert json_value(new) == frozen_reports()['reports'][name]['abi']

@pytest.mark.parametrize('change,reason',[({'row_sha256':'0'*64},'ROW_PIN_DRIFT'),
    ({'id':'missing'},'IDENTITY'),({'function_options':True},'UNSUPPORTED_BITS'),
    ({'function_options':4},'UNSUPPORTED_BITS'),({'observations':[]},'OBSERVATION_COUNT')])
def test_abi_rejection(change, reason):
    data = flat('abi'); data['abi_functions'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_observations_and_ipi_hold():
    data = flat('abi'); item = data['abi_functions'][0]
    item['observations'].append(dict(item['observations'][0]))
    with pytest.raises(PdbError, match='DUPLICATE_EVIDENCE'):
        check(data)
    item['observations'].pop(); item['observations'][0]['observed_value'] = 1
    with pytest.raises(PdbError, match='CONTRADICTORY_EVIDENCE'):
        check(data)
    item['observations'][0]['observed_value'] = 0
    data['policies'][0]['coverage'] = 'explicit_partial'
    row = next(r for r in data['ipi_items'] if r['function_id'] == item['id'])
    data['ipi_items'].remove(row)
    data['ipi_holds'] = [{'function_id':row['function_id'],'public_ids':row['public_ids'],
                         'reason_code':'IDENTITY_HELD','reason':'Explicit identity hold control','evidence':['test']}]
    with pytest.raises(PdbError, match='IPI_IDENTITY_REQUIRED'):
        check(data)

def test_aggregate_return_and_properties():
    data = flat('abi'); main = next(r for r in data['functions'] if r['id'] == 'Main')
    main['return_type'] = {'identity':'Record'}
    data['abi_functions'] = [assertion(main,'function_options',1)]
    owner = data['types'][0]
    data['abi_types'] = [assertion(owner,'udt_properties',2)]
    report = check(data)['abi']
    assert report['functions']['Main']['function_options'] == 1
    assert report['types']['Record']['udt_properties'] == 2
    main['return_type'] = {'builtin':'uint32'}
    data['abi_functions'] = [assertion(main,'function_options',1)]
    with pytest.raises(PdbError, match='UDT_RETURN'):
        check(data)

def test_constructor_and_property_contradiction():
    data = flat('abi'); main = next(r for r in data['functions'] if r['id'] == 'Main')
    owner = data['types'][0]
    main.update(name='ExampleRecord::ExampleRecord',return_type={'builtin':'void'},
                method={'owner_identity':'Record','is_static':False,'this_const':False,'this_adjust':0,'calling_convention':'near_c'})
    item = next(r for r in data['ipi_items'] if r['function_id'] == 'Main')
    item.update(kind='instance',name='ExampleRecord',owner_identity='Record')
    data['abi_functions'] = [assertion(main,'function_options',2)]
    data['abi_types'] = [assertion(owner,'udt_properties',2)]
    assert check(data)['abi']['functions']['Main']['function_options'] == 2
    data['abi_types'] = [assertion(owner,'udt_properties',0)]
    with pytest.raises(PdbError, match='CONSTRUCTOR_PROPERTY_CONTRADICTION'):
        check(data)
    data['abi_types'] = []
    main['method']['this_const'] = True
    data['abi_functions'] = [assertion(main,'function_options',2)]
    with pytest.raises(PdbError, match='CONSTRUCTOR_SIGNATURE'):
        check(data)
