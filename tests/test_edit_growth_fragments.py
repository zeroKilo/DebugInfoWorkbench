"""V21 P02b: growing an existing field list past 65,536 bytes -> LF_INDEX fragments."""
import struct

import pytest

from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_source import read_edit_tpi
from workbench.types import TypeIndex
from test_edit_family_budgets import model, wide_struct
from test_edit_resize import declarations

def test_growth_past_fieldlist_limit_splits_into_chain(tmp_path):
    m = model(limits={'type_members': 469})
    m.add_metadata(m.fragment(additions=[wide_struct(468, name='WideGrow', name_width=128)]))
    plan = m.validate()
    root = plan['additions'][0]['index']
    base = tmp_path / 'base.pdb'
    _save_combined(m, base)
    specs = declarations(base, root, {root: 1876})
    g = model(base, limits={'type_members': 469})
    g.add_metadata(g.fragment(resize={'root_index': root, 'layouts': specs}))
    plan2 = g.validate()
    growth = plan2['owners'][0]['growth']
    assert growth['growth_fragments'] == 2
    dest = tmp_path / 'cand.pdb'
    _save_combined(g, dest)
    with PDB(dest) as db:
        ti = TypeIndex(db.tpi()['records'])
        owner = ti.get(root)
        members, complete = ti.members(owner, allow_nested=False, follow_continuations=True)
        assert complete and len(members) == 469 and members[-1].name == 'Extra'
        rows = read_edit_tpi(db, db.tpi()['records']).rows
        assert rows[0x100c - 0x1000][-8:] == struct.pack('<HHI', 0x1404, 0, 0x100e)
        assert len(rows) == 15

def test_growth_fragments_compose_with_addition(tmp_path):
    m = model(limits={'type_members': 469})
    m.add_metadata(m.fragment(additions=[wide_struct(468, name='WideGrow', name_width=128)]))
    root = m.validate()['additions'][0]['index']
    base = tmp_path / 'base.pdb'
    _save_combined(m, base)
    specs = declarations(base, root, {root: 1876})
    g = model(base, limits={'type_members': 469})
    g.add_metadata(g.fragment(resize={'root_index': root, 'layouts': specs},
                              additions=[wide_struct(2, name='TinyAdd', name_width=4)]))
    plan = g.validate()
    assert plan['owners'][0]['growth']['growth_fragments'] == 2
    assert plan['additions'][0]['field_list_index'] == 0x100e + 1
    dest = tmp_path / 'cand.pdb'
    proof = _save_combined(g, dest)
    assert proof['appended_type_indices'] == [0x100e, 0x100f, 0x1010]
