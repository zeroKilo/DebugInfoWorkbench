"""Synthetic forward completion and append-only dependency examples.
The bundled compiler fixture is unchanged; all candidates are disposable.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, editing
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.util import file_sha256


def completion_fragments():
    text = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    names = json.loads((REPO / 'doc/api/behavior/pdb_completion_examples.json').read_text())
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name in names:
            snippets = re.findall(r'```python\n(.*?)\n```', body, re.S)
            assert len(snippets) == 1, name
            yield name, snippets[0]

def expect_pdb_error(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError')

def main(check_snippets=None, witness_dir=None):
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pin = file_sha256(source)
    with TemporaryDirectory() as temp, PDB(source) as db:
        root = Path(temp)
        editor = editing.Editor(source)
        udt_index = editor.add_forward('DocForward')
        enum_index = editor.add_enum_forward('DocState', underlying='int32')
        forwards = root / 'forwards.pdb'
        assert editor.save(forwards)['passed']
        forward_pin = file_sha256(forwards)
        udt_args = dict(name='DocForward', type_index=udt_index, size=4,
                        fields=[editing.Field('value', 'uint32', 0)])
        enum_args = dict(name='DocState', type_index=enum_index, underlying='int32',
                         enumerators=[('Idle', 0), ('Ready', 1)],
                         evidence={'source': 'Synthetic documentation declaration',
                                   'enumerators': 'Synthetic documentation values'})
        structures = [dict(name=n, kind='struct', size=16,
                           fields=[dict(name='value', type='uint64', offset=0),
                                   dict(name='other', type={'pointer_to': o}, offset=8)],
                           evidence=['Synthetic documentation layout'])
                      for n, o in [('DocA', 'DocB'), ('DocB', 'DocA')]]
        udt_candidate = root / 'udt.pdb'
        enum_candidate = root / 'enum.pdb'
        batch_candidate = root / 'batch.pdb'
        with PDB(forwards) as forward_db:
            assert forward_db.integrate_forward_completion(udt_candidate,
                expected_source_sha256=forward_pin, **udt_args)['completed_type_index'] == udt_index
            assert forward_db.integrate_enum_forward_completion(enum_candidate,
                expected_source_sha256=forward_pin, **enum_args)['completed_type_index'] == enum_index
            batch_report = db.integrate_dependency_batch(batch_candidate,
                expected_source_sha256=pin, structures=structures)
            expect_pdb_error(lambda: forward_db.compare_candidate_enum_forward_completion(
                enum_candidate, type_index=enum_index, enumerators=[('Idle', 0), ('Ready', 2)]))
            stale = root / 'stale.pdb'
            expect_pdb_error(lambda: forward_db.integrate_forward_completion(stale,
                expected_source_sha256='0'*64, **udt_args))
            assert not stale.exists()
            expect_pdb_error(lambda: db.compare_candidate_dependency_batch(batch_candidate,
                structures=structures, expected_indices={}, expected_pointers={}))
            paths = [source, forwards, udt_candidate, enum_candidate, batch_candidate]
            hashes = {p: file_sha256(p) for p in paths}
            with Archive(bundle(root / 'input.zip', paths)) as archive:
                ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
                values = dict(globals(), **locals())
                if check_snippets is None:
                    count = 0
                    for name, snippet in completion_fragments():
                        exec(compile(snippet, name, 'exec'), dict(values))
                        count += 1
                    print(f'{count} PDB completion documentation fragments passed')
                else:
                    check_snippets(values)
                for name in ('udt', 'enum', 'batch'):
                    direct = root / f'direct-{name}.pdb'
                    task = root / 'output' / f'task-{name}.pdb'
                    original = root / f'{name}.pdb'
                    assert file_sha256(direct) == file_sha256(task) == file_sha256(original)
            assert all(file_sha256(p) == h for p, h in hashes.items())
            if witness_dir is not None:
                witness_dir = Path(witness_dir)
                witness_dir.mkdir(parents=True, exist_ok=True)
                for path in paths[1:]:
                    (witness_dir / path.name).write_bytes(path.read_bytes())
    assert file_sha256(source) == pin
    print('PDB completion and dependency API reference examples passed')


if __name__ == '__main__':
    main()
