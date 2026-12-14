"""Control verifier outcomes without requiring LLVM in hosted unit tests."""
from pathlib import Path
import subprocess
import sys

import pytest
from tools import verify_native as v

FIX = Path(__file__).parent / 'fixtures'
ELF = FIX / 'elf_arm32/fixture.stripped.so'
PDB = FIX / 'minimal_pe_pdb/minimal.pdb'

@pytest.mark.parametrize('path,expected', [(ELF, ['llvm-dwarfdump', 'readelf']), (PDB, ['llvm-pdbutil'])])
def test_checks_and_log_hashes(tmp_path, monkeypatch, path, expected):
    monkeypatch.setattr(v, '_tool', lambda name, llvm_dir: sys.executable)
    def run(cmd, *, stdout, stderr, **kwargs):
        stdout.write(b'No errors.\n')
        assert cmd[-1] == str(path.resolve())
        assert kwargs['timeout'] == 60 and kwargs['check'] is False
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(v.subprocess, 'run', run)
    r = v.verify(path, logs=tmp_path/'logs', expected_sha256=v.digest(path))
    assert r['independent_verification'] and not r['seed_promotion_authorized']
    assert [c['tool'] for c in r['checks']] == expected
    for c in r['checks']:
        assert c['status'] == 'PASSED'
        for name in ('stdout', 'stderr'):
            log = c[name]
            assert v.digest(tmp_path/'logs'/log['name']) == log['sha256']

@pytest.mark.parametrize('mode,status', [('missing', 'UNAVAILABLE'), ('warning', 'FAILED'), ('nonzero', 'FAILED'), ('no_marker', 'FAILED'), ('timeout', 'TIMEOUT')])
def test_failure_never_counts_as_verification(monkeypatch, mode, status):
    monkeypatch.setattr(v, '_tool', lambda name, llvm_dir: None if mode == 'missing' else sys.executable)
    def run(cmd, *, stdout, stderr, **kwargs):
        if mode == 'timeout':
            raise subprocess.TimeoutExpired(cmd, 60)
        stdout.write(b'no completion\n' if mode == 'no_marker' else b'No errors.\n')
        if mode == 'warning':
            stderr.write(b'warning')
        return subprocess.CompletedProcess(cmd, int(mode == 'nonzero'))

    monkeypatch.setattr(v.subprocess, 'run', run)
    r = v.verify(ELF)
    assert not r['independent_verification'] and not r['seed_promotion_authorized']
    assert r['checks'][0]['status'] == status

def test_expected_hash_and_file_signature(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('must not launch a tool')

    monkeypatch.setattr(v.subprocess, 'run', forbidden)
    with pytest.raises(ValueError, match='SHA-256 mismatch'):
        v.verify(ELF, expected_sha256='0'*64)
    text = tmp_path/'file'; text.write_text('not a native file')
    with pytest.raises(ValueError, match='signature'):
        v.verify(text)

def test_candidate_drift_invalidates_report(tmp_path, monkeypatch):
    path = tmp_path/'candidate.pdb'; path.write_bytes(PDB.read_bytes())
    monkeypatch.setattr(v, '_tool', lambda name, llvm_dir: sys.executable)
    def run(cmd, *, stdout, stderr, **kwargs):
        path.write_bytes(path.read_bytes()+b'x')
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(v.subprocess, 'run', run)
    r = v.verify(path)
    assert r['checks'][0]['status'] == 'PASSED'
    assert not r['candidate_unchanged'] and not r['independent_verification']
