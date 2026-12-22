"""V21 P01: module scope vocabulary (SEPCODE, inline sites) and the read-only signature profile."""
import struct
import types

import pytest

from workbench import module_symbols, procedures
from workbench.errors import PdbError

def _proc(end):
    return struct.pack('<HHIIIIIIIIHB', 42, 0x1110, 0, end, 0, 7, 0, 0, 0, 1, 1, 0) + b'Test\0'

def _inline(parent, end):
    return struct.pack('<HHIIII', 18, 0x115d, parent, end, 0x1234, 0)

def _end(kind=0x0006):
    return struct.pack('<HH', 2, kind)

def test_inline_site_scope_closes_with_inlinesite_end():
    raw = struct.pack('<I', 4) + _proc(72) + _inline(4, 68) + _end(0x114e) + _end(0x0006)
    assert len(raw) == 76
    starts, limit, count = module_symbols._procedure_starts(raw, 76, modern_only=True)
    assert starts == {4} and limit == 76 and count == 4

def test_inline_site_requires_inlinesite_end():
    raw = struct.pack('<I', 4) + _proc(72) + _inline(4, 68) + _end(0x0006) + _end(0x0006)
    with pytest.raises(PdbError, match='Mismatched module scope terminator'):
        module_symbols._procedure_starts(raw, 76, modern_only=True)

def test_sepcode_scope_is_a_code_range_but_not_a_procedure_start():
    raw = struct.pack('<I', 4) + _proc(72) + _inline(4, 68) + _end(0x114e) + _end(0x0006)
    raw += struct.pack('<HHIIIIIIHH', 30, 0x1132, 0, 108, 16, 0, 0x100, 0, 1, 1) + _end(0x0006)
    from collections import Counter
    spans = Counter()
    starts, limit, count = module_symbols._procedure_starts(raw, 112, modern_only=True, spans=spans)
    assert starts == {4} and limit == 112
    assert spans == Counter({(1, 1, 7): 1, (1, 0x100, 16): 1})

def test_readonly_profile_accepts_x86_convention_and_variadic_count():
    arglist = struct.pack('<I', 2) + struct.pack('<II', 0x74, 0)
    proc = struct.pack('<IBBHI', 0x75, 0x07, 0x08, 1, 0x2000)
    types_ = {0x2000: types.SimpleNamespace(kind=0x1201, payload=arglist),
              0x2001: types.SimpleNamespace(kind=0x1008, payload=proc)}
    with pytest.raises(PdbError, match='Unsupported procedure attributes/calling convention'):
        procedures.decode_type(0x2001, types_)
    decoded = procedures.decode_type(0x2001, types_, readonly_profile=True)
    assert decoded.call == 0x07 and decoded.variadic and decoded.parameters == (0x74,)
