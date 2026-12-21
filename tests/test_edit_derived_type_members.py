"""V20 P03: structure members may use existing TPI derived types (pointer/array)."""
import pytest

from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.types import TypeIndex
from test_combined_additions import STRUCT
from test_edit_family_budgets import model

def test_pointer_member_from_existing_pointer_type(tmp_path):
    row = dict(STRUCT, name='HasPointer', size=8, alignment=8,
               members=[dict(name='P', offset=0, type_index=0x1002)])
    m = model()
    m.add_metadata(m.fragment(additions=[row]))
    plan = m.validate()
    dest = tmp_path / 'out.pdb'
    proof = _save_combined(m, dest)
    assert proof['status'] == 'validated_combined_candidate_published'
    with PDB(dest) as db:
        types = TypeIndex(db.tpi()['records'])
        owner = types.get(plan['additions'][0]['index'])
        members, complete = types.members(owner, allow_nested=False)
        assert complete and members[0].type_index == 0x1002

def test_array_member_from_existing_array_type(tmp_path):
    row = dict(STRUCT, name='HasArray', size=3, alignment=1,
               members=[dict(name='A', offset=0, type_index=0x1007)])
    m = model()
    m.add_metadata(m.fragment(additions=[row]))
    m.validate()
    dest = tmp_path / 'out.pdb'
    proof = _save_combined(m, dest)
    assert proof['status'] == 'validated_combined_candidate_published'

def test_derived_member_geometry_checked_at_validate():
    row = dict(STRUCT, name='BadPointer', size=8, alignment=8,
               members=[dict(name='P', offset=4, type_index=0x1002)])
    m = model()
    m.add_metadata(m.fragment(additions=[row]))
    with pytest.raises(PdbError):
        m.validate()

def test_unsupported_existing_type_stays_held():
    row = dict(STRUCT, name='HasStruct', size=4, alignment=4,
               members=[dict(name='S', offset=0, type_index=0x1000)])
    m = model()
    m.add_metadata(m.fragment(additions=[row]))
    with pytest.raises(PdbError, match='UNSUPPORTED_MEMBER_STORAGE'):
        m.validate()
