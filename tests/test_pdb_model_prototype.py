"""Phase U02 prototype staging only: native semantics remain unqualified."""
import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from workbench._pdb_model.model import MetadataModel, SCHEMA, stamp_fragment
from workbench.errors import PdbError
from workbench.util import file_sha256

FIX = Path(__file__).parent / 'fixtures/minimal_pe_pdb/minimal.exe'

def fragment(model, **rows):
    return stamp_fragment(dict(schema=SCHEMA, source_sha256=model.source['sha256'], pdb_identity=model.pdb_identity, **rows))

def test_empty_and_source_identity(tmp_path):
    model = MetadataModel(FIX)
    assert model.source['pointer_size'] == 8
    assert model.source['sha256'] == file_sha256(FIX)
    assert model.source['rsds'] is not None
    assert set(model.snapshot()) == {'schema', 'source_sha256', 'manifest', 'pdb_identity'}
    assert list(tmp_path.iterdir()) == []

def test_order_independent_snapshot_and_idempotence():
    a, b = MetadataModel(FIX), MetadataModel(FIX)
    t = fragment(a, types=[{'id': 'T', 'name': 'Example'}])
    f = fragment(a, functions=[{'id': 'F', 'return_type': {'identity': 'T'}}])
    assert a.add_metadata(f) == b.add_metadata(t) == 1
    assert a.add_metadata(t) == b.add_metadata(f) == 1
    assert a.add_metadata(t) == 0
    assert a.snapshot() == b.snapshot()
    assert a.snapshot() == fragment(a, types=t['types'], functions=f['functions'])

def test_atomic_conflict_and_no_silent_overwrite():
    model = MetadataModel(FIX)
    model.add_metadata(fragment(model, types=[{'id': 'T', 'name': 'First'}]))
    before = model.snapshot()
    bad = fragment(model, modules=[{'id': 'M'}], types=[{'id': 'T', 'name': 'Changed'}])
    with pytest.raises(PdbError, match='ROW_CONFLICT'):
        model.add_metadata(bad)
    assert model.snapshot() == before
    with pytest.raises(PdbError, match='ENTITY_NAMESPACE_CONFLICT'):
        model.add_metadata(fragment(model, functions=[{'id': 'T'}]))
    assert model.snapshot() == before

def test_manifest_pin_and_mutation_isolation():
    model = MetadataModel(FIX)
    good = fragment(model, types=[{'id': 'T', 'fields': [{'name': 'field'}]}])
    bad = copy.deepcopy(good)
    bad['types'][0]['fields'][0]['name'] = 'drift'
    with pytest.raises(PdbError, match='MANIFEST_DRIFT'):
        model.add_metadata(bad)
    wrong = stamp_fragment({'schema': SCHEMA, 'source_sha256': '0' * 64})
    with pytest.raises(PdbError, match='SOURCE_PIN'):
        model.add_metadata(wrong)
    model.add_metadata(good)
    before = model.snapshot()
    good['types'][0]['fields'][0]['name'] = 'changed'
    snapshot = model.snapshot()
    snapshot['types'][0]['fields'][0]['name'] = 'changed again'
    source = model.source
    source['sha256'] = '0' * 64
    assert model.snapshot() == before

def test_explicit_overlay_conflict_and_duplicate_row():
    model = MetadataModel(FIX)
    model.add_metadata(fragment(model, ipi_holds=[{'function_id': 'F', 'reason': 'pending'}]))
    before = model.snapshot()
    with pytest.raises(PdbError, match='IPI_STATE_CONFLICT'):
        model.add_metadata(fragment(model, ipi_items=[{'function_id': 'F'}]))
    with pytest.raises(PdbError, match='DUPLICATE_ROW'):
        model.add_metadata(fragment(model, types=[{'id': 'T'}, {'id': 'T'}]))
    assert model.snapshot() == before

def test_file_transport_and_source_drift(tmp_path):
    pe = tmp_path / 'fixture.exe'
    pe.write_bytes(FIX.read_bytes())
    model = MetadataModel(pe)
    meta = tmp_path / 'fragment.json'
    meta.write_text(json.dumps(fragment(model, enums=[{'id': 'E'}])), encoding='utf-8')
    assert model.add_metadata(meta) == 1
    meta.write_text('{"schema":1,"schema":2}', encoding='utf-8')
    with pytest.raises(PdbError, match='DUPLICATE_JSON_KEY'):
        model.add_metadata(meta)
    pe.write_bytes(pe.read_bytes() + b'\0')
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        model.snapshot()

def test_unversioned_or_invalid_fragment_rejected():
    model = MetadataModel(FIX)
    with pytest.raises(PdbError, match='SCHEMA'):
        model.add_metadata(stamp_fragment({'schema': 'old', 'source_sha256': model.source['sha256']}))
    with pytest.raises(PdbError, match='FRAGMENT_KEYS'):
        model.add_metadata(fragment(model, unsupported=[]))
    with pytest.raises(PdbError, match='JSON_VALUE'):
        fragment(model, types=[{'id': 'T', 'x': 1.0}])

def forward_row():
    return dict(id='T', name='Example', kind='struct', decision='EMIT_TRUE_EMPTY_FORWARD', size=None, fields=[], evidence=['forward witness'])

def complete_row():
    return dict(forward_row(), decision='RETAIN_COMPLETE', size=4, fields=[{'name': 'value', 'offset': 0, 'type': {'builtin': 'int32'}}], evidence=['forward witness', 'layout witness'])

def change(model, family, ident, replacement):
    return dict(family=family, id=ident, previous_sha256=model.row_digest(family, ident), replacement=replacement)

def test_forward_refinement_and_revision():
    model = MetadataModel(FIX)
    model.add_metadata(fragment(model, types=[forward_row()]))
    before = model.revision()
    patch = change(model, 'types', 'T', complete_row())
    after = model.refine(expected_revision=before, changes=[patch])
    assert after != before
    assert model.snapshot()['types'] == [complete_row()]
    assert model.refinement_history[0]['changes'][0]['previous'] == forward_row()
    assert model.refinement_history[0]['after_revision'] == after
    model.add_metadata(fragment(model, types=[complete_row()]))
    assert model.revision() == after
    with pytest.raises(PdbError, match='STALE_REVISION'):
        model.refine(expected_revision=before, changes=[patch])
    with pytest.raises(PdbError, match='REFINEMENT_TRANSITION'):
        model.refine(expected_revision=after, changes=[change(model, 'types', 'T', forward_row())])
    assert model.revision() == after

def test_refinement_atomic_failure_and_evidence():
    model = MetadataModel(FIX)
    model.add_metadata(fragment(model, types=[forward_row()], enums=[dict(id='E', name='E', decision='HOLD', underlying='int32', values=[], evidence=['enum witness'])]))
    before = model.revision()
    good = change(model, 'types', 'T', complete_row())
    bad = change(model, 'enums', 'E', dict(id='E', name='E', decision='RETAIN_COMPLETE', underlying='uint32', values=[], evidence=['enum witness']))
    with pytest.raises(PdbError, match='REFINEMENT_IDENTITY'):
        model.refine(expected_revision=before, changes=[good, bad])
    assert model.revision() == before and not model.refinement_history
    for replacement, diagnostic in [(dict(complete_row(), name='Other'), 'REFINEMENT_IDENTITY'), (dict(complete_row(), evidence=['new']), 'REFINEMENT_EVIDENCE_LOSS')]:
        with pytest.raises(PdbError, match=diagnostic):
            model.refine(expected_revision=before, changes=[change(model, 'types', 'T', replacement)])
    with pytest.raises(PdbError, match='STALE_ROW'):
        model.refine(expected_revision=before, changes=[dict(good, previous_sha256='0'*64)])
    assert model.revision() == before

def test_ipi_hold_refinement_audit():
    model = MetadataModel(FIX)
    held = dict(function_id='F', reason='pending', evidence=['original hold'])
    item = dict(function_id='F', name='example', evidence=['new witness'])
    model.add_metadata(fragment(model, ipi_holds=[held]))
    model.refine(expected_revision=model.revision(), changes=[change(model, 'ipi_holds', 'F', item)])
    assert 'ipi_holds' not in model.snapshot()
    assert model.snapshot()['ipi_items'] == [item]
    history = model.refinement_history
    assert history[0]['changes'][0]['previous'] == held
    history[0]['changes'][0]['previous']['reason'] = 'mutated'
    assert model.refinement_history[0]['changes'][0]['previous'] == held
    with pytest.raises(PdbError, match='IPI_STATE_CONFLICT'):
        model.add_metadata(fragment(model, ipi_holds=[held]))

def test_detached_identity_and_snapshot_roundtrip(tmp_path):
    linker = shutil.which('lld-link')
    if not linker:
        pytest.skip('optional lld-link')
    dest = tmp_path / 'detached.exe'
    subprocess.run([linker, '/nologo', '/machine:x64', '/subsystem:console', '/entry:main', '/nodefaultlib', '/Brepro', f'/out:{dest}', str(FIX.with_suffix('.obj'))], check=True, capture_output=True, timeout=30)
    identity = dict(guid_bytes='1234567890abcdef1234567890abcdef', age=1, path='detached.pdb')
    with pytest.raises(PdbError, match='DETACHED_IDENTITY_REQUIRED'):
        MetadataModel(dest)
    with pytest.raises(PdbError, match='DETACHED_REQUIRES_NO_RSDS'):
        MetadataModel(FIX, detached_identity=identity)
    for key, invalid, diagnostic in [('guid_bytes', '0'*32, 'GUID'), ('age', True, 'AGE'), ('path', 'bad\0path', 'PATH')]:
        with pytest.raises(PdbError, match='DETACHED_'+diagnostic):
            MetadataModel(dest, detached_identity=dict(identity, **{key: invalid}))
    a = MetadataModel(dest, detached_identity=identity)
    a.add_metadata(fragment(a, types=[forward_row()]))
    b = MetadataModel(dest, detached_identity=identity)
    b.add_metadata(a.snapshot())
    assert b.snapshot() == a.snapshot()
    assert a.pdb_identity['mode'] == 'detached_no_rsds' and a.source['rsds'] is None
    other = MetadataModel(dest, detached_identity=dict(identity, age=2))
    with pytest.raises(PdbError, match='PDB_IDENTITY_PIN'):
        other.add_metadata(a.snapshot())

def test_exact_aggregate_budget(monkeypatch):
    from workbench._pdb_model import model as mm
    from workbench.metadata_primitives import canonical_utf8
    model = MetadataModel(FIX)
    one = fragment(model, types=[dict(id='T', name='x'*300)])
    two = fragment(model, enums=[dict(id='E', name='y'*300)])
    all_rows = fragment(model, types=one['types'], enums=two['enums'])
    limit = len(canonical_utf8(all_rows))
    monkeypatch.setattr(mm, 'MAX_BYTES', limit - 1)
    model.add_metadata(one)
    before = model.snapshot()
    with pytest.raises(PdbError, match='MODEL_BUDGET'):
        model.add_metadata(two)
    assert model.snapshot() == before
    monkeypatch.setattr(mm, 'MAX_BYTES', limit)
    model.add_metadata(two)
    assert len(canonical_utf8(model.snapshot())) == limit
    assert model.snapshot() == all_rows

def test_x86_source_identity(tmp_path):
    import struct
    pe = FIX.parent.parent / 'unified_pdb_x86/x86_free.dll'
    model = MetadataModel(pe)
    assert model.source['target'] == 'windows_x86'
    assert model.source['pointer_size'] == 4
    assert model.pdb_identity['mode'] == 'linked'
    detached = tmp_path / 'detached32.dll'
    raw = bytearray(pe.read_bytes())
    optional = struct.unpack_from('<I', raw, 0x3c)[0] + 24
    assert struct.unpack_from('<H', raw, optional)[0] == 0x10b
    struct.pack_into('<II', raw, optional + 96 + 6*8, 0, 0)
    detached.write_bytes(raw)
    with pytest.raises(PdbError, match='DETACHED_TARGET_UNQUALIFIED'):
        MetadataModel(detached, detached_identity=dict(guid_bytes='1234567890abcdef1234567890abcdef', age=1, path='detached.pdb'))

def test_export_refinement_audit_and_layout_completion(tmp_path):
    from workbench._pdb_model.model import load_fragment, stamp_fragment
    from workbench.metadata_primitives import canonical_utf8
    model=MetadataModel(FIX)
    model.add_metadata(fragment(model, types=[forward_row()]))
    replacement=dict(complete_row(),layout_evidence=dict(source='layout witness',size=4,alignment=4,members=[dict(name='value',offset=0)]))
    model.refine(expected_revision=model.revision(), changes=[change(model,'types','T',replacement)])
    model.add_metadata(fragment(model, functions=[dict(id='later')]))
    audit=model.export_refinement_audit()
    assert audit['content_revision']==model.revision()
    assert audit['events'][0]['after_revision']!=audit['content_revision']
    assert audit['events'][0]['changes'][0]['replacement']==replacement
    assert stamp_fragment({k:v for k,v in audit.items() if k!='manifest'})==audit
    target=tmp_path/'audit.json';target.write_bytes(canonical_utf8(audit))
    assert load_fragment(target)==audit
    audit['events'][0]['changes'][0]['replacement']['size']=0
    assert model.export_refinement_audit()['events'][0]['changes'][0]['replacement']==replacement
    with pytest.raises(PdbError,match='FRAGMENT_KEYS'):
        model.add_metadata(audit)

def test_canonical_snapshot_cache_and_atomic_mutations(monkeypatch):
    from workbench import metadata_primitives as shared
    calls = []
    original = shared._measure
    def measure(*args):
        calls.append(True)
        return original(*args)
    model = MetadataModel(FIX)
    staged = fragment(model, types=[forward_row()])
    model.add_metadata(staged)
    monkeypatch.setattr(shared, '_measure', measure)
    raw = model._snapshot_bytes()
    rev = model.revision()
    assert len(calls) == 1 and model._snapshot_bytes() is raw
    model.snapshot()['types'].clear()
    assert model.snapshot()['types'] == [forward_row()]
    assert model.add_metadata(staged) == 0
    assert model._snapshot_bytes() is raw
    bad = change(model, 'types', 'T', complete_row())
    with pytest.raises(PdbError, match='DUPLICATE_REFINEMENT'):
        model.refine(expected_revision=rev, changes=[bad, bad])
    assert model._snapshot_bytes() is raw and model.revision() == rev
    model.refine(expected_revision=rev, changes=[bad])
    assert model._snapshot_bytes() != raw
    assert model.snapshot() == fragment(model, types=[complete_row()])
    updated = model._snapshot_bytes()
    model.add_metadata(fragment(model, enums=[{'id': 'E'}]))
    assert model._snapshot_bytes() != updated
    assert model.snapshot() == fragment(model, types=[complete_row()], enums=[{'id': 'E'}])

def test_warm_snapshot_never_caches_source_validation(tmp_path, monkeypatch):
    from workbench._pdb_model import model as mm
    pe = tmp_path / 'fixture.exe'
    pe.write_bytes(FIX.read_bytes())
    model = MetadataModel(pe)
    model.snapshot()
    calls = []
    def digest(path):
        calls.append(path)
        return file_sha256(path)
    monkeypatch.setattr(mm, 'file_sha256', digest)
    model.revision()
    model.snapshot()
    assert calls == [pe, pe]
    pe.write_bytes(pe.read_bytes() + b'\0')
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        model.revision()
