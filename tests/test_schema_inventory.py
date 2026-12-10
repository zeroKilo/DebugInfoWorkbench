"""Static inventory drift and representative metadata admission controls."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench import fresh_metadata as fm, elf_dwarf_metadata as dm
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
        assert rows[item['schema']]['role'] == 'input'
        assert item['profile'] in rows[item['schema']]['profiles']
    assert sum(r['role']=='input' for r in rows.values()) == 55
    assert sum(r['role']=='output' for r in rows.values()) == 29
    assert sum(len(r['profiles']) for r in rows.values()) == 68


CASES = [
    (fm,'minimal_pe_pdb/fresh_metadata_v1.json','minimal_pe_pdb/minimal.exe','G1_PREFLIGHT_ONLY'),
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
    if module is fm:
        with pytest.raises(PdbError, match='UNSUPPORTED_PROFILE'):
            module.preflight(invalid,s)
    else:
        assert module.preflight(invalid,s)['status'] == 'REJECTED'
    assert before == [hashlib.sha256(p.read_bytes()).digest() for p in (m,s)]
