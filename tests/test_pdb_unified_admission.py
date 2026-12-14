"""Consolidated semantic admission, independent of legacy preflight and output."""
from pdb_base_fixture import x86_model
import pytest
from workbench._pdb_model import admission as adm
from workbench._pdb_model.model import MetadataModel
from workbench.errors import PdbError
from test_pdb_model_prototype import FIX, fragment
from test_pdb_unified_symbols import flat
from test_pdb_unified_type_graph import udt, field

def stage(data, source=FIX):
    m = MetadataModel(source)
    m.add_metadata(fragment(m, **data))
    return m

def checked(m):
    before = m.snapshot()
    result = adm.prepare_admission(m)
    assert result.snapshot == before == m.snapshot()
    assert result.report['revision'] == m.revision()
    assert result.report['status'] == 'SEMANTIC_ADMISSION_CHECKED'
    assert result.report['authorizes_native_output'] is False
    assert result.report['ready_for_allocation_research'] is True
    result.require_current(m)
    return result

def test_x86_rich():
    m = x86_model('rich_witness')
    assert checked(m).report['pointer_size'] == 4

def test_x86_primitive():
    m = x86_model('witness')
    assert checked(m).report['pointer_size'] == 4

def test_snapshot_isolation_and_stale_admission():
    m = stage(flat())
    result = checked(m)
    result.snapshot['functions'].clear()
    result.report['native_record_geometry'].clear()
    assert result.snapshot['functions'] and result.report['native_record_geometry']
    assert result == checked(m)
    m.add_metadata(fragment(m, types=[udt('Additional')]))
    with pytest.raises(PdbError, match='STALE_ADMISSION'):
        result.require_current(m)

def test_source_drift(tmp_path):
    source = tmp_path / 'fixture.exe'
    source.write_bytes(FIX.read_bytes())
    m = stage(flat(), source)
    result = checked(m)
    source.write_bytes(source.read_bytes() + b'\0')
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        result.require_current(m)

def test_empty_model_and_overlap_hold():
    assert checked(MetadataModel(FIX)).report['budget']['top_rows'] == 0
    data = flat()
    data['functions'].append(dict(data['functions'][0], id='Overlap', name='Overlap'))
    m = stage(data)
    result = adm.prepare_admission(m)
    assert result.report['status'] == 'SEMANTIC_ADMISSION_HELD'
    assert not result.report['ready_for_allocation_research']
    assert not result.report['authorizes_native_output']
    assert result.report['allocation_holds'][0]['code'] == 'OVERLAPPING_FUNCTION_EXTENTS_UNQUALIFIED'
    with pytest.raises(PdbError, match='ALLOCATION_HELD'):
        result.require_current(m)

@pytest.mark.parametrize('expr', [{'builtin':'cv_64pint32'}, {'pointer':{'builtin':'cv_64pvoid'}}, {'builtin':'cv_64pvoid','indirection':'pointer'}])
def test_exact_pointer_role_rejection(expr):
    data = flat()
    data['functions'][0]['parameters'] = [expr]
    with pytest.raises(PdbError, match='EXACT_POINTER_ROLE'):
        adm.prepare_admission(stage(data))

def test_native_name_budget():
    data = flat()
    data['types'][0]['fields'][0]['name'] = '文' * 1400
    with pytest.raises(PdbError, match='NATIVE_NAME_BUDGET'):
        adm.prepare_admission(stage(data))

def test_nested_and_evidence_budget(monkeypatch):
    data = flat()
    data['functions'][0]['evidence'] = ['reference'] * 33
    with pytest.raises(PdbError, match='EVIDENCE_BUDGET'):
        adm.prepare_admission(stage(data))
    monkeypatch.setattr(adm, 'MAX_NESTED_ROWS', 1)
    with pytest.raises(PdbError, match='NESTED_ROW_BUDGET'):
        adm.prepare_admission(stage(flat()))

def test_collection_and_section_budget(monkeypatch):
    with pytest.raises(PdbError, match='SECTION_BUDGET'):
        adm.check_budget({}, 129)
    monkeypatch.setattr(adm, 'MAX_CALLABLES', 0)
    with pytest.raises(PdbError, match='COLLECTION_BUDGET'):
        adm.check_budget({'callable_types':[{}]}, 1)

def test_unused_and_oversized_callable():
    data = flat()
    data['callable_types'] = [dict(id='Fn',return_type={'builtin':'uint32'},parameters=[],pointer_width=8,calling_convention='near_c',evidence=['test'])]
    with pytest.raises(PdbError, match='UNUSED_CALLABLE'):
        adm.prepare_admission(stage(data))
    data['functions'][0]['parameters'] = [{'pointer':{'callable':'Fn'}}]
    assert checked(stage(data)).report['data']['callable_users']['Fn']
    data['callable_types'][0]['parameters'] = [{'builtin':'uint32'}] * 65
    with pytest.raises(PdbError, match='CALLABLE_ARGUMENT_BUDGET'):
        adm.prepare_admission(stage(data))

def test_arglist_boundary():
    data = flat()
    data['functions'][0]['parameters'] = [{'builtin':'uint32'}] * 16382
    assert adm.check_record_geometry(data, 8)['arglist_bytes']['Main'] == 65536
    data['functions'][0]['parameters'].append({'builtin':'uint32'})
    with pytest.raises(PdbError, match='ARGLIST_RECORD_BUDGET'):
        adm.check_record_geometry(data, 8)

def test_fieldlist_budget_and_geometry():
    data = flat()
    data['types'].append(udt('Large', [field(str(i)+'X'*2000, {'builtin':'uint8'}, i) for i in range(40)], size=40))
    with pytest.raises(PdbError, match='FIELDLIST_RECORD_BUDGET'):
        adm.prepare_admission(stage(data))
    small = checked(stage(flat())).report['native_record_geometry']
    assert small['fieldlist_bytes']['Record'] > 4
    assert small['arglist_bytes']['Main'] == 8

def test_enum_record_budget():
    data = flat()
    data['enums'][0]['values'] = [{'name':str(i)+'X'*2000, 'value':i} for i in range(40)]
    with pytest.raises(PdbError, match='ENUM_FIELDLIST_RECORD_BUDGET'):
        adm.prepare_admission(stage(data))

def test_encoded_record_geometry():
    import struct
    from workbench import editing, procedures
    data = flat()
    r = checked(stage(data)).report['native_record_geometry']
    for t in data['types']:
        encoded = [struct.pack('<HHI', 0x150d, 3, 0x74) + editing.numeric(f['offset']) + editing._text(f['name']) for f in t['fields']]
        assert len(editing._fieldlist(encoded)) == r['fieldlist_bytes'][t['id']]
    for e in data['enums']:
        encoded = [struct.pack('<HH', editing.LF_ENUMERATE, 3) + editing.numeric(v['value']) + editing._text(v['name']) for v in e['values']]
        assert len(editing._fieldlist(encoded)) == r['fieldlist_bytes'][e['id']]
    # The largest aligned unchained LF_ARGLIST that the encoder accepts.
    raw = struct.pack('<I', 16382) + struct.pack('<I', 0x74) * 16382
    assert len(editing.encode_record(procedures.LF_ARGLIST, raw)) == adm.MAX_RECORD_BYTES
    with pytest.raises(PdbError, match='16-bit size'):
        editing.encode_record(procedures.LF_ARGLIST, raw + b'\x74\x00\x00\x00')

def test_union_base_held():
    data = flat()
    union = udt('U', [field('v', {'builtin':'uint32'})], size=4)
    union['kind'] = 'union'
    data['types'] += [union, udt('D', size=4, bases=[{'identity':'U','offset':0,'access':'public'}])]
    with pytest.raises(PdbError, match='UNION_BASE'):
        adm.prepare_admission(stage(data))

def test_abi_variadic_combination():
    from test_pdb_unified_extensions import flat as ext_flat
    from test_pdb_unified_abi import assertion
    data = ext_flat('abi')
    main = next(r for r in data['functions'] if r['id'] == 'Main')
    main.update(return_type={'identity':'Record'}, parameters=[{'builtin':'uint32'}], variadic=True, variadic_evidence=['hypothetical variadic declaration'])
    data['abi_functions'] = [assertion(main,'function_options',1)]
    with pytest.raises(PdbError, match='VARIADIC_ABI_OPTIONS_UNQUALIFIED'):
        adm.prepare_admission(stage(data))
