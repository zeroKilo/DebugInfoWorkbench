"""One call-local public preparation per save; independent candidate checks remain."""
import shutil
import pytest
from workbench import pdb_edit_combined as combined
from workbench.errors import PdbError
from workbench.util import file_sha256
from test_edit_public_scale import _model, _rows
from test_edit_source_preflight import FIXTURE
from test_combined_additions import ENUM

@pytest.mark.parametrize('mixed',[False,True])
def test_prepare_once_per_save(tmp_path,monkeypatch,mixed):
    m=_model(128);m.add_metadata(m.fragment(publics=_rows(128),additions=[ENUM] if mixed else []))
    prepare=combined._plan_publics;compare=combined.compare_combined;calls=[];checks=[]
    def counted(*args,**kwargs):
        calls.append(kwargs.get('build',False))
        return prepare(*args,**kwargs)

    def compared(*args,**kwargs):
        checks.append(True)
        return compare(*args,**kwargs)
    monkeypatch.setattr(combined,'_plan_publics',counted)
    monkeypatch.setattr(combined,'compare_combined',compared)
    plan=m.validate();assert calls==[False] and not checks and not list(tmp_path.iterdir())
    proof=combined._save_combined(m,tmp_path/'one.pdb')
    assert calls==[False,True] and checks==[True]
    assert combined._save_combined(m,tmp_path/'two.pdb')==proof
    assert calls==[False,True,True] and checks==[True,True]
    assert m.validate()==plan and calls==[False,True,True,False]
    assert (tmp_path/'one.pdb').read_bytes()==(tmp_path/'two.pdb').read_bytes()

def test_preparation_does_not_survive_source_drift(tmp_path):
    src=tmp_path/'source.pdb';shutil.copyfile(FIXTURE,src)
    m=combined._CombinedEdit(src,expected_source_sha256=file_sha256(src));m.add_metadata(m.fragment(publics=_rows(1)))
    m.validate();src.write_bytes(src.read_bytes()+b'x')
    with pytest.raises(PdbError,match='STALE_SOURCE_SHA256'):
        combined._save_combined(m,tmp_path/'held.pdb')
    assert not (tmp_path/'held.pdb').exists()

def test_preparation_does_not_bypass_independent_comparison(tmp_path,monkeypatch):
    m=_model(1);m.add_metadata(m.fragment(publics=_rows(1)))
    prepare=combined._plan_publics
    def corrupt(*args,**kwargs):
        plan,replacements=prepare(*args,**kwargs)
        if kwargs.get('build'):
            sid=plan['symbol_stream'];raw=bytearray(replacements[sid]);raw[-1]^=1;replacements[sid]=bytes(raw)
        return plan,replacements
    monkeypatch.setattr(combined,'_plan_publics',corrupt)
    with pytest.raises(PdbError):combined._save_combined(m,tmp_path/'held.pdb')
    assert not list(tmp_path.iterdir())
