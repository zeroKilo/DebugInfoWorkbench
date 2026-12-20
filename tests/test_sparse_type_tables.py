"""Sparse type index classification, isolated appends and failure controls."""
import struct
import zlib
import pytest
from workbench import indexed_tpi as tpi, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.util import file_sha256
from test_combined_additions import STRUCT, ENUM
from test_edit_family_budgets import model, wide_struct
from test_edit_source_preflight import FIXTURE

START = '8KiB-first-start'
CROSS = '8KiB-boundary'
STRIDE = 'fixed-record-stride=16'

def table(widths, positions, *, trailing=True):
    rows = [struct.pack('<HHH', size-2, 10, 2*(size-6))+bytes(size-6) for size in widths]
    count = len(rows)
    pairs = b''.join(struct.pack('<II', 4096+i, sum(widths[:i])) for i in positions)
    values = b''.join(struct.pack('<I',(zlib.crc32(row,0xffffffff)^0xffffffff)%262143) for row in rows)
    adj = len(values)+len(pairs) if trailing else len(values)
    head = struct.pack('<5I2H8I',20040203,56,4096,4096+count,sum(widths),9,65535,4,262143,
                       0,len(values),len(values),len(pairs),adj,0)
    return head+b''.join(rows),values+pairs

def source(tmp_path, sizes=(8192,8172), indices=(0,1), *, trailing=True):
    path = tmp_path/'base.pdb'
    raw, hashes = table(sizes,indices,trailing=trailing)
    msf.clone_with_replacements(FIXTURE,path,{2:raw,9:hashes})
    return path

@pytest.mark.parametrize('widths,positions,rules,skipped,exact',[
    ([8],[0],[CROSS,START,STRIDE],0,0),
    ([8184,8],[0,1],[CROSS],0,0),
    ([8184,8,8],[0,2],[START],0,1),
    ([8192,8],[0,1],[START],0,1),
    ([8200,8],[0,1],[START],0,0),
    ([8,16384,8],[0,2],[START],1,0),
    ([8,24576,8],[0,2],[START],2,0),
    ([8,16384,8],[0,1],[CROSS],1,0),
    ([8]*33,[0,16,32],[STRIDE],0,0),
    ([8]*17,[0],[CROSS,START],0,0),
    ([8]*17,[0,15],[],0,0),
    ([8192,8192,8192],[0,1,2],[CROSS,START],0,2),
    ([8192,8192,8192],[0,1],[],0,2),
    ([8192,8192,8192],[1,2],[],0,2)])
def test_sparse_classification(widths,positions,rules,skipped,exact):
    raw,h = table(widths,positions)
    r = tpi.inspect_sparse_readonly(raw,h)
    assert r['matching_schemes']==rules and r['skipped_blocks']==skipped and r['exact_boundary_starts']==exact
    assert r['sparse_scheme']==(rules[0] if len(rules)==1 else 'UNKNOWN_OR_AMBIGUOUS')
    assert set(r['first_differences'])=={CROSS,START,STRIDE}-set(rules)
    assert r['classification']==('unique' if len(rules)==1 else 'ambiguous' if rules else 'unsupported')
    assert r['record_stride']==(16 if rules==[STRIDE] else None)
    assert not r['writer_admission'] and not r['source_mutated']
    if not rules or CROSS not in rules:
        with pytest.raises(PdbError):
            tpi.inspect(raw,h)

def test_difference_tracks_both_table_ends():
    short = tpi.inspect_sparse_readonly(*table([8184,8,8],[0]))
    assert short['first_differences'][START]==dict(entry=1,expected=[4098,8192],actual=None)
    long = tpi.inspect_sparse_readonly(*table([8,8,8],[0,2]))
    assert long['first_differences'][START]==dict(entry=1,expected=None,actual=[4098,16])

@pytest.mark.parametrize('which,where,value',[
    (0,0,1),(0,4,44),(0,8,4095),(0,12,4095),(0,16,8192),(0,20,2),(0,24,8),(0,28,2),
    (0,32,1),(0,36,4),(0,40,0),(0,44,0),(0,44,20),(0,48,3),(0,52,4),
    (0,56,0),(0,56,8188),(0,56,65534),(1,0,262143),(1,8,4097),(1,12,4),
    (1,16,4096),(1,16,4098),(1,20,8191),(1,20,8193)])
def test_corrupt_geometry(which,where,value):
    raw,h = map(bytearray,table([8192,16],[0,1]))
    struct.pack_into('<I',(raw,h)[which],where,value)
    with pytest.raises(PdbError):
        tpi.inspect_sparse_readonly(bytes(raw),bytes(h))

@pytest.mark.parametrize('positions',[[0,0],[1,0],[0,2,1],[0,1,1],[0,1,2,3]])
def test_wrong_sequence(positions):
    with pytest.raises(PdbError):
        tpi.inspect_sparse_readonly(*table([8192,8192,16],positions))

@pytest.mark.parametrize('kw',[dict(max_type_bytes=55),dict(max_type_bytes=8192),dict(max_records=1),
                              dict(max_records=True),dict(max_type_bytes=1.5)])
def test_budgets_before_stream_reads(tmp_path,monkeypatch,kw):
    with PDB(source(tmp_path)) as db:
        monkeypatch.setattr(db.msf,'read_stream',lambda *a:pytest.fail('read before admission'))
        with pytest.raises(PdbError):
            db.inspect_tpi_sparse_offsets(**kw)

def test_empty_stream_and_oversized_index(tmp_path,monkeypatch):
    with pytest.raises(PdbError):
        tpi.inspect_sparse_readonly(*table([],[]))
    with PDB(source(tmp_path)) as db:
        size=db.msf.stream_size
        monkeypatch.setattr(db.msf,'stream_size',lambda i:25 if i==9 else size(i))
        monkeypatch.setattr(db.msf,'read_stream',lambda *a:pytest.fail('unexpected stream read'))
        with pytest.raises(PdbError):
            db.inspect_tpi_sparse_offsets()

@pytest.mark.parametrize('tail,entry',[(8160,None),(8164,4100),(8172,4100),(8192,4099)])
def test_append_and_independent_oracle(tmp_path,tail,entry):
    path=source(tmp_path,(8184,16,tail-8),(0,2))
    original=file_sha256(path)
    a=model(path)
    a.add_metadata(a.fragment(additions=[STRUCT]))
    plan=a.validate()
    dest=tmp_path/'new.pdb'
    proof=_save_combined(a,dest)
    assert proof['changed_logical_streams']==[2,9] and proof['appended_type_indices']==[4099,4100]
    assert _save_combined(a,tmp_path/'again.pdb')==proof
    with PDB(path) as old,PDB(dest) as new:
        raw=old.msf.read_stream(2)
        h=new.msf.read_stream(9)
        assert raw[56:]==new.msf.read_stream(2)[56:len(raw)]
        assert new.msf.read_stream(2)[48:52]==len(h).to_bytes(4,'little')
        assert h[:12]==old.msf.read_stream(9)[:12] and h[20:36]==old.msf.read_stream(9)[12:]
        assert len(h)==(44 if entry else 36)
        if entry:
            assert struct.unpack_from('<II',h,36)==(entry,8192+tail+(28 if entry==4100 else 0))
        assert new.inspect_tpi_sparse_offsets()['matching_schemes']==[START]
    assert file_sha256(path)==original
    assert compare_combined(path,dest,plan)['candidate_sha256']==file_sha256(dest)

@pytest.mark.parametrize('what',['hash','old-hash','sparse','header','unrelated','old-type','new-type'])
def test_forged_candidate(tmp_path,what):
    src=source(tmp_path)
    a=model(src)
    a.add_metadata(a.fragment(additions=[STRUCT]))
    dest=tmp_path/'good.pdb'
    _save_combined(a,dest)
    sid,pos={'hash':(9,8),'old-hash':(9,0),'sparse':(9,-4),'header':(2,48),
             'unrelated':(3,8),'old-type':(2,73),'new-type':(2,-8)}[what]
    with PDB(dest) as pdb:
        raw=bytearray(pdb.msf.read_stream(sid))
    raw[pos]^=1
    bad=tmp_path/'bad.pdb'
    msf.clone_with_replacements(dest,bad,{sid:bytes(raw)})
    with pytest.raises(PdbError):
        compare_combined(src,bad,a.validate())

@pytest.mark.parametrize('sizes,ix,tail',[
    ([8180],[0],True),([8]*20,[0],True),([8]*19,[0,16],True),
    ([8192,8192,8192],[0,1],True),([8192,24],[0,1],False)])
def test_unqualified_layout_no_output(tmp_path,sizes,ix,tail):
    a=model(source(tmp_path,sizes,ix,trailing=tail))
    a.add_metadata(a.fragment(additions=[STRUCT]))
    with pytest.raises(PdbError):
        _save_combined(a,tmp_path/'out.pdb')
    assert not (tmp_path/'out.pdb').exists()

@pytest.mark.parametrize('rows',[[ENUM],[STRUCT,ENUM],[STRUCT,dict(STRUCT,name='Second')],[wide_struct(33)]])
def test_isolated_operation_only(tmp_path,rows):
    a=model(source(tmp_path),dict(type_members=33))
    a.add_metadata(a.fragment(additions=rows))
    with pytest.raises(PdbError,match='ISOLATED_STRUCTURE'):
        a.validate()

@pytest.mark.parametrize('change',['ipi','module','debug','age','symbol','remap','named','stale'])
def test_alias_and_stale_controls(tmp_path,change):
    src=source(tmp_path)
    with PDB(src) as db:
        sid={'ipi':4,'named':1}.get(change,3)
        data=bytearray(db.msf.read_stream(sid))
        if change=='module':
            pos=data.index(db.modules()[0].stream.to_bytes(2,'little'),64+34,64+36)
        elif change=='named':
            pos=32+int.from_bytes(data[28:32],'little')+8
            for _ in range(2):
                pos+=4+4*int.from_bytes(data[pos:pos+4],'little')
            pos+=4
        else:
            pos={'ipi':20,'debug':len(data)-12,'age':8,'symbol':12,'remap':len(data)-16,'stale':8}[change]
        struct.pack_into('<H',data,pos,9 if change!='remap' else 10)
    path=tmp_path/'changed.pdb'
    msf.clone_with_replacements(src,path,{sid:bytes(data)})
    a=model(src if change=='stale' else path)
    a.add_metadata(a.fragment(additions=[STRUCT]))
    if change=='stale':
        src.write_bytes(path.read_bytes())
    with pytest.raises(PdbError):
        _save_combined(a,tmp_path/'out.pdb')
    assert not (tmp_path/'out.pdb').exists()
