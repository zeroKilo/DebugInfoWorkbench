"""Fresh x64 PDB documentation examples, using only bundled inputs.

These demonstrate bounded construction, not recovery of original producer streams.
The initialization bytes receive a deliberately reconstructed label, not a claim
of original linkage or a source-level global variable.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import copy
import hashlib
import json
import re
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, fresh_metadata as fm, fresh_ipi_metadata as im
from workbench import fresh_type_plan as tp, fresh_ipi_plan as ip
from workbench import fresh_pdb_g3 as g3, fresh_pdb_ipi as iw
from workbench import fresh_parameter_names as pn, fresh_pdb_parameters as pw
from workbench import fresh_abi_metadata as abi, fresh_data_metadata as dm
from workbench import fresh_pdb_data as dw, fresh_typed_address as ta
from workbench import fresh_combined_abi as cb
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pe import PE
from workbench.util import file_sha256

FIX = REPO / 'tests/fixtures/minimal_pe_pdb'


def payload(doc):
    return {k: v for k, v in copy.deepcopy(doc).items() if k != 'manifest'}

def expect_error(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError')

def documents():
    """Use fixture source, recorded layout and actual native procedure locations."""
    legacy = fm.load_document(FIX / 'fresh_metadata_v1.json')
    base = payload(legacy)
    base.update(schema=fm.SCHEMA_CAPACITY, profile=fm.PROFILE_CAPACITY)
    base['types'][0]['fields'] = [
        {'name': 'value', 'offset': 0, 'type': {'builtin': 'uint32'}},
        {'name': 'state', 'offset': 4, 'type': {'identity': 'State'}},
        {'name': 'reserved', 'offset': 5, 'type': {'array': {'builtin': 'uint8'}, 'count': 3}},
    ]
    with PDB(FIX / 'minimal.pdb') as db:
        proc = {p.name: p for p in db.procedure_references()}['evaluate']
        public = next(p for p in db.publics() if p.name.startswith('?evaluate@@'))
    pe = PE(FIX / 'minimal.exe')
    rva = pe.sections[proc.section - 1]['rva'] + proc.offset
    argument = {'reference': {'modifier': {'identity': 'Record'}, 'const': True}}
    base['functions'].append({'id': 'Evaluate', 'name': 'evaluate', 'rva': rva,
        'length': proc.length, 'module_id': 'mod', 'return_type': {'builtin': 'uint32'},
        'parameters': [argument], 'evidence': ['bundled C++ declaration and native procedure record']})
    base['publics'][0].pop('kind')
    base['publics'][0]['flags'] = 2
    base['publics'].append({'id': 'PublicEvaluate', 'name': public.name, 'flags': public.flags,
        'rva': rva, 'function_id': 'Evaluate', 'evidence': ['native public record and address']})
    base = fm.stamp(base)
    ipi = im.stamp({'schema': im.SCHEMA, 'profile': im.PROFILE, 'metadata': base,
        'items': [{'function_id': f['id'], 'kind': 'free', 'name': f['name'], 'scope': None,
                   'owner_identity': None, 'public_ids': [p['id'] for p in base['publics'] if p['function_id'] == f['id']],
                   'evidence': ['bundled C++ source and native records']} for f in base['functions']]})
    source = (FIX / 'minimal.cpp').read_text(encoding='utf-8')
    params = pn.stamp({'schema': pn.SCHEMA, 'profile': pn.PROFILE, 'metadata': ipi,
        'sources': [{'id': 'fixture', 'text': source, 'sha256': hashlib.sha256(source.encode()).hexdigest()}],
        'functions': [{'function_id': 'Evaluate', 'rva': rva, 'source_id': 'fixture',
            'declaration': 'unsigned int evaluate(const ExampleRecord& record)', 'source_argument_count': 1,
            'names': [{'index': 0, 'name': 'record', 'parameter_type': argument, 'location': None,
                       'evidence': ['exact fixture declaration']}], 'evidence': ['fixture source']}]})
    # Ordinary free-function option zero; no invented constructor/aggregate ABI.
    fn = base['functions'][0]
    h = hashlib.sha256(fm.canonical_bytes(fn)).hexdigest()
    abi_doc = abi.stamp({'schema': abi.SCHEMA, 'profile': abi.PROFILE, 'ipi': ipi,
        'functions': [{'id': fn['id'], 'row_sha256': h, 'function_options': 0,
            'observations': [{'reference': 'ordinary main signature in bundled native PDB',
                              'observed_value': 0, 'row_sha256': h}]}], 'types': []})
    empty_data = dm.stamp({'schema': dm.SCHEMA, 'profile': dm.PROFILE, 'metadata': params,
        'sections': [], 'data_symbols': [], 'static_members': [], 'callable_types': []})
    # Native main at RVA 0x102c reads eight initialization bytes at RVA 0x2000.
    # The source-level object is stack-local; this is a label for its constant bytes.
    assert pe.read_rva(0x102c, 7)['data'] == bytes.fromhex('488b05cd0f0000')
    assert pe.read_rva(0x2000, 8)['data'] == bytes.fromhex('0500000003000000')
    data_row = {'id': 'InitBytes', 'storage_id': 'init_bytes', 'name': 'example_initialization_bytes',
        'rva': 0x2000, 'extent': 8, 'type': None, 'linkage': 'unknown',
        'scope': {'kind': 'global', 'name': None}, 'module_id': None,
        'evidence': ['fixture main RIP-relative load at RVA 0x102c, eight bytes; reconstructed label'], 'alias_of': None}
    scope_data = dm.stamp({**payload(empty_data), 'schema': dm.SCHEMA_SCOPE_V2,
        'profile': dm.PROFILE_SCOPE_V2, 'sections': [{'segment': 2, 'evidence': ['fixture .rdata section']}],
        'data_symbols': [data_row]})
    typed = ta.stamp({'schema': ta.SCHEMA, 'profile': ta.PROFILE, 'data': scope_data,
        'assertions': [{'id': 'InitBytes', 'row_sha256': hashlib.sha256(fm.canonical_bytes(data_row)).hexdigest(),
                        'identity_kind': 'reconstructed', 'type': {'array': {'builtin': 'uint8'}, 'count': 8},
                        'evidence': ['eight-byte load and exact raw bytes; byte-array description only']}]})
    combined = cb.stamp({'schema': cb.SCHEMA, 'profile': cb.PROFILE, 'abi': abi_doc, 'typed_address': typed})
    return legacy, base, ipi, params, abi_doc, empty_data, scope_data, typed, combined

def generation_fragments():
    page = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    parts = re.split(r'^## `([^`]+)`\s*$', page, flags=re.M)
    names = json.loads((REPO / 'doc/api/behavior/pdb_generation_examples.json').read_text())
    for name, body in zip(parts[1::2], parts[2::2]):
        if name in names:
            yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def main(check_snippets=None, saved_directory=None):
    pe_path = FIX / 'minimal.exe'
    pin = file_sha256(pe_path)
    pdb_pin = file_sha256(FIX / 'minimal.pdb')
    legacy, base, ipi, params, abi_doc, empty_data, scope_data, typed, combined = documents()
    with TemporaryDirectory() as temp:
        root = Path(temp)
        named = {'legacy': legacy, 'base': base, 'ipi': ipi, 'params': params,
                 'abi': abi_doc, 'data': empty_data, 'scope': scope_data, 'typed': typed, 'combined': combined}
        paths = {}
        for name, doc in named.items():
            paths[name] = root / (name + '.json')
            paths[name].write_bytes(fm.canonical_bytes(doc))
        with Archive(bundle(root / 'input.zip', [pe_path, *paths.values()])) as archive:
            ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
            plan = tp.build(legacy, pe_path)
            item_plan = ip.build(ipi, pe_path, hash_stream_index=13)
            candidate = g3.build(legacy, pe_path)
            data_candidate = dw.build_scope_v2(scope_data, pe_path)
            typed_candidate, catalog = ta.build(typed, pe_path)
            combined_candidate, combined_catalog = cb.build(combined, pe_path)
            data_path = data_candidate.write(root / 'data.pdb')
            typed_path = typed_candidate.write(root / 'typed.pdb')
            combined_path = combined_candidate.write(root / 'combined.pdb')
            assert data_candidate.streams == typed_candidate.streams
            assert catalog['counts']['companion_typed_storage'] == 1
            assert combined_candidate.report['parameter_name_count'] == 1
            assert cb.verify_saved(combined, pe_path, combined_path, combined_catalog)['counts']['companion_typed_storage'] == 1
            values = {**globals(), **locals()}
            if check_snippets is None:
                count = 0
                for name, snippet in generation_fragments():
                    exec(compile(snippet, name, 'exec'), dict(values))
                    count += 1
                print(f'{count} fresh PDB documentation fragments passed')
            else:
                check_snippets(values)
            if saved_directory is not None:
                saved_directory = Path(saved_directory)
                saved_directory.mkdir(exist_ok=True)
                for name, cand in [('basic', candidate), ('modern_base', g3.build(base, pe_path)), ('ipi', iw.build(ipi, pe_path)),
                    ('parameters', pw.build(params, pe_path)), ('abi', abi.build(abi_doc, pe_path)),
                    ('data', data_candidate), ('combined', combined_candidate)]:
                    cand.write(saved_directory / (name + '.pdb'))
    assert file_sha256(pe_path) == pin
    assert file_sha256(FIX / 'minimal.pdb') == pdb_pin
    print('Fresh PDB API reference examples passed')


if __name__ == '__main__':
    main()
