"""PE-backed public point correspondence, independent of symbol semantics."""
from pathlib import Path
import struct

import pytest
from workbench import msf
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pe import PE
from workbench.util import file_sha256
from workbench.pdb_edit_pe_binding import _PEBinding
from workbench.pdb_edit_budget import _budget
from test_combined_additions import ENUM

FIXTURE = Path(__file__).parent/'fixtures/psi_icf_aliases/aliases.pdb'


def row(**kwargs):
    return dict(name='NewLabel', segment=1, offset=17, flags=0,
                evidence='Explicit test-only mapped byte label') | kwargs

@pytest.mark.parametrize('arch', ['', '-x86'])
@pytest.mark.parametrize('mixed', [False, True])
def test_bound_public_publication(tmp_path, arch, mixed):
    source=FIXTURE.with_name('aliases'+arch+'.pdb'); pe=source.with_suffix('.exe')
    with Archive(write_zip(tmp_path/'input.zip', {'source.pdb':source, 'source.exe':pe})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        editor=ctx.pdb.edit('source.pdb',pe='source.exe',expected_pe_sha256=file_sha256(pe))
        editor.add_metadata(editor.fragment(publics=[row()],additions=[ENUM] if mixed else []))
        plan=editor.validate();binding=plan['pe_binding']
        assert binding['architecture']==('windows_x86' if arch else 'windows_x64')
        assert binding['association']=='matching_rsds_guid_and_age'
        sec=PE(pe).sections[0]
        assert binding['publics']==[dict(name='NewLabel',segment=1,offset=17,flags=0,rva=sec['rva']+17,preferred_va=PE(pe).image_base+sec['rva']+17,file_offset=sec['offset']+17,backing='file_backed')]
        assert not binding['symbol_semantics_certified'] and not binding['native_abi_certified']
        assert not ctx.emit.entries
        proof=editor.save('edited.pdb')
        assert proof['pe_binding']==binding and editor.save('repeat.pdb')==proof
        unbound=ctx.pdb.edit('source.pdb');unbound.add_metadata(editor.snapshot())
        assert unbound.revision()==editor.revision() and 'pe_binding' not in unbound.validate()
        unbound.save('unbound.pdb')
        assert ctx.emit.entries['edited.pdb'].read_bytes()==ctx.emit.entries['unbound.pdb'].read_bytes()==ctx.emit.entries['repeat.pdb'].read_bytes()
        assert file_sha256(pe)==binding['pe_sha256']

@pytest.mark.parametrize('kind,reason',[('guid','IDENTITY_MISMATCH'),('age','IDENTITY_MISMATCH'),('machine','DBI_MACHINE_MISMATCH'),('headers','PE_PDB_SECTION_HEADER_MISMATCH'),('map','UNSUPPORTED_SECTION_MAP_DESCRIPTOR'),('omap','UNSUPPORTED_DBI_REMAP')])
def test_bad_pair(tmp_path,kind,reason):
    pe=FIXTURE.with_suffix('.exe');out=tmp_path/'bad.pdb'
    with PDB(FIXTURE) as db:
        info=bytearray(db.msf.read_stream(1)); raw=bytearray(db.msf.read_stream(3))
        sizes=struct.unpack_from('<8i',raw,24); debug=64+sum(sizes[:6])+sizes[7]
        sid=struct.unpack_from('<H',raw,debug+10)[0]; headers=bytearray(db.msf.read_stream(sid))
        if kind=='guid':info[12]^=1
        elif kind=='age':struct.pack_into('<I',info,8,2)
        elif kind=='machine':struct.pack_into('<H',raw,58,0x14c)
        elif kind=='headers':headers[0]^=1
        elif kind=='map':struct.pack_into('<H',raw,64+sizes[0]+sizes[1]+4+6,2)
        elif kind=='omap':struct.pack_into('<H',raw,debug+6,sid)
    msf.clone_with_replacements(FIXTURE,out,{1:bytes(info),3:bytes(raw),sid:bytes(headers)})
    binding=_PEBinding(pe,file_sha256(pe),_budget())
    with pytest.raises(PdbError,match=reason):binding.verify(out,file_sha256(out),[])

@pytest.mark.parametrize('kind,reason',[('padding','SECTION_OFFSET'),('outside','SECTION_INDEX'),('data_code','CODE_NOT_FILE_BACKED_EXECUTABLE')])
def test_coordinate_rejection(tmp_path,kind,reason):
    # Exercise the address verifier independently of the older occupied-section gate.
    pe=FIXTURE.with_suffix('.exe'); image=PE(pe)
    r=row()
    if kind=='padding':r['offset']=image.sections[0]['virtual_size']
    elif kind=='outside':r['segment']=len(image.sections)+1
    else:r.update(segment=2,offset=0,flags=2)
    with pytest.raises(PdbError,match=reason):_PEBinding(pe,file_sha256(pe),_budget()).verify(FIXTURE,file_sha256(FIXTURE),[r])

def test_bound_out_of_range_never_publishes(tmp_path):
    pe=FIXTURE.with_suffix('.exe')
    with Archive(write_zip(tmp_path/'input.zip',{'source.pdb':FIXTURE,'source.exe':pe})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        editor=ctx.pdb.edit('source.pdb',pe='source.exe')
        editor.add_metadata(editor.fragment(publics=[row(offset=PE(pe).sections[0]['virtual_size'])]))
        with pytest.raises(PdbError,match='SECTION_OFFSET'):editor.save('bad.pdb')
        assert not ctx.emit.entries and not (ctx.emit.root/'bad.pdb').exists()

def test_pe_pin_and_drift(tmp_path):
    pe=tmp_path/'source.exe';pe.write_bytes(FIXTURE.with_suffix('.exe').read_bytes())
    with Archive(write_zip(tmp_path/'input.zip',{'source.pdb':FIXTURE})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        with pytest.raises(PdbError,match='PE_PIN_REQUIRES_INPUT'):ctx.pdb.edit('source.pdb',expected_pe_sha256='0'*64)
        with pytest.raises(PdbError,match='PE_SOURCE_DRIFT'):ctx.pdb.edit('source.pdb',pe=pe,expected_pe_sha256='0'*64)
        editor=ctx.pdb.edit('source.pdb',pe=pe);editor.add_metadata(editor.fragment(publics=[row()]))
        editor.validate();pe.write_bytes(pe.read_bytes()+b'x')
        with pytest.raises(PdbError,match='PE_SOURCE_DRIFT'):editor.save('bad.pdb')
        assert not ctx.emit.entries and not (ctx.emit.root/'bad.pdb').exists()

def test_pe_drift_after_binary_comparison(tmp_path,monkeypatch):
    from workbench import pdb_edit_combined as combined
    pe=tmp_path/'source.exe';pe.write_bytes(FIXTURE.with_suffix('.exe').read_bytes())
    with Archive(write_zip(tmp_path/'input.zip',{'source.pdb':FIXTURE})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        editor=ctx.pdb.edit('source.pdb',pe=pe);editor.add_metadata(editor.fragment(publics=[row()]))
        compare=combined.compare_combined
        def changed(*args,**kwargs):
            proof=compare(*args,**kwargs);pe.write_bytes(pe.read_bytes()+b'x');return proof
        monkeypatch.setattr(combined,'compare_combined',changed)
        with pytest.raises(PdbError,match='PE_SOURCE_DRIFT'):editor.save('bad.pdb')
        assert not ctx.emit.entries and not list(ctx.emit.root.iterdir())

def test_candidate_record_required():
    pe=FIXTURE.with_suffix('.exe')
    with pytest.raises(PdbError,match='CANDIDATE_PUBLIC_MISMATCH'):
        _PEBinding(pe,file_sha256(pe),_budget()).verify(FIXTURE,file_sha256(FIXTURE),[row()],candidate=True)

@pytest.mark.parametrize('bits',[32,64])
def test_virtual_zero_fill_point(tmp_path,bits):
    from test_aslr_address_validation import make_pair
    pe,pdb,_,_=make_pair(tmp_path,bits)
    binding=_PEBinding(pe,file_sha256(pe),_budget())
    r=row(segment=2,offset=0x400)
    proof=binding.verify(pdb,file_sha256(pdb),[r])
    assert proof['publics'][0]['backing']=='zero_fill'
    assert proof['publics'][0]['file_offset'] is None
    assert proof['publics'][0]['rva']==0x3400
    with pytest.raises(PdbError,match='CODE_NOT_FILE_BACKED_EXECUTABLE'):
        binding.verify(pdb,file_sha256(pdb),[dict(r,flags=2)])

def test_missing_rsds(tmp_path):
    pe=tmp_path/'detached.exe';raw=bytearray(FIXTURE.with_suffix('.exe').read_bytes())
    p=PE(FIXTURE.with_suffix('.exe'));d=p.data_directories[6]
    struct.pack_into('<I',raw,p.rva_to_offset(d['rva'])+12,0)
    pe.write_bytes(raw)
    with pytest.raises(PdbError,match='RSDS_MISSING_OR_CONFLICTING'):
        _PEBinding(pe,file_sha256(pe),_budget()).verify(FIXTURE,file_sha256(FIXTURE),[])
