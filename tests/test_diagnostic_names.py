"""Operation-based errors preserve exception classes and rejection conditions."""
from pathlib import Path
from types import SimpleNamespace
import pytest
from workbench.elf import inspect, ElfError
from workbench.elf_dwarf_reader import decode_sections, DwarfReadError
from workbench.dwarf_encoding import uleb, sleb
from workbench.elf_build_id import preserve
from workbench.elf_companion_packer import pack_elf
from workbench.errors import DwarfMetadataError

FIXTURE = Path(__file__).parent / 'fixtures/elf_arm32/fixture.stripped.so'

@pytest.mark.parametrize('operation,exception,message', [
    (lambda: inspect(FIXTURE, expected_sha256='0'*64), ElfError, 'ELF_READ_SOURCE_SHA256_MISMATCH'),
    (lambda: decode_sections(b'', b'', max_dies=0), DwarfReadError, 'DWARF_READ_DIE_LIMIT_INVALID'),
    (lambda: uleb(-1), DwarfMetadataError, 'DWARF_ENCODE_ULEB_INVALID'),
    (lambda: sleb(None), DwarfMetadataError, 'DWARF_ENCODE_SLEB_INVALID'),
    (lambda: pack_elf(SimpleNamespace(), (b'',), selected_symbols=[]), DwarfMetadataError, 'ELF_PACK_DEBUG_SECTION_COUNT'),
    (lambda: preserve(FIXTURE, SimpleNamespace(), 'invalid'), DwarfMetadataError, 'ELF_BUILD_ID_EXPECTED_BUILD_ID_INVALID'),
])
def test_operation_diagnostic(operation, exception, message):
    with pytest.raises(exception) as result:
        operation()
    assert str(result.value) == message
