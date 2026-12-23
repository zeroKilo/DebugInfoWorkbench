"""WBCR-3: same-size, same-layout replace_complete for a root UDT with by-value descendants."""
import pytest

from workbench.editing import Editor, Field, Base, VFuncTab, VirtualMethod
from workbench.pdb import PDB
from workbench.types import TypeIndex
from test_edit_source_preflight import FIXTURE

def _repair_case(tmp_path):
    base = tmp_path / 'base.pdb'
    ed = Editor(FIXTURE)
    ptr = ed.add_pointer('int32')
    root = ed.add_structure('RootX', 16, [Field('__vfptr', ptr, 0), Field('x', 'uint64', 8)])
    der = ed.add_structure('DerivedX', 16, [], bases=[Base(root)])
    der2 = ed.add_structure('Derived2X', 16, [], bases=[Base(der)])
    assert ed.save(base)['passed']
    ed = Editor(base)
    vts = ed.add_vtshape([5])
    vtptr = ed.add_pointer(vts)
    mf = ed.add_procedure_type('void', (), owner=root, evidence=('fixture: slot method',))
    item = {'name': 'RootX', 'action': 'replace_complete', 'size': 16,
            'fields': [VFuncTab(vtptr), VirtualMethod('slot0', mf, 0), Field('x', 'uint64', 8)],
            'same_layout_vfptr_repair': True,
            'evidence': {'source': 'fixture source', 'abi': 'fixture abi'}}
    return ed, root, der, der2, vts, vtptr, mf, item, ptr

def _held(ed, item):
    a = ed.assess_type_repair_batch([item])
    assert a['status'] == 'held' and a['holds']
    return a['holds'][0]['reason']

def test_same_layout_vfptr_repair_ready_and_saves(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    before = {i: ed.by_index[i].payload for i in (der, der2)}
    a = ed.assess_type_repair_batch([item])
    assert a['status'] == 'ready' and a['holds'] == []
    assert a['rows'][0]['index'] == root
    assert ed.apply_type_repair_batch([item])['status'] == 'staged_candidate_only'
    out = tmp_path / 'repaired.pdb'
    assert ed.save(out)['passed']
    with PDB(out) as db:
        ti = TypeIndex(db.tpi()['records'])
        members, complete = ti.members(ti.get(root))
        assert complete and [m.kind for m in members] == [0x1409, 0x1511, 0x150d]
        assert members[0].type_index == vtptr and members[1].name == 'slot0'
        assert members[1].details['vbase_offset'] == 0
        assert members[2].name == 'x' and members[2].offset == 8
        recs = db.tpi()['records']
        for idx, payload in before.items():
            assert recs[idx - 0x1000].payload == payload

def test_same_layout_flag_absent_still_held(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    item.pop('same_layout_vfptr_repair')
    assert _held(ed, item) == 'nested_by_value_owner_geometry_unsupported'

def test_layout_change_rejected(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    item['fields'] = [VFuncTab(vtptr), VirtualMethod('slot0', mf, 0)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_layout_changed'
    item['fields'] = [VFuncTab(vtptr), VirtualMethod('slot0', mf, 0), Field('y', 'uint64', 8)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_layout_changed'

def test_requires_vfunctab_and_onemethod(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    item['fields'] = [VirtualMethod('slot0', mf, 0), Field('x', 'uint64', 8)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_requires_vfunctab'
    item['fields'] = [VFuncTab(vtptr), Field('x', 'uint64', 8)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_requires_onemethod'

def test_removed_field_must_be_pointer(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    item['fields'] = [VFuncTab(vtptr), VirtualMethod('slot0', mf, 0), Field('__vfptr', ptr, 0)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_removed_field_not_pointer'

def test_slot_offset_range_checked(tmp_path):
    ed, root, der, der2, vts, vtptr, mf, item, ptr = _repair_case(tmp_path)
    item['fields'] = [VFuncTab(vtptr), VirtualMethod('slot0', mf, 40), Field('x', 'uint64', 8)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_slot_offset_out_of_range'
    item['fields'] = [VFuncTab(vtptr), VirtualMethod('slot0', mf, -8), Field('x', 'uint64', 8)]
    assert _held(ed, item) == 'same_layout_vfptr_repair_slot_offset_out_of_range'
