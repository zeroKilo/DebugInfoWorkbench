"""Coverage and executable examples for authored API documentation."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BEHAVIOR = ROOT / 'doc/api/behavior'


def test_behavior_reference_matches_inventory_and_signatures():
    coverage = json.loads((BEHAVIOR / 'coverage.json').read_text(encoding='utf-8'))
    inventory = json.loads((ROOT / 'doc/api/inventory.json').read_text(encoding='utf-8'))
    categories = coverage['categories']
    partial = coverage.get('partial_categories', {})
    assert set(categories) == {row['category'] for row in inventory['entries']}
    assert not partial, 'Complete behavior reference must not omit inventoried entries'
    assert len(coverage['entries']) == len(inventory['entries'])
    assert set(partial) <= set(categories)
    all_rows = [r for r in inventory['entries'] if r['category'] in categories]
    for category, omitted in partial.items():
        names = {r['api'] for r in all_rows if r['category'] == category}
        assert omitted and omitted == sorted(set(omitted))
        assert set(omitted) < names
    rows = [r for r in all_rows if r['api'] not in partial.get(r['category'], ())]
    expected = {r['api']: {k: r[k] for k in ('category', 'signature', 'source', 'implementation')} for r in rows}
    assert coverage['entries'] == expected
    assert set(categories) == {p.stem for p in BEHAVIOR.glob('*.md') if p.stem != 'INDEX'}
    for category in categories:
        text = (BEHAVIOR / (category + '.md')).read_text(encoding='utf-8')
        sections = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
        names = sections[1::2]
        expected_names = [r['api'] for r in rows if r['category'] == category]
        assert names == expected_names
        for name, body in zip(names, sections[2::2]):
            sig = expected[name]['signature'] or ' (record class)'
            assert f'**Signature:** `{name}{sig}`' in body
            for label in ('Inputs', 'Returns', 'Errors and limitations', 'Side effects', 'Example'):
                assert f'**{label}:**' in body, (name, label)
            snippets = re.findall(r'```python\n(.*?)\n```', body, re.S)
            assert len(snippets) == 1, name
            ast.parse(snippets[0], feature_version=(3, 10))

def test_documented_basics_example_runs():
    result = subprocess.run([sys.executable, str(ROOT / 'examples/api_reference_basics.py')],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'API reference examples passed' in result.stdout

def test_documented_formats_example_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_formats.py'))
    counts = {}

    def check_snippets(values):
        for category in ('ELF-DWARF', 'CodeView', 'Utilities'):
            text = (BEHAVIOR / (category + '.md')).read_text(encoding='utf-8')
            snippets = re.findall(r'```python\n(.*?)\n```', text, re.S)
            counts[category] = len(snippets)
            for i, snippet in enumerate(snippets):
                # Repository-authored examples only, not external task scripts.
                exec(compile(snippet, f'{category} example {i+1}', 'exec'), dict(values))

    namespace['main'](check_snippets=check_snippets)
    assert counts == {'ELF-DWARF': 31, 'CodeView': 22, 'Utilities': 11}

def test_documented_type_inspection_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_type_inspection.py'))
    def check_snippets(values):
        text = (BEHAVIOR / 'Types.md').read_text(encoding='utf-8')
        parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
        snippets = [snippet for name, body in zip(parts[1::2], parts[2::2])
                    if not name.startswith(('workbench.editing.', 'workbench.fresh.', 'workbench.fresh_x86_types.'))
                    for snippet in re.findall(r'```python\n(.*?)\n```', body, re.S)]
        assert len(snippets) == 51
        for i, snippet in enumerate(snippets):
            exec(compile(snippet, f'Types example {i+1}', 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_type_construction_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_type_construction.py'))
    def check_snippets(values):
        fragments = list(namespace['construction_fragments']())
        assert len(fragments) == 65
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_inspection_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_inspection.py'))
    def check_snippets(values):
        fragments = list(namespace['inspection_fragments']())
        assert len(fragments) == 48
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_generation_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_generation.py'))
    def check_snippets(values):
        fragments = list(namespace['generation_fragments']())
        assert len(fragments) == 46
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_diagnostics_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_diagnostics.py'))
    def check_snippets(values):
        fragments = list(namespace['diagnostic_fragments']())
        assert len(fragments) == 35
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_planning_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_planning.py'))
    def check_snippets(values):
        fragments = list(namespace['planning_fragments']())
        assert len(fragments) == 20
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_completion_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_completion.py'))
    def check_snippets(values):
        fragments = list(namespace['completion_fragments']())
        assert len(fragments) == 12
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_specialized_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_specialized.py'))
    def check_snippets(values):
        fragments = list(namespace['specialized_fragments']())
        assert len(fragments) == 14
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_resize_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_resize.py'))
    def check_snippets(values):
        fragments = list(namespace['resize_fragments']())
        assert len(fragments) == 28
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_associations_and_all_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_associations.py'))
    def check_snippets(values):
        fragments = list(namespace['fragments']())
        assert len(fragments) == 26
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_fixture_plans_and_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_fixtures.py'))
    def check_snippets(values):
        fragments = list(namespace['fragments']())
        assert len(fragments) == 37
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_pdb_msf_vmt_and_x86_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_pdb_final.py'))
    def check_snippets(values):
        fragments = list(namespace['fragments']())
        assert len(fragments) == 7
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_database_and_research_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_database.py'))
    def check_snippets(values):
        fragments = list(namespace['fragments']())
        assert len(fragments) == 31
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_documented_journal_and_validation_fragments():
    import runpy
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_journal_validation.py'))
    def check_snippets(values):
        fragments = list(namespace['fragments']())
        assert len(fragments) == 20
        for name, snippet in fragments:
            exec(compile(snippet, name, 'exec'), dict(values))
    namespace['main'](check_snippets=check_snippets)

def test_all_task_service_and_pe_markdown_fragments():
    import runpy
    import pytest
    from workbench.errors import WorkbenchError
    namespace = runpy.run_path(str(ROOT / 'examples/api_reference_basics.py'))
    counts = {}

    def check_snippets(values):
        for category in ('Cache', 'Context', 'Files', 'Output', 'PE', 'Progress', 'Reports'):
            text = (BEHAVIOR / (category + '.md')).read_text(encoding='utf-8')
            parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
            counts[category] = len(parts[1::2])
            for name, body in zip(parts[1::2], parts[2::2]):
                snippet, = re.findall(r'```python\n(.*?)\n```', body, re.S)
                if name == 'ctx.inspect_cooked_blueprint_calls':
                    with pytest.raises(WorkbenchError, match='PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE'):
                        exec(compile(snippet, name, 'exec'), dict(values))
                else:
                    exec(compile(snippet, name, 'exec'), dict(values))

    namespace['main'](check_snippets=check_snippets)
    assert counts == {'Cache': 2, 'Context': 9, 'Files': 21, 'Output': 7,
                      'PE': 26, 'Progress': 3, 'Reports': 3}

def test_fragment_selectors_partition_the_inventory():
    import runpy
    from collections import Counter
    def names(category):
        return re.findall(r'^## `([^`]+)`\s*$', (BEHAVIOR / (category + '.md')).read_text(), re.M)
    selected = []
    for category in ('Cache', 'Context', 'Files', 'Output', 'PE', 'Progress', 'Reports', 'ELF-DWARF', 'CodeView', 'Utilities'):
        selected.extend(names(category))
    selected.extend(n for n in names('Types') if not n.startswith(('workbench.editing.', 'workbench.fresh.', 'workbench.fresh_x86_types.')))
    selectors = {
        'type_construction': 'construction_fragments',
        'pdb_inspection': 'inspection_fragments', 'pdb_generation': 'generation_fragments',
        'pdb_diagnostics': 'diagnostic_fragments', 'pdb_planning': 'planning_fragments',
        'pdb_completion': 'completion_fragments', 'pdb_specialized': 'specialized_fragments',
        'pdb_resize': 'resize_fragments', 'pdb_associations': 'fragments', 'pdb_fixtures': 'fragments',
        'pdb_final': 'fragments', 'database': 'fragments', 'journal_validation': 'fragments',
    }
    for script, selector in selectors.items():
        namespace = runpy.run_path(str(ROOT / f'examples/api_reference_{script}.py'))
        selected.extend(name for name, _ in namespace[selector]())
    inventory = json.loads((ROOT / 'doc/api/inventory.json').read_text())
    assert Counter(selected) == Counter(row['api'] for row in inventory['entries'])
    assert len(selected) == 575
