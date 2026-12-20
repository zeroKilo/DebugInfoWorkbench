"""Per-editor resource options, legacy parity and fail-closed publication."""
from dataclasses import FrozenInstanceError
import json
from pathlib import Path

import pytest
from workbench.pdb_edit_budget import _budget
from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.util import file_sha256
from workbench.archive import Archive, write_zip
from workbench.context import Context
from test_combined_publics import row
from test_edit_source_preflight import FIXTURE
from test_combined_edits import fixture


def model(limits=None, source=FIXTURE):
    return _CombinedEdit(source, expected_source_sha256=file_sha256(source), budget=limits)

@pytest.mark.parametrize('bad',[{'public_rows':0},{'public_rows':True},{'public_rows':-1},
    {'public_rows':1025},{'public_rows':1.5},{'metadata_bytes':'200'},
    {'unknown':1},{'existing_publics':65},{'census_symbols':32},[],{'candidate_publics':145}])
def test_invalid_options(bad):
    with pytest.raises(PdbError,match='PDB_EDIT_BUDGET_'):
        _budget(bad)

def test_policy_detached_immutable():
    options={'public_rows':2};m=model(options);options['public_rows']=1
    assert m._budget.public_rows==2
    with pytest.raises(FrozenInstanceError):m._budget.public_rows=3
    assert model()._budget.public_rows==16

def test_resource_limits_not_part_of_metadata_identity(tmp_path):
    a=model();b=model({'public_rows':1});data=a.fragment(publics=[row()])
    a.add_metadata(data);b.add_metadata(data)
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    assert _save_combined(a,tmp_path/'a.pdb')==_save_combined(b,tmp_path/'b.pdb')
    assert (tmp_path/'a.pdb').read_bytes()==(tmp_path/'b.pdb').read_bytes()

def test_aggregate_public_row_limit_rollback():
    m=model({'public_rows':2});m.add_metadata(m.fragment(publics=[row(0),row(1)]))
    before=m.snapshot()
    with pytest.raises(PdbError,match='PUBLICS_COUNT'):m.add_metadata(m.fragment(publics=[row(2)]))
    assert m.snapshot()==before
    assert m.add_metadata(m.fragment(publics=[row(0)]))==0

def test_metadata_exact_and_over(tmp_path):
    a=model();doc=a.fragment(publics=[row()]);a.add_metadata(doc);size=len(a.snapshot())
    b=model({'metadata_bytes':size});b.add_metadata(doc);assert b.snapshot()==a.snapshot()
    c=model({'metadata_bytes':size-1});before=c.snapshot()
    with pytest.raises(PdbError,match='BYTE_BUDGET'):c.add_metadata(doc)
    assert c.snapshot()==before
    path=tmp_path/'metadata.json';path.write_bytes(a.snapshot()+b' ')
    with pytest.raises(PdbError,match='BYTE_BUDGET'):b.add_metadata(path)
    assert b.snapshot()==a.snapshot()

def test_fixed_row_limit_rollback(tmp_path):
    source,_,rows=fixture(tmp_path);m=model({'fixed_rows':1},source)
    before=m.snapshot()
    with pytest.raises(PdbError,match='ROW_BUDGET'):m.add_metadata(m.fragment(edits=rows))
    assert m.snapshot()==before

def test_over_default_public_batch(tmp_path):
    rows=[row(i) for i in range(17)];m=model()
    with pytest.raises(PdbError,match='PUBLICS_COUNT'):m.add_metadata(m.fragment(publics=rows))
    m=model({'public_rows':17});m.add_metadata(m.fragment(publics=rows))
    proof=_save_combined(m,tmp_path/'out.pdb');assert proof['new_publics']==17
    assert _save_combined(m,tmp_path/'repeat.pdb')==proof
    with pytest.raises(PdbError,match='SYMBOL_COUNT'):compare_combined(FIXTURE,tmp_path/'out.pdb',m.validate())

@pytest.mark.parametrize('options,reason',[({'source_bytes':1},'SOURCE_BUDGET'),
    ({'public_source_bytes':1},'SOURCE_SIZE_BUDGET'),({'source_index_bytes':1},'SOURCE_INDEX_BYTE_BUDGET'),
    ({'tpi_records':1},'TPI_RECORD_BUDGET'),({'logical_bytes':1},'STREAM_BUDGET'),
    ({'stream_count':1},'STREAM_COUNT'),({'candidate_publics':1},'CANDIDATE_COUNT_BUDGET'),
    ({'candidate_index_bytes':1},'CANDIDATE_INDEX_BYTE_BUDGET'),
    ({'public_candidate_bytes':1},'PUBLIC_FILE_BUDGET')])
def test_rejected_budget_no_publication(tmp_path,options,reason):
    output=tmp_path/'out.pdb';digest=file_sha256(FIXTURE)
    with pytest.raises(PdbError,match=reason):
        m=model(options);m.add_metadata(m.fragment(publics=[row()]));_save_combined(m,output)
    assert not list(tmp_path.iterdir()) and file_sha256(FIXTURE)==digest

def test_public_api_options(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip',{'original.pdb':FIXTURE})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        options={'public_rows':1};editor=ctx.pdb.edit('original.pdb',resource_limits=options)
        options['public_rows']=2
        editor.add_metadata(editor.fragment(publics=[row()]))
        with pytest.raises(PdbError,match='PUBLICS_COUNT'):editor.add_metadata(editor.fragment(publics=[row(1)]))
        assert editor.save('edited.pdb')['new_publics']==1
        assert ctx.pdb.edit('original.pdb').snapshot()['publics']==[]
