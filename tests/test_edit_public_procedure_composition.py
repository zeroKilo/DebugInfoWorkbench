"""One native transaction for a public suffix and source-pinned direct slots."""
import copy
import hashlib
import struct

import pytest

from workbench import msf, pdb_edit_combined as combined, procedures
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.public_append_differential import compare
from workbench.util import file_sha256
from test_combined_additions import ENUM
from test_combined_completions import forward_source
from test_combined_edits import fixture
from test_combined_procedures import direct_source
from test_combined_publics import native_rows, row
from test_edit_existing_public_aliases import FIXTURE, address_map, reverse_ties
from test_edit_existing_zero_section_publics import role_alias, zero_derivative
from test_edit_family_budgets import model
from test_edit_procedure_batch import make_batch
from test_edit_procedure_x86 import x86_source
from test_edit_producer_admission import automatic

LIMITS = dict(existing_publics=65, existing_symbols=132, census_publics=65,
              census_symbols=132, candidate_publics=67, candidate_symbols=134)

def labels():
    # The names share bucket 1101. Their lexical and length order differ.
    return [automatic(name='Mark10', offset=1), automatic(name='Mark3', offset=17)]

def staged(source, rows, limits=None, publics=None):
    m=model(source,limits)
    m.add_metadata(m.fragment(procedure=rows,publics=publics or labels()))
    return m

def stream(path,sid):
    with PDB(path) as pdb:
        return pdb.msf.read_stream(sid)

def mutated(path,out,sid,offset,patch=None):
    buf=bytearray(stream(path,sid))
    if patch is None:
        buf[offset]^=1
    else:
        buf[offset:offset+len(patch)]=patch
    msf.clone_with_replacements(path,out,{sid:bytes(buf)})
    return out

@pytest.mark.parametrize('arch',['x64','x86'])
@pytest.mark.parametrize('hashless',[False,True])
def test_one_native_write_and_public_api(tmp_path,monkeypatch,arch,hashless):
    if arch=='x86':
        source,rows=x86_source(tmp_path,hashless=hashless)
        limits=LIMITS
    else:
        source,rows,_=make_batch(tmp_path,hashless)
        limits=None
    pin=file_sha256(source)
    calls=[]
    original=msf.clone_with_replacements

    def counted(*args,**kwargs):
        calls.append(set(args[2]))
        return original(*args,**kwargs)

    monkeypatch.setattr(msf,'clone_with_replacements',counted)
    with Archive(write_zip(tmp_path/'input.zip',{'src.pdb':source})) as arc:
        ctx=Context(arc,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        a,b,c=[ctx.pdb.edit('src.pdb',resource_limits=limits) for _ in range(3)]
        assert a.add_metadata(a.fragment(publics=labels(),procedure=rows))==4
        b.add_metadata(b.fragment(publics=labels()[::-1]))
        b.add_metadata(b.fragment(procedure=rows[::-1]))
        for r in rows[::-1]:
            c.add_metadata(c.fragment(procedure=r))
        c.add_metadata(c.fragment(publics=labels()))
        assert a.snapshot()==b.snapshot()==c.snapshot()
        assert c.add_metadata(a.snapshot())==0
        plan=a.validate()
        assert plan==b.validate()==c.validate()
        assert not calls and not ctx.emit.entries
        admission=plan['publics']['admission']
        assert admission['unindexed_direct_records']==(2 if arch=='x86' else 3)
        assert admission['pinned_procedure_slots']==2
        assert 'PUBLIC_PROCEDURE_COMPOSITION_HELD' not in plan['explicit_holds']
        report=a.save('one.pdb')
        assert calls==[{2,7,8} if hashless else {2,7,8,9}]
        assert b.save('two.pdb')==c.save('three.pdb')==report
        output=ctx.emit.entries['one.pdb']
        assert output.read_bytes()==ctx.emit.entries['two.pdb'].read_bytes()==ctx.emit.entries['three.pdb'].read_bytes()
        assert report['independent_gsi_coverage_verified'] and report['independent_shared_symbol_prefix_verified']
        raw=bytearray(stream(source,8))
        for p in plan['procedure']:
            struct.pack_into('<I',raw,p['type_slot'],p['index'])
        assert stream(output,8).startswith(raw)
        suffix=(struct.pack('<HHIIH6s4x',22,0x110e,0,1,1,b'Mark10')+
                struct.pack('<HHIIH5sx',18,0x110e,0,17,1,b'Mark3'))
        assert stream(output,8)[len(raw):]==suffix
        assert stream(output,3)==stream(source,3) and stream(output,6)==stream(source,6)
        assert compare_combined(source,output,plan,budget=limits)['verified_procedure_slots']==report['verified_procedure_slots']
        assert file_sha256(source)==pin

@pytest.mark.parametrize('hashless',[False,True])
def test_all_edit_families(tmp_path,hashless):
    base,growth,edits=fixture(tmp_path,hashless)
    base,completion=forward_source(tmp_path,hashless,base=base)
    s,r=direct_source(tmp_path,base)
    m=model(s)
    m.add_metadata(m.fragment(edits=edits,resize=growth,additions=[ENUM],completions=[completion],
                              procedure=r,publics=[automatic(name=r['name'],offset=r['offset'],flags=3)]))
    plan=m.validate()
    out=tmp_path/'all.pdb'
    report=combined._save_combined(m,out)
    assert report['procedure_type_index']==plan['completions'][0]['field_list_index']+2
    assert report['new_publics']==1 and len(report['verified_procedure_slots'])==1
    assert compare_combined(s,out,plan)['candidate_sha256']==file_sha256(out)

@pytest.mark.parametrize('arch',['','-x86'])
@pytest.mark.parametrize('zero',[False,True])
def test_alias_ties_and_pe_binding(tmp_path,arch,zero):
    base=FIXTURE.with_name('aliases'+arch+'.pdb')
    rev=reverse_ties(base,tmp_path/'reverse.pdb')
    if zero:
        with PDB(rev) as pdb:
            folded={p.name for p in pdb.publics() if 'folded_' in p.name}
        rev=zero_derivative(rev,tmp_path/'zero.pdb',folded)
    s,r=direct_source(tmp_path,rev)
    with Archive(write_zip(tmp_path/'in.zip',{'a.pdb':s,'a.exe':base.with_suffix('.exe')})) as arc:
        ctx=Context(arc,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        m=ctx.pdb.edit('a.pdb',pe='a.exe')
        m.add_metadata(m.fragment(publics=labels(),procedure=r))
        plan=m.validate()
        report=m.save('out.pdb')
        assert report['pe_binding']==plan['pe_binding']
        out=ctx.emit.entries['out.pdb']
        assert [x for x in address_map(out)[3] if x<len(stream(s,8))]==address_map(s)[3]
        swapped=reverse_ties(out,tmp_path/'swap.pdb')
        with pytest.raises(PdbError,match='ORIGINAL_PSI_ADDRESS_ORDER_CHANGED'):
            compare_combined(s,swapped,plan)

def test_standalone_and_historical_profile_stay_strict(tmp_path):
    s,rows,_=make_batch(tmp_path)
    m=model(s)
    m.add_metadata(m.fragment(publics=labels()))
    with pytest.raises(PdbError,match='PRODUCER_COMPONENT_HOLD'):
        m.validate()
    m.add_metadata(m.fragment(procedure=rows))
    before=m.snapshot()
    with pytest.raises(PdbError,match='COMPOSITION_HELD'):
        m.add_metadata(m.fragment(publics=[row()]))
    assert m.snapshot()==before
    out=tmp_path/'valid.pdb'
    combined._save_combined(m,out)
    with pytest.raises(PdbError):
        compare(s,out,symbols=native_rows(labels()))
    with PDB(s) as p,pytest.raises(PdbError,match='UNSUPPORTED_GLOBAL_SYMBOL_KIND'):
        p.inspect_producer_global_index()

@pytest.mark.parametrize('fault',['gsi','indexed_direct','psi','unknown','bad_name','bad_section',
                                  'bad_type','stale_pin','module','debug','hash_as_module'])
def test_mixed_admission_fails_closed(tmp_path,fault):
    s,rows,_=make_batch(tmp_path)
    bad=tmp_path/'bad.pdb'
    sibling=procedures.direct_records(stream(s,8))[-1].record_start
    if fault=='indexed_direct':
        mutated(s,bad,6,16,struct.pack('<I',sibling+1))
    elif fault in ('module','debug'):
        role_alias(s,bad,fault,'global_stream')
    elif fault=='hash_as_module':
        mutated(s,bad,3,64+34,struct.pack('<HIII',9,0,0,0))
    elif fault=='stale_pin':
        bad=s
        rows[1]['record_sha256']='0'*64
    else:
        change={'gsi':(6,0),'psi':(7,8),'unknown':(8,sibling+2,b'\x11\x11'),
                'bad_name':(8,-1),'bad_section':(8,sibling+36),'bad_type':(8,sibling+28,b'\xff'*4)}
        mutated(s,bad,*change[fault])
    m=staged(bad,rows)
    before=m.snapshot()
    out=tmp_path/'held.pdb'
    with pytest.raises(PdbError):
        combined._save_combined(m,out)
    assert m.snapshot()==before and not out.exists()

@pytest.mark.parametrize('field,value',[('candidate_symbols',133),('candidate_publics',66),
                                        ('procedure_rows',1),('public_rows',1)])
def test_composition_budgets(tmp_path,field,value):
    s,rows=x86_source(tmp_path)
    out=tmp_path/'held.pdb'
    with pytest.raises(PdbError):
        combined._save_combined(staged(s,rows,dict(LIMITS,**{field:value})),out)
    assert not out.exists()

@pytest.mark.parametrize('fault',['sibling','high_byte','public','procedure','suffix','psi','gsi','dbi',
                                  'ipi','tpi','hash','wrong_pin','wrong_count','wrong_declaration'])
def test_independent_comparison(tmp_path,fault):
    s,rows,_=make_batch(tmp_path)
    m=staged(s,rows)
    plan=copy.deepcopy(m.validate())
    out=tmp_path/'valid.pdb'
    combined._save_combined(m,out)
    if fault=='wrong_pin':
        plan['procedure'][1]['declaration']['record_sha256']='0'*64
    elif fault=='wrong_count':
        plan['publics']['admission']['gsi_indexed_entries']+=1
    elif fault=='wrong_declaration':
        plan['publics']['declarations'][0]['name']='Changed'
    else:
        raw=stream(s,8)
        bad={'sibling':(8,procedures.direct_records(raw)[-1].type_field_offset),
             'high_byte':(8,plan['procedure'][0]['type_slot']+3),'public':(8,14),
             'procedure':(8,plan['procedure'][0]['record_start']+39),'suffix':(8,len(raw)+14),
             'psi':(7,-1),'gsi':(6,0),'dbi':(3,8),'ipi':(4,-1),'tpi':(2,-1),'hash':(9,-1)}
        out=mutated(out,tmp_path/'corrupt.pdb',*bad[fault])
    with pytest.raises(PdbError):
        compare_combined(s,out,plan)

def test_damaged_gsi_copied_into_both_inputs(tmp_path):
    s,rows,_=make_batch(tmp_path)
    m=staged(s,rows)
    plan=m.validate()
    out=tmp_path/'good.pdb'
    combined._save_combined(m,out)
    before=mutated(s,tmp_path/'bad-old.pdb',6,16)
    after=mutated(out,tmp_path/'bad-new.pdb',6,16)
    plan['source_sha256']=plan['publics']['admission']['source_sha256']=file_sha256(before)
    with pytest.raises(PdbError,match='PRODUCER_GSI'):
        compare_combined(before,after,plan)

def test_reversed_psi_collision_chain(tmp_path):
    s,rows,_=make_batch(tmp_path)
    m=staged(s,rows)
    out=tmp_path/'good.pdb'
    combined._save_combined(m,out)
    b=bytearray(stream(out,7))
    offsets={start for start,_,_ in procedures._raw_spans(stream(out,8),1) if start>=len(stream(s,8))}
    a,c=[p for p in range(44,44+struct.unpack_from('<I',b,36)[0],8)
         if struct.unpack_from('<I',b,p)[0]-1 in offsets]
    b[a:a+8],b[c:c+8]=b[c:c+8],b[a:a+8]
    bad=tmp_path/'bad.pdb'
    msf.clone_with_replacements(out,bad,{7:bytes(b)})
    with pytest.raises(PdbError,match='BUCKET_ORDER'):
        compare_combined(s,bad,m.validate())

@pytest.mark.parametrize('fault',['prefix','overlap','suffix','slot'])
def test_save_discards_bad_preparation(tmp_path,fault,monkeypatch):
    s,rows,_=make_batch(tmp_path)
    m=staged(s,rows)
    planned=combined._plan_publics
    patched=combined._patch_procedure

    def corrupt_public(*args,**kwargs):
        plan,reps=planned(*args,**kwargs)
        if kwargs['build']:
            if fault=='overlap':
                reps[2]=b''
            elif fault in ('prefix','suffix'):
                data=bytearray(reps[8])
                data[14 if fault=='prefix' else -1]^=1
                reps[8]=bytes(data)
        return plan,reps

    def corrupt_proc(*args):
        data=bytearray(patched(*args))
        data[-1]^=1
        return bytes(data)

    monkeypatch.setattr(combined,'_plan_publics',corrupt_public)
    if fault=='slot':
        monkeypatch.setattr(combined,'_patch_procedure',corrupt_proc)
    before=set(tmp_path.iterdir())
    with pytest.raises(PdbError):
        combined._save_combined(m,tmp_path/'bad.pdb')
    assert set(tmp_path.iterdir())==before

@pytest.mark.parametrize('arch',['x64','x86'])
def test_typed_reassignment_after_public_append(tmp_path,arch):
    s,rows=(x86_source(tmp_path) if arch=='x86' else make_batch(tmp_path)[:2])
    limits=dict(LIMITS,existing_symbols=134,census_symbols=134,existing_publics=67,
                census_publics=67,candidate_symbols=135,candidate_publics=68)
    old=tmp_path/'first.pdb'
    combined._save_combined(staged(s,rows,limits),old)
    raw=stream(old,8)
    first,other=procedures.direct_records(raw)[:2]
    length=struct.unpack_from('<H',raw,first.record_start)[0]+2
    decl=dict(rows[0],expected_type_index=first.type_index,parameters=['int64'],return_type='void',
              record_sha256=hashlib.sha256(raw[first.record_start:first.record_start+length]).hexdigest())
    edit=staged(old,decl,limits,[automatic(name='After',offset=3)])
    dest=tmp_path/'second.pdb'
    result=combined._save_combined(edit,dest)
    assert result['procedure_type_index']>other.type_index
    assert procedures.direct_records(stream(dest,8))[1]==other
    assert stream(dest,8)[first.type_field_offset+4:len(raw)]==raw[first.type_field_offset+4:]
    with PDB(old) as a,PDB(dest) as b:
        assert b.publics()[:-1]==a.publics()
        assert b.publics()[-1].record_offset==len(raw)

@pytest.mark.parametrize('mode',['destination','source','revision'])
def test_conflict_before_publication(tmp_path,mode):
    s,rows,_=make_batch(tmp_path)
    m=staged(s,rows)
    target=tmp_path/'held.pdb'

    def conflict():
        if mode=='destination':
            target.write_bytes(b'owner')
        elif mode=='source':
            s.write_bytes(s.read_bytes()+b'changed')
        else:
            m.add_metadata(m.fragment(additions=[ENUM]))

    with pytest.raises((PdbError,FileExistsError)):
        combined._save_combined(m,target,before_publish=conflict)
    if mode=='destination':
        assert target.read_bytes()==b'owner'
    else:
        assert not target.exists()
    assert not list(tmp_path.glob('.wb-edit-combined-*'))
