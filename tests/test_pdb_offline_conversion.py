"""Offline transport guards and public capability boundaries."""
import json
from pathlib import Path
import subprocess
import zipfile

import pytest
from dev.pdb_unification import convert_legacy as conversion
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from pdb_base_fixture import base_rows, SOURCE, x86_model

@pytest.mark.parametrize('bad_name', ['existing.zip', 'invalid.json'])
def test_conversion_rejects_output_collision_or_extension(tmp_path, bad_name):
    out = tmp_path/bad_name
    if bad_name == 'existing.zip':
        out.write_bytes(b'preserve')
    with pytest.raises(ValueError, match='MIGRATION_OUTPUT_MUST_BE_NEW_ZIP'):
        conversion.convert(tmp_path/'missing.zip', SOURCE, SOURCE, out)
    if bad_name == 'existing.zip':
        assert out.read_bytes() == b'preserve'
    else:
        assert not out.exists()

def test_conversion_requires_exact_archive(tmp_path):
    archive = tmp_path/'impostor.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('REPOSITORY_MANIFEST.json', '{}')
    out = tmp_path/'output.zip'
    with pytest.raises(ValueError, match='MIGRATION_ARCHIVE_PIN_MISMATCH'):
        conversion.convert(archive, SOURCE, SOURCE, out)
    assert not out.exists()

def test_conversion_archive_member_integrity(tmp_path, monkeypatch):
    archive = tmp_path/'fixture.zip'
    manifest = {'checkpoint':'U08B','files':{'fixture.txt':{'sha256':conversion.sha(b'expected'),'size':8}}}
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('REPOSITORY_MANIFEST.json',json.dumps(manifest))
        z.writestr('fixture.txt', b'changed!')
    monkeypatch.setattr(conversion,'ARCHIVE_SHA256',conversion.sha(archive.read_bytes()))
    with pytest.raises(ValueError, match='MIGRATION_ARCHIVE_MEMBER_DRIFT'):
        conversion.extract_pinned(archive,tmp_path/'extracted')

def test_conversion_worker_failure_no_publication(tmp_path, monkeypatch):
    monkeypatch.setattr(conversion,'extract_pinned',lambda *args: None)
    def fail(*args, **kwargs):
        raise subprocess.CalledProcessError(1,args[0])
    monkeypatch.setattr(conversion.subprocess,'run',fail)
    out = tmp_path/'output.zip'
    with pytest.raises(subprocess.CalledProcessError):
        conversion.convert(SOURCE,SOURCE,SOURCE,out)
    assert not out.exists()

@pytest.mark.parametrize('kind', ['overlap','empty-x86','x86-alias','x86-data','x86-abi'])
def test_public_unsupported_cases_never_publish(tmp_path, kind):
    if kind == 'overlap':
        source, rows = SOURCE, base_rows()
        rows['functions'].append(dict(rows['functions'][0],id='Overlap',name='Overlap'))
        diagnostic = 'ALLOCATION_HELD'
    else:
        model = x86_model()
        source = model._source
        rows = {k:v for k,v in model.snapshot().items() if isinstance(v,list)}
        if kind == 'empty-x86':
            rows, diagnostic = {}, 'ALLOCATION_HELD'
        elif kind == 'x86-alias':
            rows['publics'].append(dict(rows['publics'][0],id='alias',name='alias'))
            diagnostic = 'X86_PUBLIC_PROJECTION_UNQUALIFIED'
        elif kind == 'x86-data':
            rows['data_sections'] = [{'segment':1,'evidence':['control']}]
            diagnostic = 'X86_DATA_UNQUALIFIED'
        else:
            rows['abi_functions'] = [{'id':rows['functions'][0]['id']}]
            diagnostic = 'X86_ABI_UNQUALIFIED'
    with Archive(write_zip(tmp_path/'input.zip',{'image.exe':source})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        pdb = ctx.pdb.create('image.exe')
        pdb.add_metadata(pdb.fragment(**rows))
        if diagnostic == 'ALLOCATION_HELD':
            assert pdb.validate()['status'] == 'SEMANTIC_ADMISSION_HELD'
        with pytest.raises(PdbError,match=diagnostic):
            pdb.save('native/unsupported.pdb')
        assert not ctx.emit.entries and not ctx.emit.root.exists()
