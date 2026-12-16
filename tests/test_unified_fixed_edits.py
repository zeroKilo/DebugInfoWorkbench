"""Private unified fixed-size publication and independent verification."""
import struct

import pytest
from workbench import editing, msf
from dev.pdb_edit_verification import pdb_edit_fixed as writer
from workbench.errors import PdbError
from workbench.pdb import PDB
from dev.pdb_edit_verification.pdb_edit_fixed_compare import compare_fixed_edits
from workbench.util import file_sha256
from test_edit_metadata import edit, member, model
from test_same_index_member_edit import make_source, apply, FIXTURE

@pytest.mark.parametrize('hashless', [False, True])
@pytest.mark.parametrize('operation,replacement', [
    ('rename', [member('FirstValue', 0)]),
    ('correction', [member('A', 0, 'int32')]),
    ('split', [member('Low', 0, 'uint16'), member('High', 2, 'uint16')]),
])
def test_exact_legacy_parity(tmp_path, hashless, operation, replacement):
    source, index = make_source(tmp_path, hashless)
    store = model(source)
    store.add_metadata(store.fragment([edit(source, index, replacement=replacement)]))
    plan, snapshot = store.validate(), store.snapshot()
    assert not plan['authorizes_native_output']
    out, old, repeat = (tmp_path / name for name in ('new.pdb', 'old.pdb', 'repeat.pdb'))
    apply(source, old, index, operation)
    result = writer._save_fixed_edits(store, out)
    assert result == writer._save_fixed_edits(store, repeat)
    assert out.read_bytes() == old.read_bytes() == repeat.read_bytes()
    assert result['changed_logical_streams'] == ([2] if hashless else [2, 9])
    assert result['edit_count'] == result['owner_count'] == 1
    assert result['candidate_sha256'] == file_sha256(out)
    assert result['revision'] == store.revision() and result['size'] == out.stat().st_size
    assert result['independent_binary_proof'] and not result['independent_verification']
    assert not result['seed_promotion_authorized'] and not result['native_abi_certified']
    assert store.snapshot() == snapshot and store.validate() == plan
    assert file_sha256(source) == plan['source_sha256']

def _multi_source(tmp_path, hashless):
    source = tmp_path / 'multi.pdb'
    editor = editing.Editor(FIXTURE)
    a = editor.add_structure('One', 8, [editing.Field('A', 'uint32', 0), editing.Field('B', 'uint32', 4)])
    b = editor.add_structure('Two', 8, [editing.Field('A', 'uint32', 0), editing.Field('B', 'uint32', 4)])
    assert editor.save(source)['passed']
    if hashless:
        with PDB(source) as pdb:
            raw = bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
        struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
        new = tmp_path / 'hashless.pdb'
        msf.clone_with_replacements(source, new, {2: bytes(raw)})
        source = new
    return source, a, b

def _mixed_rows(source, a, b):
    return [edit(source, a, replacement=[member('Value', 0, 'int32')]),
            edit(source, a, original=member('B', 4), replacement=[member('Lo', 4, 'uint16'), member('Hi', 6, 'uint16')]),
            edit(source, b, replacement=[member('Z', 0)]),
            edit(source, b, original=member('B', 4), replacement=[member('Signed', 4, 'int32')])]

@pytest.mark.parametrize('hashless', [False, True])
def test_multi_owner_mixed_edit(tmp_path, hashless):
    source, a, b = _multi_source(tmp_path, hashless)
    one, two = model(source), model(source)
    rows = _mixed_rows(source, a, b)
    for row in rows:
        one.add_metadata(one.fragment([row]))
    two.add_metadata(two.fragment(list(reversed(rows))))
    assert one.snapshot() == two.snapshot()
    out, repeat = tmp_path / 'mixed.pdb', tmp_path / 'repeat.pdb'
    result = writer._save_fixed_edits(one, out)
    assert result == writer._save_fixed_edits(two, repeat)
    assert out.read_bytes() == repeat.read_bytes()
    assert result['edit_count'] == 4 and result['owner_count'] == 2
    assert len(result['changed_type_indices']) == 3
    proof = compare_fixed_edits(source, out, one.validate())
    assert proof['candidate_sha256'] == result['candidate_sha256']
    from workbench.types import TypeIndex
    with PDB(out) as pdb:
        index = TypeIndex(pdb.tpi()['records'])
        for ti, expected in [(a, [('Value', 0, 0x74), ('Lo', 4, 0x73), ('Hi', 6, 0x73)]),
                             (b, [('Z', 0, 0x75), ('Signed', 4, 0x74)])]:
            record = index.get(ti)
            members, complete = index.members(record, allow_nested=False)
            assert complete and record.size == 8
            assert [(m.name, m.offset, m.type_index) for m in members] == expected

@pytest.mark.parametrize('failure', ['empty', 'occupied', 'stale', 'conflict', 'oracle', 'revision', 'link'])
def test_failed_save_preserves_source_and_staging(tmp_path, monkeypatch, failure):
    source, index = make_source(tmp_path)
    store = model(source)
    row = edit(source, index)
    if failure == 'conflict':
        row['replacement'][0]['name'] = 'B'
    if failure != 'empty':
        store.add_metadata(store.fragment([row]))
    out = tmp_path / 'out.pdb'
    if failure == 'occupied':
        out.write_bytes(b'keep')
    elif failure == 'stale':
        source.write_bytes(source.read_bytes() + b'x')
    elif failure == 'oracle':
        def fail(*args):
            raise PdbError('INJECTED_ORACLE')
        monkeypatch.setattr(writer, 'compare_fixed_edits', fail)
    elif failure == 'revision':
        original = writer.compare_fixed_edits
        def change(*args):
            result = original(*args)
            store.add_metadata(store.fragment([edit(source, index, original=member('B', 4), replacement=[member('NewB', 4)])]))
            return result
        monkeypatch.setattr(writer, 'compare_fixed_edits', change)
    elif failure == 'link':
        from workbench import candidate_lifecycle
        def fail(*args):
            raise OSError('INJECTED_LINK')
        monkeypatch.setattr(candidate_lifecycle, '_link_candidate', fail)
    pin = file_sha256(source)
    before = store.snapshot()
    with pytest.raises((PdbError, OSError)):
        writer._save_fixed_edits(store, out)
    assert file_sha256(source) == pin
    if failure != 'revision':
        assert store.snapshot() == before
    assert not list(tmp_path.glob('.wb-*'))
    if failure == 'occupied':
        assert out.read_bytes() == b'keep'
    else:
        assert not out.exists()

@pytest.mark.parametrize('mutation', ['unrelated', 'hash', 'record', 'header'])
def test_independent_comparison_rejects_mutation(tmp_path, mutation):
    source, index = make_source(tmp_path)
    store = model(source)
    store.add_metadata(store.fragment([edit(source, index)]))
    out = tmp_path / 'out.pdb'
    writer._save_fixed_edits(store, out)
    with PDB(out) as pdb:
        stream = 1 if mutation == 'unrelated' else 9 if mutation == 'hash' else 2
        raw = bytearray(pdb.msf.read_stream(stream))
    if mutation == 'record':
        at = raw.index(b'FirstValue')
    elif mutation == 'header':
        at = 24
    else:
        at = 0
    raw[at] ^= 1
    bad = tmp_path / 'bad.pdb'
    msf.clone_with_replacements(out, bad, {stream: bytes(raw)})
    with pytest.raises(PdbError):
        compare_fixed_edits(source, bad, store.validate())

def test_reject_source_pointer_owner(tmp_path):
    source = tmp_path / 'ptr.pdb'
    editor = editing.Editor(FIXTURE)
    index = editor.add_structure('PtrOwner', 12, [editing.Field('A', 'uint32', 0),
                                 editing.Field('P', 'cv_64pvoid', 4)])
    assert editor.save(source)['passed']
    store = model(source)
    store.add_metadata(store.fragment([edit(source, index)]))
    assert store.validate()['edit_count'] == 1
    with pytest.raises(PdbError, match='NONSCALAR_SOURCE_MEMBER'):
        writer._save_fixed_edits(store, tmp_path / 'out.pdb')

def test_maximum_edit_batch_preserves_sparse_index(tmp_path):
    source = tmp_path / 'large.pdb'
    editor = editing.Editor(FIXTURE)
    a = editor.add_structure('Many', 1024, [editing.Field(f'A{i}', 'uint32', i*4) for i in range(256)])
    b = editor.add_structure('Later', 2000, [editing.Field(f'B{i}', 'uint32', i*4) for i in range(500)])
    assert editor.save(source)['passed']
    store = model(source)
    from test_edit_metadata import target
    pin = target(source, a)
    from test_same_index_member_edit import EVIDENCE
    rows = [dict(target=pin, original=member(f'A{i}', i*4),
                 replacement=[member(f'ExpandedMember{i:04}', i*4)], evidence=EVIDENCE)
            for i in range(256)]
    assert store.add_metadata(store.fragment(rows)) == 256
    out = tmp_path / 'out.pdb'
    report = writer._save_fixed_edits(store, out)
    assert report['edit_count'] == 256
    with PDB(source) as before, PDB(out) as after:
        from workbench.pdb_edit_source import read_edit_tpi
        old = read_edit_tpi(before, before.tpi()['records'])
        new = read_edit_tpi(after, after.tpi()['records'])
        assert old.rows[b - 0x1000] == new.rows[b - 0x1000]
        assert len(new.rows[pin['field_list_index'] - 0x1000]) > len(old.rows[pin['field_list_index'] - 0x1000])
        from workbench.indexed_tpi import inspect
        old_map, new_map = (dict(inspect(t.raw, t.hashes)['offsets']) for t in (old, new))
        assert old_map != new_map
    assert compare_fixed_edits(source, out, store.validate())['candidate_sha256'] == report['candidate_sha256']

@pytest.mark.parametrize('failure', ['source', 'candidate', 'output', 'cleanup'])
def test_late_publication_guards(tmp_path, monkeypatch, failure):
    source, index = make_source(tmp_path)
    store = model(source)
    store.add_metadata(store.fragment([edit(source, index)]))
    out = tmp_path / 'out.pdb'
    if failure == 'cleanup':
        from workbench import candidate_lifecycle
        original = candidate_lifecycle.tempfile.TemporaryDirectory
        class FailingCleanup(original):
            def __exit__(self, *args):
                super().__exit__(*args)
                raise OSError('INJECTED_CLEANUP')
        monkeypatch.setattr(candidate_lifecycle.tempfile, 'TemporaryDirectory', FailingCleanup)
    else:
        original = writer.compare_fixed_edits
        def modify(src, dst, plan):
            report = original(src, dst, plan)
            if failure == 'source':
                src.write_bytes(src.read_bytes() + b'x')
            elif failure == 'candidate':
                dst.write_bytes(dst.read_bytes() + b'x')
            else:
                out.write_bytes(b'preserve')
            return report
        monkeypatch.setattr(writer, 'compare_fixed_edits', modify)
    with pytest.raises((PdbError, OSError)):
        writer._save_fixed_edits(store, out)
    assert not list(tmp_path.glob('.wb-*'))
    if failure == 'output':
        assert out.read_bytes() == b'preserve'
    else:
        assert not out.exists()
