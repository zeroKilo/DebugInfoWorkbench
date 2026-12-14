"""Public companion reports, exact native pins and non-certification boundaries."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench._pdb_model.model import _encode, stamp_fragment
from workbench.pdb import PDB
from workbench.util import file_sha256
from pdb_base_fixture import SOURCE, extension_model
from test_pdb_unified_abi import assertion
from test_pdb_unified_extensions import flat
from test_pdb_unified_data import pin

@pytest.fixture
def context(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':SOURCE})) as archive:
        yield Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')

def builder(ctx, name):
    pdb = ctx.pdb.create('image.exe')
    pdb.add_metadata(extension_model(name).snapshot())
    return pdb

@pytest.mark.parametrize('name', ['typed','abi','combined'])
def test_saved_companion(context, name):
    pdb = builder(context,name)
    report = pdb.save('saved.pdb')
    catalog = report['companion']
    source = context.emit.entries['saved.pdb']
    assert catalog['schema'] == 'workbench.pdb.companion.v1'
    assert catalog['metadata_revision'] == pdb.snapshot()['manifest']['payload_sha256']
    assert catalog['pdb_sha256'] == report['sha256'] == file_sha256(source)
    assert catalog['source_sha256'] == file_sha256(SOURCE)
    assert catalog == stamp_fragment({k:v for k,v in catalog.items() if k != 'manifest'})
    assert not any(catalog[k] for k in ('evidence_certified','native_abi_certified','independent_verification'))
    with PDB(source) as native:
        assert catalog['stream_sha256'] == [hashlib.sha256(native.msf.read_stream(i)).hexdigest() for i in range(len(native.msf.streams))]
    if name != 'abi':
        row = catalog['typed_addresses'][0]
        assert row['assertion']['row_sha256'] == pin(row['declaration'])
        assert row['native']['record_kind'] == 0x110e and row['native']['type_index'] is None
        assert catalog['counts']['companion_typed_storage'] == 1
    else:
        assert not catalog['typed_addresses']
    assert catalog['counts']['native_typed_storage_for_companion'] == 0
    assert bool(catalog['abi_functions']) == (name != 'typed')
    assert pdb.verify_companion('saved.pdb',catalog)['status'] == 'COMPANION_SAVED_READBACK_CHECKED'
    assert pdb.verify_companion(source,catalog)['counts'] == catalog['counts']
    assert pdb.save('replay.pdb')['companion'] == catalog
    assert context.emit.entries['replay.pdb'].read_bytes() == source.read_bytes()

def test_aliases_and_nonzero_abi(context):
    rows = flat('combined')
    root = rows['data_symbols'][0]
    rows['data_symbols'].append(dict(root,id='alias',name='InitAlias',alias_of=root['id']))
    main = next(r for r in rows['functions'] if r['id'] == 'Main')
    main['return_type'] = {'identity':'Record'}
    rows['abi_functions'] = [assertion(main,'function_options',1)]
    owner = rows['types'][0]
    rows['abi_types'] = [assertion(owner,'udt_properties',2)]
    pdb = context.pdb.create('image.exe')
    pdb.add_metadata(pdb.fragment(**rows))
    catalog = pdb.save('nonzero.pdb')['companion']
    assert catalog['typed_addresses'][0]['aliases'][0]['declaration']['id'] == 'alias'
    assert catalog['typed_addresses'][0]['aliases'][0]['native']['type_index'] is None
    assert catalog['abi_functions'][0]['native']['function_options'] == 1
    assert catalog['abi_types'][0]['native']['udt_properties'] == 2
    assert pdb.verify_companion('nonzero.pdb',catalog)['counts']['native_typed_holds'] == 1

def test_catalog_and_file_drift(context, tmp_path):
    pdb = builder(context,'combined')
    catalog = pdb.save('saved.pdb')['companion']
    modified = copy.deepcopy(catalog)
    modified['typed_addresses'][0]['assertion']['type'] = {'builtin':'uint32'}
    modified = stamp_fragment({k:v for k,v in modified.items() if k != 'manifest'})
    with pytest.raises(PdbError,match='CATALOG_DRIFT'):
        pdb.verify_companion('saved.pdb',modified)
    different = builder(context,'typed')
    # Zero ABI options may leave identical native bytes; make a genuinely different stream.
    different.add_metadata(different.fragment(types=[dict(id='Different',name='Different',kind='struct',decision='EMIT_TRUE_EMPTY_FORWARD',size=None,fields=[],evidence=['synthetic'])]))
    different.save('different.pdb')
    with pytest.raises(PdbError,match='CATALOG_DRIFT'):
        pdb.verify_companion('different.pdb',catalog)
    changed = dict(catalog,pdb_sha256=file_sha256(context.emit.entries['different.pdb']))
    changed = stamp_fragment({k:v for k,v in changed.items() if k != 'manifest'})
    with pytest.raises(PdbError,match='STREAM_COUNT|STREAM_READBACK'):
        pdb.verify_companion('different.pdb',changed)
    pdb.add_metadata(pdb.fragment(types=[dict(id='Later',name='Later',kind='struct',decision='EMIT_TRUE_EMPTY_FORWARD',size=None,fields=[],evidence=['synthetic'])]))
    with pytest.raises(PdbError,match='CATALOG_DRIFT'):
        pdb.verify_companion('saved.pdb',catalog)

def test_no_companion_without_assertions(context):
    pdb = context.pdb.create('image.exe')
    assert 'companion' not in pdb.save('empty.pdb')
    with pytest.raises(PdbError,match='CATALOG_DRIFT'):
        pdb.verify_companion('empty.pdb',{})

def test_companion_task_and_archive_readback(tmp_path):
    root = Path(__file__).resolve().parents[1]
    metadata = tmp_path/'metadata.json'
    metadata.write_bytes(_encode(extension_model('combined').snapshot()))
    input_path = write_zip(tmp_path/'input.zip', {'image.dll':SOURCE,'metadata.json':metadata})
    output_path = tmp_path/'output.zip'
    run = subprocess.run([sys.executable,str(root/'workbench.py'),str(input_path),
                          str(root/'examples/unified_pdb_companion_task.py'),str(output_path)],
                         cwd=root,capture_output=True,text=True,timeout=60)
    assert run.returncode == 0,run.stdout+run.stderr
    with Archive(output_path) as result:
        catalog = json.loads(result.read('findings/companion.json'))
        saved = json.loads(result.read('findings/saved.json'))
        assert catalog == saved['companion']
        assert json.loads(result.read('findings/companion_verification.json'))['status']=='COMPANION_SAVED_READBACK_CHECKED'
        native = tmp_path/'runner-companion.pdb'
        native.write_bytes(result.read('candidate/combined.pdb'))
        assert file_sha256(native) == catalog['pdb_sha256']
    with Archive(write_zip(tmp_path/'recheck.zip', {'image.exe':SOURCE,'saved.pdb':native})) as archive:
        ctx = Context(archive,tmp_path/'recheck-stage',tmp_path/'recheck-output',tmp_path/'recheck-cache')
        pdb = builder(ctx,'combined')
        assert pdb.verify_companion('saved.pdb',catalog)['counts'] == catalog['counts']
        assert not ctx.emit.entries and not ctx.emit.root.exists()
