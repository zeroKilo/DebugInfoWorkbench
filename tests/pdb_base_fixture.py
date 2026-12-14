"""Frozen base declarations and semantic expectations, independent of legacy builders."""
import copy
import json
from pathlib import Path

FIXTURE = json.loads((Path(__file__).parent/'fixtures/unified_pdb_base.json').read_text())

def base_rows(name='base'):
    return copy.deepcopy(FIXTURE['cases'][name]['collections'])

FEATURE_CASES = {3:'public-alias',4:'physical-public-flags',5:'member-method',6:'forward-receiver',7:'qualifiers',8:'array-forward-enum',9:'bases-union',10:'virtual-method',12:'exact-primitive',13:'enum-identity',14:'overlay-callable',15:'exact-pointer',17:'variadic'}

def flat_model(rows, source=None):
    from workbench._pdb_model.model import MetadataModel, SCHEMA, stamp_fragment
    if source is None:
        source = Path(__file__).parent/'fixtures/minimal_pe_pdb/minimal.exe'
        from workbench.util import file_sha256
        assert file_sha256(source) == FIXTURE['source_sha256']
    model = MetadataModel(source)
    model.add_metadata(stamp_fragment(dict(schema=SCHEMA, source_sha256=model.source['sha256'], pdb_identity=model.pdb_identity, **rows)))
    return model

def feature_model(version):
    return flat_model(base_rows(FEATURE_CASES[version]))

def extension_model(name):
    from workbench.util import file_sha256
    root = Path(__file__).parent/'fixtures'
    case = json.loads((root/'unified_pdb_extensions.json').read_text())['cases'][name]
    source = root/case['source']
    assert file_sha256(source) == case['source_sha256']
    return flat_model(case['collections'], source)

def x86_model(fixture='witness'):
    assert fixture in ('witness','rich_witness')
    return extension_model('x86_free' if fixture == 'witness' else 'x86_rich')

def json_value(value):
    return json.loads(json.dumps(value))

def frozen_reports():
    from workbench.util import file_sha256
    root = Path(__file__).parent/'fixtures'
    data = json.loads((root/'unified_pdb_reports.json').read_text())
    assert file_sha256(root/'minimal_pe_pdb/minimal.exe') == data['source_sha256']
    return data

NAMES = ('ipi_v1','ipi_v2','ipi_v3','parameters','data_v1','data_v2','abi','typed','combined')
SOURCE = Path(__file__).parent/'fixtures/minimal_pe_pdb/minimal.exe'
