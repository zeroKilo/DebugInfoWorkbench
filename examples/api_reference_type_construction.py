"""Synthetic type construction and temporary candidate editing.

Run from the repository root: python examples/api_reference_type_construction.py
The declarations and proof strings are synthetic, not assertions about the
bundled PDB. No fixture is overwritten. A raw TPI stream is not a PDB file.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import struct
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import editing, codeview, procedures
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.types import TypeIndex
from workbench.util import file_sha256


def expect_error(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError for held input')

def construction_fragments():
    text = (REPO / 'doc/api/behavior/Types.md').read_text(encoding='utf-8')
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name.startswith('workbench.editing.'):
            snippets = re.findall(r'```python\n(.*?)\n```', body, re.S)
            assert len(snippets) == 1, name
            yield name, snippets[0]

def main(check_snippets=None):
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pin = file_sha256(source)
    proof = ['synthetic tutorial declaration (not target evidence)']
    # A supported append to a disposable candidate, not an original-PDB update.
    ed = editing.edit(source)
    index = ed.add_structure('TutorialValue', 4, [editing.Field('value', 'int32', 0)])
    with TemporaryDirectory() as d:
        candidate = Path(d) / 'candidate.pdb'
        report = ed.save(candidate)
        assert report['passed']
        with PDB(candidate) as db:
            assert TypeIndex.from_pdb(db).find('TutorialValue')[0].index == index
    if check_snippets is None:
        values = {**globals(), **locals()}
        count = 0
        for name, snippet in construction_fragments():
            exec(compile(snippet, name, 'exec'), dict(values))
            count += 1
        print(f'{count} construction/editing documentation fragments passed')
    else:
        check_snippets({**globals(), **locals()})
    assert file_sha256(source) == pin
    print('Type construction API reference examples passed')


if __name__ == '__main__':
    main()
