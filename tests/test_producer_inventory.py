"""Read-only inventory checks with independent PE/DBI bytes and native pairs."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

import pytest
from tools import inventory_pdb as tool
from workbench import aslr, msf
from workbench.errors import WorkbenchError
from workbench.pdb import PDB
from test_aslr_address_validation import make_pair

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT/'tests/fixtures/psi_icf_aliases'

def rewrite(path, change):
    with PDB(path) as db:
        streams = [db.msf.read_stream(i) for i in range(len(db.msf.streams))]
    change(streams)
    dst = path.with_suffix('.tmp')
    msf.rebuild(streams,dst)
    dst.replace(path)

def modify(path, off, data):
    with path.open('r+b') as f:
        f.seek(off)
        f.write(data)

def extended(tmp, bits=64, *, frame=0, extra=None, **kw):
    pe,pdb,base,_ = make_pair(tmp,bits,absolute=True,**kw)
    def change(streams):
        dbi = bytearray(streams[3])
        struct.pack_into('<H',dbi,len(dbi)-22-20+6,frame)
        struct.pack_into('<i',dbi,48,24)
        dbi.extend(b'\xff\xff')
        if bits==32:
            streams.extend([bytes(4),bytes(4)])
            for i,sid in ((0,8),(9,9)):
                struct.pack_into('<H',dbi,len(dbi)-24+2*i,sid)
        if extra:
            i,sid = extra
            struct.pack_into('<H',dbi,len(dbi)-24+2*i,sid)
        streams[3] = bytes(dbi)
    rewrite(pdb,change)
    return pe,pdb,base

@pytest.mark.parametrize('bits',[32,64])
def test_extended_map_admits_strict_binding(tmp_path,bits):
    pe,pdb,base = extended(tmp_path,bits)
    before = pe.read_bytes(),pdb.read_bytes()
    r = tool.inventory(tmp_path)
    assert r['identity_pairs']==r['section_maps']==1
    row, = r['pairs']
    assert row['architecture']==('x86' if bits==32 else 'x64')
    assert row['absolute_descriptor'] and row['inventory_extension']
    assert row['counts']==row['mapped']==dict(public=1,procedure=1,typed_data=1)
    assert r['files'][pdb.name]['observed_toolchain'] is None
    assert not r['write_authorized'] and not r['abi_certified']
    report = aslr.validate(pe,pdb,load_bases=[base])
    assert report['status']=='resolved' and report['held_records']==0
    assert report['identity']['association']=='matching_rsds_guid_and_age'
    assert report['records'][0]['rva']==0x1234
    assert before==(pe.read_bytes(),pdb.read_bytes())

@pytest.mark.parametrize('params,reason',[
    (dict(frame=4),'UNSUPPORTED_ABSOLUTE_MAP'),(dict(extra=(11,7)),'UNSUPPORTED_DBI_DEBUG_ROLES'),
    (dict(extra=(0,7)),'UNSUPPORTED_DBI_DEBUG_ROLES'),(dict(extra=(4,7)),'UNSUPPORTED_DBI_REMAP'),
    (dict(bits=32,extra=(9,8)),'DBI_DEBUG_STREAM_REFERENCE'),
    (dict(bits=32,extra=(9,5)),'DEBUG_STREAM_ALIAS'),(dict(extra=(5,99)),'DBI_DEBUG_STREAM_REFERENCE'),
    (dict(bad_map=True),'UNSUPPORTED_SECTION_MAP_DESCRIPTOR'),
    (dict(bad_headers=True),'PE_PDB_SECTION_HEADER_MISMATCH')])
def test_extended_layout_strict_holds(tmp_path,params,reason):
    pe,pdb,base = extended(tmp_path,**params)
    before = pe.read_bytes(),pdb.read_bytes()
    with pytest.raises(WorkbenchError,match='ASLR_'+reason):
        aslr.validate(pe,pdb,load_bases=[base])
    assert before==(pe.read_bytes(),pdb.read_bytes())

@pytest.mark.parametrize('bits',[32,64])
def test_extended_layout_held_coordinates(tmp_path,bits):
    pe0,pdb0,base = extended(tmp_path,bits,segment=0)
    r0 = aslr.validate(pe0,pdb0,load_bases=[base])
    assert r0['status']=='resolved_with_held' and r0['held_records']==1
    assert r0['records'][0]['status']=='held_zero_segment'
    assert r0['records'][0]['rva'] is None and r0['records'][0]['vas']==[]
    pe4,pdb4,_ = extended(tmp_path,bits,segment=4)
    r4 = aslr.validate(pe4,pdb4,load_bases=[base])
    assert r4['status']=='resolved_with_held' and r4['held_records']==1
    assert r4['records'][0]['status']=='held_absolute_descriptor'
    assert r4['records'][0]['rva'] is None

@pytest.mark.parametrize('params,reason',[
    (dict(frame=4),'UNSUPPORTED_ABSOLUTE_MAP'),(dict(extra=(11,7)),'UNSUPPORTED_DBI_DEBUG_ROLES'),
    (dict(extra=(0,7)),'UNSUPPORTED_DBI_DEBUG_ROLES'),(dict(extra=(4,7)),'UNSUPPORTED_DBI_REMAP'),
    (dict(bits=32,extra=(9,8)),'DBI_DEBUG_STREAM_REFERENCE'),
    (dict(bits=32,extra=(9,5)),'DEBUG_STREAM_ALIAS'),(dict(extra=(5,99)),'DBI_DEBUG_STREAM_REFERENCE'),
    (dict(bad_map=True),'UNSUPPORTED_SECTION_MAP_DESCRIPTOR'),
    (dict(bad_headers=True),'SECTION_HEADER_MISMATCH')])
def test_geometry_holds_do_not_hide_identity(tmp_path,params,reason):
    extended(tmp_path,**params)
    r = tool.inventory(tmp_path)
    assert r['identity_pairs']==1 and r['section_maps']==0
    assert r['pairs'][0]['hold'].endswith(reason)

@pytest.mark.parametrize('kw,key',[
    (dict(segment=0),'public/zero_segment'),(dict(segment=4,absolute=True),'public/absolute_segment'),
    (dict(segment=4),'public/outside_map'),(dict(proc_length=0),'procedure/extent'),
    (dict(proc_length=0x200),'procedure/not_executable_or_unbacked'),
    (dict(data_offset=4096),'typed_data/extent')])
def test_coordinate_holds_are_conserved(tmp_path,kw,key):
    make_pair(tmp_path,**kw)
    row, = tool.inventory(tmp_path)['pairs']
    assert row['held']=={key:1} and sum(row['mapped'].values())==2
    assert sum(row['counts'].values())==3

@pytest.mark.parametrize('case',['machine','guid','age','dbi','rsds','empty','duplicate_pe','duplicate_pdb',
                                  'bad_pe','bad_pdb','omap','two_cv'])
def test_no_guessing(tmp_path,case):
    pe,pdb,_,_ = make_pair(tmp_path,bad_machine=case=='machine',pe_omap=case=='omap')
    if case=='guid':
        modify(pe,0xa84,b'X')
    if case=='age':
        modify(pe,0xa94,b'\x02')
    if case=='rsds':
        modify(pe,0x98+112+6*8,bytes(8))
    if case=='two_cv':
        modify(pe,0x98+112+6*8+4,struct.pack('<I',56))
        modify(pe,0xa1c,pe.read_bytes()[0xa00:0xa1c])
    if case in ('dbi','empty'):
        def change(streams):
            d = bytearray(streams[3])
            d[8] = 2
            streams[3] = b'' if case=='empty' else bytes(d)
        rewrite(pdb,change)
    if case.startswith('duplicate'):
        src = pe if case=='duplicate_pe' else pdb
        shutil.copyfile(src,tmp_path/('other'+src.suffix))
    if case.startswith('bad'):
        (pe if case=='bad_pe' else pdb).write_bytes(b'bad')
    r = tool.inventory(tmp_path)
    assert not r['pairs'] and all('hold' in f for f in r['files'].values())
    if case.startswith('duplicate'):
        assert {f['hold'] for f in r['files'].values()}=={'AMBIGUOUS'}
    if case=='two_cv':
        assert r['files'][pe.name]['hold']=='INVENTORY_MULTIPLE_CODEVIEW'
    if case=='rsds':
        assert r['files'][pe.name]['hold']=='NO_RSDS'
    if case=='empty':
        assert r['files'][pdb.name]['hold']=='INVENTORY_NO_USABLE_DBI'

@pytest.mark.parametrize('case',['original','linker','language','frame'])
def test_producer_observation_uses_framed_modules(tmp_path,case):
    shutil.copyfile(FIX/'aliases.exe',tmp_path/'other.DLL')
    path = tmp_path/'MSVC.pdb'
    shutil.copyfile(FIX/'aliases.pdb',path)
    def change(streams):
        changed = 0
        for i,s in enumerate(streams):
            if not s or s[:4]!=b'\x04\0\0\0':
                continue
            marker = b'LLVM Linker' if case=='linker' else b'clang version '
            pos = s.find(marker)
            if pos<26:
                continue
            data = bytearray(s)
            if case=='linker':
                data[pos] = ord('X')
            elif case=='language':
                data[pos-22] = 7
            else:
                data[pos-26:pos-24] = bytes(2)
            streams[i] = bytes(data)
            changed += 1
        assert changed
    if case!='original':
        rewrite(path,change)
    r = tool.inventory(tmp_path)
    assert r['identity_pairs']==1
    if case=='frame':
        assert r['section_maps']==0 and r['pairs'][0]['hold']=='INVENTORY_MODULE_FRAME'
    else:
        assert r['section_maps']==1 and r['pairs'][0]['counts']==dict(public=4,procedure=4)
        assert r['files'][path.name]['observed_toolchain']==('Clang+LLD' if case=='original' else None)

def test_manifest_pin_and_standalone_tool(tmp_path):
    a = tmp_path/'a'
    a.mkdir()
    make_pair(a)
    report = tool.inventory(a)
    b = tmp_path/'b'
    shutil.copytree(a,b)
    cmd = [sys.executable,str(ROOT/'tools/inventory_pdb.py'),str(b),
           '--expected-manifest-sha256',report['manifest_sha256']]
    result = subprocess.run(cmd,cwd=tmp_path,capture_output=True,check=True)
    assert not result.stderr and json.loads(result.stdout)==report
    (b/'witness.pdb').rename(b/'moved.PDB')
    result = subprocess.run(cmd,cwd=tmp_path,capture_output=True)
    assert result.returncode==2 and b'INVENTORY_PIN' in result.stderr and not result.stdout

@pytest.mark.parametrize('kw',[dict(max_files=True),dict(max_bytes=-1),dict(max_files=1),dict(max_bytes=200)])
def test_budget(tmp_path,kw):
    make_pair(tmp_path)
    with pytest.raises(WorkbenchError,match='INVENTORY_(LIMIT|BUDGET)'):
        tool.inventory(tmp_path,**kw)

@pytest.mark.parametrize('case',['extra','change'])
def test_scan_drift(tmp_path,monkeypatch,case):
    pe,pdb,_,_ = make_pair(tmp_path)
    def drift(*a):
        if case=='change':
            modify(pe,7,b'X')
        else:
            shutil.copyfile(pdb,tmp_path/'added.pdb')
        return original(*a)
    original = tool._pair
    monkeypatch.setattr(tool,'_pair',drift)
    with pytest.raises(WorkbenchError,match='INVENTORY_SOURCE_DRIFT'):
        tool.inventory(tmp_path)

def test_link_and_empty_directory(tmp_path):
    with pytest.raises(WorkbenchError,match='INVENTORY_NO_INPUTS'):
        tool.inventory(tmp_path)
    pe,_,_,_ = make_pair(tmp_path)
    try:
        (tmp_path/'copy.exe').symlink_to(pe)
    except OSError:
        return
    with pytest.raises(WorkbenchError,match='INVENTORY_SYMLINK'):
        tool.inventory(tmp_path)
