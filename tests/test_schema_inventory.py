"""Static inventory drift and representative metadata admission controls."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench._pdb_model.model import MetadataModel, load_fragment, stamp_fragment
from workbench._pdb_model.admission import prepare_admission
from workbench._dwarf_model.model import MetadataModel as DwarfModel
from workbench._dwarf_model.contract import DwarfModelError
from workbench._dwarf_model.virtual_admission import admit_model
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
    from workbench._dwarf_model.contract import SCHEMA
    canonical = rows[SCHEMA]
    assert canonical['role'] == 'input' and canonical['profiles'] == []
    assert canonical['admission'] == 'DWARFBuilder.add_metadata / validate'
    assert canonical['writer_or_use'] == 'DWARFBuilder.save'
    assert sum(r['role']=='input' for r in rows.values()) == 5
    assert rows['workbench.pdb.edit_metadata.v1']['writer_or_use'] == 'private fixed-row staging; canonical editor lowering'
    assert not any(k.startswith('workbench.pdb.combined_edit.') for k in rows)
    assert sum(r['role']=='output' for r in rows.values()) == 24
    assert sum(len(r['profiles']) for r in rows.values()) == 0

@pytest.mark.parametrize('name', ['recovered_c11','symbols_only','collision','experimental_combined'])
def test_canonical_dwarf_fixture_and_wrong_schema_rejection(name):
    from dwarf_canonical_fixtures import catalog, SOURCE, FRESH
    from workbench._dwarf_model.contract import KEYS
    from workbench._dwarf_model.model import _encode
    doc=catalog(name)
    source=FRESH if name=='collision' else SOURCE
    model=DwarfModel(source, language=doc['policy']['language'], capacity=doc['policy']['capacity'])
    model.add_metadata(doc)
    assert admit_model(model).revision == model.revision()
    invalid=copy.deepcopy(doc)
    invalid['schema']='workbench.elf_dwarf.fresh_metadata.v7'
    invalid['manifest']['payload_sha256']=hashlib.sha256(_encode({k:v for k,v in invalid.items() if k!='manifest'})).hexdigest()
    before=model.snapshot()
    with pytest.raises(DwarfModelError,match='SCHEMA'):
        model.add_metadata(invalid)
    assert model.snapshot()==before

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
