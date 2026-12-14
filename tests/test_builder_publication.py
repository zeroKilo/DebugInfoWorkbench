"""Cross-format task publication invariants, independent of native semantics."""
from pathlib import Path

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench._dwarf_model.contract import DwarfModelError
from workbench import candidate_lifecycle as publication
from workbench.util import file_sha256
from test_pdb_model_prototype import FIX
from test_dwarf_builder import FIX as DWARF_FIX

@pytest.fixture(params=['pdb', 'dwarf'])
def builder(request, tmp_path):
    dwarf = request.param == 'dwarf'
    with Archive(write_zip(tmp_path/'input.zip', {'source.exe': FIX,
                                                  'source.so': DWARF_FIX/'witness.stripped.so'})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'out', tmp_path/'cache')
        if dwarf:
            yield ctx, ctx.elf.create('source.so'), 'out.debug', DwarfModelError, 'source.so'
        else:
            yield ctx, ctx.pdb.create('source.exe'), 'out.pdb', PdbError, 'source.exe'

def test_shared_report_contract(builder):
    ctx, b, name, _, source = builder
    admission = b.validate()
    assert admission['status'] == 'SEMANTIC_ADMISSION_CHECKED'
    assert admission['revision'] == b.snapshot()['manifest']['payload_sha256']
    assert admission['source_sha256'] == file_sha256(ctx.input(source))
    assert not admission['authorizes_native_output'] and not admission['independent_verification']
    assert not ctx.emit.root.exists()
    report = b.save(name)
    target = ctx.emit.entries[name]
    assert report['revision'] == admission['revision']
    assert report['source_sha256'] == admission['source_sha256']
    assert report['size'] == target.stat().st_size
    assert report['sha256'] == file_sha256(target)
    assert not report['independent_verification'] and not report['seed_promotion_authorized']

@pytest.mark.parametrize('kind', ['registry', 'mode', 'source', 'outside', 'link'])
def test_late_publication_guards(builder, monkeypatch, tmp_path, kind):
    ctx, b, name, error, source = builder
    original = publication.publish_new
    outside = tmp_path/'outside'; outside.mkdir()
    name = 'nested/' + name
    def intercepted(target, **kwargs):
        stage = kwargs['stage']
        def staged(path):
            report = stage(path)
            if kind == 'registry':
                ctx.emit.entries[name.upper()] = outside/'unrelated'
            elif kind == 'mode':
                ctx.set_mode('research')
            elif kind == 'source':
                p = ctx.input(source); p.chmod(0o644)
                p.write_bytes(p.read_bytes()+b'drift')
            elif kind == 'outside':
                # Move the parent containing the staged file; redirect the original
                # spelling outside the output tree. Restore for temp cleanup.
                parent = Path(target).parent
                moved = parent.with_name('moved')
                parent.rename(moved)
                try:
                    parent.symlink_to(outside, target_is_directory=True)
                except (OSError, NotImplementedError):
                    moved.rename(parent)
                    pytest.skip('directory symlinks unavailable')
                try:
                    kwargs['current']()
                finally:
                    parent.unlink()
                    moved.rename(parent)
            return report

        kwargs['stage'] = staged
        return original(target, **kwargs)

    monkeypatch.setattr('workbench.dwarf_builder.publish_new', intercepted)
    monkeypatch.setattr('workbench._pdb_model.assemble.publish_new', intercepted)
    if kind == 'link':
        def no_link(*args):
            raise OSError('unsupported link')

        monkeypatch.setattr(publication.os, 'link', no_link)
    code = {'registry':'OUTPUT_ALREADY_DECLARED', 'mode':'RESEARCH_MODE',
            'source':'SOURCE_DRIFT', 'outside':'OUTPUT_OUTSIDE_ROOT',
            'link':'ATOMIC_PUBLICATION_UNAVAILABLE'}[kind]
    with pytest.raises(error, match=code):
        b.save(name)
    assert name not in ctx.emit.entries
    assert not (ctx.emit.root/name).exists()
    assert not list(ctx.emit.root.rglob('.unified-*'))
    assert not list(outside.iterdir())
    assert set(ctx.emit.entries) == ({name.upper()} if kind == 'registry' else set())

@pytest.mark.parametrize('replace', [False, True])
def test_failed_stage_cleanup_rolls_back_only_own_output(builder, monkeypatch, tmp_path, replace):
    ctx, b, name, _, _ = builder
    original = publication.tempfile.TemporaryDirectory
    target = ctx.emit.root/name
    competing = tmp_path/'competing'; competing.write_bytes(b'other writer')
    class CleanupFailure:
        def __init__(self, *args, **kwargs):
            self.temp = original(*args, **kwargs)

        def __enter__(self):
            return self.temp.__enter__()

        def __exit__(self, *args):
            self.temp.__exit__(*args)
            if replace:
                competing.replace(target)
            raise OSError('cleanup failed after link')

    monkeypatch.setattr(publication.tempfile, 'TemporaryDirectory', CleanupFailure)
    with pytest.raises(OSError, match='cleanup failed after link'):
        b.save(name)
    assert not ctx.emit.entries
    if replace:
        assert target.read_bytes() == b'other writer'
    else:
        assert not target.exists()
    assert not list(ctx.emit.root.glob('.unified-*'))
