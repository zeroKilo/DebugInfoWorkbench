"""Runnable PDB extension contracts. Fixtures only; no executable is run."""
import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest
from workbench import fresh_metadata as fm, fresh_ipi_metadata as im
from workbench import fresh_data_metadata as dm, fresh_parameter_names as pn
from workbench import fresh_abi_metadata as abi, fresh_typed_address as ta, fresh_combined_abi as cb
from workbench import fresh_pdb_ipi as iw, fresh_pdb_parameters as pw, fresh_pdb_data as dw
from workbench import fresh_x86_parameter_names as xn, fresh_x86_symbols as xs, fresh_x86_pdb as xw
from workbench.errors import PdbError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'examples'))
from api_reference_pdb_generation import documents, payload, FIX
from api_reference_pdb_final import compile_x86
SOURCE = FIX / 'minimal.exe'


def extension_documents():
    _, base, ipi, params, abi_doc, empty, scoped, typed, combined = documents()
    row = ipi['items'][0]
    partial = im.stamp({**payload(ipi), 'schema': im.SCHEMA_EXPLICIT_PARTIAL,
        'items': ipi['items'][1:], 'holds': [{'function_id': row['function_id'],
        'reason_code': 'SOURCE_IDENTITY_HELD', 'reason': 'Identity intentionally held for this example',
        'public_ids': row['public_ids'], 'evidence': ['synthetic hold control']}],
        'coverage_policy': im.PARTIAL_POLICY})
    # Deliberately hypothetical declaration for contract geometry only, not a
    # claim that the actual fixture function is a static member.
    fbase = payload(base)
    fbase['types'].append(dict(id='Forward', name='DocForward', kind='class',
        decision='EMIT_TRUE_EMPTY_FORWARD', size=None, fields=[], evidence=['synthetic forward declaration']))
    fbase['functions'][0]['method'] = dict(owner_identity='Forward', is_static=True,
        this_const=False, this_adjust=0, calling_convention='near_c',
        forward_static_evidence=['synthetic static declaration for contract testing'])
    fitems = copy.deepcopy(ipi['items'])
    fitems[0].update(kind='static', owner_identity='Forward')
    forward = im.stamp(dict(schema=im.SCHEMA_FORWARD_STATIC, profile=im.PROFILE,
        metadata=fm.stamp(fbase), items=fitems, holds=[], coverage_policy=im.PARTIAL_POLICY,
        forward_static_policy=im.FORWARD_STATIC_POLICY))
    # v1 named data requires linkage and module. This is hypothetical ownership
    # used to exercise the strict v1 shape, not an original C++ object identity.
    d1 = payload(empty)
    d1['sections'] = scoped['sections']
    d1['data_symbols'] = [dict(scoped['data_symbols'][0], linkage='internal',
        module_id='mod', scope={'kind':'file', 'name':'mod'},
        evidence=['synthetic file ownership of fixture initialization bytes'])]
    d1 = dm.stamp(d1)
    return {'ipi_v1': (ipi, im, iw.build), 'ipi_v2': (partial, im, iw.build),
            'ipi_v3': (forward, im, iw.build), 'parameters': (params, pn, pw.build),
            'data_v1': (d1, dm, dw.build), 'data_v2': (scoped, dm, dw.build_scope_v2),
            'abi': (abi_doc, abi, abi.build), 'typed': (typed, ta, ta.build),
            'combined': (combined, cb, cb.build)}


NAMES = ['ipi_v1', 'ipi_v2', 'ipi_v3', 'parameters', 'data_v1', 'data_v2', 'abi', 'typed', 'combined']


def test_exact_extension_inventory():
    inv = json.loads((ROOT/'doc/schemas/inventory.json').read_text())
    schemas = {r['schema'] for r in inv['schemas'] if r['group']=='PDB extensions'}
    actual = {doc['schema'] for doc, _, _ in extension_documents().values()} | {xn.SCHEMA}
    assert len(actual) == 10 and actual == schemas
    text = (ROOT/'doc/schemas/PDB_EXTENSIONS.md').read_text()
    for r in inv['schemas']:
        if r['schema'] in schemas:
            assert '`'+r['schema']+'`' in text
            assert all('`'+p+'`' in text for p in r['profiles'])

@pytest.mark.parametrize('name', NAMES)
def test_extension_native_generation(name, tmp_path):
    doc, mod, build = extension_documents()[name]
    source_pin = hashlib.sha256(SOURCE.read_bytes()).digest()
    doc_pin = fm.canonical_bytes(doc)
    result = build(doc, SOURCE)
    candidate, catalog = result if isinstance(result, tuple) else (result, None)
    output = candidate.write(tmp_path / (name+'.pdb'))
    (tmp_path / (name+'.json')).write_bytes(doc_pin)
    assert output.stat().st_size > 0
    if name.startswith('ipi'):
        pre = im.preflight(doc, SOURCE)
        assert pre['item_count'] == len(doc['items'])
        if name == 'ipi_v2':
            assert pre['held_count'] == 1
        if name == 'ipi_v3':
            assert pre['items']['Main']['owner_forward']
    if name == 'parameters':
        assert pn.preflight(doc, SOURCE)['parameter_name_count'] == 1
    if name.startswith('data'):
        preflight = dm.preflight_scope_v2 if name=='data_v2' else dm.preflight
        assert len(preflight(doc, SOURCE)['rows']) == 1
        assert candidate.report['data_counts']['named_only_storage'] == 1
    if name == 'typed':
        assert catalog['counts']['companion_typed_storage'] == 1
        assert catalog['counts']['native_typed_storage_for_companion'] == 0
        assert ta.verify_saved(doc, SOURCE, output, catalog)['counts']['companion_typed_storage'] == 1
    if name == 'combined':
        assert cb.verify_saved(doc, SOURCE, output, catalog)['counts']['companion_typed_storage'] == 1
    assert fm.canonical_bytes(doc)==doc_pin
    assert hashlib.sha256(SOURCE.read_bytes()).digest()==source_pin
    with pytest.raises(PdbError):
        build({**doc, 'profile':'unregistered'}, SOURCE)
    with pytest.raises(PdbError):
        build({**doc, 'manifest':{'payload_sha256':'0'*64}}, SOURCE)

@pytest.mark.parametrize('name,mutation,match', [
    ('ipi_v1', lambda d: d['items'].pop(), 'ITEM_COVERAGE_MISMATCH'),
    ('ipi_v2', lambda d: d['holds'].clear(), 'ITEM_COVERAGE_MISMATCH'),
    ('ipi_v3', lambda d: d.update(forward_static_policy='unsupported'), 'FORWARD_STATIC_POLICY_UNSUPPORTED'),
    ('parameters', lambda d: d['functions'][0]['names'][0].update(location='stack'), 'UNSUPPORTED_LOCATION_EVIDENCE'),
    ('data_v1', lambda d: d['data_symbols'][0].update(linkage='unknown',module_id=None), 'LINKAGE_OR_MODULE|INVALID_STRING'),
    ('data_v2', lambda d: d['data_symbols'][0].update(type={'builtin':'uint64'}), 'UNKNOWN_LINKAGE_TYPED'),
    ('abi', lambda d: d['functions'][0].update(row_sha256='0'*64), 'ROW_PIN_DRIFT'),
    ('typed', lambda d: d['assertions'][0].update(type={'builtin':'uint32'}), 'EXTENT_MISMATCH'),
    ('combined', lambda d: d['abi'].update(manifest={'payload_sha256':'0'*64}), 'MANIFEST_DRIFT'),
])
def test_semantic_rejection(name, mutation, match):
    doc, mod, build = extension_documents()[name]
    p = payload(doc)
    mutation(p)
    with pytest.raises(PdbError, match=match):
        build(mod.stamp(p), SOURCE)

def test_x86_parameter_document(tmp_path):
    inputs = compile_x86(tmp_path)
    if inputs is None:
        pytest.skip('optional clang-cl and lld-link needed for compiler witness')
    dll, graph, symbols = inputs
    rows = [{k:v for k,v in r.items() if k not in ('address','source_evidence_only')} for r in symbols.report['source_functions']]
    text = (tmp_path/'doc32.cpp').read_text()
    doc = {'schema':xn.SCHEMA, 'sources':[{'id':'cpp','text':text,'sha256':hashlib.sha256(text.encode()).hexdigest()}],
           'functions':[{'function_id':'add_one','source_id':'cpp','declaration':'unsigned int __cdecl add_one(unsigned int x)',
                         'names':[{'index':0,'name':'x','location':None,'evidence':['compiler declaration']}],
                         'evidence':['compiler declaration']}]}
    assert xn.preflight(doc,rows,graph)['qualified_names']=={'add_one':[{'index':0,'name':'x'}]}
    plan=xs.build(dll,graph,expected_pe_sha256=hashlib.sha256(dll.read_bytes()).hexdigest(),functions=rows,parameter_document=doc)
    c=xw.build(dll,graph,plan)
    assert c.report['parameter_name_count']==1
    c.write(tmp_path/'x86_parameters.pdb')
    (tmp_path/'x86_parameters.json').write_bytes(fm.canonical_bytes(doc))
    bad=copy.deepcopy(doc);bad['functions'][0]['names'][0]['location']='register'
    with pytest.raises(PdbError,match='REGISTER_STACK_LOCATION_UNSUPPORTED'):
        xn.preflight(bad,rows,graph)
