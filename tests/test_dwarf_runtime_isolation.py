"""The canonical lifecycle must not import any historical generation module."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

# Install before importing workbench, unlike monkeypatching already-loaded modules.
GUARD = '''
import sys
from importlib.abc import MetaPathFinder
LEGACY = frozenset(''' + repr(tuple('workbench.' + n for n in (
    'elf_dwarf_metadata', 'elf_dwarf_schema', 'elf_dwarf_writer',
    'elf_reconstructed_dwarf', 'elf_recovered_symbols', 'elf_capacity',
    'elf_reconstructed_extents', 'elf_dwarf_globals', 'elf_dwarf_scopes',
    'elf_dwarf_function_contracts', 'elf_dwarf_vtables', 'elf_dwarf_full_vtables',
))) + ''')
class NoLegacy(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in LEGACY or fullname == 'dev' or fullname.startswith('dev.'):
            raise AssertionError('Historical dependency imported: ' + fullname)
        return None
assert not LEGACY.intersection(sys.modules)
sys.meta_path.insert(0, NoLegacy())
'''

LIFECYCLE = '''
from pathlib import Path
from tempfile import TemporaryDirectory
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.elf_dwarf_reader import read
from workbench.errors import DwarfMetadataError
from workbench.compiler_identity import checked_producer
source = Path('tests/fixtures/elf_arm32_recovered/witness.stripped.so').resolve()
metadata = source.with_name('canonical_dwarf.json')
with TemporaryDirectory() as d:
    tmp = Path(d)
    with Archive(write_zip(tmp/'input.zip', {'source.so': source, 'meta.json': metadata})) as archive:
        ctx = Context(archive, tmp/'stage', tmp/'outputs', tmp/'cache')
        builder = ctx.elf.create('source.so', language='c11')
        assert builder.add_metadata('meta.json') > 0
        before = builder.snapshot()
        plan = builder.validate()
        assert plan['counts']['symbols'] == 5
        assert not ctx.emit.entries
        report = builder.save('native.debug')
        assert report['physical_symbols'] == 5
        assert read(ctx.emit.entries['native.debug'])['counts'] == {'units': 1, 'dies': 8, 'references': 6}
        assert builder.snapshot() == before
        assert builder.save('repeat.debug') == report
        assert ctx.emit.entries['native.debug'].read_bytes() == ctx.emit.entries['repeat.debug'].read_bytes()
try:
    checked_producer('')
except DwarfMetadataError:
    pass
else:
    raise AssertionError('invalid producer admitted')
assert not LEGACY.intersection(sys.modules)
'''

def test_fresh_process_without_legacy_modules():
    result = subprocess.run([sys.executable, '-c', GUARD + LIFECYCLE],
                            cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
