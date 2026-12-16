"""Preserve the exact GW12 developer witness without a runtime fixture API."""
import ast
import copy
import hashlib
from pathlib import Path

import pytest
from dev.pdb_edit_verification import generic_catalog_fixture as gw
from dev.pdb_edit_verification.generic_catalog_oracle import verify_saved_catalog
from workbench.context import PDBService
from workbench.errors import PdbError
from workbench.pdb import PDB

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
# Generated using the unchanged P08B public direct/task writers before relocation.
EXPECTED = 'dfbd7e3f3e3ec960163348e0a5ea84cce3397d6a960d0ff82cf32720d6190ff7'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def request():
    with PDB(SOURCE) as db:
        plan = gw.create_plan(db)
    return dict(plan=plan, catalog=gw.fixture_catalog(), expected_source_sha256=gw.SOURCE_SHA256)

def test_exact_catalog_positive_and_repeat(tmp_path):
    options = request()
    preflight = gw.assess(SOURCE, **options)
    assert preflight['intent_count'] == 20 and not preflight['writer_admission_via_plan']
    left, right = tmp_path / 'first.pdb', tmp_path / 'second.pdb'
    first = gw.publish_fixture(SOURCE, left, **options)
    second = gw.publish_fixture(SOURCE, right, **options)
    assert first == second
    assert digest(left) == digest(right) == EXPECTED
    assert left.read_bytes() == right.read_bytes()
    assert first['added_structures'] == 12 and first['added_enums'] == 4
    assert first['added_publics'] == 4 and first['added_type_records'] == 32
    assert first['changed_logical_streams'] == [2, 7, 8, 9]
    assert first['original_records_preserved'] and not first['general_catalog_writer']
    assert digest(SOURCE) == gw.SOURCE_SHA256

def test_public_read_only_catalog_plan_preserved():
    options = request()
    with PDB(SOURCE) as db:
        plan = db.plan_catalog_edits(catalog=options['catalog'], expected_source_sha256=gw.SOURCE_SHA256, max_intents=50)
    assert plan == options['plan']
    assert not plan['base_plan']['writer_admission']

@pytest.mark.parametrize('fault', ['source_pin', 'catalog', 'plan', 'source_bytes', 'occupied_output'])
def test_exact_catalog_rejections_are_non_emitting(tmp_path, fault):
    options = copy.deepcopy(request())
    source = SOURCE
    out = tmp_path / 'candidate.pdb'
    if fault == 'source_pin':
        options['expected_source_sha256'] = '0' * 64
    elif fault == 'catalog':
        options['catalog']['types'][0]['name'] = 'Changed'
    elif fault == 'plan':
        options['plan']['intent_count'] = 19
    elif fault == 'source_bytes':
        source = tmp_path / 'source.pdb'
        source.write_bytes(SOURCE.read_bytes() + b'\x00')
    elif fault == 'occupied_output':
        out.write_bytes(b'preserve')
    before = digest(source)
    with pytest.raises(PdbError):
        gw.publish_fixture(source, out, **options)
    assert digest(source) == before
    if fault == 'occupied_output':
        assert out.read_bytes() == b'preserve'
    else:
        assert not out.exists()

def test_independent_oracle_rejects_unmodified_source(tmp_path):
    out = tmp_path / 'wrong.pdb'
    out.write_bytes(SOURCE.read_bytes())
    with pytest.raises(PdbError):
        verify_saved_catalog(SOURCE, out, expected_source_sha256=gw.SOURCE_SHA256, catalog=gw.fixture_catalog())

def test_relocation_has_no_runtime_dependency_or_public_wrapper():
    for cls in (PDB, PDBService):
        for name in ('assess_fixture_catalog', 'integrate_fixture_catalog',
                     'integrate_fixture_mixed_candidate', 'integrate_fixture_forward_completion',
                     'assess_fixture_indexed_ipi_forward', 'integrate_fixture_indexed_ipi_forward'):
            assert not hasattr(cls, name)
        assert hasattr(cls, 'plan_catalog_edits')
        assert hasattr(cls, 'integrate_synthetic_ipi_forward_batch')
        assert hasattr(cls, 'integrate_fixture_enum_method')
    moved = {'generic_catalog_fixture', 'generic_catalog_oracle',
             'generic_mixed_candidate', 'generic_mixed_oracle',
             'generic_forward_complete_fixture', 'generic_forward_complete_oracle',
             'generic_indexed_ipi_forward'}
    assert all(not (ROOT / 'workbench' / (name + '.py')).exists() for name in moved)
    for p in (ROOT / 'workbench').rglob('*.py'):
        tree = ast.parse(p.read_text())
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                assert not (n.module or '').startswith('dev.')
                assert (n.module or '').split('.')[-1] not in moved
            elif isinstance(n, ast.Import):
                assert all(not a.name.startswith('dev.') and a.name.split('.')[-1] not in moved for a in n.names)
