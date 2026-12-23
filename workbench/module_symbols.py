"""Strict, non-inferential MSF7 DBI module and S_PROCREF inspection.

Only existing module-backed S_[GL]PROC32 records may be linked. The module,
procedure scope, offsets and public identity must already exist. We never
synthesize module streams, function lengths, unwind ranges, or certification.
"""
from dataclasses import dataclass
import struct
from .errors import PdbError
from . import procedures

S_PROCREF = 0x1125
S_LPROCREF = 0x1127
S_END = 0x0006
S_BLOCK32 = 0x1103
S_SEPCODE = 0x1132
S_THUNK32 = 0x1102
S_INLINESITE = 0x114d
S_INLINESITE_END = 0x114e
S_INLINESITE2 = 0x115d

@dataclass(frozen=True)
class ModuleInfo:
    index: int  # Zero-based DBI module ordinal; S_PROCREF.imod is one-based
    stream: int
    symbol_bytes: int
    name: str
    object_name: str

@dataclass(frozen=True)
class ProcedureReference:
    name: str
    module_index: int
    module_stream: int
    module_offset: int
    reference_offset: int
    section: int
    offset: int
    length: int
    type_index: int
    type_field_offset: int
    record_kind: int
    record_end: int

def decode_imod(raw_imod, module_count):
    """Decode a raw one-based S_PROCREF imod to a zero-based DBI ordinal.

    Never alias legacy invalid imod=0 to module zero. All callers agree on the
    same conversion and fail closed before accessing a module stream.
    """
    if (type(raw_imod) is not int or type(module_count) is not int or
            raw_imod < 1 or raw_imod > 0xffff or raw_imod > module_count):
        raise PdbError('S_PROCREF one-based imod out of range')
    return raw_imod - 1

def encode_imod(module_index):
    """Encode a normalized zero-based API module ordinal as CodeView imod."""
    if type(module_index) is not int or not 0 <= module_index < 0xffff:
        raise PdbError('S_PROCREF normalized module index out of 16-bit range')
    return module_index + 1

def _cstring(data, offset, end):
    if offset >= end:
        raise PdbError('Missing DBI module string')
    term = data.find(b'\0', offset, end)
    if term < 0:
        raise PdbError('Unterminated DBI module string')
    return data[offset:term].decode('utf-8', 'replace'), term + 1

def modules(pdb):
    """Read DBI modules with zero-based Python/API ordinals."""
    return [mod for mod, _, _ in _descriptors(pdb)]

def _descriptors(pdb):
    """Keep the original C11 and C13 extents for read-only stream audits."""
    dbi = pdb.msf.read_stream(3)
    if dbi is None or len(dbi) < 64 or struct.unpack_from('<i', dbi)[0] != -1:
        raise PdbError('Missing or unsupported DBI module header')
    mod_size = struct.unpack_from('<I', dbi, 24)[0]
    if 64 + mod_size > len(dbi):
        raise PdbError('DBI module info substream is truncated')
    pos = 64
    stop = 64 + mod_size
    result = []
    while pos < stop:
        if pos + 64 > stop:
            raise PdbError('Truncated DBI module info record')
        stream = struct.unpack_from('<H', dbi, pos + 34)[0]
        symbol_bytes, c11, c13 = struct.unpack_from('<III', dbi, pos + 36)
        name, cursor = _cstring(dbi, pos + 64, stop)
        objname, cursor = _cstring(dbi, cursor, stop)
        end = (cursor + 3) & ~3
        if end > stop or any(dbi[cursor:end]):
            raise PdbError('Malformed DBI module name padding')
        pos = end
        if stream == 0xffff:
            if symbol_bytes or c11 or c13:
                raise PdbError('Module with no stream declares module payload')
        else:
            if stream >= len(pdb.msf.streams) or pdb.msf.stream_size(stream) is None:
                raise PdbError('DBI module stream index out of range')
            size = pdb.msf.stream_size(stream)
            if symbol_bytes + c11 + c13 + 4 > size:
                raise PdbError('Module stream shorter than declared symbol/line payload')
        result.append((ModuleInfo(len(result), stream, symbol_bytes, name, objname), c11, c13))
    if pos != stop:
        raise PdbError('DBI module info length mismatch')
    return result

def _procedure_starts(data, symbol_bytes, *, modern_only=False, max_records=None, spans=None):
    """Scan once from the signature to the DBI boundary, matching lexical scopes."""
    if data[:4] != b'\x04\0\0\0' or not 4 <= symbol_bytes <= len(data) or symbol_bytes % 4:
        raise PdbError('Malformed module symbol region')
    limit = symbol_bytes
    legacy = False
    # Older line-free Workbench streams exclude the signature and have no
    # GlobalRefsSize trailer. Never extend a modern symbol region into C13.
    if not modern_only and len(data) == limit + 4 and any(data[limit:]):
        from .public_procedures import _split_line_free_module
        region, trailer, _ = _split_line_free_module(data, symbol_bytes)
        if not trailer:
            limit = len(region)
            legacy = True
    starts = set()
    stack = []
    pos = 4
    count = 0
    while pos < limit:
        count += 1
        if max_records is not None and count > max_records:
            raise PdbError('Module symbol record budget exceeded')
        size, kind = struct.unpack_from('<HH', data, pos)
        if legacy and not size and not kind and not stack:
            pos += 4
            continue
        end = pos + size + 2
        if size < 2 or end > limit or end % 4:
            raise PdbError('Malformed module symbol frame')
        if stack and pos >= stack[-1][1] and kind not in (S_END, S_INLINESITE_END):
            raise PdbError('Missing framed module scope end')
        if kind in (procedures.S_GPROC32, procedures.S_LPROC32, S_BLOCK32):
            block = kind == S_BLOCK32
            if end - pos < (23 if block else 40):
                raise PdbError('Truncated procedure or block')
            parent, stop = struct.unpack_from('<II', data, pos + 4)
            if stop < end or stop % 4 or stop + 4 > limit:
                raise PdbError('Module scope end outside symbol region')
            if block:
                if not stack or parent != stack[-1][0] or stop >= stack[-1][1]:
                    raise PdbError('Invalid nested block scope')
                length, off, sec = struct.unpack_from('<IIH', data, pos + 12)
                _, _, section, lo, hi = stack[-1][:5]
                if modern_only and (section != sec or not lo <= off < off + length <= hi):
                    raise PdbError('Block outside enclosing code range')
            else:
                if stack or parent:
                    raise PdbError('Unexpected nested procedure scope')
                starts.add(pos)
                length = struct.unpack_from('<I', data, pos + 16)[0]
                off, sec = struct.unpack_from('<IH', data, pos + 32)
                if spans is not None:
                    spans[(sec, off, length)] += 1
            stack.append((pos, stop, sec, off, off + length, S_END))
        elif kind == S_SEPCODE:
            if end - pos < 32:
                raise PdbError('Truncated separate code scope')
            parent, stop = struct.unpack_from('<II', data, pos + 4)
            if stop < end or stop % 4 or stop + 4 > limit:
                raise PdbError('Module scope end outside symbol region')
            if parent != (stack[-1][0] if stack else 0):
                raise PdbError('Invalid separate code scope parent')
            length = struct.unpack_from('<I', data, pos + 12)[0]
            off = struct.unpack_from('<I', data, pos + 20)[0]
            sec = struct.unpack_from('<H', data, pos + 28)[0]
            if spans is not None:
                spans[(sec, off, length)] += 1
            if stack and (sec != stack[-1][2] or not stack[-1][3] <= off < off + length <= stack[-1][4]):
                raise PdbError('Separate code scope outside enclosing code range')
            if stop > (stack[-1][1] if stack else limit):
                raise PdbError('Separate code scope outside enclosing scope')
            stack.append((pos, stop, sec, off, off + length, S_END))
        elif kind in (S_INLINESITE, S_INLINESITE2):
            if end - pos < (18 if kind == S_INLINESITE2 else 14):
                raise PdbError('Truncated inline site scope')
            parent, stop = struct.unpack_from('<II', data, pos + 4)
            if stop < end or stop % 4 or stop + 4 > limit:
                raise PdbError('Module scope end outside symbol region')
            if not stack or parent != stack[-1][0]:
                raise PdbError('Invalid nested inline site scope')
            if stop > stack[-1][1]:
                raise PdbError('Inline site end outside enclosing scope')
            stack.append((pos, stop, stack[-1][2], stack[-1][3], stack[-1][4], S_INLINESITE_END))
        elif kind == S_THUNK32:
            if end - pos < 25:
                raise PdbError('Truncated thunk scope')
            parent, stop = struct.unpack_from('<II', data, pos + 4)
            if stop < end or stop % 4 or stop + 4 > limit:
                raise PdbError('Module scope end outside symbol region')
            if parent != (stack[-1][0] if stack else 0):
                raise PdbError('Invalid thunk scope parent')
            off = struct.unpack_from('<I', data, pos + 16)[0]
            sec, length = struct.unpack_from('<HH', data, pos + 20)
            stack.append((pos, stop, sec, off, off + length, S_END))
        elif kind in (S_END, S_INLINESITE_END):
            if size != 2 or not stack or stack[-1][5] != kind or stack[-1][1] != pos:
                raise PdbError('Mismatched module scope terminator')
            stack.pop()
        pos = end
    if stack:
        raise PdbError('Unclosed module procedure scope')
    return starts, limit, count

def _strict_name(raw):
    try:
        if not raw:
            raise PdbError('Empty procedure name')
        return raw.decode('utf-8', 'strict')
    except UnicodeDecodeError as exc:
        raise PdbError('Invalid UTF-8 procedure name') from exc

def _record_at(module_data, ref_offset, symbol_bytes, *, scope_cache=None):
    """Require a framed procedure start and its own matched S_END."""
    if not isinstance(module_data, bytes):
        module_data = bytes(module_data)
    key = (module_data, symbol_bytes)
    if scope_cache is None:
        scope_cache = {}
    if key not in scope_cache:
        try:
            scope_cache[key] = _procedure_starts(module_data, symbol_bytes)
        except PdbError as exc:
            # Inventories may continue after a held reference. Cache failures too.
            scope_cache[key] = str(exc)
    entry = scope_cache[key]
    if isinstance(entry, str):
        raise PdbError(entry)
    starts, limit, _ = entry
    if ref_offset not in starts:
        raise PdbError('Reference is not a framed module procedure start')
    length, kind = struct.unpack_from('<HH', module_data, ref_offset)
    end = ref_offset + length + 2
    if length < 2 or end > limit:
        raise PdbError('Out-of-bounds module symbol record')
    if kind not in (procedures.S_GPROC32, procedures.S_LPROC32):
        raise PdbError('Procedure reference does not resolve to S_[GL]PROC32')
    body = module_data[ref_offset + 4:end]
    if len(body) < 36:
        raise PdbError('Truncated backing module procedure')
    scope_end = struct.unpack_from('<I', body, 4)[0]
    proc_len = struct.unpack_from('<I', body, 12)[0]
    ty, offs, section = struct.unpack_from('<IIH', body, 24)
    if not section or not proc_len or offs + proc_len > (1 << 32) or scope_end < end or scope_end + 4 > limit:
        raise PdbError('Missing procedure location/range/scope end')
    end_len, end_kind = struct.unpack_from('<HH', module_data, scope_end)
    if end_len != 2 or end_kind != S_END:
        raise PdbError('Procedure scope does not end at S_END')
    name_end = body.find(b'\0', 35)
    if name_end < 0:
        raise PdbError('Unterminated module procedure name')
    name = _strict_name(body[35:name_end])
    return name, section, offs, proc_len, ty, ref_offset + 4 + 24, kind, scope_end

def references(pdb, *, require_public=False):
    """Resolve S_PROCREF to the existing module S_[GL]PROC32 and exact public.

    This is read-only, and returns no inferred addresses, types, or signatures.
    This reader handles S_PROCREF; local-only S_LPROCREF records are not
    interpreted. Set require_public=True for an exact public identity guard.
    """
    symbols = pdb.msf.read_stream(pdb.dbi()['symbol_stream'])
    if symbols is None:
        raise PdbError('Global symbol stream absent')
    modlist = modules(pdb)
    # Packed global symbol framing is common; support checked zero-padded style.
    try:
        spans = procedures._raw_spans(symbols, 1)
    except PdbError:
        spans = procedures._raw_spans(symbols, 4)
    pubkeys = {(p.name, p.segment, p.offset) for p in pdb.publics()} if require_public else set()
    cache = {}
    scope_cache = {}
    result = []
    for start, end, kind in spans:
        if kind != S_PROCREF:
            continue
        body = symbols[start + 4:end]
        if len(body) < 11:
            raise PdbError('Truncated S_PROCREF')
        # 4-byte checksum; 4-byte module offset; 2-byte ONE-BASED imod.
        checksum, modoff, imod = struct.unpack_from('<IIH', body)
        term = body.find(b'\0', 10)
        if term < 0:
            raise PdbError('Malformed S_PROCREF name')
        module_index = decode_imod(imod, len(modlist))
        name = _strict_name(body[10:term])
        mod = modlist[module_index]
        if mod.stream == 0xffff:
            raise PdbError('S_PROCREF targets a missing module stream')
        if mod.stream not in cache:
            cache[mod.stream] = pdb.msf.read_stream(mod.stream)
        procname, section, offs, length, typ, typeoff, rec_kind, scope_end = _record_at(
            cache[mod.stream], modoff, mod.symbol_bytes, scope_cache=scope_cache)
        if name != procname:
            raise PdbError('S_PROCREF name does not match backing procedure')
        if require_public and (name, section, offs) not in pubkeys:
            raise PdbError('S_PROCREF has no exact matching public identity')
        result.append(ProcedureReference(name, module_index, mod.stream, modoff, start,
                                         section, offs, length, typ, typeoff,
                                         rec_kind, scope_end))
    return result

def association_candidates(pdb, identity=None):
    """Return reference-backed procedure evidence without modifying the PDB."""
    refs = references(pdb, require_public=True)
    if identity is None:
        return refs
    name, section, offset = identity
    return [r for r in refs if (r.name, r.section, r.offset) == identity]

def patch_module_type(stream, reference, new_type):
    """Replace only an existing untyped module procedure type field."""
    if reference.type_index:
        raise PdbError('Refusing to overwrite an already typed module procedure')
    if not isinstance(new_type, int) or new_type < 0x1000:
        raise PdbError('Invalid new procedure type index')
    before = struct.unpack_from('<I', stream, reference.type_field_offset)[0]
    if before:
        raise PdbError('Module procedure became typed before modification')
    updated = bytearray(stream)
    struct.pack_into('<I', updated, reference.type_field_offset, new_type)
    return bytes(updated)


S_REGREL32 = 0x1111
_SCOPE_RECORD_KINDS = {0x110f, 0x1110, 0x1103, 0x1132, 0x114d, 0x115d, 0x1102}

def insert_this_local(stream, symbol_bytes, procedure_offset, *, type_index, register,
                      offset=0, name='this'):
    """Insert an S_REGREL32 `this` child before one module procedure's closing S_END.

    `type_index` is the member function's this-pointer type (LF_MFUNCTION payload
    offset 8), `register`/`offset` describe the caller's verified local location
    (MSVC x64: register 0x14f/RSP, offset 8) and `name` is the local's spelling.
    Only the module stream is changed. The caller must also shift S_PROCREF module
    offsets for the same module (adjust_procref_module_offsets) and that module's
    DBI cbSyms (adjust_dbi_module_cbuf_syms) by the returned delta.
    Returns (new_stream, delta).
    """
    from . import procedures
    if not isinstance(stream, (bytes, bytearray)):
        raise PdbError('Invalid module stream')
    if type(symbol_bytes) is not int or not 4 <= symbol_bytes <= len(stream):
        raise PdbError('Invalid module symbol region')
    if type(procedure_offset) is not int or procedure_offset < 4:
        raise PdbError('Invalid module procedure offset')
    if type(type_index) is not int or type_index < 0x1000:
        raise PdbError('Invalid this-local type index')
    if type(register) is not int or register < 0 or register > 0xffff:
        raise PdbError('Invalid this-local register')
    if type(offset) is not int or not -0x80000000 <= offset <= 0x7fffffff:
        raise PdbError('Invalid this-local offset')
    if not isinstance(name, str) or not name or '\x00' in name:
        raise PdbError('Invalid this-local name')
    spans = [(s + 4, e + 4, k) for s, e, k in procedures._raw_spans(stream[4:symbol_bytes], 1)]
    start = next((i for i, (s, e, k) in enumerate(spans) if s == procedure_offset), None)
    if start is None or spans[start][2] not in (procedures.S_GPROC32, procedures.S_LPROC32):
        raise PdbError('this_local_requires_framed_module_procedure')
    stack = []
    end = None
    for s, e, k in spans[start:]:
        if k in _SCOPE_RECORD_KINDS:
            stack.append(S_INLINESITE_END if k in (S_INLINESITE, S_INLINESITE2) else S_END)
        elif k in (S_END, S_INLINESITE_END):
            if not stack or stack[-1] != k:
                raise PdbError('this_local_scope_terminator_mismatch')
            stack.pop()
            if not stack:
                end = s
                break
    if end is None:
        raise PdbError('this_local_scope_end_not_found')
    nb = name.encode('utf-8') + b'\x00'
    body = struct.pack('<IIH', offset, type_index, register) + nb
    pad = (-(4 + len(body))) % 4
    record = struct.pack('<HH', 2 + len(body) + pad, S_REGREL32) + body + b'\x00' * pad
    delta = len(record)
    new = bytearray(stream[:end] + record + stream[end:])
    for s, e, k in spans:
        if k not in _SCOPE_RECORD_KINDS:
            continue
        ns = s + delta if s >= end else s
        positions = [ns + 4, ns + 8]
        if k in (procedures.S_GPROC32, procedures.S_LPROC32, S_THUNK32):
            positions.append(ns + 12)
        for pos in positions:
            value = struct.unpack_from('<I', new, pos)[0]
            if value and value >= end:
                struct.pack_into('<I', new, pos, value + delta)
    return bytes(new), delta

def adjust_procref_module_offsets(symbols, inserted_at, delta, *, module_index=None):
    """Shift S_PROCREF/S_LPROCREF module offsets at or after an insertion point.

    S_PROCREF/S_LPROCREF module offsets are relative to their own DBI module
    stream, so pass the zero-based `module_index` of the edited module whenever
    the symbol stream names more than one module. With `module_index=None` every
    matching reference record at/after `inserted_at` is shifted (the single-module
    case, and the behavior of the previously private helper).
    """
    from . import procedures
    if type(inserted_at) is not int or inserted_at < 0:
        raise PdbError('Invalid module insertion point')
    if type(delta) is not int or delta < 0:
        raise PdbError('Invalid module offset delta')
    if module_index is not None and (type(module_index) is not int or not 0 <= module_index < 0xffff):
        raise PdbError('Invalid S_PROCREF module index')
    try:
        spans = procedures._raw_spans(symbols, 1)
    except PdbError:
        spans = procedures._raw_spans(symbols, 4)
    out = bytearray(symbols)
    for s, e, k in spans:
        if k in (S_PROCREF, S_LPROCREF):
            if module_index is not None:
                imod = struct.unpack_from('<H', out, s + 12)[0]
                if imod != encode_imod(module_index):
                    continue
            value = struct.unpack_from('<I', out, s + 8)[0]
            if value >= inserted_at:
                struct.pack_into('<I', out, s + 8, value + delta)
    return bytes(out)

def adjust_dbi_module_cbuf_syms(dbi, module_index, delta):
    """Add delta to one DBI module record's cbSyms (symbol_bytes) field."""
    if type(module_index) is not int or module_index < 0:
        raise PdbError('Invalid DBI module index')
    if type(delta) is not int or delta < 0:
        raise PdbError('Invalid DBI symbol byte delta')
    if len(dbi) < 64:
        raise PdbError('DBI too short')
    mod_size = struct.unpack_from('<I', dbi, 24)[0]
    pos = 64
    stop = 64 + mod_size
    mi = 0
    while pos < stop:
        if pos + 64 > stop:
            raise PdbError('Truncated DBI module info record')
        name, cursor = _cstring(dbi, pos + 64, stop)
        objname, cursor = _cstring(dbi, cursor, stop)
        end = (cursor + 3) & ~3
        if end > stop:
            raise PdbError('DBI module info length mismatch')
        if mi == module_index:
            value = struct.unpack_from('<I', dbi, pos + 36)[0]
            out = bytearray(dbi)
            struct.pack_into('<I', out, pos + 36, value + delta)
            return bytes(out)
        pos = end
        mi += 1
    raise PdbError('module_index_not_found_in_dbi')
