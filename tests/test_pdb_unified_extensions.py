"""Independent flat IPI and parameter contracts; no native output from the new model."""
from pdb_base_fixture import extension_model, frozen_reports, json_value
from pdb_base_fixture import extension_model, x86_model
import pytest
from copy import deepcopy
from test_pdb_extension_public import CASES
from workbench._pdb_model.model import MetadataModel
from workbench._pdb_model.validate_extensions import validate_extensions
from workbench.errors import PdbError
from pdb_base_fixture import NAMES, SOURCE
from test_pdb_model_prototype import fragment

def flat(name):
    return deepcopy(CASES[name]['collections'])

def check(data, source=SOURCE):
    model = MetadataModel(source)
    model.add_metadata(fragment(model, **data))
    before = model.snapshot()
    result = validate_extensions(model)
    assert result['status'] == 'TYPE_SYMBOL_EXTENSION_CHECKED_ONLY'
    assert not result['authorizes_native_output']
    assert model.snapshot() == before and result['revision'] == model.revision()
    return result

@pytest.mark.parametrize('name', NAMES)
def test_extension_identity_and_name_equivalence(name):
    model = extension_model(name)
    expected = frozen_reports()['reports'][name]
    new = validate_extensions(model)
    if 'ipi' in expected:
        actual = {fid:{k:row[k] for k in ('qualified_name','item_leaf','required_tpi_leaf','owner_forward')} for fid,row in new['ipi']['items'].items()}
        assert json_value(actual) == expected['ipi']['items']
        assert sorted(new['ipi']['holds']) == expected['ipi']['holds']
    if 'parameters' in expected:
        assert json_value(new['parameters']['functions']) == expected['parameters']
    assert new['revision'] == model.revision() and not new['authorizes_native_output']

@pytest.mark.parametrize('family,change,reason', [
    ('policies', {'coverage': 'unrecognized'}, 'IPI_POLICY'),
    ('policies', {'forward_static': 1}, 'IPI_POLICY'),
    ('ipi_items', {'kind': 'static'}, 'IPI_FREE_IDENTITY'),
    ('ipi_items', {'owner_identity': 'State'}, 'IPI_FREE_IDENTITY'),
    ('ipi_items', {'scope': 'invalid scope'}, 'IPI_FREE_IDENTITY'),
    ('ipi_items', {'name': 'wrong'}, 'IPI_FUNCTION_NAME'),
    ('ipi_items', {'name': 'bad::name'}, 'IPI_NAME'),
    ('ipi_items', {'public_ids': []}, 'IPI_PUBLIC_LINK'),
    ('ipi_items', {'evidence': []}, 'EVIDENCE'),
    ('ipi_items', {'function_id': 'unknown'}, 'IPI_FUNCTION'),
])
def test_ipi_rejection(family, change, reason):
    data = flat('ipi_v1')
    data[family][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

@pytest.mark.parametrize('change,reason', [({'reason_code': 'invalid'}, 'IPI_HOLD_REASON'),
    ({'reason': 'short'}, 'IPI_HOLD_REASON'), ({'public_ids': []}, 'IPI_PUBLIC_LINK')])
def test_hold_rejection(change, reason):
    data = flat('ipi_v2')
    data['ipi_holds'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_missing_or_conflicting_coverage():
    data = flat('ipi_v2')
    data['ipi_holds'].clear()
    with pytest.raises(PdbError, match='IPI_COVERAGE'):
        check(data)
    data = flat('ipi_v2')
    item = data['ipi_items'][0]
    data['ipi_holds'][0].update(function_id=item['function_id'], public_ids=item['public_ids'])
    with pytest.raises(PdbError, match='IPI_STATE_CONFLICT'):
        check(data)

def test_forward_static_policy_required():
    data = flat('ipi_v3')
    data['policies'][0]['forward_static'] = False
    with pytest.raises(PdbError, match='IPI_FORWARD_OWNER'):
        check(data)

@pytest.mark.parametrize('family,change,reason', [
    ('parameter_sources', {'sha256': '0'*64}, 'SOURCE_PIN'),
    ('parameter_names', {'source_id': 'missing'}, 'SOURCE_DECLARATION'),
    ('parameter_names', {'declaration': 'not present'}, 'SOURCE_DECLARATION'),
    ('parameter_names', {'source_argument_count': 99}, 'ARGUMENT_COUNT'),
    ('parameter_names', {'rva': 1}, 'PARAMETER_RVA'),
    ('parameter_names', {'function_id': 'missing'}, 'PARAMETER_FUNCTION'),
])
def test_parameter_row_rejection(family, change, reason):
    data = flat('parameters')
    data[family][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

@pytest.mark.parametrize('change,reason', [({'index': True}, 'INTEGER'),
    ({'index': 99}, 'INTEGER'), ({'name': 'wrong'}, 'PARAMETER_NAME_INDEX'),
    ({'location': 'register'}, 'PARAMETER_LOCATION'), ({'parameter_type': {'builtin': 'void'}}, 'PARAMETER_TYPE'),
    ({'evidence': []}, 'EVIDENCE')])
def test_parameter_name_rejection(change, reason):
    data = flat('parameters')
    data['parameter_names'][0]['names'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_rich_x86_ipi():
    model = x86_model('rich_witness')
    dll = model._source
    data = {k: v for k, v in model.snapshot().items() if isinstance(v, list)}
    result = check(data, dll)
    assert len(result['ipi']['items']) == 2 and len(result['ipi']['holds']) == 1
    assert result['ipi']['items']['Record::read']['item_leaf'] == 'LF_MFUNC_ID'
    data['ipi_items'][0]['evidence'] = ['unbound proof']
    with pytest.raises(PdbError, match='EVIDENCE_NOT_BOUND'):
        check(data, dll)

def test_x86_parameter_names():
    # Reuse the primitive compiler fixture and its exact source declaration.
    model = x86_model('witness')
    dll = model._source
    result = validate_extensions(model)
    assert result['parameters']['count'] == 1
    assert not result['authorizes_native_output']

def test_forward_static_policy_without_items():
    data = flat('ipi_v3')
    for key in ('policies', 'ipi_items', 'ipi_holds'):
        data.pop(key, None)
    with pytest.raises(PdbError, match='FORWARD_STATIC_POLICY'):
        check(data)

def test_namespace_scope_and_name_only_projection():
    data = flat('parameters')
    item = next(row for row in data['ipi_items'] if row['kind'] == 'free')
    item['scope'] = 'Outer::Inner'
    result = check(data)
    assert result['ipi']['items'][item['function_id']]['qualified_name'] == 'Outer::Inner::' + item['name']
    assert all(row['location_status'] == 'NOT_PROVEN_NAME_ONLY' for group in result['parameters']['functions'].values() for row in group)
