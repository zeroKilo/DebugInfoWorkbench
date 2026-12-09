"""Compiler-derived source binding, fail-closed geometry and portable admission."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import struct
import zipfile
import pytest
from workbench.elf import inspect
from workbench.elf_recovered_symbols import preflight, source_identity, load_document, DwarfMetadataError
from workbench.archive import bundle
from workbench.runner import run

FIX = Path(__file__).parent/'fixtures/elf_arm32_recovered'
SOURCE=FIX/'witness.stripped.so'
FULL=FIX/'witness.full.so'
DOC=FIX/'recovered.json'

def metadata(): return load_document(DOC)
def row(d,name='hidden_arm'): return next(x for x in d['recovered'] if x['name']==name)
def rejected(d,code,source=SOURCE):
    r=preflight(d,source)
    assert r['status']=='REJECTED' and r['recovered']==[] and r['counts']['recovered_admitted']==0
    assert code in [e['code'] for e in r['issues']]

def test_real_compiler_stripped_identity():
    original=SOURCE.read_bytes(); d=metadata(); r=preflight(d,SOURCE)
    assert r['status']=='READY_FOR_R02_SYMBOL_EMISSION'
    assert r['counts']=={'original_physical':2,'recovered_admitted':4}
    w=inspect(FULL); source=inspect(SOURCE)
    assert not any(s['table']=='.symtab' for s in source.symbols)
    for o,s in zip(r['originals'],source.symbols):
        assert all(o[k]==v for k,v in s.items())
        assert bytes.fromhex(o['name_utf8_hex']).decode()==s['name']
        assert o['origin']=='original'
    for a in r['recovered']:
        b=next(s for s in w.symbols if s['table']=='.symtab' and s['name']==a['name'])
        assert a['raw_value']==b['raw_value'] and a['address']==b['code_address'] and a['size']==b['size']
        assert not any(s['name']==a['name'] for s in source.symbols)
        assert a['origin']=='recovered' and w.sha256 in a['evidence'][0]
    byname={a['name']:a for a in r['recovered']}
    assert byname['hidden_thumb']['raw_value']==byname['hidden_thumb']['address']+1
    assert byname['private_bss']['file_offset'] is None
    assert byname['private_data']['file_offset'] is not None
    full=FULL.read_bytes()
    for a in r['recovered']:
        if a['file_offset'] is not None:
            sec=next(s for s in w.sections if s['name']==a['section_name'])
            off=sec['offset']+a['address']-sec['address']
            assert original[a['file_offset']:a['file_offset']+a['size']]==full[off:off+a['size']]
    assert SOURCE.read_bytes()==original

@pytest.mark.parametrize('key,value,code',[
    ('schema','old','UNSUPPORTED_SCHEMA'),('profile','old','UNSUPPORTED_PROFILE'),('address_space','file_offset','UNSUPPORTED_ADDRESS_SPACE'),
])
def test_envelope(key,value,code):
    d=metadata();d[key]=value;rejected(d,code)

@pytest.mark.parametrize('key,value,code',[
    ('id','original:1:0','RECOVERED_ID_INVALID'),('name','bad\0name','RECOVERED_NAME_INVALID'),('name','x'*4097,'RECOVERED_NAME_INVALID'),
    ('kind','tls','SYMBOL_KIND_BINDING_VISIBILITY_INVALID'),('binding',True,'SYMBOL_KIND_BINDING_VISIBILITY_INVALID'),('visibility',4,'SYMBOL_KIND_BINDING_VISIBILITY_INVALID'),
    ('isa','mips','ISA_INVALID'),('raw_value',1,'ISA_ADDRESS_OR_EXTENT_MISMATCH'),('size',3,'ISA_ADDRESS_OR_EXTENT_MISMATCH'),
    ('size',0,'ADDRESS_OR_SIZE_INVALID'),('address',-1,'ADDRESS_OR_SIZE_INVALID'),('section_index',0,'ADDRESS_OR_SIZE_INVALID'),('evidence',[],'EVIDENCE_REQUIRED'),
    ('section_index',9,'CODE_SECTION_NOT_FILE_BACKED_EXECUTABLE'),('address',True,'ADDRESS_OR_SIZE_INVALID'),
])
def test_row_invalid(key,value,code):
    d=metadata();row(d)[key]=value;rejected(d,code)

def test_source_pin():
    d=metadata();d['source']['sha256']='0'*64;rejected(d,'SOURCE_IDENTITY_MISMATCH')

def test_long_name_and_unknown_extent():
    d=metadata();x=row(d);x['name']='scope::'+'X'*300;x['size']=None
    r=preflight(d,SOURCE);assert r['status'].startswith('READY');a=r['recovered'][0]
    assert a['name']==x['name'] and not a['extent_known'] and a['range_end'] is None

def test_duplicate_id_and_overlap():
    d=metadata();d['recovered'].append(deepcopy(row(d)));rejected(d,'DUPLICATE_RECOVERED_ID')
    d['recovered'][-1]['id']='recovered:another';rejected(d,'RECOVERED_RANGE_OVERLAP_HELD')

def test_overlap_existing_public():
    d=metadata(); s=next(s for s in inspect(SOURCE).symbols if s['name']=='public_anchor')
    row(d).update(address=s['code_address'],raw_value=s['raw_value'],size=s['size']);rejected(d,'ORIGINAL_RANGE_OVERLAP_HELD')

def test_range_outside_and_overflow():
    d=metadata();row(d).update(address=0xfffffffC,raw_value=0xfffffffC,size=8);rejected(d,'ADDRESS_OVERFLOW')
    row(d).update(address=0x5000,raw_value=0x5000,size=4);rejected(d,'RANGE_OUTSIDE_SECTION')

def test_correct_thumb_state_and_data_identity():
    d=metadata();r=row(d,'hidden_thumb');r['raw_value']-=1;rejected(d,'ISA_ADDRESS_OR_EXTENT_MISMATCH')
    d=metadata();row(d,'private_data')['raw_value']+=1;rejected(d,'DATA_ADDRESS_MISMATCH')

def test_bad_mapping_and_name_bytes(tmp_path):
    # Change PT_LOAD file-offset mapping; repin the modified bytes so the
    # geometry check, not simply source hash checking, detects the defect.
    d=metadata();raw=bytearray(SOURCE.read_bytes());inv=inspect(SOURCE)
    p=tmp_path/'bad.so';phoff=struct.unpack_from('<I',raw,28)[0]
    text=next(s for s in inv.segments if s['type']==1 and s['flags']&1)
    struct.pack_into('<I',raw,phoff+text['index']*32+4,text['offset']+4)
    p.write_bytes(raw);d['source']=source_identity(inspect(p));rejected(d,'FILE_MAPPING_MISMATCH',p)
    raw=bytearray(SOURCE.read_bytes());names=next(s for s in inv.sections if s['name']=='.dynstr');raw[names['offset']+1]=255
    p.write_bytes(raw);d['source']=source_identity(inspect(p))
    with pytest.raises(DwarfMetadataError,match='ORIGINAL_NAME_NOT_UTF8'):preflight(d,p)

def test_ambiguous_load_geometry(tmp_path):
    raw=bytearray(SOURCE.read_bytes());inv=inspect(SOURCE);p=tmp_path/'ambiguous.so';phoff=struct.unpack_from('<I',raw,28)[0]
    x=next(s for s in inv.segments if s['type']==1 and s['flags']&1)
    # duplicate the load record into the non-PT_LOAD GNU_STACK record
    y=next(s for s in inv.segments if s['type']==0x6474e551)
    raw[phoff+y['index']*32:phoff+(y['index']+1)*32]=raw[phoff+x['index']*32:phoff+(x['index']+1)*32]
    p.write_bytes(raw);d=metadata();d['source']=source_identity(inspect(p));rejected(d,'AMBIGUOUS_OR_MISSING_LOAD_MAPPING',p)

def test_portable_runner(tmp_path):
    z=tmp_path/'input.zip';bundle(z,[SOURCE,DOC]);script=Path(__file__).parent.parent/'examples/elf_recovered_symbols_task.py'
    a=tmp_path/'a.zip';b=tmp_path/'b.zip';assert run(z,script,a) and run(z,script,b)
    assert a.read_bytes()==b.read_bytes()
    with zipfile.ZipFile(a) as f:
        r=json.loads(f.read('findings/recovered_symbols.json'));assert r['counts']['recovered_admitted']==4
        assert not any(s.endswith('.debug') for s in f.namelist())


def test_original_duplicate_physical_records_preserved():
    d=metadata(); inv=inspect(FULL);d['source']=source_identity(inv);d['recovered']=[]
    r=preflight(d,FULL);assert r['status'].startswith('READY')
    assert len(r['originals'])==15
    anchors=[o for o in r['originals'] if o['name']=='public_anchor']
    assert len(anchors)==2 and len({o['id'] for o in anchors})==2
    assert {o['table'] for o in anchors}=={'.symtab','.dynsym'}
    raw=FULL.read_bytes()
    for o in r['originals']:
        off=inv.sections[o['table_section_index']]['offset']+16*o['symbol_index']
        assert bytes.fromhex(o['raw_record_hex'])==raw[off:off+16]
        nameoff,val,size,info,other,idx=struct.unpack('<IIIBBH',raw[off:off+16])
        assert (nameoff,val,size,info,other,idx)==(o['name_offset'],o['raw_value'],o['size'],(o['binding']<<4)|o['kind'],o['raw_other'],o['section_index'])


def test_duplicate_json_rejected(tmp_path):
    p=tmp_path/'bad.json';p.write_text('{"schema":1,"schema":2}')
    with pytest.raises(DwarfMetadataError,match='DUPLICATE_JSON_KEY'):load_document(p)
