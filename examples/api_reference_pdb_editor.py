"""Run each canonical existing-PDB API example with fresh synthetic metadata."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.pdb_editor import PDBEditor
from workbench.util import file_sha256

FIX = ROOT / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
DECL = dict(kind='structure', name='EditExample', size=4, alignment=4,
            members=[dict(name='value', type_index=0x75, offset=0)],
            evidence=dict(declaration='Synthetic example declaration', layout='Synthetic contiguous four-byte layout'))

def fragments():
    parts = re.split(r'^## `([^`]+)`\s*$', (ROOT/'doc/api/PDB.md').read_text(), flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name == 'ctx.pdb.edit' or name.startswith('workbench.pdb_editor.'):
            yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def main():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with Archive(write_zip(root/'input.zip', {'minimal.pdb': FIX})) as archive:
            for i, (name, snippet) in enumerate(fragments()):
                ctx = Context(archive, root/'inputs', root/f'out{i}', root/'cache')
                editor = ctx.pdb.edit('minimal.pdb')
                decl = DECL
                exec(compile(snippet, name, 'exec'), dict(globals(), **locals()))
    print('Canonical PDB editor reference examples passed')

if __name__ == '__main__':
    main()
