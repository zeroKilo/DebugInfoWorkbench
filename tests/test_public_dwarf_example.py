"""Public smoke coverage: deterministic detached DWARF generation, never execute inputs."""
from pathlib import Path
import json
from workbench._dwarf_model.model import MetadataModel
from workbench._dwarf_model.native_generation import generate_companion
from workbench.elf_dwarf_reader import read
from workbench.elf import inspect

FIX = Path(__file__).parent / 'fixtures' / 'elf_arm32_recovered'

def test_detached_dwarf_example(tmp_path):
    source = FIX / 'witness.stripped.so'
    metadata = json.loads((FIX / 'canonical_dwarf.json').read_text(encoding='utf-8'))
    before = source.read_bytes()
    model = MetadataModel(source, language='c11')
    model.add_metadata(metadata)
    native = generate_companion(model)
    assert native == generate_companion(model)
    assert native.data.startswith(b'\x7fELF')
    assert len(native.symbols) == 5
    output = tmp_path / 'witness.debug'
    output.write_bytes(native.data)
    assert read(output)['counts'] == {'units': 1, 'dies': 8, 'references': 6}
    assert inspect(source).summary()['elf_class'] == 32
    assert source.read_bytes() == before

def test_read_only_symbol_task(tmp_path):
    from workbench.archive import bundle
    from workbench.runner import run
    import zipfile
    source = FIX / 'witness.stripped.so'
    metadata = FIX / 'canonical_dwarf.json'
    z = tmp_path / 'input.zip'
    bundle(z, [source, metadata])
    task = Path(__file__).parent.parent / 'examples/elf_recovered_symbols_task.py'
    a, b = tmp_path / 'a.zip', tmp_path / 'b.zip'
    assert run(z, task, a) and run(z, task, b)
    assert a.read_bytes() == b.read_bytes()
    with zipfile.ZipFile(a) as f:
        report = json.loads(f.read('findings/recovered_symbols.json'))
        assert report['counts']['symbols'] == 5
        assert not any(n.endswith('.debug') for n in f.namelist())
