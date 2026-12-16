"""One original-source transaction for fixed edits and bounded growth."""
import copy
import struct

import pytest
from workbench import editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench import pdb_edit_combined as combined
from dev.pdb_edit_verification.pdb_edit_fixed import _save_fixed_edits
from dev.pdb_edit_verification.pdb_edit_resize_native import _save_resize
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_edit_metadata import edit, member, model
from test_edit_resize import declarations
from test_edit_source_preflight import FIXTURE, OPERATIONS, growth_fixture
from test_same_index_member_edit import make_source


def fixture(tmp_path, hashless=False):
    ed = editing.Editor(FIXTURE)
    root = ed.add_structure('GrowRoot', 8, [editing.Field('A','uint32',0), editing.Field('B','uint32',4)])
    parent = ed.add_structure('GrowParent', 12, [editing.Field('Root',root,0), editing.Field('End','uint32',8)])
    separate = ed.add_structure('Separate', 8, [editing.Field('A','uint32',0), editing.Field('B','uint32',4)])
    source = tmp_path/'source.pdb'
    assert ed.save(source)['passed']
    if hashless:
        with PDB(source) as pdb:
            raw = bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH',raw,20,0xffff,0xffff)
        struct.pack_into('<6i',raw,32,0,0,0,0,0,0)
        dest = tmp_path/'hashless.pdb'
        msf.clone_with_replacements(source,dest,{2:bytes(raw)})
        source = dest
    specs = declarations(source,root,{root:12,parent:16}, {parent:[dict(name='Root',type_index=root,offset=0), member('End',12)]})
    rows = [edit(source,root,replacement=[member('Renamed',0,'int32')]),
            edit(source,root,original=member('B',4),replacement=[member('Low',4,'uint16'),member('High',6,'uint16')]),
            edit(source,separate,replacement=[member('Other',0)])]
    return source, dict(root_index=root,layouts=specs), rows

def new_model(source):
    return combined._CombinedEdit(source,expected_source_sha256=file_sha256(source))

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('mode',['mixed','root','disjoint'])
def test_combined_native(tmp_path,hashless,mode,monkeypatch):
    source, growth, rows = fixture(tmp_path,hashless)
    rows = rows if mode=='mixed' else rows[:2] if mode=='root' else rows[2:]
    one,two = new_model(source),new_model(source)
    assert one.add_metadata(one.fragment(rows,growth)) == len(rows)+1
    assert one.add_metadata(one.fragment(rows,growth)) == 0
    two.add_metadata(two.fragment(resize=dict(growth,layouts=list(reversed(growth['layouts'])))))
    for row in reversed(rows):
        two.add_metadata(two.fragment([row]))
    assert one.snapshot()==two.snapshot()
    plan=one.validate()
    assert not plan['authorizes_native_output']
    calls=[]
    clone=msf.clone_with_replacements
    def counted(*args,**kwargs):
        calls.append(args[1])
        return clone(*args,**kwargs)
    monkeypatch.setattr(msf,'clone_with_replacements',counted)
    a,b=tmp_path/'out.pdb',tmp_path/'out2.pdb'
    report=combined._save_combined(one,a)
    assert len(calls)==1
    assert report==combined._save_combined(two,b)
    assert a.read_bytes()==b.read_bytes()
    assert report['candidate_sha256']==compare_combined(source,a,plan)['candidate_sha256']
    assert file_sha256(source)==plan['source_sha256']
    assert report['changed_logical_streams']==([2] if hashless else [2,9])
    if mode!='disjoint':
        root=next(r for r in plan['owners'] if r['index']==growth['root_index'])
        assert root['members']==[member('Renamed',0,'int32'),member('Low',4,'uint16'),member('High',6,'uint16'),member('Extra',8)]

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('operation',OPERATIONS)
def test_growth_only_parity(tmp_path,hashless,operation):
    source,_,old=growth_fixture(tmp_path,operation,hashless)
    growth=dict(root_index=min(old),layouts=declarations(source,min(old),{i:s+4 for i,s in old.items()}))
    one=new_model(source)
    one.add_metadata(one.fragment(resize=growth))
    a,b=tmp_path/'one.pdb',tmp_path/'old.pdb'
    combined._save_combined(one,a)
    _save_resize(source,b,expected_source_sha256=file_sha256(source),**growth)
    assert a.read_bytes()==b.read_bytes()

@pytest.mark.parametrize('hashless',[False,True])
@pytest.mark.parametrize('operation',['rename','split','correction'])
def test_fixed_only_parity(tmp_path,hashless,operation):
    source,ix=make_source(tmp_path,hashless)
    parts={'rename':[member('FirstValue',0)],'split':[member('Low',0,'uint16'),member('High',2,'uint16')], 'correction':[member('A',0,'int32')]}
    rows=[edit(source,ix,replacement=parts[operation])]
    one,old=new_model(source),model(source)
    one.add_metadata(one.fragment(rows)); old.add_metadata(old.fragment(rows))
    a,b=tmp_path/'one.pdb',tmp_path/'old.pdb'
    combined._save_combined(one,a); _save_fixed_edits(old,b)
    assert a.read_bytes()==b.read_bytes()

@pytest.mark.parametrize('fault',['resize_conflict','fixed_conflict','manifest','source','batch'])
def test_atomic_staging(tmp_path,fault):
    source,growth,rows=fixture(tmp_path)
    one=new_model(source)
    one.add_metadata(one.fragment(rows[:1],growth))
    snap=one.snapshot()
    changes=copy.deepcopy(growth)
    new=copy.deepcopy(rows[:1]); new[0]['replacement'][0]['name']='Changed'
    if fault=='resize_conflict':
        changes['layouts'][0]['evidence']['layout']='different'
        fragment=one.fragment(rows[1:],changes)
    elif fault=='fixed_conflict': fragment=one.fragment(new)
    elif fault=='manifest':
        fragment=one.fragment(rows[1:]); fragment['edits'].clear()
    elif fault=='source':
        fragment=one.fragment(rows[1:]); source.write_bytes(source.read_bytes()+b'x')
    else: fragment=one.fragment(rows[1:]+new)
    with pytest.raises(PdbError): one.add_metadata(fragment)
    assert one.snapshot()==snap

@pytest.mark.parametrize('fault',['name','layout','occupied','revision','candidate','stream','empty','link'])
def test_rejected_publication(tmp_path,monkeypatch,fault):
    source,growth,rows=fixture(tmp_path)
    one=new_model(source)
    if fault=='name': rows[0]['replacement'][0]['name']='Extra'
    elif fault=='layout': growth['layouts'][1]['members'][-1]['offset']=8
    if fault!='empty': one.add_metadata(one.fragment(rows,growth))
    out=tmp_path/'out.pdb'
    if fault=='occupied': out.write_bytes(b'keep')
    if fault in ('revision','candidate'):
        original=combined.compare_combined
        def changed(a,b,plan):
            report=original(a,b,plan)
            if fault=='revision': one.add_metadata(one.fragment([edit(source,rows[-1]['target']['type_index'], original=member('B',4),replacement=[member('B2',4)])]))
            else: b.write_bytes(b.read_bytes()+b'x')
            return report
        monkeypatch.setattr(combined,'compare_combined',changed)
    if fault=='stream':
        clone=msf.clone_with_replacements
        def corrupted(a,b,replacements):
            with PDB(a) as pdb: extra=pdb.msf.read_stream(1)+b'x'
            return clone(a,b,dict(replacements) | {1:extra})
        monkeypatch.setattr(msf,'clone_with_replacements',corrupted)
    if fault=='link':
        from workbench import candidate_lifecycle
        def fail(*args): raise OSError('injected')
        monkeypatch.setattr(candidate_lifecycle,'_link_candidate',fail)
    with pytest.raises(PdbError): combined._save_combined(one,out)
    assert not list(tmp_path.glob('.wb-edit-combined-*'))
    if fault=='occupied': assert out.read_bytes()==b'keep'
    else: assert not out.exists()

def test_snapshot_roundtrip(tmp_path):
    source,growth,rows=fixture(tmp_path)
    a,b=new_model(source),new_model(source)
    a.add_metadata(a.fragment(rows,growth))
    path=tmp_path/'draft.json'; path.write_bytes(a.snapshot())
    b.add_metadata(path,expected_sha256=file_sha256(path))
    assert a.snapshot()==b.snapshot() and a.validate()==b.validate()
    detached=a.validate(); detached['owners'].clear()
    assert a.validate()['owners']

@pytest.mark.parametrize('hashless',[False,True])
def test_diamond_with_root_edit(tmp_path,hashless):
    from test_edit_resize import make_diamond
    source,root,layouts,pointer=make_diamond(tmp_path)
    if hashless:
        with PDB(source) as pdb:
            raw=bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH',raw,20,0xffff,0xffff)
        struct.pack_into('<6i',raw,32,0,0,0,0,0,0)
        dest=tmp_path/'hashless.pdb'; msf.clone_with_replacements(source,dest,{2:bytes(raw)}); source=dest
    one=new_model(source)
    row=edit(source,root,original=member('X',0),replacement=[member('Lo',0,'uint16'),member('Hi',2,'uint16')])
    one.add_metadata(one.fragment([row],dict(root_index=root,layouts=layouts)))
    a,b=tmp_path/'out.pdb',tmp_path/'repeat.pdb'
    proof=combined._save_combined(one,a)
    assert proof==combined._save_combined(one,b)
    assert a.read_bytes()==b.read_bytes()
    assert proof['owner_count']==5 and pointer not in proof['changed_type_indices']
    assert len(proof['changed_type_indices'])==9

@pytest.mark.parametrize('fault',['record','hash','sparse','header','stream'])
def test_combined_oracle_rejects_mutation(tmp_path,fault):
    source,growth,rows=fixture(tmp_path)
    one=new_model(source); one.add_metadata(one.fragment(rows,growth))
    out=tmp_path/'out.pdb'; combined._save_combined(one,out)
    with PDB(out) as pdb:
        tpi=pdb.msf.read_stream(2)
        stream=struct.unpack_from('<H',tpi,20)[0] if fault in ('hash','sparse') else 1 if fault=='stream' else 2
        raw=bytearray(pdb.msf.read_stream(stream))
        pos=raw.index(b'Renamed') if fault=='record' else struct.unpack_from('<i',tpi,40)[0] if fault=='sparse' else 0
        raw[pos]^=1
    bad=tmp_path/'bad.pdb'; msf.clone_with_replacements(out,bad,{stream:bytes(raw)})
    with pytest.raises(PdbError): compare_combined(source,bad,one.validate())
