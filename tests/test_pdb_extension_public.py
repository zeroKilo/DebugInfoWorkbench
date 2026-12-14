"""Permanent extension and x86 tests using sealed flat metadata and frozen native semantics."""
import copy
import json
from pathlib import Path

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.util import file_sha256
from pdb_semantic_projection import project

FIX = Path(__file__).parent / 'fixtures'
CASES = json.loads((FIX / 'unified_pdb_extensions.json').read_text())['cases']

@pytest.mark.parametrize('name', sorted(CASES))
def test_extension_public_native(tmp_path, name):
    case = CASES[name]
    source = FIX / case['source']
    assert file_sha256(source) == case['source_sha256']
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':source})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        pdb = ctx.pdb.create('image.exe')
        for family, rows in reversed(list(case['collections'].items())):
            pdb.add_metadata(pdb.fragment(**{family:rows}))
        assert not ctx.emit.entries and not ctx.emit.root.exists()
        report = pdb.validate()
        assert report['ready_for_allocation_research']
        assert report['pointer_size'] == (4 if name.startswith('x86_') else 8)
        saved = pdb.save('extension.pdb')
        path = ctx.emit.entries['extension.pdb']
        assert json.loads(json.dumps(project(path))) == case['expected']
        assert file_sha256(path) == saved['sha256']
        if name in ('combined', 'x86_rich'):
            replay = pdb.save('replay.pdb')
            assert replay['sha256'] == saved['sha256']
            assert ctx.emit.entries['replay.pdb'].read_bytes() == path.read_bytes()
        assert not saved['independent_verification'] and not saved['seed_promotion_authorized']
        assert file_sha256(source) == case['source_sha256']

@pytest.mark.parametrize('name,family,change,reason', [
    ('x86_free','functions',{'code_sha256':'0'*64},'CODE'),
    ('x86_rich','ipi_items',{'owner_identity':'missing'},'IPI_METHOD_IDENTITY'),
    ('parameters','parameter_sources',{'sha256':'0'*64},'SOURCE_PIN'),
    ('abi','abi_functions',{'row_sha256':'0'*64},'ROW_PIN_DRIFT'),
])
def test_extension_public_rejects_without_output(tmp_path,name,family,change,reason):
    case = CASES[name]
    rows = copy.deepcopy(case['collections'])
    rows[family][0].update(change)
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':FIX/case['source']})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        pdb = ctx.pdb.create('image.exe')
        pdb.add_metadata(pdb.fragment(**rows))
        with pytest.raises(PdbError,match=reason):
            pdb.save('invalid.pdb')
        assert not ctx.emit.entries and not ctx.emit.root.exists()
