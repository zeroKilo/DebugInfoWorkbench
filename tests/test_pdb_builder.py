"""Public creation lifecycle, output registration and task-runner integration."""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError, ArchiveError
from workbench.util import file_sha256
from workbench.pdb import PDB
from workbench._pdb_model import assemble as assembly
from test_pdb_model_prototype import FIX, forward_row, complete_row
from pdb_base_fixture import base_rows
from workbench._pdb_model.model import MetadataModel
from test_pdb_model_prototype import fragment
from test_pdb_unified_type_graph import udt

ROOT = Path(__file__).resolve().parents[1]

def base_model():
    model=MetadataModel(FIX)
    model.add_metadata(fragment(model, **base_rows()))
    return model

@pytest.fixture
def ctx(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe': FIX})) as archive:
        yield Context(archive, tmp_path/'stage', tmp_path/'outputs', tmp_path/'cache')

def test_create_stage_validate_save(ctx):
    builder = ctx.pdb.create(Path('image.exe'))
    assert not ctx.emit.entries and not ctx.emit.root.exists()
    model = base_model()
    expected = model.snapshot()
    for key, rows in reversed(list(expected.items())):
        if isinstance(rows, list):
            assert builder.add_metadata(builder.fragment(**{key:rows})) == len(rows)
    assert builder.snapshot() == expected
    assert builder.validate()['revision'] == expected['manifest']['payload_sha256']
    assert not ctx.emit.entries and not ctx.emit.root.exists()
    report = builder.save('native/unified.pdb')
    p = ctx.emit.entries['native/unified.pdb']
    assert file_sha256(p) == report['sha256']
    assert not report['independent_verification'] and not report['seed_promotion_authorized']
    assembly.assemble(model).write(model,ctx.emit.root/'direct.pdb')
    assert p.read_bytes() == (ctx.emit.root/'direct.pdb').read_bytes()
    with PDB(p) as db:
        assert db.info()['guid_bytes'] == expected['pdb_identity']['guid_bytes']
    assert builder.save('native/replay.pdb')['sha256'] == report['sha256']
    assert ctx.emit.entries['native/replay.pdb'].read_bytes() == p.read_bytes()

def test_revalidate_after_invalid_addition(ctx):
    builder = ctx.pdb.create('image.exe')
    assert builder.validate()['ready_for_allocation_research']
    builder.add_metadata(builder.fragment(types=[udt('Bad', size=0)]))
    with pytest.raises(PdbError):
        builder.save('candidate.pdb')
    assert not ctx.emit.entries and not ctx.emit.root.exists()

def test_refine_via_public_api(ctx):
    builder = ctx.pdb.create('image.exe')
    builder.add_metadata(builder.fragment(types=[forward_row()]))
    rev = builder.snapshot()['manifest']['payload_sha256']
    change = {'family':'types','id':'T','previous_sha256':builder.row_digest('types','T'),'replacement':complete_row()}
    new = builder.refine(expected_revision=rev, changes=[change])
    assert new != rev and builder.validate()['revision'] == new
    assert builder.export_refinement_audit()['events'][0]['changes'][0]['previous'] == forward_row()
    with pytest.raises(PdbError, match='STALE_REVISION'):
        builder.refine(expected_revision=rev, changes=[change])
    builder.save('refined.pdb')

def test_metadata_file_input_and_seals(tmp_path):
    model = base_model()
    doc = model.snapshot()
    raw = json.dumps(doc).encode()
    input_path = write_zip(tmp_path/'input.zip', {'image.exe':FIX,'metadata/fragment.json':raw})
    with Archive(input_path) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        p = ctx.pdb.create('image.exe')
        assert p.add_metadata('metadata/fragment.json') > 0
        path = tmp_path/'absolute.json'; path.write_bytes(raw)
        assert p.add_metadata(path) == 0
        bad = p.snapshot(); bad['manifest']['payload_sha256'] = '0'*64
        with pytest.raises(PdbError,match='MANIFEST_DRIFT'):
            p.add_metadata(bad)
        assert p.snapshot() == doc
        p.save('from_metadata.pdb')

@pytest.mark.parametrize('name',['../outside.pdb','/outside.pdb','bad\\name.pdb','bad.txt'])
def test_output_path_rejections(ctx,name):
    p = ctx.pdb.create('image.exe')
    with pytest.raises((ArchiveError,PdbError)):
        p.save(name)
    assert not ctx.emit.entries

def test_existing_outputs_and_research(ctx):
    p = ctx.pdb.create('image.exe')
    ctx.emit.bytes('prior.pdb',b'preserve')
    for name in ('prior.pdb','PRIOR.pdb'):
        with pytest.raises(PdbError,match='OUTPUT_ALREADY_DECLARED'):
            p.save(name)
    orphan = ctx.emit.root/'orphan.pdb'; orphan.write_bytes(b'preserve')
    with pytest.raises(PdbError,match='OUTPUT_MUST_BE_ABSENT'):
        p.save('orphan.pdb')
    assert orphan.read_bytes() == b'preserve' and set(ctx.emit.entries) == {'prior.pdb'}
    ctx.set_mode('research')
    assert p.validate()['ready_for_allocation_research']
    with pytest.raises(PdbError,match='RESEARCH_MODE'):
        p.save('held.pdb')
    assert set(ctx.emit.entries) == {'prior.pdb'}

def test_source_drift(ctx):
    p = ctx.pdb.create('image.exe')
    path = ctx.input('image.exe'); path.chmod(0o644)
    path.write_bytes(path.read_bytes()+b'changed')
    with pytest.raises(PdbError,match='SOURCE_DRIFT'):
        p.save('drift.pdb')
    with pytest.raises(PdbError,match='ARCHIVE_INPUT_DRIFT'):
        ctx.pdb.create('image.exe')
    assert not ctx.emit.entries

def test_linked_and_detached(ctx):
    from pdb_base_fixture import frozen_reports
    case = frozen_reports()['detached']
    detached_source = ROOT/'tests/fixtures'/case['source']
    assert file_sha256(detached_source) == case['source_sha256']
    identity = {'guid_bytes':'1234567890abcdef1234567890abcdef','age':1,'path':'detached.pdb'}
    with pytest.raises(PdbError,match='DETACHED_REQUIRES_NO_RSDS'):
        ctx.pdb.create('image.exe',detached_identity=identity)
    p = ctx.pdb.create(detached_source,detached_identity=identity)
    assert p.snapshot()['pdb_identity']['mode'] == 'detached_no_rsds'
    p.save('detached.pdb')
    with PDB(ctx.emit.entries['detached.pdb']) as db:
        assert db.info()['guid_bytes'] == identity['guid_bytes']

@pytest.mark.parametrize('valid',[True,False])
def test_task_runner(tmp_path,valid):
    model = base_model()
    doc = model.snapshot()
    if not valid:
        doc['manifest']['payload_sha256']='0'*64
    src = write_zip(tmp_path/'task_input.zip',{'minimal.exe':FIX,'metadata/base.json':json.dumps(doc).encode()})
    before = file_sha256(src); output = tmp_path/'result.zip'
    proc = subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(src),str(ROOT/'examples/unified_pdb_task.py'),str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert proc.returncode == (0 if valid else 2), proc.stdout+proc.stderr
    with Archive(output) as archive:
        if valid:
            report=json.loads(archive.read('findings/unified_saved.json'))
            native=tmp_path/'runner.pdb'; native.write_bytes(archive.read('candidate/unified.pdb'))
            assert file_sha256(native)==report['sha256']
            assert archive.manifest['files']['candidate/unified.pdb']['sha256']==report['sha256']
        else:
            assert 'MANIFEST_DRIFT' in archive.read('diagnostics/traceback.txt').decode()
            assert not any(n.endswith('.pdb') for n in archive.names())
    assert file_sha256(src)==before

def test_metadata_archive_pin_checks_parsed_bytes(tmp_path, monkeypatch):
    from workbench import pdb_builder as pb
    doc = base_model().snapshot()
    raw = json.dumps(doc).encode()
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':FIX,'meta.json':raw})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        builder = ctx.pdb.create('image.exe')
        before = builder.snapshot()
        original = pb.load_fragment
        def changed_before_read(path, **kwargs):
            path.chmod(0o644)
            path.write_bytes(raw + b' ')
            return original(path, **kwargs)

        monkeypatch.setattr(pb, 'load_fragment', changed_before_read)
        with pytest.raises(PdbError, match='PDB_BUILDER_ARCHIVE_INPUT_DRIFT'):
            builder.add_metadata('meta.json')
        assert builder.snapshot() == before and not ctx.emit.entries
        monkeypatch.setattr(pb, 'load_fragment', original)
        path = tmp_path/'absolute.json'
        path.write_bytes(raw + b' ')
        assert builder.add_metadata(path) > 0
        assert builder.snapshot() == doc

def test_source_archive_pin_checks_model_identity(ctx, monkeypatch):
    from workbench import pdb_builder as pb
    original = pb.MetadataModel
    def changed_before_model(path, **kwargs):
        path.chmod(0o644)
        path.write_bytes(path.read_bytes() + b'changed')
        return original(path, **kwargs)

    monkeypatch.setattr(pb, 'MetadataModel', changed_before_model)
    with pytest.raises(PdbError, match='PDB_BUILDER_ARCHIVE_INPUT_DRIFT'):
        ctx.pdb.create('image.exe')
    assert not ctx.emit.entries
