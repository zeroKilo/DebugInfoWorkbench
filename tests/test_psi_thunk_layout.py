"""V20 P01b: PSI thunk map + section map (read-only validation)."""
import struct
import pytest
from workbench import psi_producer_audit as psi
from workbench.errors import PdbError

_HASH = 532
_ADDR = 4

def _index(target, *, n=1, so=(4096, 1, 0xffff)):
    head = 28 + _HASH + _ADDR
    tail = b''.join(struct.pack('<I', target) for _ in range(n))
    tail += struct.pack('<IHH', *so)
    return b'\0' * head + tail

def _publics(*pairs):
    return {i: (b'x', 0x110e, s, o) for i, (s, o) in enumerate(pairs)}

def test_thunk_target_maps_to_a_public_address():
    got = psi._thunk_layout(_index(4096), _HASH, _ADDR, (1, 5, 1, 5, 1), _publics((1, 0)))
    assert got == 1

def test_thunk_target_must_map_to_a_public_address():
    with pytest.raises(PdbError) as info:
        psi._thunk_layout(_index(4097), _HASH, _ADDR, (1, 5, 1, 5, 1), _publics((1, 0)))
    assert 'THUNK_TARGET_NOT_A_PUBLIC_ADDRESS' in str(info.value)

def test_thunk_tail_size_must_match():
    with pytest.raises(PdbError) as info:
        psi._thunk_layout(_index(4096)[:-1], _HASH, _ADDR, (1, 5, 1, 5, 1), _publics((1, 0)))
    assert 'THUNK_SECTION_GEOMETRY' in str(info.value)

def test_thunk_table_must_not_overlap_a_public():
    with pytest.raises(PdbError) as info:
        psi._thunk_layout(_index(4096), _HASH, _ADDR, (1, 5, 1, 5, 1), _publics((1, 0), (1, 6)))
    assert 'THUNK_TABLE_OVERLAPS_PUBLIC' in str(info.value)
