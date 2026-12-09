"""Independent byte-level PE32/PE32+ arithmetic fixtures and native controls."""
import json
from pathlib import Path
import struct
import subprocess
import sys

import pytest
from workbench.aslr import validate
from workbench import msf
from workbench.archive import Archive, write_zip
from workbench.errors import WorkbenchError
from workbench.util import file_sha256

ROOT = Path(__file__).resolve().parents[1]
GUID = bytes(range(16))


def symbol(kind, body):
    n = len(body)+4
    body += bytes((-n)%4)
    return struct.pack('<HH', len(body)+2, kind)+body


def make_pair(root, bits=64, *, segment=1, offset=0x234, proc_length=0x30,
              bad_headers=False, bad_map=False, remap=False, pe_omap=False,
              bad_identity=False, bad_machine=False, overlap=False, data_offset=0x400,
              map_length=None, absolute=False, bad_debug=False):
    """Independent fixture; does not use any Workbench PE/PDB writer except MSF framing."""
    pe, pdb = root/'witness.exe', root/'witness.pdb'
    base = 0x140000000 if bits==64 else 0x400000
    machine = 0x8664 if bits==64 else 0x14c
    optsize = 240 if bits==64 else 224
    buf = bytearray(0xc00)
    buf[:2] = b'MZ'; struct.pack_into('<I',buf,0x3c,0x80)
    buf[0x80:0x84]=b'PE\0\0'
    struct.pack_into('<HHIIIHH',buf,0x84,machine,3,0,0,0,optsize,0x22)
    opt=0x98
    struct.pack_into('<H',buf,opt,0x20b if bits==64 else 0x10b)
    struct.pack_into('<Q' if bits==64 else '<I',buf,opt+(24 if bits==64 else 28),base)
    struct.pack_into('<II',buf,opt+32,0x1000,0x200)
    struct.pack_into('<II',buf,opt+56,0x5000,0x400)
    count=108 if bits==64 else 92
    struct.pack_into('<I',buf,opt+count,16)
    struct.pack_into('<II',buf,opt+count+4+6*8,0x4000,56 if pe_omap else 28)
    sections=[(b'.text',0x2000,0x1000,0x400,0x400,0x60000020),
              (b'.data',0x1000,0x2000 if overlap else 0x3000,0x200,0x800,0xc0000040),
              (b'.rdata',0x200,0x4000,0x200,0xa00,0x40000040)]
    headers=b''.join(struct.pack('<8sIIIIIIHHI',name,v,r,n,o,0,0,0,0,flags)
                     for name,v,r,n,o,flags in sections)
    buf[opt+optsize:opt+optsize+len(headers)]=headers
    cv=b'RSDS'+GUID+struct.pack('<I',1)+b'witness.pdb\0'
    struct.pack_into('<IIHHIIII',buf,0xa00,0,0,0,0,2,len(cv),0x4080,0xa80)
    if pe_omap: struct.pack_into('<IIHHIIII',buf,0xa1c,0,0,0,0,7,0,0,0)
    buf[0xa80:0xa80+len(cv)]=cv
    pe.write_bytes(buf)
    # global public, ID procedure and data record with zero-initialized backing.
    pub=symbol(0x110e,struct.pack('<IIH',2,offset,segment)+b'entry\0')
    proc=symbol(0x1147,struct.pack('<IIIIIIIIHB',0,0,0,proc_length,0,0,0x1000,0x234,1,0)+b'entry\0')
    data=symbol(0x110d,struct.pack('<IIH',0x74,data_offset,2)+b'zero\0')
    nmap=4 if absolute else 3
    smap=struct.pack('<HH',nmap,nmap)+b''.join(
        struct.pack('<HHHHHHII',0x109,0,0,(2 if bad_map and i==1 else i),0xffff,0xffff,0,
                    map_length if map_length is not None and i==1 else v)
        for i,(_,v,_,_,_,_) in enumerate(sections,1))
    if absolute: smap+=struct.pack('<HHHHHHII',0x208,0,0,4,0xffff,0xffff,0,0xffffffff)
    slots=[0xffff]*11; slots[5]=6
    if remap: slots[3]=7
    dbg=struct.pack('<11H',*slots)
    header=bytearray(64)
    struct.pack_into('<iIIHHHHHH',header,0,-1,19990903,1,0xffff,0,0xffff,0,5,0)
    struct.pack_into('<8I',header,24,0,0,len(smap),0,0,0,len(dbg),0)
    struct.pack_into('<H',header,58,0x14c if bad_machine else machine)
    if bad_debug: struct.pack_into('<I',header,48,20)
    info=struct.pack('<III',20000404,0,1)+(bytes(16) if bad_identity else GUID)
    if bad_headers: headers=b'X'+headers[1:]
    msf.rebuild([b'',info,b'',bytes(header)+smap+dbg,b'',pub+proc+data,headers,b''],pdb)
    return pe,pdb,base,((5,0),(5,len(pub)),(5,len(pub)+len(proc)))


@pytest.mark.parametrize('bits',[32,64])
def test_exact_oracle_and_conservation(tmp_path,bits):
    pe,pdb,base,keys=make_pair(tmp_path,bits)
    alternates=[0x180000000,0x7ff6a8fc0000] if bits==64 else [0x10000000,0x60000000]
    expect=dict(zip(keys,[0x1234,0x1234,0x3400]))
    before=pe.read_bytes(),pdb.read_bytes()
    r=validate(pe,pdb,load_bases=alternates,expected_rvas=expect)
    assert r['status']=='resolved' and r['address_width']==bits
    assert r['counts']=={'public':1,'procedure':1,'typed_data':1}
    assert r['load_bases']==[base,*alternates]
    assert r['records'][0]['vas']==[b+0x1234 for b in [base,*alternates]]
    assert r['records'][1]['extent']==0x30
    assert r['records'][2]['backing']=='zero_fill'
    assert r['records'][2]['extent'] is None
    assert all(x['round_trip'] for x in r['records'])
    assert r==validate(pe,pdb,load_bases=alternates,expected_rvas=expect)
    assert (pe.read_bytes(),pdb.read_bytes())==before
    assert not r['loader_verified'] and not r['promotion_authorized']


@pytest.mark.parametrize('kwargs,reason',[
    ({'bad_headers':True},'PE_PDB_SECTION_HEADER_MISMATCH'),
    ({'bad_map':True},'UNSUPPORTED_SECTION_MAP_DESCRIPTOR'),
    ({'map_length':0x123},'UNSUPPORTED_SECTION_MAP_DESCRIPTOR'),
    ({'remap':True},'UNSUPPORTED_DBI_REMAP'),
    ({'pe_omap':True},'UNSUPPORTED_PE_OMAP'),
    ({'bad_identity':True},'PE_PDB_IDENTITY_MISMATCH'),
    ({'bad_machine':True},'DBI_MACHINE_MISMATCH'),
    ({'overlap':True},'OVERLAPPING_PE_SECTIONS'),
    ({'bad_debug':True},'DBI_GEOMETRY'),
])
def test_invalid_mapping(tmp_path,kwargs,reason):
    pe,pdb,base,_=make_pair(tmp_path,**kwargs)
    before=file_sha256(pe),file_sha256(pdb)
    with pytest.raises(WorkbenchError,match=reason): validate(pe,pdb,load_bases=[base])
    assert before==(file_sha256(pe),file_sha256(pdb))


@pytest.mark.parametrize('kwargs,which,reason',[
    ({'segment':0},0,'INVALID_SECTION_INDEX'),
    ({'segment':4,'absolute':True},0,'INVALID_SECTION_INDEX'),
    ({'offset':0x2000},0,'OFFSET_OR_EXTENT_OUT_OF_RANGE'),
    ({'proc_length':0x2000},1,'OFFSET_OR_EXTENT_OUT_OF_RANGE'),
    ({'proc_length':0},1,'OFFSET_OR_EXTENT_OUT_OF_RANGE'),
    ({'data_offset':0x1000},2,'OFFSET_OR_EXTENT_OUT_OF_RANGE'),
])
def test_invalid_record(tmp_path,kwargs,which,reason):
    pe,pdb,base,_=make_pair(tmp_path,**kwargs)
    r=validate(pe,pdb,load_bases=[base]); assert r['status']=='invalid'
    assert r['records'][which]['issues']==[reason]
    assert r['records'][which]['rva'] is None


@pytest.mark.parametrize('bits',[32,64])
def test_width_and_expected_controls(tmp_path,bits):
    pe,pdb,base,keys=make_pair(tmp_path,bits)
    for value in [-1,1<<bits,(1<<bits)-0x4000,True]:
        with pytest.raises(WorkbenchError,match='ADDRESS_WIDTH_OVERFLOW'):
            validate(pe,pdb,load_bases=[value])
    r=validate(pe,pdb,load_bases=[base],expected_rvas={keys[0]:0x1235,(5,99999):0})
    assert r['status']=='invalid' and r['records'][0]['issues']==['EXPECTED_RVA_MISMATCH']
    assert r['missing_expected_records']==[[5,99999]]
    with pytest.raises(WorkbenchError,match='SYMBOL_RECORD_BUDGET'):
        validate(pe,pdb,load_bases=[base],max_records=1)


@pytest.mark.parametrize('name,counts',[
    ('minimal_pe_pdb/minimal.exe',{'public':2,'procedure':2,'typed_data':0}),
])
def test_native_compiler_pairs(name,counts):
    pe=ROOT/'tests/fixtures'/name; pdb=pe.with_suffix('.pdb')
    report=validate(pe,pdb,load_bases=[0x140000000,0x180000000])
    assert report['status']=='resolved' and report['counts']==counts
    assert any(r['module_index'] is not None and r['family']=='procedure' for r in report['records'])


def test_runner(tmp_path):
    pe,pdb,base,_=make_pair(tmp_path)
    src=tmp_path/'input.zip'; write_zip(src,{'witness.exe':pe,'witness.pdb':pdb})
    out=[]; before=file_sha256(src)
    for i in range(2):
        dest=tmp_path/f'out{i}.zip'
        proc=subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(src),str(ROOT/'examples/aslr_address_validation_task.py'),str(dest)],capture_output=True,text=True)
        assert proc.returncode==0, proc.stdout+proc.stderr
        with Archive(dest) as arc:
            r=json.loads(arc.read('findings/aslr_addresses.json'))
            assert r['status']=='resolved' and r['records'][0]['rva']==0x1234
        out.append(dest.read_bytes())
    assert out[0]==out[1] and before==file_sha256(src)


def test_detached_requires_both_pins(tmp_path):
    pe,pdb,base,_=make_pair(tmp_path)
    raw=bytearray(pe.read_bytes()); struct.pack_into('<II',raw,0x98+112+6*8,0,0); pe.write_bytes(raw)
    pins={'expected_pe_sha256':file_sha256(pe),'expected_pdb_sha256':file_sha256(pdb)}
    with pytest.raises(WorkbenchError,match='DETACHED_PAIR_REQUIRES_BOTH_PINS'):
        validate(pe,pdb,load_bases=[base],expected_pe_sha256=pins['expected_pe_sha256'])
    r=validate(pe,pdb,load_bases=[base],**pins)
    assert r['status']=='resolved'
    assert r['identity']['association']=='detached_explicit_source_pins_only'
    with pytest.raises(WorkbenchError,match='SOURCE_PIN_MISMATCH'):
        validate(pe,pdb,load_bases=[base],**{**pins,'expected_pe_sha256':'0'*64})


def test_pins_cannot_override_rsds_mismatch(tmp_path):
    pe,pdb,base,_=make_pair(tmp_path,bad_identity=True)
    with pytest.raises(WorkbenchError,match='PE_PDB_IDENTITY_MISMATCH'):
        validate(pe,pdb,load_bases=[base],expected_pe_sha256=file_sha256(pe),expected_pdb_sha256=file_sha256(pdb))
