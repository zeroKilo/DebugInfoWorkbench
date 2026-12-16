"""Historical combined metadata stays offline; strict migration and runtime boundaries."""
import ast
import hashlib
import json
from pathlib import Path

import pytest
from dev.pdb_edit_migration.convert import convert, LEGACY_SCHEMAS, FAMILIES
from workbench.errors import PdbError
from workbench.pdb_edit_combined import _encode, EDIT_SCHEMA
from workbench.util import file_sha256
from test_combined_edits import fixture, new_model
from test_combined_additions import ENUM
from test_public_pdb_editor import legacy_document

ROOT = Path(__file__).resolve().parents[1]

def reseal(payload):
    payload = {k: v for k, v in payload.items() if k != 'manifest'}
    return dict(payload, manifest={'payload_sha256': hashlib.sha256(_encode(payload)).hexdigest()})

@pytest.mark.parametrize('version', range(1, 6))
def test_runtime_rejects_all_historical_schemas(tmp_path, version):
    source, _, rows = fixture(tmp_path)
    editor = new_model(source)
    payload = dict(schema=LEGACY_SCHEMAS[version-1], source_sha256=file_sha256(source), edits=rows, resize=None)
    payload.update({k: None if k == 'procedure' else [] for k in FAMILIES[:version-1]})
    before = editor.snapshot()
    with pytest.raises(PdbError, match='SOURCE_OR_SCHEMA'):
        editor.add_metadata(reseal(payload))
    assert editor.snapshot() == before

@pytest.mark.parametrize('version', range(2, 6))
def test_migration_rejects_empty_terminal_family(tmp_path, version):
    source, _, rows = fixture(tmp_path)
    payload = dict(schema=LEGACY_SCHEMAS[version-1], source_sha256=file_sha256(source), edits=rows, resize=None)
    payload.update({k: None if k == 'procedure' else [] for k in FAMILIES[:version-1]})
    with pytest.raises(PdbError, match='EMPTY_LEGACY_DOCUMENT'):
        convert(source, reseal(payload))

@pytest.mark.parametrize('fault', ['null_edits', 'unknown_key', 'missing_key', 'wrong_source', 'wrong_schema', 'canonical', 'null_earlier_family'])
def test_strict_offline_decoder(tmp_path, fault):
    source, growth, rows = fixture(tmp_path)
    editor = new_model(source)
    document = legacy_document(editor.fragment(edits=rows, resize=growth, additions=[ENUM]))
    if fault == 'null_edits':
        document['edits'] = None
    elif fault == 'unknown_key':
        document['extra'] = 1
    elif fault == 'missing_key':
        del document['resize']
    elif fault == 'wrong_source':
        document['source_sha256'] = '0' * 64
    elif fault == 'wrong_schema':
        document['schema'] = 'workbench.pdb.combined_edit.v6'
    elif fault == 'canonical':
        document = editor.fragment(edits=rows)
    else:
        document.update(schema=LEGACY_SCHEMAS[2], additions=None, completions=[{}])
    before = file_sha256(source)
    with pytest.raises(PdbError):
        convert(source, reseal(document))
    assert file_sha256(source) == before

def test_offline_migration_and_native_lifecycle_are_separate(tmp_path):
    source, growth, rows = fixture(tmp_path)
    editor = new_model(source)
    editor.add_metadata(editor.fragment(edits=rows, resize=growth, additions=[ENUM]))
    before = editor.snapshot()
    migrated = convert(source, legacy_document(json.loads(before)))
    assert migrated == before
    assert json.loads(migrated)['schema'] == EDIT_SCHEMA
    assert sorted(p.name for p in tmp_path.glob('*.pdb')) == ['source.pdb']

def test_removed_private_publication_paths_are_not_runtime_imports():
    from workbench import pdb_edit_fixed, pdb_edit_resize_native, pdb_edit_fixed_compare, pdb_edit_resize_compare
    for module, name in [(pdb_edit_fixed, '_save_fixed_edits'), (pdb_edit_resize_native, '_save_resize'),
                         (pdb_edit_fixed_compare, 'compare_fixed_edits'), (pdb_edit_resize_compare, 'compare_resize')]:
        assert not hasattr(module, name)
    for path in (ROOT / 'workbench').rglob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        assert not any(isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith('workbench.pdb.combined_edit.v') for n in ast.walk(tree)), path
        assert not any(isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] == 'dev' for n in ast.walk(tree)), path
        assert not any(isinstance(n, ast.Import) and any(a.name.split('.')[0] == 'dev' for a in n.names) for n in ast.walk(tree)), path
