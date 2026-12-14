"""Static inventory drift and representative metadata admission controls."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench import elf_dwarf_metadata as dm
from workbench._pdb_model.model import MetadataModel, load_fragment, stamp_fragment
from workbench._pdb_model.admission import prepare_admission
from workbench import elf_recovered_symbols as rs, elf_reconstructed_dwarf as rd
from workbench.errors import PdbError

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures'


def test_schema_inventory_is_reproducible():
    p = subprocess.run([sys.executable, str(ROOT/'tools/build_schema_inventory.py'), '--check'],
                       cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr

def test_registered_profiles_match_runtime():
    inv = json.loads((ROOT/'doc/schemas/inventory.json').read_text())
    rows = {r['schema']: r for r in inv['schemas']}
    for registry in (dm._FRESH_SCHEMAS, rd._RECONSTRUCTED_SCHEMAS):
        for schema, entry in registry.items():
            row = rows[schema]
            assert row['role'] == 'input'
            assert row['profiles'] == [entry.profile]
            assert row['registry_capabilities'] == sorted(entry.capabilities)
            assert row['registry_fields'] == sorted(entry.fields)
    for item in inv['fixture_schema_occurrences']:
        if item['schema'] == 'workbench.minimal-pe-pdb-fixture.v1':
            assert item['schema'] not in rows
            continue
        row = rows[item['schema']]
        assert row['role'] == 'input'
        if row['profile_declared']:
            assert item['profile'] in row['profiles']
        else:
            assert item['profile'] is None and not row['profiles']
    assert sum(r['role']=='input' for r in rows.values()) == 29
    assert sum(r['role']=='output' for r in rows.values()) == 25
    assert sum(len(r['profiles']) for r in rows.values()) == 27


CASES = [
    (dm,'elf_arm32/elf_dwarf_metadata.json','elf_arm32/fixture.stripped.so','READY_WITH_HELDS'),
    (rs,'elf_arm32_recovered/recovered.json','elf_arm32_recovered/witness.stripped.so','READY_FOR_R02_SYMBOL_EMISSION'),
    (rd,'elf_arm32_recovered/reconstructed_symbols.json','elf_arm32_recovered/witness.stripped.so','READY_FOR_RECONSTRUCTED_EMISSION'),
    (rd,'elf_arm32_recovered/reconstructed_typed.json','elf_arm32_recovered/witness.stripped.so','READY_FOR_RECONSTRUCTED_EMISSION'),
]

@pytest.mark.parametrize('module,metadata,source,status', CASES, ids=[x[1] for x in CASES])
def test_fixture_profiles_and_wrong_profile_rejection(module,metadata,source,status):
    m,s = FIX/metadata,FIX/source
    before = [hashlib.sha256(p.read_bytes()).digest() for p in (m,s)]
    doc = module.load_document(m)
    assert module.preflight(doc,s)['status'] == status
    invalid = copy.deepcopy(doc)
    invalid['profile'] = 'not_a_registered_profile'
    assert module.preflight(invalid,s)['status'] == 'REJECTED'
    assert before == [hashlib.sha256(p.read_bytes()).digest() for p in (m,s)]

def test_unified_fixture_schema_and_wrong_schema_rejection():
    m,s = FIX/'unified_pdb_preflight.json',FIX/'minimal_pe_pdb/minimal.exe'
    before = [hashlib.sha256(p.read_bytes()).digest() for p in (m,s)]
    doc = load_fragment(m)
    model = MetadataModel(s)
    model.add_metadata(doc)
    assert prepare_admission(model).report['status'] == 'SEMANTIC_ADMISSION_CHECKED'
    wrong = stamp_fragment({**{k:v for k,v in doc.items() if k != 'manifest'},'schema':'workbench.pdb.metadata.v999'})
    with pytest.raises(PdbError,match='SCHEMA'):
        model.add_metadata(wrong)
    assert before == [hashlib.sha256(p.read_bytes()).digest() for p in (m,s)]

@pytest.mark.parametrize('schema', ['pe_pdb_workbench.fresh_metadata.v1', 'pe_pdb_workbench.fresh_metadata.v17',
                                    'pe_pdb_workbench.fresh_combined_abi.v1', 'pe_pdb_workbench.x86_parameter_names.v1'])
def test_legacy_schema_rejected_without_implicit_migration(schema):
    model = MetadataModel(FIX/'minimal_pe_pdb/minimal.exe')
    before = model.snapshot()
    document = stamp_fragment({'schema':schema,'source_sha256':model.source['sha256']})
    with pytest.raises(PdbError,match='SCHEMA'):
        model.add_metadata(document)
    assert model.snapshot()==before
