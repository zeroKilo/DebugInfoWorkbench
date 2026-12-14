"""Canonical source and symbol admission, without native emission."""
from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest
from workbench._dwarf_model.admission import admit
from workbench._dwarf_model.contract import DwarfModelError, KEYS, reference
from workbench._dwarf_model.model import MetadataModel
from dwarf_canonical_fixtures import catalog as frozen, SOURCE, E

@pytest.fixture(scope='module')
def catalog():
    return frozen("recovered_c11")

def make(snapshot, *, source=SOURCE):
    model = MetadataModel(source, language=snapshot['policy']['language'])
    rows = {k: deepcopy(snapshot[k]) for k in KEYS if k in snapshot}
    model.add_metadata(model.fragment(**rows))
    return model

def reject(snapshot, code):
    model = make(snapshot)
    old = model.snapshot()
    with pytest.raises(DwarfModelError, match=code):
        admit(model)
    assert model.snapshot() == old

def test_admit_deterministic_without_permissions(catalog, monkeypatch):
    from workbench.dwarf_encoding import _Dwarf
    def forbidden(*args, **kwargs):
        pytest.fail('non-emitting stage invoked native encoder')
    monkeypatch.setattr(_Dwarf, '__init__', forbidden)
    model = make(catalog)
    before = model.snapshot()
    plan = admit(model)
    assert plan == admit(model)
    assert plan.revision == model.revision()
    assert len(plan.symbols) == 5 and len(plan.function_bindings) == 3
    assert model.snapshot() == before
    with pytest.raises(FrozenInstanceError):
        plan.revision = 'wrong'
    rows = plan.symbol_rows()
    rows.clear()
    assert len(plan.symbol_rows()) == 5
    assert plan.source_sha256 == model.source['sha256']

@pytest.mark.parametrize('changes', [dict(name='wrong'), dict(size=52), dict(binding=0),
    dict(visibility=1), dict(raw_other=1), dict(table='.symtab'), dict(section_index=5),
    dict(address=4636,raw_value=4636)])
def test_physical_facts(catalog, changes):
    snap = deepcopy(catalog)
    snap['original_symbols'][0].update(changes)
    reject(snap, 'ADMISSION_ORIGINAL_MISMATCH')

@pytest.mark.parametrize('changes,code', [
    (dict(evidence=[]),'ADMISSION_EVIDENCE_REQUIRED'),
    (dict(binding=8),'ADMISSION_SYMBOL_NAME_BINDING'),
    (dict(name=''),'ADMISSION_SYMBOL_NAME_BINDING'),
    (dict(unknown=True),'ADMISSION_SYMBOL_FIELDS'),
    (dict(address=4632,raw_value=4632),'ADMISSION_ORIGINAL_RANGE_OVERLAP'),
    (dict(size=44),'ADMISSION_RECOVERED_RANGE_OVERLAP'),
    (dict(address=0,raw_value=0),'ADMISSION_RANGE_OUTSIDE_SECTION'),
])
def test_recovered_rejection(catalog, changes, code):
    snap = deepcopy(catalog)
    snap['recovered_symbols'][0].update(changes)
    reject(snap, code)

def test_missing_unit(catalog):
    snap = deepcopy(catalog)
    del snap['units']
    reject(snap, 'ADMISSION_SINGLE_UNIT_REQUIRED')

def test_wrong_symbol_kind(catalog):
    snap = deepcopy(catalog)
    snap['functions'][0]['symbol'] = reference('recovered_symbols','recovered:private_bss')
    reject(snap, 'ADMISSION_FUNCTION_SYMBOL_KIND')

def test_duplicate_function(catalog):
    snap = deepcopy(catalog)
    snap['functions'].append(dict(snap['functions'][0],id='duplicate'))
    reject(snap, 'ADMISSION_DUPLICATE_FUNCTION_SYMBOL')

def test_typed_entry(catalog):
    snap = frozen("experimental_typed_entry")
    plan = admit(make(snap))
    assert sum(r['effective_size'] is None for r in plan.symbol_rows().values()) == 2
    assert len(plan.function_bindings) == 3
    snap['typed_entry_only'].pop()
    reject(snap, 'ADMISSION_TYPED_ENTRY_CONTRACT')

@pytest.mark.parametrize('field,value,code', [('name','wrong','ADMISSION_ENTRY_IDENTITY'),
    ('source_sha256','0'*64,'ADMISSION_ENTRY_IDENTITY'),('address_attribute','high_pc','ADMISSION_ENTRY_POLICY')])
def test_entry_source(field,value,code):
    snap = frozen("entries_entry_pc")
    assert len(admit(make(snap)).entries) == 2
    snap['entry_identities'][0][field] = value
    reject(snap, code)

def test_alias_chain(catalog):
    snap = deepcopy(catalog)
    sym = snap['recovered_symbols'][0]
    alias = dict(id='same', target_id=reference('recovered_symbols',sym['id']), name='alias_a',
                 raw_value=sym['raw_value'],size=sym['size'],binding=0,visibility=0,evidence=E)
    snap['aliases'] = [dict(alias,id='earlier',name='alias_b',target_id=reference('aliases','same')),alias]
    plan = admit(make(snap))
    rows = plan.symbol_rows()
    assert rows['aliases','earlier']['address'] == sym['address']
    assert rows['aliases','same']['size'] == sym['size']
    snap['aliases'][0]['name'] = sym['name']
    reject(snap,'ADMISSION_ALIAS_NAME_COLLISION')

def test_source_drift(catalog,tmp_path):
    path = tmp_path/'source.so'
    path.write_bytes(SOURCE.read_bytes())
    model = make(catalog, source=path)
    path.write_bytes(path.read_bytes()+b'x')
    with pytest.raises(DwarfModelError):
        admit(model)
