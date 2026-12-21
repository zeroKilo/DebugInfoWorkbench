"""Canonical public lifecycle and legacy metadata migration boundaries."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import ArchiveError, PdbError, WorkbenchError
from workbench.pdb_editor import PDBEditor
from workbench.pdb_edit_combined import _save_combined
from workbench.util import file_sha256
from test_combined_edits import fixture, new_model
from test_combined_additions import ENUM
from dev.pdb_edit_migration.convert import convert, LEGACY_SCHEMAS, FAMILIES
from workbench.pdb_edit_combined import _encode

ROOT = Path(__file__).resolve().parents[1]

def legacy_document(doc):
    """Construct historical envelopes only in verification code."""
    payload = copy.deepcopy(doc)
    del payload['manifest']
    version = max((i+2 for i, key in enumerate(FAMILIES) if payload[key]), default=1)
    for key in FAMILIES[version-1:]:
        del payload[key]
    payload.pop('data_symbols', None)
    payload['schema'] = LEGACY_SCHEMAS[version-1]
    payload['manifest'] = {'payload_sha256': hashlib.sha256(_encode(payload)).hexdigest()}
    return payload

@pytest.mark.parametrize('hashless', [False, True])
def test_canonical_mixed_and_migration(tmp_path, hashless):
    source, growth, rows = fixture(tmp_path, hashless)
    old = new_model(source)
    old.add_metadata(old.fragment(rows, growth, [ENUM]))
    path = tmp_path/'old.json'
    path.write_bytes(_encode(legacy_document(json.loads(old.snapshot()))))
    migrated = json.loads(convert(source, path))
    with Archive(write_zip(tmp_path/'input.zip', {'original.pdb': source, 'edits.json': json.dumps(migrated).encode()})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'out', tmp_path/'cache')
        editor = ctx.pdb.edit('original.pdb', expected_source_sha256=file_sha256(source))
        assert editor.add_metadata('edits.json') == len(rows)+2
        assert editor.add_metadata(migrated) == 0
        assert editor.snapshot() == migrated
        assert editor.revision() == editor.validate()['revision']
        assert not ctx.emit.entries and not ctx.emit.root.exists()
        plan = editor.validate()
        assert plan == old.validate()
        report = editor.save('native/edited.pdb')
        _save_combined(old, tmp_path/'legacy.pdb')
        assert ctx.emit.entries['native/edited.pdb'].read_bytes() == (tmp_path/'legacy.pdb').read_bytes()
        assert report['candidate_sha256'] == file_sha256(ctx.emit.entries['native/edited.pdb'])
        assert not report['independent_verification'] and not report['seed_promotion_authorized']
        assert report['revision'] == editor.revision()
        assert editor.save('repeat.pdb') == report
        with pytest.raises(PdbError):
            editor.save('NATIVE/EDITED.PDB')
        assert ctx.pdb.edit_types('original.pdb').next_index > 0x1000
        assert file_sha256(source) == migrated['source_sha256']

@pytest.fixture
def setup(tmp_path):
    source, growth, rows = fixture(tmp_path)
    with Archive(write_zip(tmp_path/'input.zip', {'original.pdb':source})) as archive:
        yield Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache'), source, growth, rows

@pytest.mark.parametrize('bad', ['legacy','hash','source','missing','unknown','shape'])
def test_reject_bad_envelope(setup,bad):
    ctx,source,growth,rows=setup
    editor=ctx.pdb.edit('original.pdb')
    before=editor.snapshot()
    data=editor.fragment(edits=rows)
    if bad=='legacy':data=legacy_document(new_model(source).fragment(rows))
    elif bad=='hash':data['manifest']['payload_sha256']='0'*64
    elif bad=='source':data['source_sha256']='0'*64
    elif bad=='missing':del data['procedure']
    elif bad=='unknown':data['extra']=1
    else:data['additions']=False
    with pytest.raises(PdbError):editor.add_metadata(data)
    assert editor.snapshot()==before

@pytest.mark.parametrize('name', ['../outside.pdb','/outside.pdb','bad.txt','bad\\name.pdb'])
def test_bad_destination(setup,name):
    ctx,_,_,rows=setup
    editor=ctx.pdb.edit('original.pdb');editor.add_metadata(editor.fragment(edits=rows))
    with pytest.raises((ArchiveError,PdbError)):editor.save(name)
    assert not ctx.emit.entries

def test_research_and_source_guard(setup):
    ctx,source,_,rows=setup
    ctx.set_mode('research')
    with pytest.raises(PdbError,match='SOURCE_DRIFT'):ctx.pdb.edit('original.pdb',expected_source_sha256='0'*64)
    editor=ctx.pdb.edit('original.pdb');editor.add_metadata(editor.fragment(edits=rows));editor.validate()
    with pytest.raises(PdbError,match='RESEARCH_MODE'):editor.save('candidate.pdb')
    with pytest.raises(WorkbenchError):ctx.pdb.edit_types('original.pdb')
    ctx.set_mode('integrate')
    path=ctx.input('original.pdb')
    original_mode=path.stat().st_mode & 0o777
    assert original_mode & 0o222 == 0
    original_digest=file_sha256(source)
    # Deliberately simulate external source drift without relying on root privileges.
    try:
        path.chmod(original_mode | 0o200)
        path.write_bytes(path.read_bytes()+b'x')
    finally:
        path.chmod(original_mode)
    assert path.stat().st_mode & 0o222 == 0
    assert file_sha256(path)!=original_digest
    with pytest.raises(PdbError,match='SOURCE_DRIFT'):editor.validate()
    with pytest.raises(PdbError,match='STALE_SOURCE_SHA256'):editor.save('candidate.pdb')
    assert file_sha256(source)==original_digest
    assert not ctx.emit.entries and not (ctx.emit.root/'candidate.pdb').exists()

def test_snapshot_and_conflict_atomic(setup):
    ctx,_,growth,rows=setup
    editor=ctx.pdb.edit('original.pdb');editor.add_metadata(editor.fragment(edits=rows))
    before=editor.snapshot(); detached=editor.snapshot();detached['edits'].clear()
    assert editor.snapshot()==before
    conflict=copy.deepcopy(rows[0]);conflict['replacement'][0]['name']='Conflict'
    with pytest.raises(PdbError):editor.add_metadata(editor.fragment(edits=[conflict],resize=growth))
    assert editor.snapshot()==before

def test_registry_rechecked_before_publication(setup,monkeypatch):
    from workbench import pdb_edit_combined as combined
    ctx,_,_,rows=setup
    editor=ctx.pdb.edit('original.pdb');editor.add_metadata(editor.fragment(edits=rows))
    compare=combined.compare_combined
    def drift(*a,**kw):
        result=compare(*a,**kw)
        ctx.set_mode('research')
        return result
    monkeypatch.setattr(combined,'compare_combined',drift)
    with pytest.raises(PdbError,match='RESEARCH_MODE'):editor.save('candidate.pdb')
    assert not ctx.emit.entries and not (ctx.emit.root/'candidate.pdb').exists()

def test_documented_editor_examples():
    p=subprocess.run([sys.executable,str(ROOT/'examples/api_reference_pdb_editor.py')],capture_output=True,text=True,timeout=30)
    assert p.returncode==0,p.stdout+p.stderr

@pytest.mark.parametrize('valid', [True, False])
def test_task_runner(tmp_path, valid):
    source,growth,rows=fixture(tmp_path)
    old=new_model(source);old.add_metadata(old.fragment(rows,growth,[ENUM]))
    path=tmp_path/'old.json';path.write_bytes(_encode(legacy_document(json.loads(old.snapshot()))))
    doc=json.loads(convert(source,path))
    if not valid:
        doc['manifest']['payload_sha256']='0'*64
    input_zip=write_zip(tmp_path/'task_input.zip',{'original.pdb':source,'edits.json':json.dumps(doc).encode()})
    before=file_sha256(input_zip);output=tmp_path/'result.zip'
    run=subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(input_zip),str(ROOT/'examples/unified_pdb_edit_task.py'),str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert run.returncode==(0 if valid else 2),run.stdout+run.stderr
    with Archive(output) as archive:
        if valid:
            report=json.loads(archive.read('findings/edit_report.json'))
            assert archive.manifest['files']['candidate/updated.pdb']['sha256']==report['candidate_sha256']
            assert json.loads(archive.read('findings/edit_snapshot.json'))==doc
            expected=tmp_path/'legacy.pdb';_save_combined(old,expected)
            assert archive.read('candidate/updated.pdb')==expected.read_bytes()
        else:
            assert 'MANIFEST_MISMATCH' in archive.read('diagnostics/traceback.txt').decode()
            assert not any(n.endswith('.pdb') for n in archive.names())
    assert file_sha256(input_zip)==before

def test_metadata_archive_pin(tmp_path,monkeypatch):
    from workbench import pdb_edit_combined as combined
    source,growth,rows=fixture(tmp_path)
    old=new_model(source);old.add_metadata(old.fragment(rows,growth))
    path=tmp_path/'old.json';path.write_bytes(_encode(legacy_document(json.loads(old.snapshot()))));data=convert(source,path)
    with Archive(write_zip(tmp_path/'input.zip',{'original.pdb':source,'edits.json':data})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'out',tmp_path/'cache')
        editor=ctx.pdb.edit('original.pdb');before=editor.snapshot()
        load=combined.load_metadata
        def changed(path,*args,**kwargs):
            path.chmod(0o644);path.write_bytes(data+b' ')
            return load(path,*args,**kwargs)
        monkeypatch.setattr(combined,'load_metadata',changed)
        with pytest.raises(PdbError,match='ARCHIVE_INPUT_DRIFT'):editor.add_metadata('edits.json')
        assert editor.snapshot()==before and not ctx.emit.entries

def test_migration_rejects_tampered_old_snapshot(setup):
    ctx,source,_,rows=setup
    old=new_model(source);data=legacy_document(old.fragment(rows))
    data['edits'][0]['replacement'][0]['name']='Tampered'
    with pytest.raises(PdbError,match='MANIFEST_MISMATCH'):convert(source,data)
    assert not ctx.emit.entries
