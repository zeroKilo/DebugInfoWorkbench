"""MSF7 global-symbol hash index inspection/rebuilding (GSI v1).

Implements the indexed CodeView S_PROCREF lookup table. Never alters PSI
(public-address hash) because S_PUB32 identities and offsets are preserved.
"""
import struct
from collections import defaultdict
from .errors import PdbError
from . import procedures

BUCKETS=4096
BITMAP_WORDS=129
HEADER=(0xffffffff,0xf12f091a)


def hash_v1(name):
    name=name.encode('utf-8') if isinstance(name,str) else name
    result=0
    for i in range(0,len(name)//4*4,4):result ^= int.from_bytes(name[i:i+4],'little')
    rest=name[len(name)//4*4:]
    if len(rest)>=2:result ^= int.from_bytes(rest[:2],'little')
    if len(rest)%2:result ^= rest[-1]
    result |= 0x20202020
    result ^= result>>11
    return (result^(result>>16))&0xffffffff

def _records(data):
    try: return procedures._raw_spans(data,1)
    except PdbError: return procedures._raw_spans(data,4)

def globals_by_offset(data, *, allow_data=False):
    """Return indexed global names; data kinds are admitted only by explicit opt-in."""
    result={}
    for start,end,kind in _records(data):
        if kind==0x110e:  # S_PUB32 is indexed by PSI, never GSI.
            continue
        if kind!=0x1125 and not (allow_data and kind in (0x110c, 0x110d)):
            raise PdbError('GSI reconstruction only supports S_PUB32/S_PROCREF global-symbol streams')
        body=data[start+4:end]
        if len(body)<11:raise PdbError('Truncated global S_PROCREF' if kind==0x1125 else 'Truncated global data symbol')
        endname=body.find(b'\0',10)
        if endname<0:raise PdbError('Unterminated global S_PROCREF' if kind==0x1125 else 'Unterminated global data symbol')
        if allow_data and (endname==10 or any(body[endname+1:])):raise PdbError('Invalid indexed symbol name or padding')
        result[start]=body[10:endname]
    return result

def decode(data,global_data, *, allow_data=False):
    """Independently check each hash bucket against actual symbol names/offsets."""
    if data is None or len(data)<16+BITMAP_WORDS*4:raise PdbError('Missing GSI index')
    signature,version,record_bytes,bucket_bytes=struct.unpack_from('<4I',data)
    if (signature,version)!=HEADER or record_bytes%8 or bucket_bytes<BITMAP_WORDS*4 or bucket_bytes%4 or 16+record_bytes+bucket_bytes!=len(data):
        raise PdbError('Unsupported GSI hash layout')
    record_count=record_bytes//8
    record_rows=[struct.unpack_from('<II',data,16+i*8) for i in range(record_count)]
    bitmap=struct.unpack_from('<%dI'%BITMAP_WORDS,data,16+record_bytes)
    if bitmap[-1]&~1:raise PdbError('Unexpected reserved GSI bitmap bits')
    nonempty=[i for i in range(BUCKETS) if bitmap[i//32]&(1<<(i%32))]
    nindexes=(bucket_bytes-BITMAP_WORDS*4)//4
    if nindexes!=len(nonempty):raise PdbError('GSI bitmap/bucket offset count mismatch')
    bucket_starts=struct.unpack_from('<%dI'%nindexes,data,16+record_bytes+BITMAP_WORDS*4) if nindexes else ()
    if any(x%12 for x in bucket_starts):raise PdbError('Malformed GSI bucket offset alignment')
    boundaries=[x//12 for x in bucket_starts]+[record_count]
    if boundaries and (boundaries[0]!=0 or any(b>=e for b,e in zip(boundaries,boundaries[1:]))):
        raise PdbError('Malformed GSI bucket boundaries')
    symbols=globals_by_offset(global_data, allow_data=allow_data)
    seen=set()
    for bucket,start,stop in zip(nonempty,boundaries,boundaries[1:]):
        for off,refcount in record_rows[start:stop]:
            if off==0 or off-1 not in symbols or refcount!=1 or off in seen:
                raise PdbError('GSI index contains dangling/duplicate/noncanonical symbol reference')
            if hash_v1(symbols[off-1])%BUCKETS!=bucket:
                raise PdbError('GSI name hash bucket disagrees with symbol record')
            seen.add(off)
    if seen!={offset+1 for offset in symbols}:
        raise PdbError('GSI does not index every global symbol exactly once')
    return {'entries':len(seen),'buckets':len(nonempty)}

def _encode_v1_index(rows, *, sort_key):
    """Common GSI/PSI wire framing; caller retains its producer sort policy."""
    buckets=defaultdict(list)
    for offset,name in rows:
        buckets[hash_v1(name)%BUCKETS].append((offset,name))
    bitmap=[0]*BITMAP_WORDS
    starts=[]; pairs=[]
    for bucket in sorted(buckets):
        bitmap[bucket//32]|=1<<(bucket%32)
        starts.append(len(pairs)*12)
        group=buckets[bucket]
        group.sort(key=sort_key)
        pairs.extend((off+1,1) for off,_ in group)
    blob=struct.pack('<4I',*HEADER,len(pairs)*8,BITMAP_WORDS*4+len(starts)*4)
    blob+=b''.join(struct.pack('<II',*pair) for pair in pairs)
    blob+=struct.pack('<%dI'%BITMAP_WORDS,*bitmap)
    blob+=struct.pack('<%dI'%len(starts),*starts) if starts else b''
    return blob

def rebuild(global_data, *, allow_data=False):
    """Build indexed global symbols using CodeView V1 hash and bucket maps."""
    symbols=globals_by_offset(global_data, allow_data=allow_data)
    # GSI compares byte length and ASCII-folded byte names; PSI uses its
    # established text-name order. Do not silently normalize either policy.
    blob=_encode_v1_index(symbols.items(), sort_key=lambda item:(
        len(item[1]),item[1].lower() if item[1].isascii() else item[1],item[0]))
    decode(blob,global_data, allow_data=allow_data)
    return blob

def rebuild_indexed(global_data, *, max_symbols=1000000):
    """Canonical V1 index over every indexed global-symbol family.

    Uses the read-only producer audit's symbol-name reader (S_UDT, S_CONSTANT,
    data, local/global references) and validates the result with the same
    independent reader. No writer admission is implied beyond the returned blob.
    """
    from .gsi_producer_audit import _inspect_gsi, _symbol_names
    names,counts,pub,total=_symbol_names(global_data,max_symbols)
    rows=[(off,value[0]) for off,value in names.items()]
    blob=_encode_v1_index(rows,sort_key=lambda item:(
        len(item[1]),item[1].lower() if item[1].isascii() else item[1],item[0]))
    _inspect_gsi(blob,names,max_symbols,canonical=False)
    return blob
