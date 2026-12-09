"""Public smoke coverage: deterministic detached DWARF generation, never execute inputs."""
from pathlib import Path
import json
from workbench.elf_reconstructed_dwarf import build
from workbench.elf import inspect

FIX = Path(__file__).parent / 'fixtures' / 'elf_arm32_recovered'

def test_detached_dwarf_example():
    source = FIX / 'witness.stripped.so'
    metadata = json.loads((FIX / 'reconstructed_typed.json').read_text(encoding='utf-8'))
    before = source.read_bytes()
    blob, report = build(metadata, source)
    again, second = build(metadata, source)
    assert blob == again and report == second
    assert blob.startswith(b'\x7fELF')
    assert report['physical_symbols_written'] == 5
    assert report['dwarf_counts']['typed_functions'] == 3
    assert inspect(source).summary()['elf_class'] == 32
    assert source.read_bytes() == before
