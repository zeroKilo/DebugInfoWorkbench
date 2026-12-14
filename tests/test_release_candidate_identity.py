"""Check the public release identity and its separately sealed runtime hashes."""
import hashlib
import json
from pathlib import Path
from workbench import __version__, API_VERSION

ROOT = Path(__file__).resolve().parents[1]

def test_release_candidate_identity():
    history = json.loads((ROOT / 'metadata/VERSION_HISTORY.json').read_text())
    ledger = json.loads((ROOT / history['development_checkpoint']['candidate_runtime_ledger']).read_text())
    inventory = json.loads((ROOT / 'doc/schemas/inventory.json').read_text())
    assert history['version'] == ledger['version'] == inventory['runtime_version'] == __version__
    assert API_VERSION == 1
    paths = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'workbench').rglob('*.py')} | {'workbench.py'}
    assert paths == set(ledger['source_hashes'])
    assert ledger['runtime_source_count'] == len(paths)
    for name in paths:
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == ledger['source_hashes'][name], name
