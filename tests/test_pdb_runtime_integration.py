"""U06A: the relocated runtime needs no migration tool or historical builder."""
import ast
from pathlib import Path
import subprocess
import sys



def test_runtime_has_no_direct_legacy_fresh_or_development_imports():
    root = Path(__file__).resolve().parents[1] / 'workbench/_pdb_model'
    for path in root.glob('*.py'):
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or '', *(a.name for a in node.names)]
            else:
                continue
            assert not any('dev.pdb_unification' in n or any(part.startswith('fresh_') for part in n.split('.')) for n in names), (path, names)

def test_public_generation_without_legacy_imports(tmp_path):
    root = Path(__file__).resolve().parents[1]
    script = r"""
import importlib.abc
import json
from pathlib import Path
import sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'workbench.fresh' or fullname.startswith('workbench.fresh_') or fullname.startswith('dev.pdb_unification'):
            raise AssertionError('Historical import: '+fullname)
sys.meta_path.insert(0, Block())
from workbench.archive import Archive, write_zip
from workbench.context import Context
root = Path.cwd()
work = Path(sys.argv[1])
fix = root/'tests/fixtures'
base = json.loads((fix/'unified_pdb_base.json').read_text())
exts = json.loads((fix/'unified_pdb_extensions.json').read_text())['cases']
cases = [(fix/'minimal_pe_pdb/minimal.exe',base['cases']['base']['collections'])]
cases += [(fix/exts[name]['source'],exts[name]['collections']) for name in ('combined','x86_rich')]
for i,(source,rows) in enumerate(cases):
    with Archive(write_zip(work/f'input-{i}.zip', {'image.exe':source})) as archive:
        ctx=Context(archive,work/f'stage-{i}',work/f'output-{i}',work/f'cache-{i}')
        model=ctx.pdb.create('image.exe')
        model.add_metadata(model.fragment(**rows))
        assert model.validate()['ready_for_allocation_research']
        result=model.save('unified.pdb')
        assert result['status']=='NATIVE_CANDIDATE_SAVED_INTERNAL_READBACK'
        if 'companion' in result:
            assert model.verify_companion('unified.pdb', result['companion'])['status']=='COMPANION_SAVED_READBACK_CHECKED'
assert not any(n=='workbench.fresh' or n.startswith('workbench.fresh_') for n in sys.modules)
"""
    run = subprocess.run([sys.executable,'-c',script,str(tmp_path)],cwd=root,capture_output=True,text=True,timeout=60)
    assert run.returncode==0,run.stdout+run.stderr

def test_retired_task_entrypoints_absent():
    from workbench.context import PDBService
    retired = ('preflight_fresh_metadata','preflight_fresh_ipi','build_fresh_type_plan',
               'build_fresh_pdb_g3','build_fresh_pdb_ipi','build_fresh_pdb_parameters')
    assert all(not hasattr(PDBService,name) for name in retired)

def test_no_retired_modules_or_schema_ladder():
    import json
    import importlib.util
    root = Path(__file__).resolve().parents[1]
    assert not list((root/'workbench').glob('fresh*.py'))
    for module in ('fresh', 'fresh_metadata', 'fresh_pdb_g3', 'fresh_pdb_ipi',
                   'fresh_x86_pdb', 'fresh_combined_abi'):
        assert importlib.util.find_spec('workbench.'+module) is None
    rows = json.loads((root/'doc/schemas/inventory.json').read_text())['schemas']
    assert [r['schema'] for r in rows if r['role']=='input' and r['group'].startswith('PDB')]==['workbench.pdb.metadata.v1']
