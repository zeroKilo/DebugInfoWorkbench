"""Check documentation status wording, version consistency and relative links.

Run from the repository root:  python tools/check_doc_standards.py
Exit status 0 when the documentation standards hold, 1 otherwise (problems on stdout).
The normative rules are in doc/contributing/DOCUMENTATION_STANDARDS.md.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STATUS_FILES = ('README.md', 'AGENTS.md', 'doc/schemas/QUALIFICATION.md',
                'doc/release/PUBLIC_TEST_RESULTS.md')
PENDING = re.compile(r'(?i)(?:remain|remains|remaining)\s+pending|promotion\s+pending')
CI_GREEN = re.compile(r'Hosted CI green: Python 3\.10 \+ 3\.13 \(\d{4}-\d{2}-\d{2}\)')
CI_PENDING = re.compile(r'Hosted CI pending \(since \d{4}-\d{2}-\d{2}\)')
REQUIRED_TERMS = ('STABLE', 'release candidate', 'development checkpoint', 'accepted', 'qualified',
                  'independent verification', 'supported', 'held', 'baseline', 'freeze', 'pass',
                  'checkpoint', 'scope', 'producer', 'evidence', 'claim')

def _version(root):
    text = (root / 'workbench' / '__init__.py').read_text(encoding='utf-8')
    m = re.search(r"__version__\s*=\s*'([^']+)'", text)
    return m[1] if m else None

def _links(text):
    """Yield relative link targets outside fenced code blocks."""
    fenced = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(('```', '~~~')):
            fenced = not fenced
            continue
        if fenced:
            continue
        for m in re.finditer(r'\[[^\]]*\]\(([^)\s]+)\)', line):
            target = m[1].strip('<>')
            if '://' in target or target.startswith(('#', 'mailto:')):
                continue
            yield target.split('#')[0]

def check(root=ROOT):
    """Return human-readable documentation standards violations; empty when compliant."""
    root = Path(root)
    problems = []
    history = json.loads((root / 'metadata' / 'VERSION_HISTORY.json').read_text(encoding='utf-8'))
    version = history.get('version')
    status = history.get('distribution_status', '')
    stable = status.startswith('stable:')

    # 1. Version consistency across the ledgers.
    ledgers = {
        'workbench/__init__.py': _version(root),
        'metadata/RUNTIME_HASHES.json': json.loads(
            (root / 'metadata' / 'RUNTIME_HASHES.json').read_text(encoding='utf-8')).get('version'),
        'metadata/REPOSITORY_MANIFEST.json': json.loads(
            (root / 'metadata' / 'REPOSITORY_MANIFEST.json').read_text(encoding='utf-8')).get('version'),
        'doc/schemas/inventory.json': json.loads(
            (root / 'doc' / 'schemas' / 'inventory.json').read_text(encoding='utf-8')).get('runtime_version'),
    }
    for name, value in ledgers.items():
        if value != version:
            problems.append(f'version mismatch: {name} says {value!r}, VERSION_HISTORY says {version!r}')
    if f'runtime {version}' not in (root / 'doc' / 'schemas' / 'INVENTORY.md').read_text(encoding='utf-8'):
        problems.append('doc/schemas/INVENTORY.md does not name the current runtime version')
    if not status.startswith(('stable:', 'release candidate:', 'development:')):
        problems.append('VERSION_HISTORY.distribution_status must start with stable:, '
                        'release candidate: or development:')

    # 2. Current status wording must exist and agree.
    if stable:
        for name in STATUS_FILES:
            text = (root / name).read_text(encoding='utf-8')
            if version not in text:
                problems.append(f'{name}: current version {version} not mentioned')
            if not (CI_GREEN.search(text) or CI_PENDING.search(text)):
                problems.append(f'{name}: missing "Hosted CI green: Python 3.10 + 3.13 (YYYY-MM-DD)" '
                                'or the dated "Hosted CI pending (since YYYY-MM-DD)" form')
            for i, line in enumerate(text.splitlines(), 1):
                if 'Hosted CI pending' in line and not CI_PENDING.search(line):
                    problems.append(f'{name}:{i}: CI pending needs the dated form '
                                    '"Hosted CI pending (since YYYY-MM-DD)"')
                if PENDING.search(line):
                    problems.append(f'{name}:{i}: stale pending wording: {line.strip()[:120]}')
        for name in ('README.md', 'AGENTS.md'):
            if 'release candidate' in (root / name).read_text(encoding='utf-8').lower():
                problems.append(f'{name}: "release candidate" wording in a stable edition')
        changelog = (root / 'doc' / 'CHANGELOG.md').read_text(encoding='utf-8')
        top = next((line for line in changelog.splitlines() if line.startswith('## ')), '')
        if version not in top or 'stable' not in top.lower():
            problems.append(f'CHANGELOG top heading is not the current stable entry: {top[:100]}')
        if version not in (root / 'doc' / 'guides' / 'pdb' / 'EDIT_LIMITATIONS.md').read_text(encoding='utf-8'):
            problems.append('doc/guides/pdb/EDIT_LIMITATIONS.md does not name the current baseline')

    # 3. Definitions exist.
    standards = root / 'doc' / 'contributing' / 'DOCUMENTATION_STANDARDS.md'
    if not standards.exists():
        problems.append('missing doc/contributing/DOCUMENTATION_STANDARDS.md')
    else:
        text = standards.read_text(encoding='utf-8')
        for term in REQUIRED_TERMS:
            if term not in text:
                problems.append(f'standards document does not define the term: {term}')
    glossary = (root / 'doc' / 'concepts' / 'GLOSSARY.md').read_text(encoding='utf-8')
    if 'Project, status and qualification terms' not in glossary:
        problems.append('glossary has no project/status vocabulary section')

    # 4. Relative Markdown links resolve.
    files = sorted((root / 'doc').rglob('*.md')) + [root / 'README.md', root / 'AGENTS.md']
    for path in files:
        for target in _links(path.read_text(encoding='utf-8')):
            if not target or '{' in target:
                continue
            if not (path.parent / target).exists():
                problems.append(f'{path.relative_to(root).as_posix()}: missing link target {target}')
    return problems

def main():
    problems = check(ROOT)
    for item in problems:
        print(item)
    print('doc standards: OK' if not problems else f'{len(problems)} problem(s)')
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
