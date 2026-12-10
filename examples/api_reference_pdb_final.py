"""Raw MSF, synthetic typed table and optional native i386 fixture examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, editing, fresh_metadata, fresh_x86_symbols, module_symbols
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.fresh_x86_pdb import build as x86_build
from workbench.fresh_x86_types import X86FreshTypeGraph
from workbench.msf import MSF, StreamSource, clone_with_replacements, rebuild
from workbench.pdb import PDB
from workbench.pe import PE
from workbench.util import file_sha256


def reject(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError')

def fragments():
    text = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    names = json.loads((REPO / 'doc/api/behavior/pdb_final_examples.json').read_text())
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name in names:
            yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def compile_x86(root):
    clang, lld = shutil.which('clang-cl'), shutil.which('lld-link')
    if not clang or not lld:
        return None
    cpp, obj, dll, pdb = [root / ('doc32.' + ext) for ext in ('cpp', 'obj', 'dll', 'pdb')]
    cpp.write_text('extern "C" __declspec(dllexport) unsigned int __cdecl add_one(unsigned int x) { return x + 1; }\n')
    subprocess.run([clang, '-target', 'i686-pc-windows-msvc', '/nologo', '/Z7', '/Od', '/c', str(cpp), '/Fo'+str(obj)], check=True, capture_output=True)
    subprocess.run([lld, '/dll', '/noentry', '/nodefaultlib', '/debug', '/out:'+str(dll), '/pdb:'+str(pdb), str(obj)], check=True, capture_output=True)
    pe = PE(dll)
    identity = fresh_metadata.pe_identity(dll, allow_x86=True)
    with PDB(pdb) as db:
        assert identity['rsds']['guid_bytes'] == db.info()['guid_bytes']
        assert identity['rsds']['age'] == db.info()['age']
        ref, = [r for r in module_symbols.references(db) if r.name == 'add_one']
        public, = [p for p in db.publics() if (p.segment, p.offset) == (ref.section, ref.offset)]
        rva = pe.sections[ref.section-1]['rva'] + ref.offset
        start = pe.rva_to_offset(rva)
        raw = dll.read_bytes()[start:start+ref.length]
        assert len(raw) == ref.length
    graph = X86FreshTypeGraph()
    signature = graph.procedure('uint32', ('uint32',), evidence=['synthetic add_one declaration'])
    rows = [dict(id='add_one', name=ref.name, public_name=public.name, rva=rva, length=ref.length,
                 code_sha256=hashlib.sha256(raw).hexdigest(), signature_index=signature,
                 evidence=['compiler PDB sha256:'+file_sha256(pdb)])]
    symbols = fresh_x86_symbols.build(dll, graph, expected_pe_sha256=file_sha256(dll), functions=rows, module_name='doc32.obj')
    return dll, graph, symbols

def main(check_snippets=None, witness_dir=None):
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pe64 = source.with_suffix('.exe')
    original_pin = file_sha256(source)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        raw_path = rebuild([None, b'', b'abcdef'], root / 'raw-source.msf', 512)
        raw_pin = file_sha256(raw_path)
        # Failure must not replace an existing destination.
        occupied = root / 'occupied.msf'
        occupied.write_bytes(b'keep')
        reject(lambda: rebuild([StreamSource(2, lambda: iter([b'x']))], occupied))
        assert occupied.read_bytes() == b'keep'
        reject(lambda: clone_with_replacements(raw_path, raw_path))
        reject(lambda: clone_with_replacements(raw_path, root / 'invalid.msf', {3: b'bad'}))
        editor = editing.Editor(source)
        owner = editor.add_structure('DocOwner', 4, [editing.Field('Value', 'uint32', 0)])
        sig1 = editor.add_procedure_type('void', ('uint32',), owner=owner, evidence=['synthetic declaration'])
        sig2 = editor.add_procedure_type('uint32', (), owner=owner, this_const=True, evidence=['synthetic declaration'])
        staged = root / 'vmt-source.pdb'
        assert editor.save(staged)['passed']
        pin = file_sha256(staged)
        tables = [dict(name='DocTable', owner_index=owner, owner_name='DocOwner', slots=[
            dict(name='First', offset=0, signature_index=sig1), dict(name='Second', offset=8, signature_index=sig2)],
            evidence=dict(declaration='synthetic table declaration', layout='two consecutive 8-byte pointers',
                          slot_order='synthetic First then Second', owner_identity='synthetic DocOwner index'))]
        vmt_candidate = root / 'vmt-candidate.pdb'
        x86_inputs = compile_x86(root)
        with PDB(staged) as db, Archive(bundle(root / 'input.zip', [staged])) as archive:
            ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
            result = db.integrate_typed_vmt_batch(vmt_candidate, expected_source_sha256=pin, tables=tables)
            indices = [r['index'] for r in result['tables']]
            assert result['changed_logical_streams'] == [2, 9]
            reject(lambda: db.integrate_typed_vmt_batch(root / 'reject.pdb', expected_source_sha256='0'*64, tables=tables))
            reject(lambda: db.compare_candidate_typed_vmt_batch(vmt_candidate, tables=tables, expected_indices=[indices[0]+1]))
            assert not (root / 'reject.pdb').exists()
            values = dict(globals(), **locals())
            if check_snippets is None:
                count = 0
                for name, snippet in fragments():
                    exec(compile(snippet, name, 'exec'), dict(values))
                    count += 1
                assert count == 7
            else:
                check_snippets(values)
        assert file_sha256(root / 'vmt-direct.pdb') == file_sha256(root / 'output/vmt-task.pdb') == file_sha256(vmt_candidate)
        assert file_sha256(staged) == pin and file_sha256(raw_path) == raw_pin
        paths = [staged, vmt_candidate, root / 'vmt-direct.pdb', root / 'output/vmt-task.pdb']
        if x86_inputs is not None:
            dll, graph, symbols = x86_inputs
            before = file_sha256(dll)
            repeat = x86_build(dll, graph, symbols)
            repeat.write(root / 'repeat-x86.pdb')
            assert file_sha256(root / 'repeat-x86.pdb') == file_sha256(root / 'fresh-x86.pdb')
            reject(lambda: repeat.write(root / 'fresh-x86.pdb'))
            assert file_sha256(dll) == before
            paths += [root / 'doc32.pdb', root / 'fresh-x86.pdb', root / 'doc32.dll', root / 'doc32.cpp']
        if witness_dir is not None:
            witness_dir = Path(witness_dir)
            witness_dir.mkdir(parents=True, exist_ok=True)
            for path in paths:
                shutil.copyfile(path, witness_dir / path.name)
        print('7 PDB final fragments passed; x86 compiler positive:', x86_inputs is not None)
    assert file_sha256(source) == original_pin


if __name__ == '__main__':
    main(witness_dir=sys.argv[1] if len(sys.argv)>1 else None)
