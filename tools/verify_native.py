"""Read an existing PDB or ELF/DWARF companion using independent native tools.

This is a repository utility, not a Workbench task verb or a promotion tool.
It invokes trusted, locally installed verifiers, never the input executable.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

def digest(path):
    with path.open('rb') as stream:
        return _digest_stream(stream)

def _digest_stream(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()

def _kind(path):
    with path.open('rb') as stream:
        magic = stream.read(32)
    if magic.startswith(b'Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0'):
        return 'pdb'
    if magic.startswith(b'\x7fELF'):
        return 'elf-dwarf'
    raise ValueError('unsupported file signature; expected MSF7 PDB or ELF')

def _tool(name, llvm_dir):
    if llvm_dir is not None and name.startswith('llvm-'):
        return shutil.which(str(Path(llvm_dir).absolute() / name))
    return shutil.which(name)

def _run(name, args, path, directory, llvm_dir, timeout):
    tool = _tool(name, llvm_dir)
    result = {'tool': name, 'status': 'UNAVAILABLE', 'returncode': None}
    if tool is None:
        return result
    executable = Path(tool).resolve(strict=True)
    result.update(executable=str(executable), executable_sha256=digest(executable))
    stdout, stderr = directory / (name + '.stdout.log'), directory / (name + '.stderr.log')
    try:
        with stdout.open('xb') as out, stderr.open('xb') as err:
            run = subprocess.run([str(executable), *args, str(path)], stdout=out, stderr=err,
                                 timeout=timeout, check=False)
        result['returncode'] = run.returncode
        # GNU may return zero despite diagnostics; fail conservatively. LLVM's
        # DWARF verifier must explicitly report its successful completion.
        with stdout.open('rb') as out:
            out.seek(max(0, stdout.stat().st_size - 4096))
            tail = out.read()
        good = run.returncode == 0 and stderr.stat().st_size == 0
        if name == 'llvm-dwarfdump':
            good = good and b'No errors.' in tail.splitlines()
        result['status'] = 'PASSED' if good else 'FAILED'
    except subprocess.TimeoutExpired:
        result['status'] = 'TIMEOUT'
    except OSError as exc:
        result.update(status='FAILED', error=str(exc))
    for log in (stdout, stderr):
        if log.is_file():
            result[log.name.split('.')[-2]] = {'name': log.name, 'sha256': digest(log), 'size': log.stat().st_size}
    return result

def verify(path, *, llvm_dir=None, timeout=60, expected_sha256=None, logs=None):
    """Return a conservative, hash-bound report; missing tools never pass."""
    path = Path(path).resolve(strict=True)
    if not path.is_file() or timeout <= 0:
        raise ValueError('expected a regular file and positive timeout')
    before = digest(path)
    if expected_sha256 is not None and expected_sha256 != before:
        raise ValueError('candidate SHA-256 mismatch before verification')
    kind = _kind(path)
    specs = [('llvm-pdbutil', ['dump', '--all'])] if kind == 'pdb' else [
        ('llvm-dwarfdump', ['--verify']), ('readelf', ['-W', '-h', '-S', '-s', '-n', '--debug-dump=info'])]
    size = path.stat().st_size
    with tempfile.TemporaryDirectory(prefix='native-verification-') as tmp:
        directory = Path(tmp)
        if logs is not None:
            directory = Path(logs).absolute()
            directory.mkdir(parents=True, exist_ok=False)
        checks = [_run(name, args, path, directory, llvm_dir, timeout) for name, args in specs]
    unchanged = digest(path) == before and path.stat().st_size == size
    passed = unchanged and all(c['status'] == 'PASSED' for c in checks)
    return {'status': 'NATIVE_READBACK_PASSED' if passed else 'NATIVE_READBACK_INCOMPLETE',
            'format': kind, 'sha256': before, 'size': size, 'candidate_unchanged': unchanged,
            'checks': checks, 'independent_verification': passed, 'seed_promotion_authorized': False,
            'logs_retained': logs is not None}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--llvm-dir', type=Path, help='directory containing trusted LLVM tools')
    parser.add_argument('--expected-sha256', help='SHA-256 from the builder save report')
    parser.add_argument('--logs', type=Path, help='new directory for complete verifier logs')
    parser.add_argument('--timeout', type=int, default=60, help='seconds per verifier')
    args = parser.parse_args()
    try:
        report = verify(args.candidate, llvm_dir=args.llvm_dir, timeout=args.timeout,
                        expected_sha256=args.expected_sha256, logs=args.logs)
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report['independent_verification'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
