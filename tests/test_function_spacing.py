"""Repository-local compact definition spacing, independent of PEP 8's two-line rule."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

def test_adjacent_function_definitions_have_one_blank_line():
    paths = [ROOT / 'workbench.py']
    for directory in ('workbench', 'tests', 'examples', 'tools', 'dev'):
        paths.extend(sorted((ROOT / directory).rglob('*.py')))
    violations = []
    for path in paths:
        source = path.read_text(encoding='utf-8')
        lines = source.splitlines()
        for node in ast.walk(ast.parse(source)):
            for _, value in ast.iter_fields(node):
                if not isinstance(value, list):
                    continue
                for left, right in zip(value, value[1:]):
                    if not isinstance(left, DEFINITIONS) or not isinstance(right, DEFINITIONS):
                        continue
                    start = min([right.lineno] + [item.lineno for item in right.decorator_list])
                    gap = lines[left.end_lineno:start - 1]
                    # Standalone comments between declarations require human review.
                    if all(not line.strip() for line in gap) and len(gap) != 1:
                        violations.append((path.relative_to(ROOT).as_posix(), start, len(gap)))
    assert not violations, violations
