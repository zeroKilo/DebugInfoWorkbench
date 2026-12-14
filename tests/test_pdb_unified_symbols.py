"""Independent symbol validation; hypothetical negative controls are not ABI claims."""
from pdb_base_fixture import base_rows, feature_model, x86_model
import copy
import hashlib

import pytest
from workbench._pdb_model.model import MetadataModel
from workbench._pdb_model.validate_symbols import validate_symbols, SourceRanges
from workbench.errors import PdbError
from workbench.pe import PE
from test_pdb_model_prototype import FIX, fragment
from pdb_base_fixture import base_rows


def flat():
    return base_rows()

def check(data, source=FIX):
    model = MetadataModel(source)
    model.add_metadata(fragment(model, **data))
    before = model.snapshot()
    result = validate_symbols(model)
    assert result['status'] == 'TYPE_AND_SYMBOL_GRAPH_CHECKED_ONLY'
    assert result['authorizes_native_output'] is False
    assert result['revision'] == model.revision() and model.snapshot() == before
    return result

def test_x86_rich_compiler_addresses():
    model = x86_model('rich_witness')
    dll = model._source
    result = validate_symbols(model)
    assert result['verified_code_pins'] == 3
    assert result['methods']['Record::read']['calling_convention'] == 'thiscall'
    assert result['methods']['Record::twice']['calling_convention'] == 'cdecl'
    assert list(result['callable_users'].values()) == [['call_it']]
    for row in model.snapshot()['functions']:
        assert result['functions'][row['id']]['file_offset'] == PE(dll).rva_to_offset(row['rva'])

@pytest.mark.parametrize('change, reason', [
    ({'module_id': 'missing'}, 'UNKNOWN_MODULE'),
    ({'rva': 0x2000}, 'NOT_EXECUTABLE'),
    ({'rva': 0x5000}, 'RVA_NOT_UNIQUE'),
    ({'length': 513}, 'RANGE_NOT_FILE_BACKED'),
    ({'rva': 0xfffffffe, 'length': 3}, 'RANGE_OVERFLOW'),
    ({'rva': True}, 'INTEGER'),
    ({'length': 0}, 'INTEGER'),
    ({'evidence': []}, 'EVIDENCE'),
    ({'calling_convention': 'stdcall'}, 'CALL_CONVENTION'),
    ({'code_sha256': 'x' * 64}, 'CODE_PIN'),
    ({'code_sha256': '0' * 64}, 'CODE_BYTES'),
    ({'variadic': True}, 'VARIADIC'),
    ({'variadic_evidence': ['test']}, 'VARIADIC'),
    ({'extra': 1}, 'KEYS'),
])
def test_function_rejection(change, reason):
    data = flat()
    data['functions'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

@pytest.mark.parametrize('change, reason', [
    ({'flags': True}, 'INTEGER'),
    ({'flags': 4}, 'INTEGER'),
    ({'flags': 1}, 'PUBLIC_FUNCTION_LINK'),
    ({'function_id': 'missing'}, 'PUBLIC_FUNCTION_LINK'),
    ({'rva': 4096}, 'PUBLIC_FUNCTION_LINK'),
    ({'name': 'é' * 2049}, 'NAME_BUDGET'),
])
def test_public_rejection(change, reason):
    data = flat()
    data['publics'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_public_physical_identity_and_data_address():
    data = flat()
    base = data['publics'][0]
    data['publics'].append(dict(base, id='alias', flags=3))
    data['publics'].append(dict(id='data', name=base['name'], flags=0, rva=8192, evidence=['synthetic public data location']))
    result = check(data)
    assert result['publics']['data']['function_id'] is None
    assert result['publics']['data']['segment'] == 2
    data['publics'].append(dict(base, id='duplicate'))
    with pytest.raises(PdbError, match='DUPLICATE_PUBLIC'):
        check(data)

def test_code_pin_and_overlap_report():
    data = flat(); main = data['functions'][0]
    start = PE(FIX).rva_to_offset(main['rva'])
    main['code_sha256'] = hashlib.sha256(FIX.read_bytes()[start:start + main['length']]).hexdigest()
    data['functions'].append(dict(main, id='Overlaps', name='hypothetical overlapping extent'))
    result = check(data)
    assert result['verified_code_pins'] == 2 and result['overlapping_function_starts'] == ['Overlaps']

def method_data(version=5):
    model = feature_model(version)
    return {k: v for k, v in model.snapshot().items() if isinstance(v, list)}

@pytest.mark.parametrize('change, reason', [
    ({'owner_identity': 'State'}, 'METHOD_OWNER'),
    ({'is_static': True}, 'METHOD_FLAGS'),
    ({'this_const': 1}, 'METHOD_FLAGS'),
    ({'this_adjust': 4}, 'INTEGER'),
    ({'calling_convention': 'thiscall'}, 'CALL_CONVENTION'),
    ({'receiver_only_evidence': ['inapplicable']}, 'FORWARD_METHOD_EVIDENCE'),
])
def test_method_rejection(change, reason):
    data = method_data()
    data['functions'][0]['method'].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data)

def test_forward_requires_evidence():
    data = method_data(6)
    del data['functions'][0]['method']['receiver_only_evidence']
    with pytest.raises(PdbError, match='FORWARD_METHOD_EVIDENCE'):
        check(data)

def test_overloads_and_field_conflicts():
    data = method_data(); row = data['functions'][0]
    row['parameters'] = [{'builtin': 'uint32', 'indirection': 'pointer'}]
    second = copy.deepcopy(row); second['id'] = 'Second'
    second['method']['this_const'] = False
    second['parameters'] = [{'pointer': {'builtin': 'uint32'}}]
    data['functions'].append(second)
    assert len(check(data)['methods']) == 2
    second['method']['this_const'] = True
    second['return_type'] = {'builtin': 'uint32'}
    with pytest.raises(PdbError, match='DUPLICATE_OVERLOAD'):
        check(data)
    second['method'].update(is_static=True, this_const=False)
    with pytest.raises(PdbError, match='DUPLICATE_OVERLOAD'):
        check(data)
    data['functions'].pop()
    row['method']['declaration']['name'] = 'value'
    with pytest.raises(PdbError, match='METHOD_DECLARATION'):
        check(data)

def test_virtual_slot_layout_and_duplicate():
    data = method_data(10); row = data['functions'][0]
    decl = row['method']['declaration']; decl['vftable_offset_bytes'] = 1
    with pytest.raises(PdbError, match='VIRTUAL_SLOT'):
        check(data)
    decl['vftable_offset_bytes'] = 0
    second = copy.deepcopy(row); second['id'] = 'Second'; second['method']['declaration']['name'] = 'Other'
    data['functions'].append(second)
    with pytest.raises(PdbError, match='VIRTUAL_SLOT'):
        check(data)
    data['functions'].pop()
    next(r for r in data['types'] if r['id'] == 'Virtual')['fields'][0]['type'] = {'builtin': 'uint64'}
    with pytest.raises(PdbError, match='VIRTUAL_SLOT'):
        check(data)

@pytest.mark.parametrize('change, reason', [
    ({'calling_convention': 'thiscall'}, 'CALL_CONVENTION'),
    ({'code_sha256': '0' * 64}, 'CODE_BYTES'),
    ({'signature_evidence': []}, 'EVIDENCE'),
    ({'variadic': True, 'variadic_evidence': ['test']}, 'VARIADIC'),
])
def test_x86_negative_provenance(change, reason):
    model = x86_model('witness')
    dll = model._source
    data = {k: v for k, v in model.snapshot().items() if isinstance(v, list)}
    data['functions'][0].update(change)
    with pytest.raises(PdbError, match=reason):
        check(data, dll)

def test_x86_overlap_and_unqualified_public():
    model = x86_model('witness')
    dll = model._source
    data = {k: v for k, v in model.snapshot().items() if isinstance(v, list)}
    data['functions'].append(dict(data['functions'][0], id='Second'))
    with pytest.raises(PdbError, match='FUNCTION_OVERLAP'):
        check(data, dll)
    data['functions'].pop()
    data['publics'].append(dict(data['publics'][0], id='alias', name='alias'))
    with pytest.raises(PdbError, match='X86_PUBLIC_PROJECTION_UNQUALIFIED'):
        check(data, dll)

def test_ambiguous_raw_section_geometry():
    pe = PE(FIX); sec = dict(pe.sections[0]); sec['rva'] += 10
    pe.sections.append(sec)
    with pytest.raises(PdbError, match='RANGE_AMBIGUOUS'):
        SourceRanges(pe).locate(4096, 20, 'synthetic range')
    with pytest.raises(PdbError, match='RVA_NOT_UNIQUE'):
        SourceRanges(pe).locate(4106, 1, 'synthetic range')

def test_empty_and_public_only_models():
    report = check({})
    assert report['functions'] == report['publics'] == report['modules'] == {}
    data = flat()
    public = data['publics'][0]
    del public['function_id']
    report = check({'publics': [public]})
    assert report['publics']['PublicMain']['function_id'] is None
    assert report['functions'] == {}

def test_incremental_order_independent_report():
    data = flat()
    a, b = MetadataModel(FIX), MetadataModel(FIX)
    for k in data:
        a.add_metadata(fragment(a, **{k: data[k]}))
    for k in reversed(data):
        b.add_metadata(fragment(b, **{k: list(reversed(data[k]))}))
    assert validate_symbols(a) == validate_symbols(b)

def test_source_drift(tmp_path):
    target = tmp_path / 'fixture.exe'
    target.write_bytes(FIX.read_bytes())
    model = MetadataModel(target)
    model.add_metadata(fragment(model, **flat()))
    with target.open('ab') as handle:
        handle.write(b'changed')
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        validate_symbols(model)

def test_addressed_row_budget(monkeypatch):
    from workbench._pdb_model import validate_symbols as validator
    data = flat()
    data['publics'].append(dict(data['publics'][0], id='alias', flags=3))
    monkeypatch.setattr(validator, 'MAX_ADDRESSED_ROWS', 1)
    with pytest.raises(PdbError, match='ROW_BUDGET'):
        check(data)

def test_x86_missing_required_pin_and_convention():
    model = x86_model('witness')
    dll = model._source
    data = {k: v for k, v in model.snapshot().items() if isinstance(v, list)}
    row = data['functions'][0]
    # These are hypothetical calling-convention admission controls, not
    # claims about the compiled add_one function's actual calling convention.
    for convention in ('stdcall', 'fastcall'):
        row['calling_convention'] = convention
        assert check(data, dll)['functions'][row['id']]['calling_convention'] == convention
    del row['code_sha256']
    with pytest.raises(PdbError, match='X86_PROVENANCE'):
        check(data, dll)
