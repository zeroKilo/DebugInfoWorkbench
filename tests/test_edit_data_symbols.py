"""V20 P04 first slice: canonical S_GDATA32 data symbol additions."""
import struct

import pytest

from workbench import gsi_producer_audit
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from test_combined_additions import STRUCT
from test_edit_family_budgets import model

ROW = dict(name='g_counter', type_index=0x75, segment=1, offset=40,
           evidence='Synthetic data symbol for planner test')

def _symbol_names(source):
    with PDB(source) as pdb:
        raw = pdb.msf.read_stream(pdb.dbi()['symbol_stream'])
    names, _, _, _ = gsi_producer_audit._symbol_names(raw, 100000)
    return raw, names

def test_data_symbol_added_and_gsi_rebuilt(tmp_path):
    m = model()
    assert m.add_metadata(m.fragment(data_symbols=[ROW])) == 1
    plan = m.validate()
    assert plan['data_symbols'] == [dict(ROW, kind='gdata32')]
    dest = tmp_path / 'out.pdb'
    proof = _save_combined(m, dest)
    assert proof['new_data_symbols'] == 1 and proof['independent_data_symbol_differential'] is True
    assert 6 in proof['changed_logical_streams'] and 8 in proof['changed_logical_streams']
    raw, _ = _symbol_names(dest)
    assert b'g_counter\0' in raw
    pos = raw.index(b'g_counter\0') - 14
    assert struct.unpack_from('<H', raw, pos + 2)[0] == 0x110d
    assert struct.unpack_from('<I', raw, pos + 4)[0] == 0x75

def test_data_symbol_existing_name_collision():
    _, names = _symbol_names(model()._source)
    existing = next(iter(names.values()))[0].decode('ascii')
    row = dict(ROW, name=existing)
    m = model()
    m.add_metadata(m.fragment(data_symbols=[row]))
    with pytest.raises(PdbError, match='EXISTING_NAME_COLLISION'):
        m.validate()

def test_data_symbol_unknown_type_index():
    row = dict(ROW, name='g_bad_type', type_index=0x9999)
    m = model()
    m.add_metadata(m.fragment(data_symbols=[row]))
    with pytest.raises(PdbError, match='UNKNOWN_TYPE_INDEX'):
        m.validate()

def test_data_symbol_composition_with_additions(tmp_path):
    m = model()
    m.add_metadata(m.fragment(additions=[STRUCT], data_symbols=[ROW]))
    plan = m.validate()
    assert plan['additions'] and plan['data_symbols']
    dest = tmp_path / 'out.pdb'
    proof = _save_combined(m, dest)
    assert proof['new_data_symbols'] == 1 and len(proof['appended_type_indices']) == 2

def test_data_symbol_duplicate_name_rejected():
    m = model()
    with pytest.raises(PdbError, match='DUPLICATE_NAME'):
        m.add_metadata(m.fragment(data_symbols=[ROW, dict(ROW, offset=8)]))

def test_data_symbol_kinds_ldata_gthread(tmp_path):
    rows = [dict(ROW, name='g_a', kind='ldata32'), dict(ROW, name='t_a', kind='gthread32', offset=48)]
    m = model()
    assert m.add_metadata(m.fragment(data_symbols=rows)) == 2
    plan = m.validate()
    assert [r['kind'] for r in plan['data_symbols']] == ['ldata32', 'gthread32']
    dest = tmp_path / 'out.pdb'
    _save_combined(m, dest)
    raw, _ = _symbol_names(dest)
    for name, kind in (('g_a', 0x110c), ('t_a', 0x1113)):
        idx = raw.index(name.encode() + b'\0') - 14
        assert struct.unpack_from('<H', raw, idx + 2)[0] == kind

def test_data_symbol_rows_own_budget():
    m = model(limits={'data_symbol_rows': 1})
    with pytest.raises(PdbError, match='DECLARATION_BUDGET'):
        m.add_metadata(m.fragment(data_symbols=[ROW, dict(ROW, name='g_two')]))
    m2 = model(limits={'public_rows': 1})
    assert m2.add_metadata(m2.fragment(data_symbols=[ROW, dict(ROW, name='g_two')])) == 2

def test_data_symbol_address_out_of_section():
    m = model()
    m.add_metadata(m.fragment(data_symbols=[dict(ROW, name='g_oob', offset=0x1234)]))
    with pytest.raises(PdbError, match='ADDRESS_OUT_OF_SECTION'):
        m.validate()
    m2 = model()
    m2.add_metadata(m2.fragment(data_symbols=[dict(ROW, name='g_abs', segment=4)]))
    with pytest.raises(PdbError, match='ADDRESS_OUT_OF_SECTION'):
        m2.validate()

def test_data_symbol_address_clash_is_observed():
    m = model()
    m.add_metadata(m.fragment(data_symbols=[dict(ROW, name='g_clash', offset=32)]))
    plan = m.validate()
    obs = plan['data_symbol_address_observations']
    assert obs['public_address_clashes'] == ['g_clash']
    assert obs['existing_data_symbol_clashes'] == []
