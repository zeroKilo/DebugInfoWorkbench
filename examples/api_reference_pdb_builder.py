"""Runnable fragments for the unified public model (synthetic declarations)."""
import re
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.pdb_builder import PDBBuilder

FIX = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.exe'

def fragments():
    page = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    parts = re.split(r'^## `([^`]+)`\s*$', page, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name == 'ctx.pdb.create' or name.startswith('workbench.pdb_builder.'):
            yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def main():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        archive_path = write_zip(root/'source.zip', {'minimal.exe': FIX})
        with Archive(archive_path) as archive:
            ctx = Context(archive, root/'inputs', root/'outputs', root/'cache')
            for name, snippet in fragments():
                pdb = ctx.pdb.create('minimal.exe')
                forward = dict(id='Demo', name='Demo', kind='struct', decision='EMIT_TRUE_EMPTY_FORWARD', evidence=['synthetic identity'])
                complete = dict(forward, decision='RETAIN_COMPLETE', size=4,
                                fields=[dict(name='value', offset=0, type={'builtin':'uint32'})],
                                evidence=['synthetic identity','synthetic layout'])
                change = dict(family='types', id='Demo', previous_sha256=None, replacement=complete)
                rows = json.loads((FIX.parent.parent/'unified_pdb_extensions.json').read_text())['cases']['combined']['collections']
                combined_metadata = pdb.fragment(**rows)
                exec(compile(snippet, name, 'exec'), dict(globals(), **locals()))
    print('Unified PDB builder reference examples passed')

if __name__ == '__main__':
    main()
