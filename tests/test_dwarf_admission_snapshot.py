"""One snapshot per generation; shared admission must retain all checks."""
import pytest
from workbench._dwarf_model.model import MetadataModel
from workbench._dwarf_model.native_generation import generate_companion
from workbench._dwarf_model.contract import DwarfModelError
from workbench._dwarf_model.type_admission import validate_types
from workbench._dwarf_model.admission import SymbolPlan
from test_dwarf_source_admission import make
from dwarf_canonical_fixtures import catalog as frozen, SOURCE

@pytest.mark.parametrize('typed',[True,False])
def test_single_generation_snapshot(monkeypatch,typed):
    m=make(frozen('recovered_c11' if typed else 'symbols_only'))
    original=m.snapshot
    calls=[]
    def counted():
        calls.append(1)
        return original()
    monkeypatch.setattr(m,'snapshot',counted)
    result=generate_companion(m)
    assert len(calls)==1 and len(result.symbols)==5
    assert bool(result.offsets)==typed

def test_symbol_only_single_decode(monkeypatch):
    m=make(frozen('symbols_only'))
    original=SymbolPlan.symbol_rows; calls=[]
    def counted(plan):
        calls.append(1)
        return original(plan)
    monkeypatch.setattr(SymbolPlan,'symbol_rows',counted)
    assert len(generate_companion(m).symbols)==5
    assert len(calls)==1

def test_standalone_validation_still_checks_digest():
    model=MetadataModel(SOURCE,language='c++')
    snapshot=model.snapshot()
    snapshot['policy']['language']='c11'
    with pytest.raises(DwarfModelError,match='SNAPSHOT_DIGEST'):
        validate_types(snapshot)

def test_symbol_only_malformed_geometry_rejected():
    snap=frozen('symbols_only')
    snap['recovered_symbols'][0]['raw_value']^=1
    with pytest.raises(DwarfModelError,match='SYMBOL_ISA_GEOMETRY'):
        generate_companion(make(snap))
