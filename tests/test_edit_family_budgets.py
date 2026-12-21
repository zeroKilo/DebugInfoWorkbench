"""Shared edit-family budgets; exact boundaries and native publication controls."""
import hashlib

import pytest
from workbench import editing
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_budget import _budget
from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_source import read_edit_tpi
from workbench.util import file_sha256
from test_combined_additions import STRUCT, ENUM
from test_combined_procedures import direct_source
from test_combined_edits import fixture
from test_edit_resize import make_diamond, declarations
from test_edit_source_preflight import FIXTURE


def model(source=FIXTURE, limits=None):
    return _CombinedEdit(source, expected_source_sha256=file_sha256(source), budget=limits)

def wide_struct(count, name='WideStructure', name_width=0):
    return dict(STRUCT, name=name, size=count*4, members=[
        dict(name=(f'M{i:05d}').ljust(name_width,'X'), type_index=0x75, offset=i*4) for i in range(count)])

def wide_enum(count, name='WideEnum'):
    return dict(ENUM, name=name, enumerators=[[f'Value{i}',i] for i in range(count)])

def many_forwards(tmp, count):
    editor=editing.Editor(FIXTURE)
    indices=[editor.add_forward(f'Forward{i:04d}') for i in range(count)]
    source=tmp/'forward.pdb'
    assert editor.save(source)['passed']
    with PDB(source) as pdb:
        native=read_edit_tpi(pdb,pdb.tpi()['records'])
    rows=[dict(index=ix,record_sha256=hashlib.sha256(native.rows[ix-0x1000]).hexdigest(),
               declaration=dict(STRUCT,name=f'Forward{i:04d}')) for i,ix in enumerate(indices)]
    return source,rows

def many_owners(tmp,count):
    editor=editing.Editor(FIXTURE)
    root=editor.add_structure('BudgetRoot',4,[editing.Field('X','uint32',0)])
    sizes={root:8}
    for i in range(count-1):
        ix=editor.add_structure(f'BudgetParent{i:04d}',4,[editing.Field('Root',root,0)])
        sizes[ix]=8
    source=tmp/'many_owners.pdb'
    assert editor.save(source)['passed']
    return source,dict(root_index=root,layouts=declarations(source,root,sizes))

def save_pair(source, limits, fragment, tmp):
    m=model(source,limits);m.add_metadata(m.fragment(**fragment));plan=m.validate()
    out=tmp/'candidate.pdb';proof=_save_combined(m,out)
    checked=compare_combined(source,out,plan,budget=limits)
    assert checked=={k:proof[k] for k in checked}
    repeat=tmp/'repeat.pdb';assert _save_combined(m,repeat)==proof and repeat.read_bytes()==out.read_bytes()
    assert file_sha256(source)==plan['source_sha256']
    return proof

@pytest.mark.parametrize('key',['resize_owners','resize_members','addition_rows','completion_rows','type_members','enum_values','procedure_parameters','procedure_evidence','dependency_edges','candidate_tpi_records','candidate_bytes'])
def test_invalid_family_option(key):
    with pytest.raises(PdbError,match='PDB_EDIT_BUDGET_INVALID'):_budget({key:True})
    with pytest.raises(PdbError,match='PDB_EDIT_BUDGET_INVALID'):_budget({key:0})

def test_large_additions_and_fields(tmp_path):
    rows=[wide_struct(33)]+[wide_enum(33)]+[dict(STRUCT,name=f'Extra{i:04d}') for i in range(63)]
    m=model();before=m.snapshot()
    with pytest.raises(PdbError,match='DECLARATION_BUDGET'):m.add_metadata(m.fragment(additions=rows))
    assert m.snapshot()==before
    proof=save_pair(FIXTURE,dict(addition_rows=65,type_members=33,enum_values=33),dict(additions=rows),tmp_path)
    assert len(proof['appended_type_indices'])==130

@pytest.mark.parametrize('key,row,reason',[('type_members',wide_struct(33),'MEMBER_BUDGET'),('enum_values',wide_enum(33),'ENUMERATOR_BUDGET')])
def test_default_and_exact_member_limits(tmp_path,key,row,reason):
    m=model();before=m.snapshot()
    with pytest.raises(PdbError,match=reason):m.add_metadata(m.fragment(additions=[row]))
    assert m.snapshot()==before
    expanded=model(limits={key:33});expanded.add_metadata(expanded.fragment(additions=[row]));expanded.validate()
    tight=model(limits={key:32});before=tight.snapshot()
    with pytest.raises(PdbError,match=reason):tight.add_metadata(expanded.fragment(additions=[row]))
    assert tight.snapshot()==before

def test_cumulative_addition_limit():
    m=model(limits={'addition_rows':1});m.add_metadata(m.fragment(additions=[STRUCT]));before=m.snapshot()
    with pytest.raises(PdbError,match='DECLARATION_BUDGET'):m.add_metadata(m.fragment(additions=[ENUM]))
    assert m.snapshot()==before

def test_fieldlist_representation_boundary():
    # 468 wide members fit one LF_FIELDLIST record; 469 need two fragments.
    single=model(limits={'type_members':468})
    assert single.add_metadata(single.fragment(additions=[wide_struct(468,name_width=128)]))==1
    assert single.validate()['additions'][0]['fragment_count']==1
    m=model(limits={'type_members':469})
    assert m.add_metadata(m.fragment(additions=[wide_struct(469,name_width=128)]))==1
    plan=m.validate()
    assert plan['additions'][0]['fragment_count']==2

def test_completion_count_and_width(tmp_path):
    source,rows=many_forwards(tmp_path,65)
    rows[0]['declaration']=wide_struct(33,rows[0]['declaration']['name'])
    m=model(source);before=m.snapshot()
    with pytest.raises(PdbError,match='DECLARATION_BUDGET'):m.add_metadata(m.fragment(completions=rows))
    assert m.snapshot()==before
    proof=save_pair(source,dict(completion_rows=65,type_members=33),dict(completions=rows),tmp_path)
    assert len(proof['appended_type_indices'])==65 and len(proof['changed_type_indices'])==65

def test_cumulative_completion_limit(tmp_path):
    source,rows=many_forwards(tmp_path,2);m=model(source,{'completion_rows':1})
    m.add_metadata(m.fragment(completions=rows[:1]));before=m.snapshot()
    with pytest.raises(PdbError,match='DECLARATION_BUDGET'):m.add_metadata(m.fragment(completions=rows[1:]))
    assert m.snapshot()==before

def test_resize_owner_count(tmp_path):
    source,growth=many_owners(tmp_path,257);m=model(source);before=m.snapshot()
    with pytest.raises(PdbError,match='OWNER_BUDGET'):m.add_metadata(m.fragment(resize=growth))
    assert m.snapshot()==before
    proof=save_pair(source,dict(resize_owners=257),dict(resize=growth),tmp_path)
    assert proof['owner_count']==257

@pytest.mark.parametrize('key,reason',[('resize_owners','OWNER_BUDGET'),('resize_members','MEMBER_BUDGET')])
def test_resize_tight_budget(tmp_path,key,reason):
    source,root,rows,_=make_diamond(tmp_path);m=model(source,{key:1});before=m.snapshot()
    with pytest.raises(PdbError,match=reason):m.add_metadata(m.fragment(resize=dict(root_index=root,layouts=rows)))
    assert m.snapshot()==before

def test_procedure_over_defaults(tmp_path):
    source,row=direct_source(tmp_path,FIXTURE,parameters=['uint32']*17)
    row['evidence']=[f'Fixture declaration {i}' for i in range(9)]
    m=model(source);before=m.snapshot()
    with pytest.raises(PdbError,match='PARAMETERS'):m.add_metadata(m.fragment(procedure=row))
    assert m.snapshot()==before
    m=model(source,{'procedure_parameters':17});before=m.snapshot()
    with pytest.raises(PdbError,match='EVIDENCE'):m.add_metadata(m.fragment(procedure=row))
    assert m.snapshot()==before
    proof=save_pair(source,dict(procedure_parameters=17,procedure_evidence=9),dict(procedure=row),tmp_path)
    assert proof['independent_procedure_slot_and_signature_verified']

@pytest.mark.parametrize('key,reason',[('candidate_bytes','FILE_BUDGET'),('dependency_edges','EDGE_BUDGET')])
def test_candidate_resource_rejection(tmp_path,key,reason):
    m=model(limits={key:1});m.add_metadata(m.fragment(additions=[STRUCT]));before=m.snapshot()
    with pytest.raises(PdbError,match=reason):_save_combined(m,tmp_path/'out.pdb')
    assert m.snapshot()==before and not list(tmp_path.iterdir())

def test_candidate_record_count_exact_and_over(tmp_path):
    with PDB(FIXTURE) as pdb:count=len(pdb.tpi()['records'])
    m=model(limits={'candidate_tpi_records':count+1});m.add_metadata(m.fragment(additions=[STRUCT]))
    with pytest.raises(PdbError,match='TYPE_RECORD_BUDGET'):_save_combined(m,tmp_path/'out.pdb')
    assert not list(tmp_path.iterdir())
    proof=save_pair(FIXTURE,{'candidate_tpi_records':count+2},dict(additions=[STRUCT]),tmp_path)
    m=model();m.add_metadata(m.fragment(additions=[STRUCT]))
    with pytest.raises(PdbError,match='TPI_RECORD_BUDGET'):
        compare_combined(FIXTURE,tmp_path/'candidate.pdb',m.validate(),budget={'candidate_tpi_records':count+1})
    assert len(proof['appended_type_indices'])==2
