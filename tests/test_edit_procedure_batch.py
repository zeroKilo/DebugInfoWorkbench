"""Pinned direct procedure batches and reassignments; original signatures stay intact."""
import copy
import hashlib
import struct

import pytest
from workbench import msf, procedures
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_edits import fixture, new_model
from test_combined_procedures import direct_source


def make_batch(tmp_path, hashless=False):
    base,_,_=fixture(tmp_path,hashless)
    untyped,original=direct_source(tmp_path,base)
    seed=new_model(untyped);seed.add_metadata(seed.fragment(procedure=original))
    typed=tmp_path/'typed.pdb';old=_save_combined(seed,typed)['procedure_type_index']
    with PDB(typed) as pdb:
        sid=pdb.dbi()['symbol_stream']; raw=pdb.msf.read_stream(sid)
    slots=procedures.direct_records(raw);assert len(slots)==1
    rec=slots[0];old_record=raw[rec.record_start:]
    declarations=[dict(original,record_sha256=hashlib.sha256(old_record).hexdigest(),expected_type_index=old,return_type='float64',parameters=['int16','uint32'])]
    suffix=b''
    for i,name in enumerate(('UntypedSlot','SharedOldTy')):
        kind=0x110f if i==0 else 0x1110
        offset=0x124+i*4;typ=0 if i==0 else old
        body=struct.pack('<IIIIIIIIHB',0,0,0,4,0,4,typ,offset,1,0)+name.encode()+b'\0'
        body+=b'\0'*((-len(body)-4)%4)
        record=struct.pack('<HH',len(body)+2,kind)+body
        suffix+=record
        if i==0:
            declarations.append(dict(original,name=name,offset=offset,record_sha256=hashlib.sha256(record).hexdigest(),return_type='void',parameters=[]))
    source=tmp_path/'batch-source.pdb';msf.clone_with_replacements(typed,source,{sid:raw+suffix})
    return source,declarations,old

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('mixed',[False,True])
def test_batch_native(tmp_path,hashless,mixed):
    source,rows,old=make_batch(tmp_path,hashless)
    a,b=new_model(source),new_model(source)
    assert a.add_metadata(a.fragment(procedure=list(reversed(rows)),additions=[ENUM] if mixed else None))==len(rows)+int(mixed)
    assert a.add_metadata(a.fragment(procedure=rows))==0
    for row in reversed(rows):
        b.add_metadata(b.fragment(procedure=row))
    if mixed:b.add_metadata(b.fragment(additions=[ENUM]))
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    plan=a.validate();out=tmp_path/'candidate.pdb';proof=_save_combined(a,out)
    repeat=tmp_path/'repeat.pdb';assert _save_combined(b,repeat)==proof and repeat.read_bytes()==out.read_bytes()
    assert proof['procedure_type_indices']==[p['index'] for p in plan['procedure']]
    assert compare_combined(source,out,plan)['candidate_sha256']==proof['candidate_sha256']
    with PDB(source) as src,PDB(out) as dst:
        before=src.tpi()['records'];after=dst.tpi()['records']
        assert [(r.kind,r.payload) for r in before]==[(r.kind,r.payload) for r in after[:len(before)]]
        sid=dst.dbi()['symbol_stream'];records={r.name:r for r in procedures.direct_records(dst.msf.read_stream(sid))}
        assert records['SharedOldTy'].type_index==old
        assert records['ProbeDirect'].type_index!=old
        assert records['UntypedSlot'].type_index!=0
        assert procedures.decode_type(old,{r.index:r for r in after}).parameters==(0x75,)
    assert file_sha256(source)==plan['source_sha256']

@pytest.mark.parametrize('hashless',[False,True])
def test_single_reassignment(tmp_path,hashless):
    source,rows,old=make_batch(tmp_path,hashless);m=new_model(source)
    m.add_metadata(m.fragment(procedure=rows[0]));out=tmp_path/'candidate.pdb';proof=_save_combined(m,out)
    assert proof['procedure_type_index']!=old
    assert proof['independent_procedure_slot_and_signature_verified']

@pytest.mark.parametrize('fault',['missing_pin','wrong_type','wrong_record','nonprocedure','duplicate','budget','conflict','null_row'])
def test_batch_rejection(tmp_path,fault):
    source,rows,old=make_batch(tmp_path)
    if fault=='missing_pin':rows[0].pop('expected_type_index')
    if fault=='wrong_type':rows[0]['expected_type_index']=old+1
    if fault=='wrong_record':rows[0]['record_sha256']='0'*64
    if fault=='nonprocedure':
        with PDB(source) as pdb:
            sid=pdb.dbi()['symbol_stream'];raw=bytearray(pdb.msf.read_stream(sid))
        rec=procedures.direct_records(raw)[0];struct.pack_into('<I',raw,rec.type_field_offset,0x1000)
        new=tmp_path/'bad-type.pdb';msf.clone_with_replacements(source,new,{sid:bytes(raw)});source=new
        spans=procedures._raw_spans(raw,1);end=next(end for start,end,_ in spans if start==rec.record_start)
        rows[0].update(expected_type_index=0x1000,record_sha256=hashlib.sha256(raw[rec.record_start:end]).hexdigest())
    if fault=='duplicate':rows.append(dict(rows[0]))
    if fault=='null_row':rows.append(None)
    m=_CombinedEdit(source,expected_source_sha256=file_sha256(source),budget={'procedure_rows':1} if fault=='budget' else None)
    if fault=='conflict':
        m.add_metadata(m.fragment(procedure=rows[0]));rows[0]['return_type']='void'
    snapshot=m.snapshot();out=tmp_path/'candidate.pdb'
    if fault in ('duplicate','budget','conflict','null_row'):
        with pytest.raises(PdbError):m.add_metadata(m.fragment(procedure=rows))
        assert m.snapshot()==snapshot
    else:
        m.add_metadata(m.fragment(procedure=rows))
        with pytest.raises(PdbError):_save_combined(m,out)
    assert not out.exists()

@pytest.mark.parametrize('fault',['old_pin','untouched_slot','second_slot','signature'])
def test_batch_independent_rejection(tmp_path,fault):
    source,rows,old=make_batch(tmp_path);m=new_model(source);m.add_metadata(m.fragment(procedure=rows))
    plan=m.validate();out=tmp_path/'candidate.pdb';_save_combined(m,out)
    if fault in ('old_pin','signature'):
        plan=copy.deepcopy(plan)
        if fault=='old_pin':plan['procedure'][0]['declaration']['expected_type_index']=old+1
        else:plan['procedure'][1]['return_type_index']=0x75
    else:
        with PDB(out) as pdb:
            sid=pdb.dbi()['symbol_stream'];raw=bytearray(pdb.msf.read_stream(sid))
        slot=next(r.type_field_offset for r in procedures.direct_records(raw) if r.name==('SharedOldTy' if fault=='untouched_slot' else 'UntypedSlot'))
        struct.pack_into('<I',raw,slot,0);bad=tmp_path/'bad.pdb';msf.clone_with_replacements(out,bad,{sid:bytes(raw)});out=bad
    with pytest.raises(PdbError):compare_combined(source,out,plan)

def test_total_candidate_type_budget(tmp_path):
    source,rows,_=make_batch(tmp_path)
    with PDB(source) as pdb:count=len(pdb.tpi()['records'])
    m=_CombinedEdit(source,expected_source_sha256=file_sha256(source),budget={'candidate_tpi_records':count+3})
    m.add_metadata(m.fragment(procedure=rows));out=tmp_path/'candidate.pdb'
    with pytest.raises(PdbError,match='TYPE_RECORD_BUDGET'):_save_combined(m,out)
    assert not out.exists()

def make_wide_batch(tmp_path,count):
    source,_,_=fixture(tmp_path)
    with PDB(source) as pdb:
        sid=pdb.dbi()['symbol_stream'];raw=pdb.msf.read_stream(sid)
    suffix=bytearray();rows=[]
    for i in range(count):
        name=f'BatchSlot{i:04d}';offset=0x200+i*4
        body=struct.pack('<IIIIIIIIHB',0,0,0,4,0,4,0,offset,1,0)+name.encode()+b'\0'
        body+=b'\0'*((-len(body)-4)%4)
        record=struct.pack('<HH',len(body)+2,0x1110)+body;suffix.extend(record)
        rows.append(dict(name=name,section=1,offset=offset,record_sha256=hashlib.sha256(record).hexdigest(),return_type='int32',parameters=['uint32'],evidence=['Synthetic direct-record capacity witness']))
    dest=tmp_path/'wide-source.pdb';msf.clone_with_replacements(source,dest,{sid:raw+suffix})
    return dest,rows

def test_wide_batch_budget(tmp_path):
    source,rows=make_wide_batch(tmp_path,65)
    m=new_model(source);before=m.snapshot()
    with pytest.raises(PdbError,match='ROW_BUDGET'):m.add_metadata(m.fragment(procedure=rows))
    assert m.snapshot()==before
    m=_CombinedEdit(source,expected_source_sha256=file_sha256(source),budget={'procedure_rows':65})
    assert m.add_metadata(m.fragment(procedure=rows))==65
    out=tmp_path/'wide.pdb';proof=_save_combined(m,out)
    assert len(proof['procedure_type_indices'])==65 and len(proof['appended_type_indices'])==130
    with PDB(out) as pdb:
        records=procedures.direct_records(pdb.msf.read_stream(pdb.dbi()['symbol_stream']))
        assert [r.type_index for r in records]==proof['procedure_type_indices']
    repeat=tmp_path/'repeat.pdb';assert _save_combined(m,repeat)==proof and repeat.read_bytes()==out.read_bytes()

def test_singleton_list_canonical(tmp_path):
    source,rows,_=make_batch(tmp_path);m=new_model(source)
    assert m.add_metadata(m.fragment(procedure=rows[0]))==1
    before=m.snapshot()
    assert m.add_metadata(m.fragment(procedure=[rows[0]]))==0
    assert m.snapshot()==before
    other=new_model(source);other.add_metadata(other.fragment(procedure=[rows[0]]))
    assert other.snapshot()==before
