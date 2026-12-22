"""WBCR-2: LF_VTSHAPE constructor, pointer->VTSHAPE, LF_ONEMETHOD virtual-method entries."""
import struct

import pytest

from workbench import codeview
from workbench.editing import Editor, Field, VFuncTab, VirtualMethod
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.types import TypeIndex
from test_edit_source_preflight import FIXTURE

def _class_editor():
    ed = Editor(FIXTURE)
    base = ed.add_structure('SlotBase', 8, [Field('x', 'uint64', 0)])
    mf = ed.add_procedure_type('void', (), owner=base, evidence=('fixture: slot method',))
    return ed, mf

def test_add_vtshape_roundtrip():
    ed = Editor(FIXTURE)
    v = ed.add_vtshape([5, 5, 5])
    r = ed.by_index[v]
    assert r.kind == codeview.LF_VTSHAPE
    assert r.payload == struct.pack('<H', 3) + b'\x55\x50'
    c = ed.add_vtshape(2)
    assert ed.by_index[c].payload == struct.pack('<H', 2) + b'\x55\xf1'
    with pytest.raises(PdbError, match='VTSHAPE slot kind'):
        ed.add_vtshape([6])
    with pytest.raises(PdbError, match='at least one slot'):
        ed.add_vtshape([])

def test_add_pointer_accepts_vtshape():
    ed = Editor(FIXTURE)
    v = ed.add_vtshape([5])
    p = ed.add_pointer(v)
    r = ed.by_index[p]
    assert r.kind == 0x1002
    assert struct.unpack_from('<I', r.payload, 0)[0] == v

def test_vtshape_vfunctab_onemethod_composition(tmp_path):
    ed, mf = _class_editor()
    v = ed.add_vtshape([5, 5])
    vp = ed.add_pointer(v)
    cls = ed.add_structure('ExampleClass', 16, [VFuncTab(vp), VirtualMethod('slot0', mf, 0),
                                                VirtualMethod('slot1', mf, 8), Field('x', 'uint64', 8)],
                           allow_gaps=True)
    out = tmp_path / 'out.pdb'
    assert ed.save(out)['passed']
    with PDB(out) as db:
        ti = TypeIndex(db.tpi()['records'])
        members, complete = ti.members(ti.get(cls))
        assert complete and [m.kind for m in members] == [0x1409, 0x1511, 0x1511, 0x150d]
        assert members[0].type_index == vp
        assert members[1].name == 'slot0' and members[1].attributes == 0x13
        assert members[1].details['vbase_offset'] == 0 and members[1].details['member_property'] == 4
        assert members[2].details['vbase_offset'] == 8
        assert members[1].type_index == mf

def test_virtualmethod_attr_variants(tmp_path):
    ed, mf = _class_editor()
    v = ed.add_vtshape(1)
    vp = ed.add_pointer(v)
    cls = ed.add_structure('Impl', 16, [VFuncTab(vp), VirtualMethod('ov', mf, attributes=0x7),
                                        VirtualMethod('pure', mf, 16, attributes=0x1b),
                                        Field('x', 'uint64', 8)], allow_gaps=True)
    out = tmp_path / 'out.pdb'
    assert ed.save(out)['passed']
    with PDB(out) as db:
        ti = TypeIndex(db.tpi()['records'])
        members, complete = ti.members(ti.get(cls))
        assert complete
        assert members[1].details['member_property'] == 1 and members[1].details['vbase_offset'] is None
        assert members[2].details['member_property'] == 6 and members[2].details['vbase_offset'] == 16

def test_virtualmethod_rejects_non_mfunction():
    ed, mf = _class_editor()
    proc = ed.add_procedure_type('void', (), evidence=('fixture: plain procedure',))
    with pytest.raises(PdbError, match='LF_MFUNCTION'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', proc, 0), Field('x', 'uint64', 8)],
                         allow_gaps=True)

def test_virtualmethod_rejects_bad_attributes():
    ed, mf = _class_editor()
    with pytest.raises(PdbError, match='Invalid method attribute mask'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', mf, attributes=0x400), Field('x', 'uint64', 8)],
                         allow_gaps=True)
    with pytest.raises(PdbError, match='Invalid method attribute mask'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', mf, attributes=0x1c), Field('x', 'uint64', 8)],
                         allow_gaps=True)

def test_virtualmethod_slot_offset_rules():
    ed, mf = _class_editor()
    with pytest.raises(PdbError, match='slot_offset requires an introducing'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', mf, 8, attributes=0x7), Field('x', 'uint64', 8)],
                         allow_gaps=True)
    with pytest.raises(PdbError, match='Introducing virtual method requires'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', mf, None, attributes=0x13), Field('x', 'uint64', 8)],
                         allow_gaps=True)
    with pytest.raises(PdbError, match='Duplicate member name'):
        ed.add_structure('Bad', 16, [VirtualMethod('m', mf, 0), VirtualMethod('m', mf, 8),
                                     Field('x', 'uint64', 8)], allow_gaps=True)
