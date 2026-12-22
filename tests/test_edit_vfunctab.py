"""WBCR-1: LF_VFUNCTAB (non-instance class vfptr) writer in editing.Editor."""
import struct

import pytest

from workbench import codeview, editing
from workbench.editing import Editor, Field, VFuncTab
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.types import TypeIndex
from test_edit_source_preflight import FIXTURE

def _vtable_editor():
    ed = Editor(FIXTURE)
    sig = ed.add_procedure_type('void', (), evidence=('fixture: opaque vtable slot',))
    ptr = ed.add_callable_pointer(sig)
    vt = ed.add_structure('ExampleClassVTable', 8, [Field('slot0', ptr, 0)])
    return ed, vt, sig, ptr

def test_vfunctab_write_readback(tmp_path):
    ed, vt, sig, ptr = _vtable_editor()
    vtptr = ed.add_pointer(vt)
    cls = ed.add_structure('ExampleClass', 16, [VFuncTab(vtptr), Field('x', 'uint64', 8)],
                           allow_gaps=True)
    out = tmp_path / 'out.pdb'
    assert ed.save(out)['passed']
    with PDB(out) as db:
        ti = TypeIndex(db.tpi()['records'])
        r = ti.get(cls)
        members, complete = ti.members(r)
        assert complete and len(members) == 2
        assert members[0].kind == 0x1409 and members[0].offset is None
        assert members[0].name is None and members[0].type_index == vtptr
        assert members[1].kind == 0x150d
        fl = [x for x in db.tpi()['records'] if x.index == r.field_list][0]
        assert fl.payload[:8] == struct.pack('<HHI', 0x1409, 0, vtptr)

def test_vfunctab_accepts_pointer_to_vtshape(tmp_path):
    ed, vt, sig, ptr = _vtable_editor()
    vts = ed._add(editing.encode_record(codeview.LF_VTSHAPE, struct.pack('<HH', 1, 0)))
    vtsptr = ed._add(editing.encode_record(editing.LF_POINTER, struct.pack('<II', vts, 0x1000c)))
    cls = ed.add_structure('ShapeClass', 16, [VFuncTab(vtsptr), Field('x', 'uint64', 8)],
                           allow_gaps=True)
    out = tmp_path / 'out.pdb'
    assert ed.save(out)['passed']
    with PDB(out) as db:
        ti = TypeIndex(db.tpi()['records'])
        members, complete = ti.members(ti.get(cls))
        assert complete and members[0].kind == 0x1409 and members[0].type_index == vtsptr

def test_vfunctab_rejects_non_pointer():
    ed, vt, sig, ptr = _vtable_editor()
    with pytest.raises(PdbError, match='LF_POINTER'):
        ed.add_structure('BadClass', 8, [VFuncTab(sig)], allow_gaps=True)

def test_vfunctab_rejects_pointer_to_non_udt():
    ed, vt, sig, ptr = _vtable_editor()
    ip = ed.add_pointer('int32')
    with pytest.raises(PdbError, match='complete struct/class or LF_VTSHAPE'):
        ed.add_structure('BadClass2', 8, [VFuncTab(ip)], allow_gaps=True)

def test_vfunctab_rejects_duplicate():
    ed, vt, sig, ptr = _vtable_editor()
    vtptr = ed.add_pointer(vt)
    with pytest.raises(PdbError, match='Duplicate LF_VFUNCTAB'):
        ed.add_structure('DupClass', 16, [VFuncTab(vtptr), VFuncTab(vtptr), Field('x', 'uint64', 8)],
                         allow_gaps=True)

def test_vfunctab_rejected_on_union():
    ed, vt, sig, ptr = _vtable_editor()
    vtptr = ed.add_pointer(vt)
    with pytest.raises(PdbError):
        ed.add_structure('UnionClass', 8, [VFuncTab(vtptr)], kind='union')

def test_typed_vftable_address_point_symbol(tmp_path):
    from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
    from workbench.util import file_sha256
    ed, vt, sig, ptr = _vtable_editor()
    vtptr = ed.add_pointer(vt)
    cls = ed.add_structure('ExampleClass', 16, [VFuncTab(vtptr), Field('x', 'uint64', 8)],
                           allow_gaps=True)
    base = tmp_path / 'vf.pdb'
    assert ed.save(base)['passed']
    m = _CombinedEdit(base, expected_source_sha256=file_sha256(base))
    row = dict(name='??_7ExampleClass@@6B@', type_index=vtptr, segment=1, offset=40,
               evidence='fixture vftable address point')
    m.add_metadata(m.fragment(data_symbols=[row]))
    plan = m.validate()
    assert plan['data_symbols'][0]['type_index'] == vtptr
    dest = tmp_path / 'vf_symbol.pdb'
    proof = _save_combined(m, dest)
    assert proof['new_data_symbols'] == 1
    with PDB(dest) as db:
        raw = db.msf.read_stream(db.dbi()['symbol_stream'])
        assert b'??_7ExampleClass@@6B@\x00' in raw
        pos = raw.index(b'??_7ExampleClass@@6B@\x00') - 14
        assert struct.unpack_from('<H', raw, pos + 2)[0] == 0x110d
        assert struct.unpack_from('<I', raw, pos + 4)[0] == vtptr
        assert struct.unpack_from('<I', raw, pos + 8)[0] == 40
        assert struct.unpack_from('<H', raw, pos + 12)[0] == 1
