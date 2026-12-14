"""Shared storage invariants, independent of native declaration admission."""
import hashlib
import json
import random

import pytest

from workbench.metadata_primitives import _RowStore, canonical_utf8
from workbench._pdb_model import model as pdb
from workbench._dwarf_model import model as dwarf
from test_pdb_model_prototype import FIX, fragment, forward_row, complete_row, change
from test_dwarf_model_prototype import SOURCE, make
from test_dwarf_model_refinement import held, complete, item


def reject(code):
    raise ValueError(code)

def independent(store, header):
    payload = {key: json.loads(raw) for key, raw in header.items()}
    for family, rows in store.rows.items():
        if rows:
            payload[family] = [json.loads(rows[key]) for key in sorted(rows)]
    revision = hashlib.sha256(canonical_utf8(payload)).hexdigest()
    return revision, canonical_utf8({**payload, 'manifest': {'payload_sha256': revision}})

@pytest.mark.parametrize('seed', range(4))
def test_randomized_projection_digest_and_accounting(seed):
    rng = random.Random(seed)
    store = _RowStore(('types', 'sections', 'empty'))
    header = {'schema': canonical_utf8('example'), 'source': canonical_utf8({'name': '源'})}
    base = len(canonical_utf8({'schema': 'example', 'source': {'name': '源'},
                               'manifest': {'payload_sha256': '0'*64}}))
    for i in range(60):
        batch = store.batch()
        for family, ident in [('types', f'type:{i}'), ('sections', i)]:
            raw = canonical_utf8({'id': ident, 'name': 'ä' * rng.randrange(1, 25)})
            batch.add(family, ident, raw, reject)
        if i:
            batch.replace('types', f'type:{i-1}', canonical_utf8({'id': f'type:{i-1}', 'name': 'x'}))
        size = batch.projected_size(base)
        batch.commit()
        expected = independent(store, header)
        assert len(expected[1]) == size
        assert store.snapshot_token(header, size, reject) == (expected[0], None)
        assert store.snapshot_token(header, size, reject, materialize=True) == expected
        assert store.count == 2*(i+1)
        assert store.byte_count == sum(len(v) for rows in store.rows.values() for v in rows.values())
        with pytest.raises(ValueError, match='BYTE_BUDGET'):
            store.snapshot_token(header, size-1, reject, materialize=True)

def test_replay_conflict_stale_and_fork():
    store = _RowStore(('a', 'b'))
    header = {'schema': b'"test"'}
    raw = b'{"id":"x"}'
    add = store.batch(); add.add('a', 'x', raw, reject); add.commit()
    token = store.snapshot_token(header, 4096, reject, materialize=True)
    replay = store.batch(); replay.add('a', 'x', raw, reject); replay.commit()
    assert store.cache is token and store.count == 1
    bad = store.batch(); bad.add('b', 'y', b'{}', reject)
    with pytest.raises(ValueError, match='ROW_CONFLICT'):
        bad.add('a', 'x', b'{}', reject)
    assert store.cache is token and not store.rows['b']
    trial = store.fork(); trial.remove('a', 'x')
    moved = trial.batch(); moved.add('b', 'x', raw, reject); moved.commit()
    assert trial.count == store.count and trial.byte_count == store.byte_count
    assert trial.snapshot_token(header, 4096, reject, materialize=True) != token
    assert store.cache is token and store.rows['a']['x'] is raw
    actual = store.batch(); actual.replace('a', 'x', b'{"id":"x","size":4}'); actual.commit()
    with pytest.raises(AssertionError, match='stale'):
        bad.commit()
    with pytest.raises(AssertionError, match='already committed'):
        actual.commit()
    assert store.count == 1 and not store.rows['b']

def test_store_duplicate_pending_row_rejected():
    store = _RowStore(('a',))
    batch = store.batch(); batch.add('a', 'x', b'{}', reject)
    with pytest.raises(ValueError, match='DUPLICATE_ROW'):
        batch.add('a', 'x', b'{}', reject)
    assert not store.rows['a'] and store.count == 0

@pytest.mark.parametrize('format', ['pdb', 'dwarf'])
def test_snapshot_matches_independent_canonical_reference(format):
    if format == 'pdb':
        model = pdb.MetadataModel(FIX)
        stamp = lambda **rows: fragment(model, **rows)
        first = forward_row()
        second = complete_row()
        refine = lambda rev: model.refine(expected_revision=rev, changes=[change(model, 'types', 'T', second)])
    else:
        model = make()
        stamp = model.fragment
        first = held()
        second = complete(first)
        refine = lambda rev: model.refine([item(model, second)], expected_revision=rev)
    empty = model.snapshot()
    assert model.add_metadata(stamp(types=[first])) == 1
    old = model.snapshot(); revision = model.revision(); token = model._store.cache
    assert model.add_metadata(stamp(types=[first])) == 0
    assert model._store.cache is token
    assert model.snapshot() == old
    refine(revision)
    current = model.snapshot()
    assert current == stamp(types=[second]) and current != old and current != empty
    assert model.revision() == independent(model._store, model._header)[0]
    assert model._store.byte_count == len(canonical_utf8(second)) and model._store.count == 1
    if format == 'pdb':
        event = model.refinement_history[0]
        assert event['before_revision'] == revision and event['after_revision'] == model.revision()
        assert event['changes'][0]['previous'] == first
        assert event['changes'][0]['replacement'] == second
    else:
        assert model._store.cache[1] is None

def test_pdb_history_budget_rolls_back_trial(monkeypatch):
    model = pdb.MetadataModel(FIX)
    first = forward_row()
    replacement = dict(complete_row(), evidence=['forward witness', 'layout witness', 'α'*600])
    model.add_metadata(fragment(model, types=[first]))
    old = model.snapshot(); revision = model.revision(); store = model._store
    limit = len(canonical_utf8(fragment(model, types=[replacement])))
    monkeypatch.setattr(pdb, 'MAX_BYTES', limit)
    with pytest.raises(pdb.PdbError, match='HISTORY_BUDGET'):
        model.refine(expected_revision=revision, changes=[change(model, 'types', 'T', replacement)])
    assert model._store is store and model.snapshot() == old and not model.refinement_history
    assert model.revision() == revision

def test_pdb_global_row_budget_rollback(monkeypatch):
    model = pdb.MetadataModel(FIX)
    model.add_metadata(fragment(model, types=[{'id': 'T'}]))
    before = model.snapshot(); token = model._store.cache
    monkeypatch.setattr(pdb, 'MAX_ROWS', 1)
    with pytest.raises(pdb.PdbError, match='MODEL_BUDGET'):
        model.add_metadata(fragment(model, enums=[{'id': 'E'}]))
    assert model.snapshot() == before and model._store.cache is token
    assert model._store.count == 1
