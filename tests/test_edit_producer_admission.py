"""Content-selected packed PSI admission with exact legacy and rejection parity."""
import json

import pytest
from workbench import msf
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.public_append_transaction import publish
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_edits import fixture
from test_combined_publics import row, native_rows, EVIDENCE
from test_edit_family_budgets import model
from test_edit_source_preflight import FIXTURE


def automatic(i=0, **changes):
    value=row(i, **changes)
    del value['producer_profile']
    return value

@pytest.mark.parametrize('count',[1,4,16])
def test_automatic_exact_legacy_native_parity(tmp_path,count):
    m=model();old=model();rows=[automatic(i) for i in range(count)]
    m.add_metadata(m.fragment(publics=rows));old.add_metadata(old.fragment(publics=[row(i) for i in range(count)]))
    plan=m.validate();admission=plan['publics']['admission']
    assert admission['geometry']=='CONTENT_DETECTED_PACKED_PSI_V1'
    assert admission['observed_components']==['DBI','GSI','IPI','PSI','TPI']
    assert admission['source_sha256']==file_sha256(FIXTURE)
    assert admission['symbol_framing']=='packed'
    assert admission['original_publics']==admission['psi_hash_entries']==admission['psi_address_entries']
    assert admission['pe_section_binding_certified'] is False
    assert admission['whole_pdb_dependency_closure_certified'] is False
    assert plan['authorizes_native_output'] is False
    assert 'OBSERVED_PACKED_PSI_GEOMETRY_ONLY' in plan['explicit_holds']
    assert 'SYNTHETIC_CANONICAL_SOURCE_ONLY' not in plan['explicit_holds']
    assert 'producer_profile' not in json.loads(m.snapshot())['publics'][0]
    assert 'admission' not in old.validate()['publics']
    assert not list(tmp_path.iterdir())
    a=tmp_path/'auto.pdb';b=tmp_path/'legacy.pdb'
    proof=_save_combined(m,a);_save_combined(old,b)
    assert a.read_bytes()==b.read_bytes()
    assert compare_combined(FIXTURE,a,plan)['candidate_sha256']==proof['candidate_sha256']
    assert _save_combined(m,tmp_path/'repeat.pdb')==proof
    assert a.read_bytes()==(tmp_path/'repeat.pdb').read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
def test_mixed_types_and_selection_modes(tmp_path,hashless):
    source,growth,edits=fixture(tmp_path,hashless);m=model(source);n=model(source)
    m.add_metadata(m.fragment(edits=edits,resize=growth,additions=[ENUM],publics=[row(0),automatic(1)]))
    n.add_metadata(n.fragment(publics=[automatic(1)]))
    n.add_metadata(n.fragment(edits=edits,resize=growth,additions=[ENUM],publics=[row(0)]))
    assert m.snapshot()==n.snapshot() and m.validate()==n.validate()
    a=tmp_path/'a.pdb';b=tmp_path/'b.pdb'
    assert _save_combined(m,a)==_save_combined(n,b)
    assert a.read_bytes()==b.read_bytes()

@pytest.mark.parametrize('bad',[None,'AUTO','CONTENT_DETECTED_PACKED_PSI_V1','other',True])
def test_caller_cannot_attest_detected_geometry(bad):
    m=model();before=m.snapshot()
    with pytest.raises(PdbError,match='PUBLICS_PROFILE'):
        m.add_metadata(m.fragment(publics=[row(producer_profile=bad)]))
    assert m.snapshot()==before

@pytest.mark.parametrize('changes,reason',[(dict(name='main'),'IDENTITY_PREFLIGHT'),
    (dict(offset=0),'IDENTITY_PREFLIGHT'),(dict(segment=2),'SEGMENT_NOT_PRESENT'),
    (dict(evidence=''),'PUBLICS_EVIDENCE')])
def test_automatic_identity_rejections(tmp_path,changes,reason):
    m=model();out=tmp_path/'out.pdb'
    with pytest.raises(PdbError,match=reason):
        m.add_metadata(m.fragment(publics=[automatic(**changes)]));_save_combined(m,out)
    assert not list(tmp_path.iterdir())

@pytest.mark.parametrize('fault',['psi_extension','psi_address','gsi'])
def test_damaged_source_is_not_admitted(tmp_path,fault):
    with PDB(FIXTURE) as pdb:
        roles=pdb.dbi();sid=roles['global_stream' if fault=='gsi' else 'public_stream']
        data=bytearray(pdb.msf.read_stream(sid))
    data[8 if fault=='psi_extension' else -1 if fault=='psi_address' else 0]^=1
    source=tmp_path/'damaged.pdb';msf.clone_with_replacements(FIXTURE,source,{sid:bytes(data)})
    digest=file_sha256(source)
    for declaration in (automatic(),row()):
        m=model(source);m.add_metadata(m.fragment(publics=[declaration]))
        with pytest.raises(PdbError):_save_combined(m,tmp_path/'out.pdb')
    assert file_sha256(source)==digest and list(tmp_path.iterdir())==[source]

@pytest.mark.parametrize('limits,reason',[({'public_source_bytes':1},'SOURCE_SIZE_BUDGET'),
    ({'existing_publics':1},'SYNTHETIC_SYMBOL_BUDGET'),({'candidate_publics':1},'CANDIDATE_COUNT_BUDGET')])
def test_automatic_does_not_bypass_budgets(tmp_path,limits,reason):
    m=model(limits=limits);m.add_metadata(m.fragment(publics=[automatic()]))
    with pytest.raises(PdbError,match=reason):_save_combined(m,tmp_path/'out.pdb')
    assert not list(tmp_path.iterdir())

def test_legacy_standalone_still_requires_selector(tmp_path):
    with pytest.raises(PdbError,match='UNSUPPORTED_PRODUCER_PROFILE'):
        publish(FIXTURE,tmp_path/'out.pdb',expected_source_sha256=file_sha256(FIXTURE),
            symbols=native_rows([row()]),producer_profile=None,evidence=EVIDENCE)
    assert not list(tmp_path.iterdir())

def test_public_api_conflict_and_save(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip',{'original.pdb':FIXTURE})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        editor=ctx.pdb.edit('original.pdb');draft=editor.fragment(publics=[automatic()])
        assert editor.add_metadata(draft)==1 and editor.add_metadata(draft)==0
        before=editor.snapshot()
        with pytest.raises(PdbError,match='PUBLIC_CONFLICT'):
            editor.add_metadata(editor.fragment(publics=[row()]))
        assert editor.snapshot()==before
        assert editor.validate()['publics']['admission']['geometry']=='CONTENT_DETECTED_PACKED_PSI_V1'
        assert not ctx.emit.entries
        proof=editor.save('edited.pdb');assert proof['new_publics']==1

@pytest.mark.parametrize('fault',['psi','prefix','unrelated'])
def test_automatic_candidate_oracle(tmp_path,fault):
    m=model();m.add_metadata(m.fragment(publics=[automatic()]));plan=m.validate()
    out=tmp_path/'out.pdb';_save_combined(m,out)
    with PDB(out) as pdb:
        roles=pdb.dbi();sid={'psi':roles['public_stream'],'prefix':roles['symbol_stream'],'unrelated':1}[fault]
        raw=bytearray(pdb.msf.read_stream(sid))
    raw[-1 if fault=='psi' else 0]^=1
    bad=tmp_path/'bad.pdb';msf.clone_with_replacements(out,bad,{sid:bytes(raw)})
    with pytest.raises(PdbError):compare_combined(FIXTURE,bad,plan)

def test_automatic_source_drift_no_publication(tmp_path):
    source=tmp_path/'source.pdb';source.write_bytes(FIXTURE.read_bytes());m=model(source)
    m.add_metadata(m.fragment(publics=[automatic()]));m.validate()
    source.write_bytes(source.read_bytes()+b'x')
    with pytest.raises(PdbError,match='STALE_SOURCE_SHA256'):_save_combined(m,tmp_path/'out.pdb')
    assert list(tmp_path.iterdir())==[source]
