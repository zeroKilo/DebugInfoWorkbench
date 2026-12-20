"""Synthetic exact direct-slot assignments; no target executable execution."""
import copy
import hashlib
import struct

import pytest
from workbench import msf, procedures
from workbench.direct_procedure_transaction import publish_direct_procedure_type_patch
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_publics import _plan_publics
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_completions import forward_source
from test_combined_edits import fixture, new_model
from test_combined_publics import row as public_row


def direct_source(tmp, base, *, kind=0x1110, count=1, initial_type=0, return_type='int32', parameters=None):
    with PDB(base) as p:
        sid=p.dbi()['symbol_stream']; raw=p.msf.read_stream(sid)
    body=struct.pack('<IIIIIIIIHB',0,0,0,4,0,4,initial_type,0x120,1,0)+b'ProbeDirect\0'
    body+=b'\0'*((-len(body)-4)%4)
    record=struct.pack('<HH',len(body)+2,kind)+body
    dest=tmp/'direct.pdb'; msf.clone_with_replacements(base,dest,{sid:raw+record*count})
    row=dict(name='ProbeDirect',section=1,offset=0x120,record_sha256=hashlib.sha256(record).hexdigest(),
        return_type=return_type,parameters=['uint32'] if parameters is None else parameters,evidence=['Synthetic fixture declaration'])
    return dest,row

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('kind',[0x110f,0x1110])
@pytest.mark.parametrize('signature',[('void',[]),('int32',['uint32']),('float64',['int32']*16)])
def test_legacy_parity(tmp_path,hashless,kind,signature):
    base,_,_=fixture(tmp_path,hashless); source,row=direct_source(tmp_path,base,kind=kind,return_type=signature[0],parameters=signature[1])
    model=new_model(source); assert model.add_metadata(model.fragment(procedure=row))==1
    assert model.add_metadata(model.fragment(procedure=row))==0
    plan=model.validate(); assert not plan['authorizes_native_output']
    out=tmp_path/'candidate.pdb'; proof=_save_combined(model,out)
    old=tmp_path/'legacy.pdb'
    publish_direct_procedure_type_patch(source,old,expected_source_sha256=file_sha256(source),**{k:v for k,v in row.items() if k!='record_sha256'})
    assert old.read_bytes()==out.read_bytes()
    assert proof['changed_logical_streams']==([2,8] if hashless else [2,8,9])
    assert proof['independent_procedure_slot_and_signature_verified']
    repeat=tmp_path/'repeat.pdb'; assert _save_combined(model,repeat)==proof and repeat.read_bytes()==out.read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
def test_mixed(tmp_path,hashless,monkeypatch):
    base,growth,edits=fixture(tmp_path,hashless); base,completion=forward_source(tmp_path,hashless,False,'structure',base=base)
    source,row=direct_source(tmp_path,base); a,b=new_model(source),new_model(source)
    a.add_metadata(a.fragment(edits,growth,[ENUM],[completion],procedure=row))
    b.add_metadata(b.fragment(procedure=row)); b.add_metadata(b.fragment(edits,growth,[ENUM],[completion]))
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    plan=a.validate(); calls=[]; original=msf.clone_with_replacements
    def counted(*args,**kwargs):
        calls.append(args[1]); return original(*args,**kwargs)
    monkeypatch.setattr(msf,'clone_with_replacements',counted)
    out=tmp_path/'candidate.pdb'; proof=_save_combined(a,out)
    assert len(calls)==1
    assert proof['procedure_type_index']==plan['completions'][0]['field_list_index']+2
    assert compare_combined(source,out,plan)['candidate_sha256']==proof['candidate_sha256']
    repeat=tmp_path/'repeat.pdb'; assert _save_combined(b,repeat)==proof and repeat.read_bytes()==out.read_bytes()

@pytest.mark.parametrize('changes',[dict(name=''),dict(section=True),dict(offset=-1),dict(return_type='unknown'),dict(parameters=['void']),dict(parameters=['int32']*17),dict(evidence=[]),dict(record_sha256='xyz')])
def test_invalid_declaration(tmp_path,changes):
    base,_,_=fixture(tmp_path);source,row=direct_source(tmp_path,base); m=new_model(source); before=m.snapshot()
    with pytest.raises(PdbError):m.add_metadata(m.fragment(procedure=dict(row,**changes)))
    assert m.snapshot()==before

@pytest.mark.parametrize('mode',['ambiguous','typed','wrong_pin','absent','arm64'])
def test_source_rejection(tmp_path,mode):
    base,_,_=fixture(tmp_path);source,row=direct_source(tmp_path,base,count=2 if mode=='ambiguous' else 1,initial_type=0x1000 if mode=='typed' else 0)
    if mode=='wrong_pin':row['record_sha256']='0'*64
    if mode=='absent':row['name']='missing'
    if mode=='arm64':
        with PDB(source) as p: raw=bytearray(p.msf.read_stream(3))
        struct.pack_into('<H',raw,58,0xaa64); dest=tmp_path/'arm64.pdb';msf.clone_with_replacements(source,dest,{3:bytes(raw)});source=dest
    m=new_model(source);m.add_metadata(m.fragment(procedure=row));out=tmp_path/'candidate.pdb'
    with pytest.raises(PdbError):_save_combined(m,out)
    assert not out.exists()

@pytest.mark.parametrize('mode',['different_signature','public_first','procedure_first'])
def test_atomic_conflict(tmp_path,mode):
    base,_,_=fixture(tmp_path);source,row=direct_source(tmp_path,base);m=new_model(source)
    m.add_metadata(m.fragment(publics=[public_row()]) if mode=='public_first' else m.fragment(procedure=row))
    before=m.snapshot()
    fragment=m.fragment(publics=[public_row()]) if mode=='procedure_first' else m.fragment(procedure=dict(row,return_type='void') if mode=='different_signature' else row)
    with pytest.raises(PdbError):m.add_metadata(fragment)
    assert m.snapshot()==before

def test_public_producer_hold(tmp_path):
    base,_,_=fixture(tmp_path); source,_=direct_source(tmp_path,base)
    with pytest.raises(PdbError,match='PRODUCER_COMPONENT_HOLD'):_plan_publics(source,file_sha256(source),[public_row()])

@pytest.mark.parametrize('fault',['slot','name','tpi','hash','unrelated','stream_pin','record_pin','signature_plan'])
def test_independent_comparison(tmp_path,fault):
    base,_,_=fixture(tmp_path);source,row=direct_source(tmp_path,base);m=new_model(source);m.add_metadata(m.fragment(procedure=row));plan=m.validate()
    out=tmp_path/'candidate.pdb';_save_combined(m,out); bad=copy.deepcopy(plan)
    if fault in ('stream_pin','record_pin','signature_plan'):
        if fault=='stream_pin':bad['procedure']['symbol_sha256']='0'*64
        elif fault=='record_pin':bad['procedure']['declaration']['record_sha256']='0'*64
        else:bad['procedure']['return_type_index']=3
        with pytest.raises(PdbError):compare_combined(source,out,bad)
        return
    stream={'slot':8,'name':8,'tpi':2,'hash':9,'unrelated':1}[fault]
    with PDB(out) as p: raw=bytearray(p.msf.read_stream(stream))
    slot=plan['procedure']['type_slot'] if fault=='slot' else plan['procedure']['record_start']+39 if fault=='name' else len(raw)-1
    raw[slot]^=1; mutated=tmp_path/'mutated.pdb';msf.clone_with_replacements(out,mutated,{stream:bytes(raw)})
    with pytest.raises(PdbError):compare_combined(source,mutated,plan)
