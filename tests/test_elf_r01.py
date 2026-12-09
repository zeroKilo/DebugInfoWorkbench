"""V8-R01: synthetic compiler ELF and source pin, no reconstructed debug yet."""
from pathlib import Path
import hashlib
import json
import struct
import zipfile
import pytest
from workbench.elf import inspect, ElfError
from workbench.archive import bundle
from workbench.runner import run

FIXTURE = Path(__file__).parent / 'fixtures/elf_arm32/fixture.stripped.so'


def test_fixture_inventory():
    x = inspect(FIXTURE)
    d = x.summary()
    assert (d['elf_class'],d['machine'],d['elf_type'],d['section_count']) == (32,40,3,19)
    assert d['dynamic_symbol_count'] == 7
    assert d['defined_function_count'] == 4
    assert not d['has_debug_info'] and not d['has_gnu_debuglink'] and not d['has_gnu_build_id']
    symbols = [s for s in x.symbols if s['table'] == '.dynsym' and s['kind'] == 2]
    assert {s['name'] for s in symbols} >= {'wbcr_probe'}
    assert all(s['code_address'] == s['raw_value'] for s in symbols)
    assert all(s['section_name'] == '.text' for s in symbols)


def test_wrong_digest():
    with pytest.raises(ElfError,match='SOURCE_SHA256_MISMATCH'):
        inspect(FIXTURE,expected_sha256='0'*64)


@pytest.mark.parametrize('offset, replacement, error',[ 
    (0,b'BAD!', 'MAGIC'),
    (4,b'\x02','CLASS_ENDIAN_VERSION_UNSUPPORTED'),
    (5,b'\x02','CLASS_ENDIAN_VERSION_UNSUPPORTED'),
    (16,b'\x02\x00','ARM_EABI5_ET_DYN_UNSUPPORTED'),
    (18,b'\x3e\x00','ARM_EABI5_ET_DYN_UNSUPPORTED'),
    (32,b'\xff\xff\xff\xff','SECTION_TABLE_BOUNDS'),
    (46,b'\x30\x00','HEADER_ENTRY_SIZE_UNSUPPORTED'),
    (50,b'\xff\xff','EXTENDED_SECTION_OR_SEGMENT_COUNT_UNSUPPORTED'),
])
def test_reject_mutations(tmp_path,offset,replacement,error):
    data=bytearray(FIXTURE.read_bytes())
    data[offset:offset+len(replacement)]=replacement
    p=tmp_path/'mutated.so';p.write_bytes(data)
    with pytest.raises(ElfError,match=error):inspect(p)


def test_thumb_raw_address_is_preserved(tmp_path):
    raw=bytearray(FIXTURE.read_bytes())
    shoff=struct.unpack_from('<I',raw,32)[0]
    # Fixture's .dynsym is index 1. Entry 1 is a valid code function.
    symtaboff=struct.unpack_from('<I',raw,shoff+40+16)[0]
    st_value_offset=symtaboff+16+4
    value=struct.unpack_from('<I',raw,st_value_offset)[0]
    assert not value & 1
    struct.pack_into('<I',raw,st_value_offset,value|1)
    p=tmp_path/'thumb.so';p.write_bytes(raw)
    sym=next(s for s in inspect(p).symbols if s['table']=='.dynsym' and s['symbol_index']==1)
    assert sym['thumb'] and sym['raw_value']==value+1 and sym['code_address']==value


def test_portable_runner_and_determinism(tmp_path):
    inzip=tmp_path/'input.zip'
    bundle(inzip,[FIXTURE])
    task=Path(__file__).parent.parent/'examples/elf_r01_inventory_task.py'
    a=tmp_path/'a.zip';b=tmp_path/'b.zip'
    assert run(inzip,task,a)
    assert run(inzip,task,b)
    assert a.read_bytes()==b.read_bytes()
    with zipfile.ZipFile(a) as z:
        record=json.loads(z.read('findings/elf_inventory.json'))
        assert record['dynamic_symbol_count']==7
        manifest=json.loads(z.read('results/manifest.json'))
        assert manifest['status']=='success'
