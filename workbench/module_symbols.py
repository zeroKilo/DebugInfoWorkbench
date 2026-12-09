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
        result.append(ModuleInfo(len(result), stream, symbol_bytes, name, objname))
    if pos != stop:
        raise PdbError('DBI module info length mismatch')
    return result


def _record_at(module_data, ref_offset, symbol_bytes):
    """Read an existing, fully framed module symbol at its exact offset."""
    limit = 4 + symbol_bytes
    if (len(module_data) < limit or module_data[:4] != b'\x04\x00\x00\x00'
            or ref_offset < 4 or ref_offset + 4 > limit or ref_offset % 4):
        raise PdbError('Malformed module symbol prefix/reference offset')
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
    if not section or not proc_len or scope_end <= ref_offset or scope_end + 4 > limit:
        raise PdbError('Missing procedure location/range/scope end')
    end_len, end_kind = struct.unpack_from('<HH', module_data, scope_end)
    if end_len != 2 or end_kind != S_END:
        raise PdbError('Procedure scope does not end at S_END')
    name_end = body.find(b'\0', 35)
    if name_end < 0:
        raise PdbError('Unterminated module procedure name')
    name = body[35:name_end].decode('utf-8', 'replace')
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
        name = body[10:term].decode('utf-8', 'replace')
        mod = modlist[module_index]
        if mod.stream == 0xffff:
            raise PdbError('S_PROCREF targets a missing module stream')
        if mod.stream not in cache:
            cache[mod.stream] = pdb.msf.read_stream(mod.stream)
        procname, section, offs, length, typ, typeoff, rec_kind, scope_end = _record_at(
            cache[mod.stream], modoff, mod.symbol_bytes)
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
