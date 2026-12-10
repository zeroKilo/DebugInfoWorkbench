"""Documentation inventory gates: static generation and real Python bindings.

These checks cover signatures and declared scope, not semantic documentation
or validation of all producer-specific operations.
"""
import ast
import importlib
import inspect
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / 'doc/api/inventory.json'
TASK_CLASSES = {
    'ctx': 'Context', 'ctx.files': 'Files', 'ctx.emit': 'Emitter',
    'ctx.report': 'Report', 'ctx.progress': 'Progress', 'ctx.cache': 'Cache',
    'ctx.elf': 'ELFService', 'ctx.pdb': 'PDBService', 'ctx.pe': 'PEService',
    'ctx.db': 'DatabaseService', 'ctx.journal': 'JournalService',
}


def entries():
    return json.loads(INVENTORY.read_text(encoding='utf-8'))['entries']

def test_inventory_and_navigation_match_source():
    result = subprocess.run([sys.executable, str(ROOT / 'tools/build_api_inventory.py'), '--check'],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr

def test_task_services_have_no_unlisted_public_methods():
    from workbench import context
    expected = {f'{prefix}.{name}' for prefix, cls in TASK_CLASSES.items()
                for name, value in vars(getattr(context, cls)).items()
                if not name.startswith('_') and inspect.isfunction(value)}
    actual = {row['api'] for row in entries() if row['surface'] == 'task'}
    assert expected == actual
    row = next(row for row in entries() if row['api'] == 'ctx.inspect_cooked_blueprint_calls')
    assert row['status'] == 'unavailable'
    assert next(row for row in entries() if row['api'] == 'ctx.pdb.integrate_fixture_catalog')['status'] == 'fixture-limited'

def _resolve(name):
    if name.startswith('ctx.'):
        prefix, member = name.rsplit('.', 1)
        return getattr(getattr(importlib.import_module('workbench.context'), TASK_CLASSES[prefix]), member)
    pieces = name.split('.')
    # All selected public direct imports are in workbench or its immediate modules.
    if len(pieces) == 2:
        return getattr(importlib.import_module(pieces[0]), pieces[1])
    obj = importlib.import_module('.'.join(pieces[:2]))
    for member in pieces[2:]:
        obj = getattr(obj, member)
    return obj

def _shape(signature):
    node = ast.parse('def f' + signature + ': pass').body[0].args
    result = []
    positional = node.posonlyargs + node.args
    first_default = len(positional) - len(node.defaults)
    for i, arg in enumerate(positional):
        result.append((arg.arg, 'POSITIONAL_ONLY' if i < len(node.posonlyargs) else 'POSITIONAL_OR_KEYWORD', i >= first_default))
    if node.vararg:
        result.append((node.vararg.arg, 'VAR_POSITIONAL', False))
    result.extend((arg.arg, 'KEYWORD_ONLY', default is not None) for arg, default in zip(node.kwonlyargs, node.kw_defaults))
    if node.kwarg:
        result.append((node.kwarg.arg, 'VAR_KEYWORD', False))
    return result

def test_inventory_names_and_parameter_shapes_resolve_in_python():
    rows = entries()
    assert len({row['api'] for row in rows}) == len(rows)
    for row in rows:
        obj = _resolve(row['api'])
        if row['kind'] == 'property':
            assert not callable(obj), row['api']
            continue
        assert callable(obj), row['api']
        if row['signature'] is None:
            # Implicit/dataclass/inherited constructors are described separately.
            assert row['kind'] == 'class', row['api']
            continue
        params = list(inspect.signature(obj).parameters.values())
        if row['kind'] == 'method' and params and params[0].name in ('self', 'cls'):
            params.pop(0)
        actual = [(p.name, p.kind.name, p.default is not inspect.Parameter.empty) for p in params]
        assert actual == _shape(row['signature']), row['api']

def test_inherited_and_reexported_names_are_present():
    rows = {r['api']: r for r in entries()}
    for name in ('workbench.pe.PE.read_rva', 'workbench.pe.compare_images',
                 'workbench.elf_recovered_symbols.load_document',
                 'workbench.fresh_x86_types.X86FreshTypeGraph.reserve', 'workbench.Context'):
        row = rows[name]
        assert row['alias_of'] == row['implementation']
        assert (ROOT / row['source']).is_file()
    assert rows['workbench.codeview.Public']['declared_fields'][2]['name'] == 'segment'

def test_signature_inventory_detects_new_task_method_and_changed_default(tmp_path):
    import shutil
    from tools.build_api_inventory import inventory, rendered
    shutil.copytree(ROOT / 'workbench', tmp_path / 'workbench',
                    ignore=shutil.ignore_patterns('__pycache__'))
    before, _ = inventory(tmp_path)
    path = tmp_path / 'workbench/context.py'
    original = path.read_text(encoding='utf-8')
    modified = original.replace('    def set_mode(self,mode):',
                                '    def documentation_test_only(self, *, count=1):\n        return count\n    def set_mode(self,mode=\'standard\'):')
    assert modified != original
    path.write_text(modified, encoding='utf-8')
    after, _ = inventory(tmp_path)
    a = {e['api']: e for e in after['entries']}
    b = {e['api']: e for e in before['entries']}
    assert 'ctx.documentation_test_only' not in b
    assert a['ctx.documentation_test_only']['signature'] == '(*, count=1)'
    assert a['ctx.set_mode']['signature'] != b['ctx.set_mode']['signature']
    assert rendered(before) != rendered(after)
