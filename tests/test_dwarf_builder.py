"""Public builder lifecycle, publication guards and actual task execution."""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive, ArchiveError, write_zip
from workbench.context import Context
from workbench import dwarf_builder as db
from workbench import candidate_lifecycle as publication
from workbench._dwarf_model.contract import DwarfModelError, KEYS
from workbench._dwarf_model.refinement import HOLD, COMPLETE
from workbench.elf_dwarf_reader import read
from workbench.util import file_sha256
from test_dwarf_native_generation import physical
from test_dwarf_type_admission import scalar, row, ref, struct

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/elf_arm32_recovered'
SOURCE = FIX / 'witness.stripped.so'
METADATA = FIX / 'canonical_dwarf.json'
DOC = json.loads(METADATA.read_text())

@pytest.fixture
def ctx(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'source.so': SOURCE, 'meta.json': METADATA})) as a:
        yield Context(a, tmp_path/'stage', tmp_path/'outputs', tmp_path/'cache')

def test_incremental_validate_save(ctx, monkeypatch):
    b = ctx.elf.create(Path('source.so'), language='c11')
    for k in reversed(list(KEYS)):
        if k in DOC:
            assert b.add_metadata(b.fragment(**{k: DOC[k]})) == len(DOC[k])
    assert b.snapshot() == DOC
    with monkeypatch.context() as m:
        def forbidden(*args, **kwargs):
            pytest.fail('validation invoked native generation')
        from workbench._dwarf_model import native_identity, native_lowering, native_generation
        for mod, name in ((db, 'generate_companion'), (native_identity, 'prepare_emission'),
                          (native_lowering, 'lower_dwarf'), (native_generation, 'pack_elf')):
            m.setattr(mod, name, forbidden)
        plan = b.validate()
    assert plan['counts']['symbols'] == 5 and plan['counts']['functions'] == 3
    assert plan['revision'] == DOC['manifest']['payload_sha256']
    assert not ctx.emit.entries and not ctx.emit.root.exists()
    report = b.save('native/witness.debug')
    p = ctx.emit.entries['native/witness.debug']
    assert file_sha256(p) == report['sha256']
    assert len(physical(p.read_bytes())[3]) == 5
    assert read(p)['counts'] == {'units': 1, 'dies': 8, 'references': 6}
    assert not report['independent_verification'] and not report['seed_promotion_authorized']
    assert b.save('native/replay.debug') == report
    assert ctx.emit.entries['native/replay.debug'].read_bytes() == p.read_bytes()
    assert b.snapshot() == DOC

def test_file_and_snapshot_reopen(ctx):
    b = ctx.elf.create(SOURCE, language='c11')
    assert b.add_metadata(Path('meta.json')) > 0
    assert b.add_metadata(METADATA) == 0
    c = ctx.elf.create('source.so', language='c11')
    assert c.add_metadata(b.snapshot()) > 0 and c.snapshot() == DOC
    bad = b.snapshot(); bad['manifest']['payload_sha256'] = '0'*64
    with pytest.raises(DwarfModelError, match='MANIFEST_DRIFT'):
        b.add_metadata(bad)
    assert b.snapshot() == DOC

def test_refine_and_held_report(ctx):
    b = ctx.elf.create('source.so')
    h = dict(row('s','struct',name='s'), state=HOLD, hold_reason='layout pending')
    f = {'id':'f','state':HOLD,'evidence':['observed call']}
    b.add_metadata(b.fragment(types=[h,scalar()],functions=[f],units=[{'id':'cu','name':'fixture'}]))
    plan = b.validate()
    assert plan['held_type_ids'] == ['s'] and plan['held_function_ids'] == ['f']
    change = {'family':'types','id':'s','expected_sha256':b.row_digest('types','s'),
              'row':dict(h, **(struct() | {'evidence':h['evidence'] + ['new layout']}))}
    assert b.refine(expected_revision=plan['revision'],changes=[change]) == 1
    assert b.validate()['counts']['complete_types'] == 2
    with pytest.raises(DwarfModelError, match='STALE_REVISION'):
        b.refine(expected_revision=plan['revision'],changes=[change])
    b.save('refined.debug')
    g = read(ctx.emit.entries['refined.debug'])
    assert g['counts']['dies'] == 4

def test_unresolved_can_stage_but_not_save(ctx):
    b = ctx.elf.create('source.so')
    b.add_metadata(b.fragment(types=[row('p','pointer',size=4,target=ref('i'))]))
    before = b.snapshot()
    with pytest.raises(DwarfModelError):
        b.validate()
    with pytest.raises(DwarfModelError):
        b.save('missing.debug')
    assert b.snapshot() == before and not ctx.emit.root.exists()
    b.add_metadata(b.fragment(types=[scalar()],units=[{'id':'cu','name':'fixture'}]))
    b.save('resolved.debug')

def test_revalidate_after_invalid_addition(ctx):
    b = ctx.elf.create('source.so')
    b.validate()
    b.add_metadata(b.fragment(types=[scalar(size=0)]))
    with pytest.raises(DwarfModelError):
        b.save('bad.debug')
    assert not ctx.emit.entries and not ctx.emit.root.exists()

@pytest.mark.parametrize('name',['../outside.debug','/outside.debug','bad\\name.debug','bad.txt'])
def test_output_path_rejections(ctx,name):
    b = ctx.elf.create('source.so')
    with pytest.raises((ArchiveError,DwarfModelError)):
        b.save(name)
    assert not ctx.emit.entries and not ctx.emit.root.exists()

def test_existing_outputs_research_and_empty(ctx):
    b = ctx.elf.create('source.so')
    ctx.emit.bytes('prior.debug',b'preserve')
    for name in ('prior.debug','PRIOR.DEBUG'):
        with pytest.raises(DwarfModelError,match='OUTPUT_ALREADY_DECLARED'):
            b.save(name)
    orphan = ctx.emit.root/'orphan.debug'; orphan.write_bytes(b'preserve')
    with pytest.raises(DwarfModelError,match='OUTPUT_MUST_BE_ABSENT'):
        b.save('orphan.debug')
    assert orphan.read_bytes() == b'preserve'
    ctx.set_mode('research'); b.validate()
    with pytest.raises(DwarfModelError,match='RESEARCH_MODE'):
        b.save('held.debug')
    ctx.set_mode('integrate')
    b.save('empty.debug')
    _,names,_,rows = physical(ctx.emit.entries['empty.debug'].read_bytes())
    assert not rows and '.debug_info' not in names

def test_source_and_metadata_drift(ctx):
    b = ctx.elf.create('source.so')
    path = ctx.input('meta.json'); path.chmod(0o644); path.write_bytes(path.read_bytes()+b' ')
    with pytest.raises(DwarfModelError,match='ARCHIVE_INPUT_DRIFT'):
        b.add_metadata('meta.json')
    path = ctx.input('source.so'); path.chmod(0o644); path.write_bytes(path.read_bytes()+b'x')
    with pytest.raises(DwarfModelError,match='SOURCE_DRIFT'):
        b.save('drift.debug')
    with pytest.raises(DwarfModelError,match='ARCHIVE_INPUT_DRIFT'):
        ctx.elf.create('source.so')
    assert not ctx.emit.entries

@pytest.mark.parametrize('kind',['source','revision','staged','exists','link'])
def test_publication_failures(ctx, monkeypatch, kind):
    b = ctx.elf.create('source.so', language='c11'); b.add_metadata('meta.json')
    generate = db.generate_companion
    if kind in ('source','revision','exists'):
        def altered(*args, **kwargs):
            r = generate(*args, **kwargs)
            if kind=='source':
                p=ctx.input('source.so'); p.chmod(0o644); p.write_bytes(p.read_bytes()+b'x')
            elif kind=='revision':
                b.add_metadata(b.fragment(types=[scalar('extra')]))
            else:
                ctx.emit.root.mkdir(); (ctx.emit.root/'out.debug').write_bytes(b'external')
            return r
        monkeypatch.setattr(db,'generate_companion',altered)
    elif kind=='staged':
        monkeypatch.setattr(db,'file_sha256',lambda p:'0'*64)
    else:
        def no_link(*args):
            raise OSError('link unavailable')
        monkeypatch.setattr(publication.os,'link',no_link)
    with pytest.raises(DwarfModelError,match={'source':'SOURCE_DRIFT','revision':'STALE_CANDIDATE','staged':'STAGED_BYTES_DRIFT','exists':'OUTPUT_MUST_BE_ABSENT','link':'ATOMIC_PUBLICATION_UNAVAILABLE'}[kind]):
        b.save('out.debug')
    assert not ctx.emit.entries and not list(ctx.emit.root.glob('.unified-dwarf-*'))
    target=ctx.emit.root/'out.debug'
    assert (target.read_bytes()==b'external') if kind=='exists' else not target.exists()

def test_policy_no_feature_selection(ctx):
    with pytest.raises(TypeError):
        ctx.elf.create('source.so',capabilities=['globals'])
    b = ctx.elf.create('source.so',language='c11',capacity='large')
    assert b.snapshot()['policy'] == {'language':'c11','capacity':'large'}
    with pytest.raises(DwarfModelError,match='POLICY_PIN'):
        b.add_metadata(DOC)

@pytest.mark.parametrize('valid',[True,False])
def test_actual_task_runner(tmp_path,valid):
    d=json.loads(METADATA.read_text())
    if not valid:
        d['manifest']['payload_sha256']='0'*64
    src=write_zip(tmp_path/'input.zip',{'witness.stripped.so':SOURCE,'canonical_dwarf.json':json.dumps(d).encode()})
    pin=file_sha256(src); out=tmp_path/'result.zip'
    run=subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(src),str(ROOT/'examples/unified_dwarf_task.py'),str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert run.returncode==(0 if valid else 2),run.stdout+run.stderr
    with Archive(out) as a:
        assert a.has('candidate/witness.so.debug')==valid
        if valid:
            report=json.loads(a.read('findings/saved.json'))
            assert a.hashes['candidate/witness.so.debug']==report['sha256']
            assert len(physical(a.read('candidate/witness.so.debug'))[3])==5
    assert file_sha256(src)==pin

def test_legacy_generation_not_called(ctx):
    b=ctx.elf.create('source.so',language='c11'); b.add_metadata('meta.json')
    assert b.validate()['counts']['functions']==3
    b.save('unified.debug')

def test_output_symlink_escape(ctx,tmp_path):
    b=ctx.elf.create('source.so')
    ctx.emit.root.mkdir()
    outside=tmp_path/'outside'; outside.mkdir()
    try:
        (ctx.emit.root/'alias').symlink_to(outside,target_is_directory=True)
    except (OSError,NotImplementedError):
        pytest.skip('directory symlinks unavailable')
    with pytest.raises(DwarfModelError,match='OUTPUT_OUTSIDE_ROOT'):
        b.save('alias/out.debug')
    assert not list(outside.iterdir()) and not ctx.emit.entries

def test_concurrent_target_appearance(ctx,monkeypatch):
    b=ctx.elf.create('source.so')
    link=publication.os.link
    def intervening(source,target):
        Path(target).write_bytes(b'intervening output')
        return link(source,target)
    monkeypatch.setattr(publication.os,'link',intervening)
    with pytest.raises(DwarfModelError,match='OUTPUT_MUST_BE_ABSENT'):
        b.save('out.debug')
    assert (ctx.emit.root/'out.debug').read_bytes()==b'intervening output'
    assert not ctx.emit.entries and not list(ctx.emit.root.glob('.unified-dwarf-*'))
