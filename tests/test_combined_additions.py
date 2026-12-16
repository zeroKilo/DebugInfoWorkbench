"""Unified append declarations mixed with same-index edits and resizing."""
import copy
import json
import struct

import pytest
from workbench import editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_metadata import _SCALARS
from workbench.util import file_sha256
from test_combined_edits import fixture, new_model
from test_same_index_member_edit import make_source

EVIDENCE = dict(declaration='Synthetic declaration',layout='Explicit fixture geometry')
STRUCT = dict(kind='structure',name='AddedPair',size=8,alignment=4,members=[dict(name='X',offset=0,type_index=0x75),dict(name='Y',offset=4,type_index=0x74)],evidence=EVIDENCE)
ENUM = dict(kind='enum',name='AddedState',underlying=0x74,enumerators=[['Minus',-1],['Zero',0],['High',0x7fffffff]],evidence=EVIDENCE)

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('rows',[[STRUCT],[ENUM],[ENUM,STRUCT]])
def test_legacy_append_parity(tmp_path,hashless,rows):
    source,_ = make_source(tmp_path,hashless)
    draft = new_model(source)
    draft.add_metadata(draft.fragment(additions=rows))
    plan = draft.validate()
    assert plan['authorizes_native_output'] is False
    assert not list(tmp_path.glob('out*.pdb'))
    out,previous = tmp_path/'out.pdb',tmp_path/'previous.pdb'
    proof = _save_combined(draft,out)
    old = editing.Editor(source)
    for r in sorted(rows,key=lambda x:x['name']):
        if r['kind']=='structure':
            old.add_structure(r['name'],r['size'],[editing.Field(m['name'],m['type_index'],m['offset']) for m in r['members']])
        else:
            old.add_enum(r['name'],r['enumerators'],underlying='int32')
    assert old.save(previous)['passed']
    assert out.read_bytes()==previous.read_bytes()
    assert len(proof['appended_type_indices'])==2*len(rows)
    assert proof['changed_type_indices']==[]
    assert _save_combined(draft,tmp_path/'out2.pdb')==proof
    assert (tmp_path/'out2.pdb').read_bytes()==out.read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
def test_mixed_append_and_edit(tmp_path,hashless):
    source,growth,rows=fixture(tmp_path,hashless)
    a,b=new_model(source),new_model(source)
    a.add_metadata(a.fragment(rows,growth,[ENUM,STRUCT]))
    b.add_metadata(b.fragment(additions=[STRUCT])); b.add_metadata(b.fragment(rows,growth,[ENUM]))
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    assert b.add_metadata(b.fragment(additions=[STRUCT]))==0
    out=tmp_path/'out.pdb'; proof=_save_combined(a,out)
    assert len(proof['appended_type_indices'])==4 and proof['changed_type_indices']
    assert proof['source_sha256']==file_sha256(source)
    assert compare_combined(source,out,a.validate())['candidate_sha256']==file_sha256(out)

@pytest.mark.parametrize('fault',['gap','pointer','empty','duplicate','enum_range','enum_base','no_evidence','conflict','duplicate_type'])
def test_rejected_additions(tmp_path,fault):
    source,_=make_source(tmp_path); draft=new_model(source)
    draft.add_metadata(draft.fragment(additions=[STRUCT])); pin=draft.snapshot()
    r=copy.deepcopy(ENUM if fault.startswith('enum') else STRUCT); r['name']='Other'
    if fault=='gap': r['members'][1]['offset']=5
    elif fault=='pointer': r['members'][0]['type_index']=0x0603
    elif fault=='empty': r['members']=[]
    elif fault=='duplicate': r['members'][1]['name']='X'
    elif fault=='enum_range': r['enumerators'][0][1]=2**31
    elif fault=='enum_base': r['underlying']=0x40
    elif fault=='no_evidence': r['evidence']['layout']=''
    elif fault=='conflict': r['name']=STRUCT['name']; r['members'][0]['name']='Z'
    elif fault=='duplicate_type':
        r['name']='PilotPair'; draft.add_metadata(draft.fragment(additions=[r]))
        with pytest.raises(PdbError,match='EXISTING_NAME_COLLISION'): _save_combined(draft,tmp_path/'out.pdb')
        assert not (tmp_path/'out.pdb').exists(); return
    with pytest.raises(PdbError): draft.add_metadata(draft.fragment(additions=[r]))
    assert draft.snapshot()==pin

@pytest.mark.parametrize('fault',['type','hash','other_stream','end_index'])
def test_independent_comparison(tmp_path,fault):
    source,_=make_source(tmp_path); draft=new_model(source)
    draft.add_metadata(draft.fragment(additions=[STRUCT,ENUM])); out=tmp_path/'out.pdb'; _save_combined(draft,out)
    with PDB(out) as pdb:
        tpi=bytearray(pdb.msf.read_stream(2)); hs=struct.unpack_from('<H',tpi,20)[0]
        if fault=='type': tpi[-4]^=1; replacements={2:bytes(tpi)}
        elif fault=='end_index': tpi[12]^=1; replacements={2:bytes(tpi)}
        elif fault=='hash': raw=bytearray(pdb.msf.read_stream(hs)); raw[-1]^=1; replacements={hs:bytes(raw)}
        else: replacements={1:pdb.msf.read_stream(1)+b'X'}
    broken=tmp_path/'broken.pdb'; msf.clone_with_replacements(out,broken,replacements)
    with pytest.raises(PdbError): compare_combined(source,broken,draft.validate())

def test_canonical_snapshot_preserved(tmp_path):
    source,_,_=fixture(tmp_path); draft=new_model(source)
    assert json.loads(draft.snapshot())['schema'].endswith('.v1')
    draft.add_metadata(draft.fragment(additions=[STRUCT])); assert json.loads(draft.snapshot())['schema'] == 'workbench.pdb.edit.v1'
    target=new_model(source); target.add_metadata(json.loads(draft.snapshot())); assert target.snapshot()==draft.snapshot()

@pytest.mark.parametrize('base,values',[(0x68,[-128,127]),(0x69,[0,255]),(0x72,[-32768,32767]),(0x73,[32768,65535]),(0x74,[-2147483648,2147483647]),(0x75,[65536,4294967295]),(0x76,[-9223372036854775808,9223372036854775807]),(0x77,[4294967296,18446744073709551615])])
def test_enum_numeric_boundaries(tmp_path,base,values):
    source,_=make_source(tmp_path); draft=new_model(source)
    r=dict(ENUM,underlying=base,enumerators=[['Lo',values[0]],['Hi',values[1]]])
    draft.add_metadata(draft.fragment(additions=[r])); out=tmp_path/'out.pdb'
    assert len(_save_combined(draft,out)['appended_type_indices'])==2

@pytest.mark.parametrize('fault',['over_budget','bad_collection','duplicate_row'])
def test_addition_collection_bounds(tmp_path,fault):
    source,_=make_source(tmp_path); draft=new_model(source); pin=draft.snapshot()
    rows=[dict(STRUCT,name=f'Added{i:02}') for i in range(65)] if fault=='over_budget' else {} if fault=='bad_collection' else [STRUCT,STRUCT]
    with pytest.raises(PdbError): draft.add_metadata(draft.fragment(additions=rows))
    assert draft.snapshot()==pin

def test_maximum_additions_and_sparse_offsets(tmp_path):
    source,_=make_source(tmp_path); draft=new_model(source)
    rows=[dict(STRUCT,name=f'Added{i:02}',size=128,members=[dict(name=f'member{j:02}',offset=j*4,type_index=0x75) for j in range(32)]) for i in range(64)]
    draft.add_metadata(draft.fragment(additions=rows)); out=tmp_path/'out.pdb'
    proof=_save_combined(draft,out)
    assert len(proof['appended_type_indices'])==128
    with PDB(out) as pdb:
        raw=pdb.msf.read_stream(2)
        assert struct.unpack_from('<i',raw,44)[0]>8
    with pytest.raises(PdbError): draft.add_metadata(draft.fragment(additions=[dict(ENUM,name='TooMany')]))

def test_exact_case_identity(tmp_path):
    source,_=make_source(tmp_path); draft=new_model(source)
    draft.add_metadata(draft.fragment(additions=[dict(STRUCT,name='pilotpair'),dict(STRUCT,name='PILOTPAIR')]))
    assert len(_save_combined(draft,tmp_path/'out.pdb')['appended_type_indices'])==4
