"""Controlled direct records on an independently compiled x86 PDB base."""
import hashlib
import struct
from pathlib import Path

import pytest
from workbench import msf, procedures
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from test_combined_additions import ENUM
from test_combined_edits import new_model

BASE=Path(__file__).parent/'fixtures/p05a2_x86_compiler.pdb'
BASE_SHA='0eac5660b699b916551637be0363f7b7075d5433431c1e165c098422df83b989'

def x86_source(tmp_path, *, machine=0x14c, hashless=False):
    assert hashlib.sha256(BASE.read_bytes()).hexdigest()==BASE_SHA
    with PDB(BASE) as p:
        sid=p.dbi()['symbol_stream']; raw=p.msf.read_stream(sid)
        dbi=bytearray(p.msf.read_stream(3)); tpi=bytearray(p.msf.read_stream(2))
    assert struct.unpack_from('<H',dbi,58)[0]==0x14c
    suffix=b''; rows=[]
    for i,kind in enumerate((0x110f,0x1110)):
        name=f'X86Direct{i}';offset=0x120+i*4
        body=struct.pack('<IIIIIIIIHB',0,0,0,4,0,4,0,offset,1,0)+name.encode()+b'\0'
        body+=b'\0'*((-len(body)-4)%4)
        rec=struct.pack('<HH',len(body)+2,kind)+body; suffix+=rec
        rows.append(dict(name=name,section=1,offset=offset,record_sha256=hashlib.sha256(rec).hexdigest(),return_type='int32',parameters=['uint32','float64'],evidence=['Controlled x86 direct-slot fixture; no ABI inference']))
    replacements={sid:raw+suffix}
    if machine!=0x14c:
        struct.pack_into('<H',dbi,58,machine);replacements[3]=bytes(dbi)
    if hashless:
        struct.pack_into('<HH',tpi,20,0xffff,0xffff)
        struct.pack_into('<6i',tpi,32,0,0,0,0,0,0);replacements[2]=bytes(tpi)
    source=tmp_path/'source.pdb';msf.clone_with_replacements(BASE,source,replacements)
    return source,rows

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('mixed',[False,True])
def test_x86_batch_and_reassignment(tmp_path,hashless,mixed):
    source,rows=x86_source(tmp_path,hashless=hashless)
    editor=new_model(source);editor.add_metadata(editor.fragment(procedure=rows,additions=[ENUM] if mixed else None))
    plan=editor.validate();out=tmp_path/'typed.pdb';proof=_save_combined(editor,out)
    repeat=tmp_path/'repeat.pdb';assert _save_combined(editor,repeat)==proof and repeat.read_bytes()==out.read_bytes()
    assert compare_combined(source,out,plan)['candidate_sha256']==proof['candidate_sha256']
    with PDB(out) as p:
        sid=p.dbi()['symbol_stream'];raw=p.msf.read_stream(sid)
        assert struct.unpack_from('<H',p.msf.read_stream(3),58)[0]==0x14c
        records=procedures.direct_records(raw)
        assert [r.type_index for r in records]==proof['procedure_type_indices']
        start,end,_=next(s for s in procedures._raw_spans(raw,1) if s[0]==records[0].record_start)
    row=dict(rows[0],expected_type_index=records[0].type_index,record_sha256=hashlib.sha256(raw[start:end]).hexdigest(),return_type='void',parameters=['int64'])
    second=new_model(out);second.add_metadata(second.fragment(procedure=row));reassigned=tmp_path/'reassigned.pdb';report=_save_combined(second,reassigned)
    repeat=tmp_path/'reassigned-repeat.pdb';assert _save_combined(second,repeat)==report and repeat.read_bytes()==reassigned.read_bytes()
    with PDB(reassigned) as p:
        result=procedures.direct_records(p.msf.read_stream(sid));types={r.index:r for r in p.tpi()['records']}
        assert result[1]==records[1]
        assert procedures.decode_type(records[0].type_index,types).parameters==(0x75,0x41)
        assert procedures.decode_type(result[0].type_index,types).parameters==(0x76,)
        assert procedures.decode_type(result[0].type_index,types).return_type==3

@pytest.mark.parametrize('field,value',[('return_type','cv_64pvoid'),('parameters',['cv_64pint32'])])
def test_x86_reject_near64(tmp_path,field,value):
    source,rows=x86_source(tmp_path);rows[0][field]=value
    editor=new_model(source);editor.add_metadata(editor.fragment(procedure=rows));out=tmp_path/'invalid.pdb'
    with pytest.raises(PdbError,match='SIGNATURE_MACHINE'):_save_combined(editor,out)
    assert not out.exists()

def test_unsupported_machine(tmp_path):
    source,rows=x86_source(tmp_path,machine=0xaa64)
    editor=new_model(source);editor.add_metadata(editor.fragment(procedure=rows));out=tmp_path/'invalid.pdb'
    with pytest.raises(PdbError,match='SOURCE_MACHINE'):_save_combined(editor,out)
    assert not out.exists()

def with_machine(source, dest, machine):
    with PDB(source) as p:
        raw=bytearray(p.msf.read_stream(3))
    struct.pack_into('<H',raw,58,machine)
    msf.clone_with_replacements(source,dest,{3:bytes(raw)})
    return dest

def test_x86_independent_machine_rejection(tmp_path):
    source,rows=x86_source(tmp_path,machine=0x8664)
    row=dict(rows[0],return_type='cv_64pvoid')
    editor=new_model(source);editor.add_metadata(editor.fragment(procedure=row))
    plan=editor.validate();out=tmp_path/'typed.pdb';_save_combined(editor,out)
    x86=with_machine(source,tmp_path/'x86.pdb',0x14c)
    x86_out=with_machine(out,tmp_path/'x86-typed.pdb',0x14c)
    plan['source_sha256']=hashlib.sha256(x86.read_bytes()).hexdigest()
    with pytest.raises(PdbError,match='PROCEDURE_SIGNATURE_MACHINE'):
        compare_combined(x86,x86_out,plan)
    with PDB(x86_out) as p:
        raw=p.msf.read_stream(p.dbi()['symbol_stream']);r=procedures.direct_records(raw)[0]
        start,end,_=next(s for s in procedures._raw_spans(raw,1) if s[0]==r.record_start)
    row=dict(rows[0],expected_type_index=r.type_index,record_sha256=hashlib.sha256(raw[start:end]).hexdigest())
    editor=new_model(x86_out);editor.add_metadata(editor.fragment(procedure=row));invalid=tmp_path/'invalid.pdb'
    with pytest.raises(PdbError,match='OLD_SIGNATURE_PROFILE'):_save_combined(editor,invalid)
    assert not invalid.exists()
