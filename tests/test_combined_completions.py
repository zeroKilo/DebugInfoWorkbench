"""Bounded forward completions, original physical identity and atomicity."""
import copy
import hashlib
import struct

import pytest
from workbench import editing, msf, codeview
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_source import read_edit_tpi
from workbench.util import file_sha256
from test_combined_additions import STRUCT, ENUM
from test_combined_edits import fixture, new_model
from test_same_index_member_edit import FIXTURE


def forward_source(root, hashless=False, unique=False, kind='structure', pointer=False, base=None):
    ed = editing.Editor(base or FIXTURE)
    label = 'ForwardState' if kind=='enum' else 'ForwardPair'
    decorated = '.?AW4ForwardState@@' if kind=='enum' else '.?AUForwardPair@@'
    if kind=='enum':
        ix = ed.add_enum_forward(label,underlying='int32',unique_name=decorated if unique else None,exact_cv=unique)
    elif unique:
        ix = ed._add(editing._structure(label,0,0,0,codeview.LF_CLASS if kind=='class' else codeview.LF_STRUCTURE,True,unique_name=decorated,options=0x200))
    else:
        ix = ed.add_forward(label,kind='class' if kind=='class' else 'struct')
    if pointer:
        ed._add(editing.encode_record(0x1002,struct.pack('<II',ix,0x1000c)))
    source = root/'forward.pdb'
    assert ed.save(source)['passed']
    if hashless:
        with PDB(source) as pdb:
            raw = bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH',raw,20,0xffff,0xffff)
        struct.pack_into('<6i',raw,32,0,0,0,0,0,0)
        dest=root/'forward_hashless.pdb'; msf.clone_with_replacements(source,dest,{2:bytes(raw)});source=dest
    with PDB(source) as pdb:
        raw=read_edit_tpi(pdb,pdb.tpi()['records']).rows[ix-0x1000]
    return source,dict(index=ix,record_sha256=hashlib.sha256(raw).hexdigest(),declaration=dict(ENUM if kind=='enum' else STRUCT,name=label))

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('kind',['structure','class','enum'])
@pytest.mark.parametrize('unique',[False,True])
def test_forward_completion(tmp_path,hashless,kind,unique):
    source,row=forward_source(tmp_path,hashless,unique,kind,pointer=kind!='enum')
    model=new_model(source)
    assert model.add_metadata(model.fragment(completions=[row]))==1
    assert model.add_metadata(model.fragment(completions=[row]))==0
    plan=model.validate(); assert not plan['authorizes_native_output']
    out=tmp_path/'out.pdb'; proof=_save_combined(model,out)
    assert proof['changed_type_indices']==[row['index']] and len(proof['appended_type_indices'])==1
    assert proof==_save_combined(model,tmp_path/'repeat.pdb')
    assert out.read_bytes()==(tmp_path/'repeat.pdb').read_bytes()
    assert proof['source_sha256']==file_sha256(source)
    assert proof['candidate_sha256']==compare_combined(source,out,plan)['candidate_sha256']
    # The legacy hashless UDT implementation drops unique names; do not require parity there.
    if not (hashless and unique and kind!='enum'):
        old=editing.Editor(source);d=row['declaration']
        if kind=='enum': old.complete_enum_forward(d['name'],d['enumerators'],'int32',dict(source='fixture',enumerators='fixture'))
        else: old.complete_forward(d['name'],d['size'],[editing.Field(m['name'],m['type_index'],m['offset']) for m in d['members']])
        dest=tmp_path/'old.pdb';assert old.save(dest)['passed'];assert dest.read_bytes()==out.read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
def test_mixed_forward_completion(tmp_path,hashless):
    base,growth,rows=fixture(tmp_path,hashless)
    source,completion=forward_source(tmp_path,hashless,False,'structure',base=base)
    m=new_model(source);m.add_metadata(m.fragment(rows,growth,[ENUM],[completion]));plan=m.validate()
    assert plan['completions'][0]['field_list_index']==plan['additions'][0]['index']+1
    out=tmp_path/'out.pdb';p=_save_combined(m,out);assert len(p['appended_type_indices'])==3
    assert completion['index'] in p['changed_type_indices']
    n=new_model(source);n.add_metadata(n.fragment(completions=[completion]));n.add_metadata(n.fragment(rows,growth,[ENUM]));assert n.snapshot()==m.snapshot()

@pytest.mark.parametrize('failure',['hash','index','name','underlying','duplicate','conflict','missing_evidence','existing_name'])
def test_rejections(tmp_path,failure):
    source,r=forward_source(tmp_path,kind='enum');m=new_model(source);bad=copy.deepcopy(r)
    if failure=='hash': bad['record_sha256']='0'*64
    elif failure=='index': bad['index']=0xffff
    elif failure=='name': bad['declaration']['name']='Different'
    elif failure=='underlying': bad['declaration']['underlying']=0x75
    elif failure=='missing_evidence': bad['declaration']['evidence']['layout']=''
    elif failure=='conflict':
        m.add_metadata(m.fragment(completions=[r]));bad['declaration']['enumerators']=[['Other',1]]
    initial=m.snapshot()
    with pytest.raises(PdbError):
        if failure=='duplicate':m.add_metadata(m.fragment(completions=[r,r]))
        elif failure=='existing_name':m.add_metadata(m.fragment(additions=[r['declaration']],completions=[r]));m.validate()
        else:m.add_metadata(m.fragment(completions=[bad]));m.validate()
    if failure in ('duplicate','conflict','missing_evidence'):assert m.snapshot()==initial
    assert not (tmp_path/'out.pdb').exists()

@pytest.mark.parametrize('hashless',[False,True])
def test_oracle_rejects_unrelated_stream(tmp_path,hashless):
    source,r=forward_source(tmp_path,hashless);m=new_model(source);m.add_metadata(m.fragment(completions=[r]));out=tmp_path/'out.pdb';_save_combined(m,out)
    with PDB(out) as pdb:raw=pdb.msf.read_stream(1)
    bad=tmp_path/'bad.pdb';msf.clone_with_replacements(out,bad,{1:raw+b'X'})
    with pytest.raises(PdbError):compare_combined(source,bad,m.validate())

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('kind',['structure','enum'])
def test_legacy_public_transaction_parity(tmp_path,hashless,kind):
    source,r=forward_source(tmp_path,hashless,False,kind);d=r['declaration']
    m=new_model(source);m.add_metadata(m.fragment(completions=[r]));out=tmp_path/'out.pdb';_save_combined(m,out)
    old=tmp_path/'legacy.pdb'
    with PDB(source) as pdb:
        opts=dict(expected_source_sha256=file_sha256(source),name=d['name'],type_index=r['index'])
        if kind=='enum':pdb.integrate_enum_forward_completion(old,enumerators=d['enumerators'],underlying='int32',evidence=dict(source='fixture',enumerators='fixture'),**opts)
        else:pdb.integrate_forward_completion(old,size=d['size'],fields=[editing.Field(x['name'],'uint32' if x['type_index']==0x75 else 'int32',x['offset']) for x in d['members']],**opts)
    assert old.read_bytes()==out.read_bytes()

@pytest.mark.parametrize('kind',['array','member_pointer','alias'])
def test_unsupported_inbound_or_duplicate_identity(tmp_path,kind):
    source,r=forward_source(tmp_path);ix=r['index'];ed=editing.Editor(source)
    if kind=='array':ed._add(editing.encode_record(0x1503,struct.pack('<IIH',ix,0x75,8)+b'\0'))
    elif kind=='member_pointer':ed._add(editing.encode_record(0x1002,struct.pack('<II',ix,0x1000c | (2<<5))))
    else:ed._add(editing._structure(r['declaration']['name'],8,0,0))
    dest=tmp_path/'unsupported.pdb';assert ed.save(dest)['passed']
    m=new_model(dest);m.add_metadata(m.fragment(completions=[r]))
    with pytest.raises(PdbError,match='INBOUND_REFERENCE_HELD|AMBIGUOUS_NAME'):m.validate()

@pytest.mark.parametrize('hashless',[False,True])
def test_two_completions_canonical_order(tmp_path,hashless):
    a=tmp_path/'a';a.mkdir();b=tmp_path/'b';b.mkdir()
    source,r=forward_source(a,False,False,'structure');source2,s=forward_source(b,hashless,True,'enum',base=source)
    m,n=new_model(source2),new_model(source2)
    m.add_metadata(m.fragment(completions=[s,r]));n.add_metadata(n.fragment(completions=[r,s]))
    assert m.snapshot()==n.snapshot();plan=m.validate();assert [q['index'] for q in plan['completions']]==[r['index'],s['index']]
    proof=_save_combined(m,tmp_path/'out.pdb');assert len(proof['appended_type_indices'])==2
