"""Raw MSF and synthetic typed table editing examples."""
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
from workbench import Context, editing
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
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
                assert count == 6
            else:
                check_snippets(values)
        assert file_sha256(root / 'vmt-direct.pdb') == file_sha256(root / 'output/vmt-task.pdb') == file_sha256(vmt_candidate)
        assert file_sha256(staged) == pin and file_sha256(raw_path) == raw_pin
        paths = [staged, vmt_candidate, root / 'vmt-direct.pdb', root / 'output/vmt-task.pdb']
        if witness_dir is not None:
            witness_dir = Path(witness_dir)
            witness_dir.mkdir(parents=True, exist_ok=True)
            for path in paths:
                shutil.copyfile(path, witness_dir / path.name)
        print('6 PDB final fragments passed')
    assert file_sha256(source) == original_pin


if __name__ == '__main__':
    main(witness_dir=sys.argv[1] if len(sys.argv)>1 else None)
