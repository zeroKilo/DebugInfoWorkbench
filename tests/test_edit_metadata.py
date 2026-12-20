"""Private edit drafts must remain source-pinned, transactional and non-emitting."""
import copy
import hashlib
import json
from pathlib import Path

import pytest
from workbench import editing, msf, pdb_edit_metadata as draft
from workbench.errors import PdbError
from workbench.metadata_primitives import canonical_utf8
from workbench.pdb import PDB
from workbench.pdb_edit_source import read_edit_tpi
from workbench.types import TypeIndex
from workbench.util import file_sha256
from test_same_index_member_edit import make_source, EVIDENCE, FIXTURE, apply


def member(name, offset, typ='uint32'):
    return dict(name=name, offset=offset, type_index=editing.BUILTINS[typ][0])

def target(source, index):
    with PDB(source) as pdb:
        records = pdb.tpi()['records']
        rows = read_edit_tpi(pdb, records).rows
        owner = TypeIndex(records).get(index)
        return dict(type_index=index, name=owner.name, field_list_index=owner.field_list,
                    record_sha256=hashlib.sha256(rows[index - 0x1000]).hexdigest(),
                    field_list_sha256=hashlib.sha256(rows[owner.field_list - 0x1000]).hexdigest())

def edit(source, index, original=None, replacement=None):
    return dict(target=target(source, index), original=original or member('A', 0),
                replacement=replacement or [member('FirstValue', 0)], evidence=dict(EVIDENCE))

def model(source, budget=None):
    return draft._EditMetadata(source, expected_source_sha256=file_sha256(source), budget=budget)

@pytest.mark.parametrize('hashless', [False, True])
@pytest.mark.parametrize('operation', ['rename', 'correction', 'split'])
def test_legacy_desired_layout_parity(tmp_path, hashless, operation):
    source, index = make_source(tmp_path, hashless)
    store = model(source)
    replacements = {'rename': [member('FirstValue', 0)], 'correction': [member('A', 0, 'int32')],
                    'split': [member('Low', 0, 'uint16'), member('High', 2, 'uint16')]}
    row = edit(source, index, replacement=replacements[operation])
    assert store.add_metadata(store.fragment([row])) == 1
    snapshot = store.snapshot()
    plan = store.validate()
    assert plan == store.validate() and plan['revision'] == store.revision()
    assert not plan['authorizes_native_output'] and not plan['native_abi_certified']
    assert not plan['independent_verification'] and plan['owners'][0]['size'] == 8
    assert store.snapshot() == snapshot
    assert not (tmp_path / 'out.pdb').exists()
    output = tmp_path / 'out.pdb'
    apply(source, output, index, operation)
    with PDB(output) as pdb:
        types = TypeIndex(pdb.tpi()['records'])
        members, complete = types.members(types.get(index), allow_nested=False)
        assert complete
        assert plan['owners'][0]['desired_members'] == [dict(name=m.name, offset=m.offset,
                    type_index=m.type_index) for m in members]
    assert file_sha256(source) == plan['source_sha256']

def test_batch_order_replay_snapshot_and_detachment(tmp_path):
    source, index = make_source(tmp_path)
    a, b = model(source), model(source)
    one = edit(source, index, replacement=[member('a', 0)])
    two = edit(source, index, original=member('B', 4), replacement=[member('A', 4, 'int32')])
    first = a.fragment([one]); second = a.fragment([two])
    assert a.add_metadata(first) == a.add_metadata(second) == 1
    snap = a.snapshot(); token = a._store.cache
    assert a.add_metadata(first) == 0 and a._store.cache is token
    assert b.add_metadata(b.fragment([two, one])) == 2
    assert b.snapshot() == snap
    restored = model(source)
    assert restored.add_metadata(json.loads(snap)) == 2
    assert restored.snapshot() == snap
    payload = json.loads(snap); manifest = payload.pop('manifest')
    assert manifest['payload_sha256'] == hashlib.sha256(canonical_utf8(payload)).hexdigest()
    plan = a.validate(); plan['owners'][0]['desired_members'].clear()
    assert [m['name'] for m in a.validate()['owners'][0]['desired_members']] == ['a', 'A']
    first['edits'][0]['replacement'][0]['name'] = 'changed'
    assert a.snapshot() == snap

def test_multiple_owners_one_read_only_plan(tmp_path):
    source = tmp_path / 'two.pdb'
    editor = editing.Editor(FIXTURE)
    a = editor.add_structure('One', 4, [editing.Field('A', 'uint32', 0)])
    b = editor.add_structure('Two', 4, [editing.Field('A', 'uint32', 0)])
    assert editor.save(source)['passed']
    store = model(source)
    assert store.add_metadata(store.fragment([edit(source, b), edit(source, a)])) == 2
    plan = store.validate()
    assert [p['target']['type_index'] for p in plan['owners']] == [a, b]
    assert plan['edit_count'] == 2

@pytest.mark.parametrize('case', ['duplicate', 'conflict', 'owner_pin', 'row_budget', 'byte_budget', 'wrong_source', 'manifest'])
def test_atomic_rejection(tmp_path, case):
    source, index = make_source(tmp_path)
    one = edit(source, index)
    two = edit(source, index, original=member('B', 4), replacement=[member('Second', 4)])
    # Configure the immutable execution policy before staging; keep the
    # aggregate budget failure and cache-identity assertion unchanged.
    probe = model(source)
    probe.add_metadata(probe.fragment([one]))
    limits = {'fixed_rows': 1} if case == 'row_budget' else (
        {'metadata_bytes': len(probe.snapshot()) + 10} if case == 'byte_budget' else None)
    store = model(source, limits)
    store.add_metadata(store.fragment([one]))
    before = store.snapshot(); token = store._store.cache
    rows = [two]
    if case == 'duplicate':
        rows.append(two)
    elif case == 'conflict':
        rows.append(edit(source, index, replacement=[member('Other', 0)]))
    elif case == 'owner_pin':
        two['target']['record_sha256'] = '1' * 64
    document = probe.fragment(rows)
    if case == 'wrong_source':
        document['source_sha256'] = '2' * 64
    elif case == 'manifest':
        document['manifest']['payload_sha256'] = '3' * 64
    with pytest.raises(PdbError):
        store.add_metadata(document)
    assert store._store.cache is token and store.snapshot() == before

@pytest.mark.parametrize('case', ['width', 'offset', 'unknown_type', 'bool', 'duplicate_parts', 'no_change',
                                  'evidence', 'unicode', 'float', 'boolean_index', 'extra_field', 'pointer'])
def test_invalid_declarations(tmp_path, case):
    source, index = make_source(tmp_path)
    store = model(source)
    row = edit(source, index)
    if case == 'width': row['replacement'] = [member('X', 0, 'uint16')]
    elif case == 'offset': row['replacement'][0]['offset'] = 1
    elif case == 'unknown_type': row['replacement'][0]['type_index'] = 0x2000
    elif case == 'bool':
        row['original'] = member('A', 0, 'uint8'); row['replacement'] = [member('A', 0, 'bool8')]
    elif case == 'duplicate_parts': row['replacement'] = [member('X', 0, 'uint16'), member('X', 2, 'uint16')]
    elif case == 'no_change': row['replacement'] = [row['original']]
    elif case == 'evidence': row['evidence']['layout'] = ' '
    elif case == 'unicode': row['replacement'][0]['name'] = '\ud800'
    elif case == 'float': row['original']['offset'] = 0.0
    elif case == 'boolean_index': row['target']['type_index'] = True
    elif case == 'extra_field': row['unexpected'] = 1
    elif case == 'pointer': row['replacement'][0]['type_index'] = editing.BUILTINS['cv_64pvoid'][0]
    before = store.snapshot()
    with pytest.raises(PdbError):
        store.add_metadata(store.fragment([row]))
    assert store.snapshot() == before

@pytest.mark.parametrize('case', ['owner_name', 'owner_hash', 'field_hash', 'field_index', 'original', 'collision', 'source_drift'])
def test_nonemitting_validation_rejects_bad_source_claims(tmp_path, case):
    source, index = make_source(tmp_path)
    store = model(source); row = edit(source, index)
    if case == 'owner_name': row['target']['name'] = 'Other'
    elif case == 'owner_hash': row['target']['record_sha256'] = '1' * 64
    elif case == 'field_hash': row['target']['field_list_sha256'] = '2' * 64
    elif case == 'field_index': row['target']['field_list_index'] = index
    elif case == 'original': row['original']['type_index'] = editing.BUILTINS['int32'][0]
    elif case == 'collision': row['replacement'][0]['name'] = 'B'
    store.add_metadata(store.fragment([row]))
    before = store.snapshot()
    if case == 'source_drift': source.write_bytes(source.read_bytes() + b'x')
    files = set(tmp_path.iterdir())
    with pytest.raises(PdbError):
        store.validate()
    assert store.snapshot() == before and set(tmp_path.iterdir()) == files

def test_file_transport_and_exact_hash(tmp_path):
    source, index = make_source(tmp_path)
    store = model(source)
    path = tmp_path / 'edits.json'
    path.write_bytes(canonical_utf8(store.fragment([edit(source, index)])))
    pin = file_sha256(path)
    assert store.add_metadata(path, expected_sha256=pin) == 1
    before = store.snapshot()
    path.write_bytes(path.read_bytes() + b' ')
    with pytest.raises(PdbError, match='ARCHIVE_INPUT_DRIFT'):
        store.add_metadata(path, expected_sha256=pin)
    path.write_text('{"schema":1,"schema":2}')
    with pytest.raises(PdbError, match='DUPLICATE_JSON_KEY'):
        store.add_metadata(path)
    assert store.snapshot() == before

@pytest.mark.parametrize('bad', [None, [], 42, 'not a dictionary'])
def test_non_object_documents(tmp_path, bad):
    source, _ = make_source(tmp_path)
    store = model(source)
    path = tmp_path / 'bad.json'; path.write_text(json.dumps(bad))
    with pytest.raises(PdbError, match='DOCUMENT_SHAPE'):
        store.add_metadata(path)

def test_empty_snapshot_and_source_pin(tmp_path):
    source, _ = make_source(tmp_path)
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        draft._EditMetadata(source, expected_source_sha256='0'*64)
    store = model(source)
    assert store.add_metadata(json.loads(store.snapshot())) == 0
    assert store.validate()['owners'] == []
