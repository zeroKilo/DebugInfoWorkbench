"""WBCR-4: module-stream `this` local insertion helper (S_REGREL32 + offset fixups).

The helpers work on raw CodeView bytes; the Editor hook and the validation path
are covered by tests/test_module_this_local_editor.py.
"""
import struct

import pytest

from workbench import module_symbols, procedures
from workbench.errors import PdbError

def _record(kind, body):
    raw = bytearray(struct.pack('<HH', 2 + len(body), kind) + body)
    pad = (-len(raw)) % 4
    raw += b'\x00' * pad
    struct.pack_into('<H', raw, 0, len(raw) - 2)
    return bytes(raw)

def _proc(name, stop, typind=0x1000, off=0x1000, seg=1, length=16):
    body = (struct.pack('<8I', 0, stop, 0, length, 0, 0, typind, off) + struct.pack('<H', seg)
            + b'\x00' + name.encode() + b'\x00')
    return _record(0x1110, body)

def _module():
    p1 = _proc('first', 0)
    e1 = 4 + len(p1)
    p1 = _proc('first', e1)
    end1 = _record(0x0006, b'')
    p2off = e1 + len(end1)
    p2 = _proc('second', 0)
    e2 = p2off + len(p2)
    p2 = _proc('second', e2)
    end2 = _record(0x0006, b'')
    stream = b'\x04\x00\x00\x00' + p1 + end1 + p2 + end2
    return stream, e1, p2off, e2

def test_insert_this_local_shifts_and_parses():
    stream, e1, p2off, e2 = _module()
    sb = len(stream)
    new, delta = module_symbols.insert_this_local(stream, sb, 4, type_index=0x3261, register=0x14f,
                                                  offset=8)
    assert delta == 20 and len(new) == sb + 20
    spans = [(s + 4, e + 4, k) for s, e, k in procedures._raw_spans(new[4:], 1)]
    hit = [s for s, e, k in spans if s == e1]
    assert hit == [e1]
    assert new[e1 + 2:e1 + 4] == struct.pack('<H', 0x1111)
    assert new[e1 + 4:e1 + 14] == struct.pack('<IIH', 8, 0x3261, 0x14f)
    assert new[e1 + 14:e1 + 19] == b'this\x00'
    starts, limit, _ = module_symbols._procedure_starts(new, sb + 20)
    assert 4 in starts and p2off + 20 in starts
    stop2 = struct.unpack_from('<I', new, p2off + 20 + 8)[0]
    assert stop2 == e2 + 20
    stop1 = struct.unpack_from('<I', new, 4 + 8)[0]
    assert stop1 == e1 + 20
    with pytest.raises(PdbError, match='framed_module_procedure'):
        module_symbols.insert_this_local(stream, sb, e1, type_index=0x3261, register=0x14f)
    with pytest.raises(PdbError, match='Invalid this-local register'):
        module_symbols.insert_this_local(stream, sb, 4, type_index=0x3261, register=-1)
    with pytest.raises(PdbError, match='Invalid module symbol region'):
        module_symbols.insert_this_local(stream, sb + 1, 4, type_index=0x3261, register=0x14f)

def test_insert_this_local_handles_inline_sites_and_thunks():
    # Procedure -> S_BLOCK32 (S_END), S_INLINESITE (S_INLINESITE_END), S_THUNK32 (S_END).
    # The insertion point is the procedure's own S_END. Scope references that point
    # at records before S_END stay put; the thunk's pNext (which points at S_END) moves.
    offset = 4
    inline_end = _record(0x114e, b'')
    thunk_end = _record(0x0006, b'')
    proc_end = _record(0x0006, b'')
    proc_len = len(_proc('scoped', 0, off=0x1000, length=64))
    block_len = len(_record(0x1103, struct.pack('<IIIIH', 0, 0, 8, 0x20, 1) + b'b\x00'))
    inline_len = len(_record(0x114d, struct.pack('<III', 0, 0, 0x10)))
    thunk_len = len(_record(0x1102, struct.pack('<IIIIHHB', 0, 0, 0, 0x40, 1, 8, 0) + b't\x00'))
    block_off = offset + proc_len
    block_end = block_off + block_len
    inline_off = block_end + 4
    inline_stop = inline_off + inline_len
    thunk_off = inline_stop + len(inline_end)
    thunk_stop = thunk_off + thunk_len
    proc_stop = thunk_stop + len(thunk_end)
    block = _record(0x1103, struct.pack('<IIIIH', offset, block_end, 8, 0x20, 1) + b'b\x00')
    inline = _record(0x114d, struct.pack('<III', offset, inline_stop, 0x10))
    thunk = _record(0x1102, struct.pack('<IIIIHHB', offset, thunk_stop, proc_stop, 0x40, 1, 8, 0) + b't\x00')
    stream = (b'\x04\x00\x00\x00' + _proc('scoped', proc_stop, off=0x1000, length=64)
              + block + _record(0x0006, b'') + inline + inline_end + thunk + thunk_end + proc_end)
    starts, limit, _ = module_symbols._procedure_starts(stream, len(stream))
    assert starts == {offset}
    new, delta = module_symbols.insert_this_local(stream, len(stream), offset, type_index=0x1009,
                                                  register=0x14f, offset=8)
    assert delta == 20
    assert struct.unpack_from('<I', new, offset + 4)[0] == 0              # pParent
    assert struct.unpack_from('<I', new, offset + 8)[0] == proc_stop + delta  # pEnd
    assert struct.unpack_from('<I', new, block_off + 4)[0] == offset      # block pParent
    assert struct.unpack_from('<I', new, block_off + 8)[0] == block_end   # block pEnd
    assert struct.unpack_from('<I', new, inline_off + 4)[0] == offset     # inline pParent
    assert struct.unpack_from('<I', new, inline_off + 8)[0] == inline_stop
    assert struct.unpack_from('<I', new, thunk_off + 4)[0] == offset      # thunk pParent
    assert struct.unpack_from('<I', new, thunk_off + 8)[0] == thunk_stop  # thunk pEnd
    assert struct.unpack_from('<I', new, thunk_off + 12)[0] == proc_stop + delta  # thunk pNext
    starts2, _, _ = module_symbols._procedure_starts(new, len(new))
    assert starts2 == {offset}
    assert new[proc_stop:proc_stop + 4] == struct.pack('<HH', 18, 0x1111)
    assert new[proc_stop + delta:proc_stop + delta + 4] == struct.pack('<HH', 2, 0x0006)

def test_adjust_procref_module_offsets():
    def procref(modoff, name, kind=0x1125, imod=1):
        return _record(kind, struct.pack('<IIH', 0, modoff, imod) + name + b'\x00')

    symbols = (procref(0x10, b'low') + procref(0x200, b'high')
               + procref(0x200, b'local', kind=0x1127) + procref(0x300, b'other', imod=2))
    out = module_symbols.adjust_procref_module_offsets(symbols, 0x100, 20)
    spans = procedures._raw_spans(out, 1)
    vals = [struct.unpack_from('<I', out, s + 8)[0] for s, e, k in spans]
    assert vals == [0x10, 0x214, 0x214, 0x314]
    # Module-relative offsets: only references whose one-based imod names module 0
    # move; the module-1 reference at the very same byte offset stays put.
    out = module_symbols.adjust_procref_module_offsets(symbols, 0x100, 20, module_index=0)
    spans = procedures._raw_spans(out, 1)
    vals = [struct.unpack_from('<I', out, s + 8)[0] for s, e, k in spans]
    assert vals == [0x10, 0x214, 0x214, 0x300]
    assert len(out) == len(symbols)
    assert [k for s, e, k in spans] == [0x1125, 0x1125, 0x1127, 0x1125]
    with pytest.raises(PdbError, match='Invalid S_PROCREF module index'):
        module_symbols.adjust_procref_module_offsets(symbols, 0, 20, module_index=-1)
    with pytest.raises(PdbError, match='Invalid module offset delta'):
        module_symbols.adjust_procref_module_offsets(symbols, 0, -1)

def test_adjust_dbi_module_cbuf_syms():
    dbi = bytearray(64)
    struct.pack_into('<i', dbi, 0, -1)
    mod = bytearray(64)
    struct.pack_into('<H', mod, 34, 11)
    struct.pack_into('<I', mod, 36, 570976)
    names = b'm.obj\x00obj\x00'
    payload = bytes(mod) + names + b'\x00' * ((-len(names)) % 4)
    struct.pack_into('<I', dbi, 24, len(payload))
    full = bytes(dbi) + payload
    out = module_symbols.adjust_dbi_module_cbuf_syms(full, 0, 20)
    assert struct.unpack_from('<I', out, 64 + 36)[0] == 570996
    assert out[:64 + 36] == full[:64 + 36] and out[64 + 40:] == full[64 + 40:]
    with pytest.raises(PdbError, match='module_index_not_found_in_dbi'):
        module_symbols.adjust_dbi_module_cbuf_syms(full, 3, 20)
    with pytest.raises(PdbError, match='Invalid DBI module index'):
        module_symbols.adjust_dbi_module_cbuf_syms(full, -1, 20)
    with pytest.raises(PdbError, match='Invalid DBI symbol byte delta'):
        module_symbols.adjust_dbi_module_cbuf_syms(full, 0, -20)
