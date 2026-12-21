"""V20 P01c: MSVC module-stream extras for the read-only module procedure audit."""
import struct
from types import SimpleNamespace

import pytest

from tools import inspect_module_procedures as audit
from workbench.errors import PdbError

MOD = SimpleNamespace(symbol_bytes=4)

def _trailer(offsets):
    return struct.pack('<I', len(offsets) * 4) + b''.join(struct.pack('<I', o) for o in offsets)

def test_nonempty_global_refs_trailer_is_checked_against_global_symbol_starts():
    c13 = struct.pack('<II', 0xf4, 4) + b'\0' * 4
    raw = b'\0' * 4 + c13 + _trailer([4, 8])
    assert audit._line_ranges(raw, MOD, 0, len(c13), 10, {4, 8}) == {}
    with pytest.raises(PdbError) as info:
        audit._line_ranges(raw, MOD, 0, len(c13), 10, {4})
    assert 'MODULE_LAYOUT' in str(info.value)

def test_f6_inlinee_lines_shape_is_accepted_or_rejected():
    body = struct.pack('<I', 0) + struct.pack('<III', 0x1001, 1, 12)
    c13 = struct.pack('<II', 0xf6, len(body)) + body
    raw = b'\0' * 4 + c13 + _trailer([])
    assert audit._line_ranges(raw, MOD, 0, len(c13), 10, set()) == {}
    bad = struct.pack('<I', 1) + struct.pack('<III', 0x1001, 1, 12)
    c13bad = struct.pack('<II', 0xf6, len(bad)) + bad
    rawbad = b'\0' * 4 + c13bad + _trailer([])
    with pytest.raises(PdbError) as info:
        audit._line_ranges(rawbad, MOD, 0, len(c13bad), 10, set())
    assert 'C13_INLINE' in str(info.value)
