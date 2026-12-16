"""Read-only PDB and MSF examples. Run from the repository root.
The executable is never run; the original fixture is hash-checked.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import json
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, pdb as pdb_module
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.msf import MSF
from workbench.pdb import PDB
from workbench.symbols import SymbolIndex
from workbench.util import file_sha256


def expect_error(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError')

def inspection_fragments():
    text = (REPO / 'doc/api/PDB.md').read_text(encoding='utf-8')
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    generation = json.loads((REPO / "doc/api/example_sets/pdb_diagnostics_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_planning_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_completion_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_specialized_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_resize_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_association_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_fixture_examples.json").read_text())
    generation += json.loads((REPO / "doc/api/example_sets/pdb_final_examples.json").read_text())
    for name, body in zip(parts[1::2], parts[2::2]):
        if name in generation or name in ('ctx.pdb.create', 'ctx.pdb.edit') or name.startswith(('workbench.pdb_builder.', 'workbench.pdb_editor.')):
            continue
        fragments = re.findall(r'```python\n(.*?)\n```', body, re.S)
        assert len(fragments) == 1, name
        yield name, fragments[0]

def main(check_snippets=None):
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pin = file_sha256(source)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with Archive(bundle(root / 'input.zip', [source])) as archive, PDB(source) as db:
            ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
            index = SymbolIndex(db.publics())
            snapshot, summary = db.reference_graph_tpi()
            assert db.type_count() == 12
            values = {**globals(), **locals()}
            if check_snippets is None:
                count = 0
                for name, snippet in inspection_fragments():
                    exec(compile(snippet, name, 'exec'), dict(values))
                    count += 1
                print(f'{count} PDB inspection documentation fragments passed')
            else:
                check_snippets(values)
    assert file_sha256(source) == pin
    print('PDB inspection API reference examples passed')


if __name__ == '__main__':
    main()
