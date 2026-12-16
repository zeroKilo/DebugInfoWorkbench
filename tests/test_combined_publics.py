"""Synthetic canonical public append combined with independently proved TPI edits."""
import copy
import json
from pathlib import Path

import pytest
from workbench import msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.public_append_transaction import publish
from workbench.public_append_differential import compare
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_completions import forward_source
from test_combined_edits import fixture, new_model
from test_edit_source_preflight import FIXTURE

PROFILE='SYNTHETIC_CANONICAL_PSI_V1'
EVIDENCE='Explicit synthetic fixture symbol coordinates'


def row(i=0, **changes):
    return dict(dict(name='AddedPublic'+str(i),segment=1,offset=0x100+i*4,flags=i%4,
                     producer_profile=PROFILE,evidence=EVIDENCE),**changes)

def native_rows(rows):
    return [{k:r[k] for k in ('name','segment','offset','flags')} for r in rows]

@pytest.mark.parametrize('count',[1,4,16])
def test_legacy_parity(tmp_path,count):
    rows=[row(i) for i in range(count)];m=new_model(FIXTURE)
    assert m.add_metadata(m.fragment(publics=rows))==count
    assert m.add_metadata(m.fragment(publics=rows))==0
    plan=m.validate();assert plan['authorizes_native_output'] is False
    assert not list(tmp_path.iterdir())
    dest=tmp_path/'candidate.pdb';proof=_save_combined(m,dest)
    old=tmp_path/'old.pdb';publish(FIXTURE,old,expected_source_sha256=file_sha256(FIXTURE),
        symbols=native_rows(rows),producer_profile=PROFILE,evidence=EVIDENCE)
    assert dest.read_bytes()==old.read_bytes()
    assert proof['changed_logical_streams']==[7,8] and proof['new_publics']==count
    assert proof['changed_type_indices']==[]
    n=new_model(FIXTURE)
    for r in reversed(rows):n.add_metadata(n.fragment(publics=[r]))
    assert m.snapshot()==n.snapshot() and m.validate()==n.validate()
    assert _save_combined(n,tmp_path/'repeat.pdb')==proof
    assert dest.read_bytes()==(tmp_path/'repeat.pdb').read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
def test_all_families(tmp_path,hashless,monkeypatch):
    base,growth,edits=fixture(tmp_path,hashless)
    source,r=forward_source(tmp_path,hashless,False,'structure',base=base)
    m=new_model(source);rows=[row(1),row(0)]
    m.add_metadata(m.fragment(edits,growth,[ENUM],[r],rows))
    plan=m.validate();n=new_model(source)
    n.add_metadata(n.fragment(publics=list(reversed(rows))))
    n.add_metadata(n.fragment(edits,growth,[ENUM],[r]))
    assert n.snapshot()==m.snapshot() and n.validate()==plan
    calls=[];original=msf.clone_with_replacements
    def counted(*a,**kw):
        calls.append(a[1]);return original(*a,**kw)
    monkeypatch.setattr(msf,'clone_with_replacements',counted)
    dest=tmp_path/'candidate.pdb';proof=_save_combined(m,dest)
    assert len(calls)==1
    assert proof['changed_logical_streams']==([2,7,8] if hashless else [2,7,8,9])
    assert proof['new_publics']==2 and proof['independent_psi_and_global_differential']
    assert compare_combined(source,dest,plan)['candidate_sha256']==proof['candidate_sha256']
    # The standalone oracle must still reject type changes.
    with pytest.raises(PdbError):compare(source,dest,symbols=native_rows(rows))
    assert _save_combined(n,tmp_path/'repeat.pdb')==proof
    assert dest.read_bytes()==(tmp_path/'repeat.pdb').read_bytes()

@pytest.mark.parametrize('bad',[dict(name=''),dict(name='é'),dict(flags=True),dict(flags=4),dict(segment=0),dict(offset=-1),dict(evidence=''),dict(producer_profile='other')])
def test_invalid_declarations(bad):
    m=new_model(FIXTURE);before=m.snapshot()
    with pytest.raises(PdbError):m.add_metadata(m.fragment(publics=[row(**bad)]))
    assert m.snapshot()==before

@pytest.mark.parametrize('bad',[row(name='main'),row(offset=0),row(segment=2)])
def test_source_admission(tmp_path,bad):
    m=new_model(FIXTURE);m.add_metadata(m.fragment(publics=[bad]));dest=tmp_path/'candidate.pdb'
    with pytest.raises(PdbError):_save_combined(m,dest)
    assert not dest.exists()

@pytest.mark.parametrize('conflict',['same_name','same_address','budget','manifest','source'])
def test_transactional_conflict(tmp_path,conflict):
    source=tmp_path/'source.pdb';source.write_bytes(FIXTURE.read_bytes());m=new_model(source)
    m.add_metadata(m.fragment(publics=[row()]));before=m.snapshot()
    if conflict=='same_name':doc=m.fragment(publics=[row(offset=0x200)])
    elif conflict=='same_address':doc=m.fragment(publics=[row(1,offset=0x100)])
    elif conflict=='budget':doc=m.fragment(publics=[row(i) for i in range(1,17)])
    else:
        doc=m.fragment(publics=[row(1)])
        if conflict=='manifest':doc['publics'][0]['flags']=3
        else:source.write_bytes(source.read_bytes()+b'x')
    with pytest.raises(PdbError):m.add_metadata(doc)
    assert m.snapshot()==before

@pytest.mark.parametrize('fault',['psi','prefix','gsi','unrelated','tpi','stream_pin','role','flags'])
def test_independent_comparison(tmp_path,fault):
    source,growth,edits=fixture(tmp_path);m=new_model(source)
    m.add_metadata(m.fragment(edits,growth,publics=[row()]));plan=m.validate()
    dest=tmp_path/'out.pdb';_save_combined(m,dest)
    if fault in ('stream_pin','role'):
        bad=copy.deepcopy(plan);bad['publics']['symbol_sha256' if fault=='stream_pin' else 'symbol_stream']='0'*64 if fault=='stream_pin' else 6
        with pytest.raises(PdbError):compare_combined(source,dest,bad)
        return
    stream={'psi':7,'prefix':8,'gsi':6,'unrelated':1,'tpi':2,'flags':8}[fault]
    with PDB(dest) as p:raw=bytearray(p.msf.read_stream(stream))
    if fault=='flags':
        with PDB(source) as p:offset=len(p.msf.read_stream(8))+4
    else:offset=0 if fault!='psi' else len(raw)-1
    raw[offset]^=1;bad=tmp_path/'bad.pdb';msf.clone_with_replacements(dest,bad,{stream:bytes(raw)})
    with pytest.raises(PdbError):compare_combined(source,bad,plan)

@pytest.mark.parametrize('fault',['occupied','revision','candidate'])
def test_publication_rollback(tmp_path,monkeypatch,fault):
    from workbench import pdb_edit_combined as combined
    m=new_model(FIXTURE);m.add_metadata(m.fragment(publics=[row()]));dest=tmp_path/'out.pdb'
    if fault=='occupied':dest.write_bytes(b'keep')
    else:
        original=combined.compare_combined
        def changed(source,candidate,plan):
            proof=original(source,candidate,plan)
            if fault=='revision':m.add_metadata(m.fragment(publics=[row(1)]))
            else:Path(candidate).write_bytes(Path(candidate).read_bytes()+b'x')
            return proof
        monkeypatch.setattr(combined,'compare_combined',changed)
    with pytest.raises(PdbError):_save_combined(m,dest)
    assert dest.read_bytes()==b'keep' if fault=='occupied' else not dest.exists()
    assert not list(tmp_path.glob('.wb-edit-combined-*'))
