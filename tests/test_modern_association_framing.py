"""Synthetic public-only association controls; no original ABI claims."""
import hashlib
from pathlib import Path
import runpy
import struct
import os
import shutil
import subprocess
import pytest
from workbench import pdb, msf, module_symbols, public_procedures, fresh_metadata as fm, fresh_pdb_g3 as g3
from workbench.errors import PdbError
from workbench.pe import PE
from workbench.validation import validate_public_procedure_candidate, validate_public_procedure_batch_candidate

ROOT=Path(__file__).resolve().parents[1]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

@pytest.fixture
def modern(tmp_path):
    ns=runpy.run_path(str(ROOT/'tests/test_pdb_base_contracts.py'))
    pe=ns['SOURCE']; doc=ns['payload'](11); doc['functions']=[]; doc['publics']=[]; image=PE(pe)
    rows=[]
    with pdb.open(pe.with_suffix('.pdb')) as db:
        names={(p.segment,p.offset):p.name for p in db.publics()}
        for i,ref in enumerate(module_symbols.references(db,require_public=False)):
            name=names[(ref.section,ref.offset)]
            doc['publics'].append(dict(id=f'Public{i}',name=name,rva=image.sections[ref.section-1]['rva']+ref.offset,flags=2,evidence=['synthetic compiler fixture public']))
            rows.append(dict(name=name,section=ref.section,offset=ref.offset,module_index=0,length=ref.length,evidence={'prototype':'hypothetical contract only','range':'compiler fixture exact record','abi':'hypothetical contract only'}))
    src=tmp_path/'source.pdb';g3.build(fm.stamp(doc),pe).write(src)
    return src,rows

def geometry(path):
    with pdb.open(path) as db:
        mod=module_symbols.modules(db)[0]; raw=db.msf.read_stream(mod.stream)
        return mod,raw

def assert_native_shape(src,candidate,rows):
    old,oldraw=geometry(src); new,raw=geometry(candidate)
    assert oldraw[old.symbol_bytes:]==b'\0'*4
    assert raw[new.symbol_bytes:]==b'\0'*4
    assert raw[:old.symbol_bytes]==oldraw[:old.symbol_bytes]
    assert len(raw)==new.symbol_bytes+4
    with pdb.open(candidate) as db:
        refs=module_symbols.references(db,require_public=True)
        assert len(refs)==len(rows)
        cursor=old.symbol_bytes
        for ref,row in zip(refs,rows):
            assert (ref.name,ref.section,ref.offset,ref.length)==(row['name'],row['section'],row['offset'],row['length'])
            assert ref.module_offset==cursor
            assert raw[ref.record_end:ref.record_end+4]==b'\x02\0\x06\0'
            cursor=ref.record_end+4
        assert cursor==new.symbol_bytes
    return refs

@pytest.mark.parametrize('kind',['batch','single','member'])
def test_modern_association(modern,tmp_path,kind):
    src,rows=modern; pin=sha(src); dest=tmp_path/f'{kind}.pdb';repeat=tmp_path/f'{kind}-repeat.pdb'
    signature=dict(return_type='uint32',parameters=['uint8'],signature_evidence=['hypothetical contract only'])
    for out in (dest,repeat):
        with pdb.open(src) as db:
            if kind=='batch':
                report=db.integrate_procedure_batch_association(out,expected_source_sha256=pin,associations=rows,**signature)
                expects=[dict(row,type_index=report['new_procedure_type_index']) for row in rows]
                db.compare_candidate_procedure_batch_association(out,associations=expects)
            elif kind=='member':
                owner=next(r for r in db.tpi()['records'] if r.name=='ExampleRecord' and not r.forward)
                members=[dict(row,owner_index=owner.index,owner_name=owner.name,this_const=bool(i),**signature) for i,row in enumerate(rows)]
                report=db.integrate_heterogeneous_member_batch(out,expected_source_sha256=pin,associations=members)
                db.compare_candidate_heterogeneous_member_batch(out,associations=[dict(row,type_index=rec['type_index']) for row,rec in zip(members,report['types'])])
            else:
                row=rows[0]; editor=pdb.edit(src);typ=editor.add_procedure_type('uint32',['uint8'],evidence=['hypothetical contract only'])
                ident=(row['name'],row['section'],row['offset'])
                prepared=public_procedures.prepare(db,ident,typ,row['length'],0,row['evidence'])
                link=public_procedures.build(prepared,ident,typ,row['length'],0)
                editor.associate_public_procedure(*ident,typ,length=row['length'],module_index=0,evidence=row['evidence'])
                assert editor.save(out)['passed']
                assert validate_public_procedure_candidate(src,out,link)['passed']
                assert validate_public_procedure_batch_candidate(src,out,editor.public_links)['passed']
                db.compare_candidate_procedure_association(out,**{k:v for k,v in row.items() if k!='evidence'},type_index=typ)
        assert sha(src)==pin
        assert_native_shape(src,out,rows[:1] if kind=='single' else rows)
    assert dest.read_bytes()==repeat.read_bytes()
    llvm=os.environ.get('WORKBENCH_LLVM_PDBUTIL') or shutil.which('llvm-pdbutil-19') or shutil.which('llvm-pdbutil')
    if llvm:
        for path in (src,dest):
            result=subprocess.run([llvm,'dump','--all',str(path)],capture_output=True,text=True,timeout=30)
            assert result.returncode==0 and not result.stderr.strip(),result.stderr
            assert not any(term in result.stdout.lower() for term in ('error loading module stream','invalid module stream','the pdb file is corrupt')),result.stdout
            if path==dest: assert 'S_GPROC32' in result.stdout and 'S_PROCREF' in result.stdout

@pytest.mark.parametrize('bad',['nonzero-trailer','line-data','bad-signature','extra-data'])
def test_reject_unsupported_framing(modern,tmp_path,bad):
    src,rows=modern; mod,raw=geometry(src)
    with pdb.open(src) as db: dbi=bytearray(db.msf.read_stream(3))
    desc=public_procedures._module_header_offset(dbi,0)
    if bad=='nonzero-trailer': raw=raw[:-4]+b'\x01\0\0\0'
    elif bad=='line-data': struct.pack_into('<I',dbi,desc+44,4); raw+=b'\0'*4
    elif bad=='bad-signature': raw=b'\x03\0\0\0'+raw[4:]
    else: raw+=b'\0'*4
    damaged=tmp_path/'damaged.pdb';msf.clone_with_replacements(src,damaged,{3:bytes(dbi),mod.stream:raw})
    with pdb.open(damaged) as db:
        row=rows[0];pre=public_procedures.prepare(db,(row['name'],row['section'],row['offset']),0x1000,row['length'],0,row['evidence'])
        assert pre['status']=='unsupported',pre
        with pytest.raises(PdbError): db.integrate_procedure_batch_association(tmp_path/'rejected.pdb',expected_source_sha256=sha(damaged),associations=rows,return_type='uint32',parameters=['uint8'],signature_evidence=['control'])
    assert not (tmp_path/'rejected.pdb').exists()

def test_reject_stale_overlap_and_bad_candidate(modern,tmp_path):
    src,rows=modern; output=tmp_path/'valid.pdb'; sig=dict(return_type='uint32',parameters=['uint8'],signature_evidence=['control'])
    with pdb.open(src) as db:
        for pin,request in [('0'*64,rows),(sha(src),[dict(rows[0],length=rows[1]['offset']-rows[0]['offset']+1),rows[1]])]:
            with pytest.raises(PdbError):db.integrate_procedure_batch_association(output,expected_source_sha256=pin,associations=request,**sig)
            assert not output.exists()
        report=db.integrate_procedure_batch_association(output,expected_source_sha256=sha(src),associations=rows,**sig)
        expected=[dict(row,type_index=report['new_procedure_type_index']) for row in rows]
        mod,raw=geometry(output)
        bad=tmp_path/'bad-candidate.pdb';msf.clone_with_replacements(output,bad,{mod.stream:raw[:-4]+b'\x01\0\0\0'})
        with pytest.raises(PdbError):db.compare_candidate_procedure_batch_association(bad,associations=expected)
        # Reproduce the original misplaced zero trailer (same raw size, wrong region).
        source_mod,_=geometry(src)
        misplaced=tmp_path/'misplaced-trailer.pdb'
        wrong=raw[:source_mod.symbol_bytes]+raw[-4:]+raw[source_mod.symbol_bytes:-4]
        msf.clone_with_replacements(output,misplaced,{mod.stream:wrong})
        with pytest.raises(PdbError):db.compare_candidate_procedure_batch_association(misplaced,associations=expected)
