"""Read-only protection of known native stream roles for type and public edits."""
import struct

from .errors import PdbError


def _protected_roles(pdb):
    """Return known non-public consumers; never infer unknown stream ownership."""
    protected={'MODULE_STREAM_ALIAS':{m.stream for m in pdb.modules() if m.stream!=0xffff}}
    raw=pdb.msf.read_stream(3)
    if raw is None or len(raw)<64:
        raise PdbError('PUBLIC_APPEND_DBI_HEADER')
    mod,contrib,section_map,files,servers=struct.unpack_from('<5i',raw,24)
    debug,ec=struct.unpack_from('<2i',raw,48)
    if min(mod,contrib,section_map,files,servers,debug,ec)<0 or debug%2:
        raise PdbError('PUBLIC_APPEND_DBI_SUBSTREAM_EXTENT')
    offset=64+mod+contrib+section_map+files+servers+ec
    if offset+debug!=len(raw):
        raise PdbError('PUBLIC_APPEND_DBI_SUBSTREAM_EXTENT')
    debug_roles={i for (i,) in struct.iter_unpack('<H',raw[offset:]) if i!=0xffff}
    if any(i>=len(pdb.msf.streams) or pdb.msf.stream_size(i) is None for i in debug_roles):
        raise PdbError('PUBLIC_APPEND_DBI_DEBUG_STREAM_ROLE')
    protected['DEBUG_STREAM_ALIAS']=debug_roles
    type_roles=set()
    for stream in (2,4):
        header=pdb.msf.read_stream_range(stream,0,24)
        if header is None or len(header)!=24:
            raise PdbError('PUBLIC_APPEND_TYPE_HEADER')
        type_roles.update(i for i in struct.unpack_from('<HH',header,20) if i!=0xffff)
    protected['TYPE_HASH_STREAM_ALIAS']=type_roles
    return protected

def _check_public_stream_roles(pdb,streams,fail):
    """Check shared DBI/module/type role references before changing streams."""
    for reason,refs in _protected_roles(pdb).items():
        if streams & refs:
            fail(reason)

def _check_composed_type_roles(pdb,fail):
    """Keep the TPI and its writable hash disjoint from all other known roles."""
    hs=struct.unpack_from('<H',pdb.msf.read_stream_range(2,0,24),20)[0]
    changed={2} if hs==0xffff else {2,hs}
    roles=_protected_roles(pdb)
    if changed & (roles['MODULE_STREAM_ALIAS'] | roles['DEBUG_STREAM_ALIAS']):
        fail('COMPOSED_TYPE_DBI_ALIAS')
    ipi=struct.unpack_from('<HH',pdb.msf.read_stream_range(4,0,24),20)
    if changed & set(ipi):
        fail('COMPOSED_TYPE_IPI_ALIAS')
    return changed

def _named_roles(pdb, fail):
    """Read stream numbers from the bounded PDB Info named stream map."""
    data = pdb.msf.read_stream(1)
    if not data or len(data) < 32 or struct.unpack_from('<I', data)[0] != 20000404:
        fail('UNSUPPORTED_NAMED_STREAM_HEADER')
    pos = 28

    def word():
        nonlocal pos
        if pos + 4 > len(data):
            fail('NAMED_STREAM_BOUNDS')
        value = struct.unpack_from('<I', data, pos)[0]
        pos += 4
        return value

    size = word()
    strings = pos
    pos += size
    count, capacity = word(), word()
    if not capacity or count > capacity:
        fail('NAMED_STREAM_CAPACITY')

    def bitmap():
        nonlocal pos
        words = word()
        if words > (capacity + 31) // 32 or pos + 4 * words > len(data):
            fail('NAMED_STREAM_BITMAP')
        start = pos
        pos += words * 4
        if words and words * 32 > capacity:
            last = struct.unpack_from('<I', data, pos - 4)[0]
            if last >> (capacity - 32 * (words - 1)):
                fail('NAMED_STREAM_BITMAP')
        return memoryview(data)[start:pos]

    present, deleted = bitmap(), bitmap()
    if (sum(v.bit_count() for v in present) != count or any(a & b for a,b in zip(present,deleted))
            or pos + count * 8 > len(data)):
        fail('NAMED_STREAM_ENTRIES')
    roles = set()
    last_nul = data.rfind(b'\0', strings, strings + size)
    for _ in range(count):
        name, stream = word(), word()
        if (strings + name >= last_nul or not data[strings + name] or
                stream >= len(pdb.msf.streams) or pdb.msf.stream_size(stream) is None):
            fail('NAMED_STREAM_ENTRY')
        roles.add(stream)
    return roles

def _check_type_stream_roles(pdb, fail):
    """Guard both streams even when the editor only changes type records."""
    changed = _check_composed_type_roles(pdb, fail)
    dbi = pdb.dbi()
    if any(dbi[k] in changed for k in ('symbol_stream', 'global_stream', 'public_stream')):
        fail('TYPE_SYMBOL_STREAM_ALIAS')
    if changed & _named_roles(pdb, fail):
        fail('TYPE_NAMED_STREAM_ALIAS')

def _check_block_roles(pdb, fail):
    """Bound the roles observed in the block-start structure append profile."""
    _check_type_stream_roles(pdb, fail)
    msf = pdb.msf
    raw = msf.read_stream(3)
    machine, = struct.unpack_from('<H',raw,58)
    debug, = struct.unpack_from('<I',raw,48)
    if (debug not in (22,24) or raw[40:44] != bytes(4) or raw[8:12] == bytes(4)
            or raw[8:12] != msf.read_stream_range(1,8,4)):
        fail('BLOCK_DBI_LAYOUT')
    slots = {i:s for i,(s,) in enumerate(struct.iter_unpack('<H',raw[-debug:])) if s!=0xffff}
    if set(slots) != {0x14c:{0,5,9}, 0x8664:{5}}.get(machine):
        fail('BLOCK_DEBUG_SLOTS')
    ipi = msf.read_stream_range(4,0,24)
    ih, aux = struct.unpack_from('<HH',ipi,20)
    if struct.unpack_from('<III',ipi) != (20040203,56,4096) or aux!=0xffff:
        fail('BLOCK_IPI_LAYOUT')
    dbi = pdb.dbi()
    roles = [ih, *slots.values(), dbi['symbol_stream'], dbi['global_stream'], dbi['public_stream']]
    roles.extend(m.stream for m in pdb.modules() if m.stream!=0xffff)
    if (len(roles) != len(set(roles)) or set(roles) & _named_roles(pdb, fail) or
            any(not 5<=i<len(msf.streams) or not msf.stream_size(i) for i in roles)):
        fail('BLOCK_STREAM_ROLES')
