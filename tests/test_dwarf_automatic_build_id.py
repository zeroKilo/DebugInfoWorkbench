"""Source-derived identity association, with explicit assertions still enforced."""
from pathlib import Path
from struct import pack_into

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.elf import inspect
from workbench.elf_build_id import discover
from workbench._dwarf_model.contract import DwarfModelError
from workbench._dwarf_model.model import MetadataModel
from workbench._dwarf_model.native_generation import generate_companion
from test_dwarf_native_generation import physical

FIX = Path(__file__).parent / 'fixtures'
SOURCE = FIX / 'elf_arm32_build_id/witness.stripped.so'
IDENTITY = '7bdc59e46d13064a5d4d0bf461ddc0029cea9d36'

def test_automatic_note_matches_explicit_and_preserves_metadata():
    m = MetadataModel(SOURCE, language='c++')
    before = m.snapshot()
    automatic = generate_companion(m)
    assert m.snapshot() == before and not before.get('options')
    assert automatic.build_id_status == 'SOURCE_VERIFIED'
    flags, names, headers, rows = physical(automatic.data)
    h = headers[names.index('.note.gnu.build-id')]
    assert h[1] == 7 and automatic.data[h[4]+16:h[4]+36].hex() == IDENTITY
    m.add_metadata(m.fragment(options=[{'id': 'gnu_build_id', 'value': IDENTITY}]))
    assert generate_companion(m).data == automatic.data

@pytest.mark.parametrize('bad', ['00'*20, None, 'INVALID'])
def test_explicit_assertion_is_not_ignored(bad):
    m = MetadataModel(SOURCE, language='c++')
    m.add_metadata(m.fragment(options=[{'id': 'gnu_build_id', 'value': bad}]))
    with pytest.raises(DwarfModelError, match='BUILD_ID_MISMATCH|EXPECTED_BUILD_ID_INVALID'):
        generate_companion(m)

def test_no_note_does_not_invent_identity():
    result = generate_companion(MetadataModel(FIX / 'elf_arm32/fixture.stripped.so', language='c++'))
    assert result.build_id_status == 'NO_NAMED_BUILD_ID' and not result.build_id_notes

@pytest.mark.parametrize('mutation', ['owner', 'kind', 'size', 'segment_flags'])
def test_invalid_automatic_note_is_held(tmp_path, mutation):
    raw = bytearray(SOURCE.read_bytes())
    inv = inspect(SOURCE)
    sec = next(s for s in inv.sections if s['name'] == '.note.gnu.build-id')
    off = sec['offset']
    if mutation == 'owner':
        raw[off+12] = ord('X')
    elif mutation == 'kind':
        pack_into('<I', raw, off+8, 2)
    elif mutation == 'size':
        pack_into('<I', raw, off+4, 0x1000)
    else:
        from struct import unpack_from
        phoff = unpack_from('<I', raw, 28)[0]
        for i, seg in enumerate(inv.segments):
            if seg['type'] == 4:
                pack_into('<I', raw, phoff+i*32+24, 6)
    path = tmp_path/'source.so'
    path.write_bytes(raw)
    payload, status = discover(path, inspect(path))
    assert not payload and status.startswith('HELD:')
    result = generate_companion(MetadataModel(path, language='c++'))
    assert not result.build_id_notes and result.build_id_status == status
    m = MetadataModel(path, language='c++')
    m.add_metadata(m.fragment(options=[{'id': 'gnu_build_id', 'value': IDENTITY}]))
    with pytest.raises(DwarfModelError):
        generate_companion(m)

def test_public_reports_and_source_immutable(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'source.so': SOURCE})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'out', tmp_path/'cache')
        b = ctx.elf.create('source.so')
        before = b.snapshot()
        report = b.validate()
        assert report['build_id_status'] == 'SOURCE_VERIFIED' and not ctx.emit.entries
        saved = b.save('witness.debug')
        assert saved['build_id_status'] == report['build_id_status'] and saved['build_id_preserved']
        assert b.snapshot() == before
        assert ctx.input('source.so').read_bytes() == SOURCE.read_bytes()
