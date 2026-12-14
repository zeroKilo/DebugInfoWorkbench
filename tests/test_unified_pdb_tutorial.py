"""Run the actual public tutorial commands and compare saved native semantics."""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive
from workbench.util import file_sha256
from pdb_semantic_projection import project

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures'

@pytest.mark.parametrize('bits,source,metadata', [
    (64, 'minimal_pe_pdb/minimal.exe', 'unified_pdb_preflight.json'),
    (32, 'unified_pdb_x86/x86_rich.dll', 'unified_pdb_x86/rich_metadata.json'),
])
def test_public_generation_tutorial(tmp_path, bits, source, metadata):
    src, meta = FIX/source, FIX/metadata
    pins = file_sha256(src), file_sha256(meta)
    # Use the exact two commands from the public tutorial, with an isolated cwd
    # and absolute paths to the same neutral fixtures and task.
    guide = (ROOT/'doc/tutorials/PDB_GENERATION.md').read_text(encoding='utf-8')
    commands = next(block.splitlines() for block in guide.split('```sh\n')[1:]
                    if block.startswith(f'python -c "from zipfile import ZipFile; z=ZipFile(\'pdb{bits}-input.zip\''))[:2]
    assert source in commands[0] and metadata in commands[0]
    pack = commands[0].removeprefix('python -c "').removesuffix('"')
    pack = pack.replace('tests/fixtures/', FIX.as_posix() + '/')
    subprocess.run([sys.executable, '-c', pack], cwd=tmp_path, check=True, timeout=30)
    runner = commands[1].split()[1:]
    runner[0], runner[2] = str(ROOT/runner[0]), str(ROOT/runner[2])
    run = subprocess.run([sys.executable, *runner], cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    with Archive(tmp_path/f'pdb{bits}-output.zip') as archive:
        report = json.loads(archive.read('findings/saved.json'))
        admission = json.loads(archive.read('findings/admission.json'))
        snap = json.loads(archive.read('findings/metadata.json'))
        assert admission['pointer_size'] == bits//8
        assert admission['status'] == 'SEMANTIC_ADMISSION_CHECKED'
        assert not admission['authorizes_native_output']
        assert snap['source_sha256'] == pins[0]
        native = tmp_path/f'pdb{bits}.pdb'
        native.write_bytes(archive.read('candidate/image.pdb'))
        assert report['sha256'] == file_sha256(native)
        assert not report['independent_verification'] and not report['seed_promotion_authorized']
        assert archive.manifest['files']['candidate/image.pdb']['sha256'] == report['sha256']
        if bits == 32:
            recipe = json.loads((FIX/'unified_pdb_extensions.json').read_text())['cases']['x86_rich']
            assert all(sorted(snap[k], key=lambda r: json.dumps(r,sort_keys=True)) == sorted(rows, key=lambda r: json.dumps(r,sort_keys=True)) for k, rows in recipe['collections'].items())
            assert json.loads(json.dumps(project(native))) == recipe['expected']
        else:
            decoded = json.dumps(project(native))
            assert 'ExampleRecord' in decoded and 'ExampleState' in decoded and 'main' in decoded
    assert pins == (file_sha256(src), file_sha256(meta))
