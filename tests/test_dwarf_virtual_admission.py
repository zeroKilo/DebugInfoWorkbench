"""Compiler-backed virtual-table admission and negative source probes."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
from pathlib import Path
import json
from struct import pack_into

import pytest
from workbench._dwarf_model.contract import DwarfModelError, reference
from workbench._dwarf_model.virtual_admission import admit_model
from workbench.elf import inspect
from test_dwarf_source_admission import make

FIXTURE = Path(__file__).parent / 'fixtures/elf_arm32_virtuals'
SOURCE = FIXTURE / 'virtuals.stripped.so'

@pytest.fixture
def catalog():
    return json.loads((FIXTURE/'v10_r06b.json').read_text())

def row(catalog, family, ident):
    return next(r for r in catalog[family] if r['id'] == ident)

def reject(catalog, code, source=SOURCE):
    model = make(catalog, source=source)
    before = model.snapshot()
    with pytest.raises(DwarfModelError, match=code):
        admit_model(model)
    assert model.snapshot() == before

def test_full_admission(catalog, monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    model = make(catalog,source=SOURCE)
    before = model.snapshot()
    plan = admit_model(model)
    assert plan == admit_model(model) and model.snapshot() == before
    assert plan.revision == model.revision()
    t, = plan.table_rows()
    f, = plan.full_table_rows()
    assert t['address'] == 0x203d0 and t['address_point'] == 0x203d8 and t['size'] == 16
    assert [s['target_raw_value'] for s in t['slots']] == [0x102b8,0x102dc]
    assert [s['offset'] for s in f['slots']] == [8,12]
    assert [s['value'] for s in f['header']] == [0,0]
    t['slots'].clear()
    assert len(plan.table_rows()[0]['slots']) == 2
    with pytest.raises(FrozenInstanceError):
        plan.virtual_tables = ()

def test_address_point_only():
    c = json.loads((FIXTURE/'v10_r06a.json').read_text())
    p = admit_model(make(c,source=SOURCE))
    assert len(p.virtual_tables) == 1 and not p.full_tables

def test_unclaimed_overlay(catalog):
    del catalog['vtables'], catalog['full_vtables']
    p = admit_model(make(catalog,source=SOURCE))
    assert not p.virtual_tables and not p.full_tables

def test_no_historical_header_spelling_or_field_order(catalog):
    row(catalog,'types','full_table')['fields'][0]['name'] = 'top_delta'
    row(catalog,'types','full_table')['fields'][1]['name'] = 'type_info'
    row(catalog,'types','full_table')['fields'].reverse()
    row(catalog,'types','address_point')['fields'].reverse()
    p = admit_model(make(catalog,source=SOURCE))
    assert [h['name'] for h in p.full_table_rows()[0]['header']] == ['top_delta','type_info']

@pytest.mark.parametrize('change,code', [
    (lambda c:c['vtables'][0].update(address_point_offset=4),'ADDRESS_POINT'),
    (lambda c:c['vtables'][0].update(evidence=[]),'TABLE_CONTRACT'),
    (lambda c:c['vtables'][0].update(extra=True),'TABLE_CONTRACT'),
    (lambda c:c['vtables'][0].update(name='value'),'VFPTR_NAME'),
    (lambda c:c['vtables'][0].update(name='shift'),'VFPTR_NAME'),
    (lambda c:c['vtables'][0].update(pointer_type=reference('types','t_this')),'POINTER_TYPE'),
    (lambda c:c['vtables'][0].update(table_type=reference('types','t_virtual')),'TABLE_TYPE'),
    (lambda c:c['vtables'][0].update(symbol_id=reference('original_symbols','original:1:1')),'TABLE_SYMBOL'),
    (lambda c:c['vtables'][0]['slots'].reverse(),'SLOT_METHOD'),
    (lambda c:c['vtables'][0]['slots'].pop(),'TABLE_SIZE'),
    (lambda c:c['vtables'][0]['slots'][0].update(evidence=[]),'SLOT_CONTRACT'),
    (lambda c:row(c,'types','slot0_fn').update(parameters=[reference('types','t_const_this'),reference('types','t_int')]),'SLOT_SIGNATURE'),
    (lambda c:row(c,'types','slot0_fn').update(return_type=None),'SLOT_SIGNATURE'),
    (lambda c:row(c,'types','slot0_fn').update(variadic=True),'SLOT_SIGNATURE'),
    (lambda c:row(c,'types','address_point')['fields'][0].update(access='private'),'SLOT_LAYOUT'),
    (lambda c:c.pop('vtables'),'FULL_CONTRACT'),
    (lambda c:c['full_vtables'][0].update(evidence=[]),'FULL_CONTRACT'),
    (lambda c:c['full_vtables'][0].update(full_type=reference('types','address_point')),'FULL_OBJECT'),
    (lambda c:row(c,'types','full_table')['fields'][2].update(type=reference('types','slot1_ptr')),'FULL_SLOT'),
    (lambda c:row(c,'types','full_table')['fields'][0].update(type=reference('types','opaque_rtti')),'OFFSET_TYPE'),
    (lambda c:row(c,'types','full_table')['fields'][1].update(type=reference('types','t_this')),'RTTI_TYPE'),
    (lambda c:row(c,'types','full_table')['fields'][2].update(access='private'),'FULL_LAYOUT'),
])
def test_bad_overlay(catalog, change, code):
    change(catalog)
    reject(catalog, 'VIRTUAL_ADMISSION_'+code)

@pytest.mark.parametrize('offset,value,code', [
    (0x3d0,1,'HEADER_OR_ADDEND'),
    (0x3d4,1,'HEADER_OR_ADDEND'),
    (0x3d8,1,'HEADER_OR_ADDEND'),
    (0x268,0x203d0,'RELOCATION_COVERAGE'),
    (0x268,0x203d7,'RELOCATION_COVERAGE'),
    (0x26c,0x202,'SLOT_RELOCATION'),
    (0x26c,0x103,'SLOT_RELOCATION'),
    (0x278,0x203d8,'SLOT_RELOCATION'),
    (0x2a0,0x203dc,'SLOT_RELOCATION'),
])
def test_modified_physical_evidence(catalog,tmp_path,offset,value,code):
    raw=bytearray(SOURCE.read_bytes())
    pack_into('<I',raw,offset,value)
    target=tmp_path/'mutated.so'
    target.write_bytes(raw)
    reject(catalog,'VIRTUAL_ADMISSION_'+code,source=target)

@pytest.mark.parametrize('tag,value,code', [(17,0x269,'REL_DYNAMIC_BINDING'),(19,4,'DYNAMIC_REL'),(6,0x158,'REL_LINK'),(20,7,'DYNAMIC_PLT')])
def test_dynamic_binding(catalog,tmp_path,tag,value,code):
    raw=bytearray(SOURCE.read_bytes())
    for offset in range(0x3e0,0x450,8):
        if int.from_bytes(raw[offset:offset+4],'little')==tag:
            pack_into('<I',raw,offset+4,value)
            break
    else:
        pytest.fail('fixture tag missing')
    target=tmp_path/'mutated.so'
    target.write_bytes(raw)
    reject(catalog,'VIRTUAL_ADMISSION_'+code,source=target)

def test_source_drift(catalog,tmp_path,monkeypatch):
    from workbench._dwarf_model import virtual_admission as va
    target=tmp_path/'source.so'
    target.write_bytes(SOURCE.read_bytes())
    m=make(catalog,source=target)
    old=va._table_rows
    def drift(*a):
        result=old(*a)
        target.write_bytes(target.read_bytes()+b'x')
        return result
    monkeypatch.setattr(va,'_table_rows',drift)
    with pytest.raises(DwarfModelError):
        admit_model(m)

def test_unsupported_dynamic_encoding(catalog,tmp_path):
    raw=bytearray(SOURCE.read_bytes())
    # Replace the SONAME tag with DT_RELA; the qualified source uses REL.
    pack_into('<II',raw,0x3e0,7,0x268)
    target=tmp_path/'mutated.so'
    target.write_bytes(raw)
    reject(catalog,'VIRTUAL_ADMISSION_RELOCATION_ENCODING',source=target)

def test_relocation_section_link(catalog,tmp_path):
    raw=bytearray(SOURCE.read_bytes())
    # ELF32 section header 4 is the main REL table; point sh_link at .symtab.
    pack_into('<I',raw,0x7d4+4*40+24,16)
    target=tmp_path/'mutated.so'
    target.write_bytes(raw)
    reject(catalog,'VIRTUAL_ADMISSION_REL_LINK',source=target)

def test_revision_drift(catalog,monkeypatch):
    from workbench._dwarf_model import virtual_admission as va
    model=make(catalog,source=SOURCE)
    old=va._table_rows
    def drift(*a):
        result=old(*a)
        model.add_metadata(model.fragment(types=[dict(id='new_type',kind='base',name='unsigned',size=4,encoding='unsigned',state='RETAIN_COMPLETE',evidence=['test'])]))
        return result
    monkeypatch.setattr(va,'_table_rows',drift)
    with pytest.raises(DwarfModelError,match='VIRTUAL_ADMISSION_REVISION_DRIFT'):
        admit_model(model)
