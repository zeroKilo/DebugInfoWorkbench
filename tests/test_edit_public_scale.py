"""Large canonical append batches: order, exact counts, conflicts, rollback."""
import pytest
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_publics import row
from test_edit_source_preflight import FIXTURE


def _rows(count):
    result=[]
    for i in range(count):
        value=row(i)
        del value['producer_profile']
        result.append(value)
    return result

def _model(count, **limits):
    return _CombinedEdit(FIXTURE,expected_source_sha256=file_sha256(FIXTURE),
        budget=dict(public_rows=count,candidate_publics=count+32,
                    candidate_symbols=count+64,**limits))

@pytest.mark.parametrize('count',[128,1000,1024])
@pytest.mark.parametrize('mixed',[False,True])
def test_large_public_batch_order_and_inventory(tmp_path,count,mixed):
    rows=_rows(count)
    a=_model(count);b=_model(count)
    a.add_metadata(a.fragment(publics=rows,additions=[ENUM] if mixed else []))
    for start in range(count,0,-128):
        b.add_metadata(b.fragment(publics=list(reversed(rows[max(0,start-128):start]))))
    if mixed:b.add_metadata(b.fragment(additions=[ENUM]))
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    plan=a.validate();first=tmp_path/'first.pdb';second=tmp_path/'second.pdb'
    proof=_save_combined(a,first)
    assert proof==_save_combined(b,second) and first.read_bytes()==second.read_bytes()
    assert proof['new_publics']==count
    with PDB(FIXTURE) as source,PDB(first) as candidate:
        original=source.publics();observed=candidate.publics()
        assert observed[:len(original)]==original
        assert [(p.name,p.segment,p.offset,p.flags) for p in observed[len(original):]]==[(r['name'],r['segment'],r['offset'],r['flags']) for r in rows]
    assert compare_combined(FIXTURE,first,plan,budget=a._budget)['candidate_sha256']==proof['candidate_sha256']

@pytest.mark.parametrize('kind',['count','name','address','casefold'])
def test_large_batch_conflict_rolls_back(tmp_path,kind):
    m=_model(1024);rows=_rows(1024)
    if kind=='count':
        m.add_metadata(m.fragment(publics=rows));before=m.snapshot()
        with pytest.raises(PdbError,match='PUBLICS_COUNT'):
            m.add_metadata(m.fragment(publics=_rows(1025)[-1:]))
        assert before==m.snapshot()
    else:
        rows[-1]=dict(rows[-1],**({'name':rows[0]['name']} if kind=='name' else {'offset':rows[0]['offset']} if kind=='address' else {'name':rows[0]['name'].upper()}))
        before=m.snapshot()
        if kind!='casefold':
            with pytest.raises(PdbError,match='CONFLICT'):
                m.add_metadata(m.fragment(publics=rows))
            assert before==m.snapshot()
        else:
            m.add_metadata(m.fragment(publics=rows))
            with pytest.raises(PdbError,match='IDENTITY_PREFLIGHT_REJECTED'):
                _save_combined(m,tmp_path/'held.pdb')
    assert not list(tmp_path.iterdir())
