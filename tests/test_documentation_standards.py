"""Documentation standards are enforced: status wording, version consistency and relative links."""
from pathlib import Path

from tools import check_doc_standards

ROOT = Path(__file__).resolve().parents[1]

def test_documentation_standards():
    problems = check_doc_standards.check(ROOT)
    assert not problems, '\n'.join(problems)

def test_required_definition_terms_exist():
    text = (ROOT / 'doc' / 'contributing' / 'DOCUMENTATION_STANDARDS.md').read_text(encoding='utf-8')
    assert 'Two audiences' in text and 'Audience test' in text
    assert 'Hosted CI green' in text and 'X.Y.Z' in text
