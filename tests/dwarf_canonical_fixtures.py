"""Frozen source-pinned canonical cases; no historical converter is needed."""
import json
from pathlib import Path

FIX = Path(__file__).parent / 'fixtures'
SOURCE = FIX / 'elf_arm32_recovered/witness.stripped.so'
FRESH = FIX / 'elf_arm32/fixture.stripped.so'
E = ['Synthetic documentation layout assertion, not an original program ABI claim.']

def catalog(name):
    path = (FIX / 'elf_arm32_recovered' / 'canonical_dwarf.json' if name == 'recovered_c11'
            else FIX / 'dwarf_canonical_cases' / (name + '.json'))
    return json.loads(path.read_text(encoding='utf-8'))
