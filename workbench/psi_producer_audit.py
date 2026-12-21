"""Step 4C: conservative, source-pinned *read-only* public-symbol index audit.

Recognizes one original producer layout: zero-thunk PSI header, a conventional
GSI-style name hash section, and a complete sorted address-to-S_PUB32 map.
All relationships refer to original global-symbol byte offsets (NOT TPI/IPI).
A successful audit does not certify a PSI writer, owner relocation or C13.
"""
from collections import Counter
import hashlib
import struct

from . import procedures
from .errors import PdbError
from .gsi_producer_audit import _BUCKETS, _hash_v1, _inspect_gsi, _name

def _require(cond, msg):
    if not cond:
        raise PdbError('PRODUCER_PSI_' + msg)

def _source_hash(path):
    h=hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(1<<20),b''):
            h.update(chunk)
    return h.hexdigest()

def _section_contributions(pdb):
    """Bounded DBI section-contribution rows: (section, offset, size), read-only."""
    data=pdb.msf.read_stream(3)
    _require(data is not None and len(data)>=64,'DBI_HEADER')
    modinfo,secsize=struct.unpack_from('<ii',data,24)
    start=64+modinfo
    _require(modinfo>=0 and secsize>=4 and start+secsize<=len(data),'DBI_SECTION_CONTRIBUTION')
    _require(struct.unpack_from('<I',data,start)[0]==0xf12eba2d,'DBI_SECTION_CONTRIBUTION_VERSION')
    rows=[]
    for p in range(start+4,start+secsize-27,28):
        isect,_,offset,size,_,imod,_,_,_=struct.unpack_from('<H2siiIH2sII',data,p)
        rows.append((isect,offset,size))
    return rows

def _coff_short_name_buckets(pdb,publics):
    """LLD/LLVM hashes BulkPublic::Name through a C string (strlen). A COFF short
    name of exactly 8 bytes has no NUL terminator, so the V1 hash reads the
    next COFF symbol fields: the object-relative Value (little endian, stopped
    at the first NUL byte). That Value is recovered as the public offset minus
    the covering DBI section-contribution offset. Return {record offset:
    allowed buckets} only for names where a computed bucket differs from the
    plain name hash. Read-only; never widens any writer admission."""
    try:
        contributions=_section_contributions(pdb)
    except PdbError:
        return {}
    out={}
    for off,(name,_kind,segment,offset) in publics.items():
        if len(name)!=8:continue
        plain=_hash_v1(name)%_BUCKETS
        allowed={plain}
        for isect,base,size in contributions:
            if isect==segment and base<=offset<base+size:
                value=offset-base
                tail=value.to_bytes(4,'little').split(b'\0')[0]
                if len(tail)==4:continue
                allowed.add(_hash_v1(name+tail)%_BUCKETS)
        if len(allowed)>1:out[off]=allowed
    return out

def _thunk_layout(index,hash_bytes,address_bytes,fields,publics):
    """Validate the observed PSI thunk map + section map (read-only).

    fields = (nThunks, cbSizeOfThunk, isectThunkTable, offThunkTable, nSects).
    A thunk target is a flat offset mapped through the SO section map to a
    (section, offset) pair that must be the address of an S_PUB32 record.
    Returns the number of verified thunk targets.
    """
    nThunks,cbSizeOfThunk,isectThunkTable,offThunkTable,nSects=fields
    _require(nThunks>0 and cbSizeOfThunk>0 and nSects>0 and 1<=isectThunkTable<=0xffff,'THUNK_LAYOUT')
    tail=28+hash_bytes+address_bytes
    _require(tail+nThunks*4+nSects*8==len(index),'THUNK_SECTION_GEOMETRY')
    smap=[struct.unpack_from('<IHH',index,tail+nThunks*4+i*8) for i in range(nSects)]
    _require(all(0<isect<0xffff for _off,isect,_pad in smap) and
             all(smap[i][0]<smap[i+1][0] for i in range(nSects-1)),'THUNK_SECTION_MAP')
    _require(any(isect==isectThunkTable for _off,isect,_pad in smap),'THUNK_TABLE_SECTION')
    addresses={(v[2],v[3]) for v in publics.values()}
    for v in struct.unpack_from('<%dI'%nThunks,index,tail):
        hit=None
        for i in range(nSects-1,-1,-1):
            if v>=smap[i][0]:
                hit=i
                break
        _require(hit is not None,'THUNK_TARGET_UNMAPPED')
        isect,poff=smap[hit][1],v-smap[hit][0]
        _require((isect,poff) in addresses,'THUNK_TARGET_NOT_A_PUBLIC_ADDRESS')
    lo,hi=offThunkTable,offThunkTable+nThunks*cbSizeOfThunk
    _require(all(not (seg==isectThunkTable and lo<=off<hi) for seg,off in addresses),
             'THUNK_TABLE_OVERLAPS_PUBLIC')
    return nThunks

def inspect(pdb, *, max_psi_bytes=64*1024*1024,
            max_symbol_bytes=64*1024*1024, max_publics=200000,
            max_symbols=200000, max_source_bytes=256*1024*1024):
    """Validate original physical PSI-to-S_PUB32 index geometry, never write.

    Named hash uses source bytes and producer's known V1 name bucket scheme;
    address map is a one-to-one sorted permutation of physical public offsets.
    Reject unknown PSI header extensions rather than treating them as safe.
    """
    for budget in (max_psi_bytes,max_symbol_bytes,max_publics,max_symbols,max_source_bytes):
        _require(type(budget) is int and budget>0, 'INVALID_BUDGET')
    _require(pdb.path.stat().st_size<=max_source_bytes,'SOURCE_BUDGET')
    original=_source_hash(pdb.path)
    dbi=pdb.dbi()
    symbols_id=dbi['symbol_stream']
    psi_id=dbi['public_stream']
    n=len(pdb.msf.streams)
    _require(symbols_id not in (0xffff,0,1,2,3,4) and
             psi_id not in (0xffff,0,1,2,3,4,symbols_id) and
             symbols_id<n and psi_id<n,'STREAM_ROLE')
    sizes={s:pdb.msf.stream_size(s) for s in (symbols_id,psi_id)}
    _require(sizes[symbols_id] is not None and sizes[symbols_id]<=max_symbol_bytes,
             'GLOBAL_SYMBOL_BUDGET')
    _require(sizes[psi_id] is not None and 44<=sizes[psi_id]<=max_psi_bytes,
             'PSI_BUDGET')
    globals_data=pdb.msf.read_stream(symbols_id)
    index=pdb.msf.read_stream(psi_id)
    _require(index is not None and len(index)>=44,'PSI_TRUNCATED')
    hash_bytes,address_bytes,nThunks,cbSizeOfThunk,isectThunkTable,offThunkTable,nSects=struct.unpack_from('<7I',index,0)
    thunked=any((nThunks,cbSizeOfThunk,isectThunkTable,offThunkTable,nSects))
    _require(hash_bytes>=16+516 and address_bytes%4==0,'PSI_SECTION_GEOMETRY')
    _require(thunked or 28+hash_bytes+address_bytes==len(index),'PSI_SECTION_GEOMETRY')
    public_count=address_bytes//4
    _require(public_count<=max_publics,'PUBLIC_COUNT_BUDGET')
    try:
        spans=procedures._raw_spans(globals_data,1)
        framing='packed'
    except PdbError:
        spans=procedures._raw_spans(globals_data,4)
        framing='aligned4'
    _require(len(spans)<=max_symbols,'TOTAL_SYMBOL_COUNT_BUDGET')
    publics={}
    zero_section_publics=0
    for a,b,kind in spans:
        if kind!=0x110e:continue
        body=globals_data[a+4:b]
        _require(len(body)>=11,'TRUNCATED_PUBLIC')
        try:
            name=_name(body,10)
        except PdbError as exc:
            raise PdbError('PRODUCER_PSI_BAD_PUBLIC_NAME:'+str(exc)) from exc
        offset=struct.unpack_from('<I',body,4)[0]
        segment=struct.unpack_from('<H',body,8)[0]
        zero_section_publics += int(segment==0)
        _require(a not in publics,'DUPLICATE_PHYSICAL_PUBLIC')
        publics[a]=(name,kind,segment,offset)
    _require(len(publics)==public_count,'PUBLIC_COUNT_DISAGREEMENT')
    hashed=index[28:28+hash_bytes]
    # LLD 19 hashes an 8-byte COFF short name via strlen; the hash then
    # includes the following COFF Value bytes. Accept only buckets computed
    # from a covering section-contribution value for such names.
    exceptions=_coff_short_name_buckets(pdb,publics) if any(len(v[0])==8 for v in publics.values()) else {}
    try:
        hash_records,buckets=_inspect_gsi(hashed,
               {off:(v[0],v[1]) for off,v in publics.items()},max_publics,
               bucket_exceptions=exceptions)
    except PdbError as exc:
        raise PdbError('PRODUCER_PSI_PUBLIC_HASH:'+str(exc)) from exc
    _require(hash_records==public_count,'PUBLIC_HASH_ENTRY_COUNT')
    previous=None;seen=set();same_address=0
    for j in range(public_count):
        off=struct.unpack_from('<I',index,28+hash_bytes+4*j)[0]
        _require(off in publics,'ADDRESS_MAP_DANGLING_PUBLIC_OFFSET')
        _require(off not in seen,'ADDRESS_MAP_DUPLICATE_PUBLIC_OFFSET')
        seen.add(off)
        cur=(publics[off][2],publics[off][3])
        _require(previous is None or previous<=cur,'ADDRESS_MAP_ORDER')
        same_address+=int(previous==cur)
        previous=cur
    _require(len(seen)==len(publics),'INCOMPLETE_ADDRESS_MAP_COVERAGE')
    thunk_targets=0
    if thunked:
        thunk_targets=_thunk_layout(index,hash_bytes,address_bytes,
            (nThunks,cbSizeOfThunk,isectThunkTable,offThunkTable,nSects),publics)
    _require(_source_hash(pdb.path)==original,'SOURCE_CHANGED_DURING_AUDIT')
    return {'status':'source_psi_public_index_verified_read_only',
            'source_sha256':original,'psi_stream':psi_id,'global_symbol_stream':symbols_id,
            'psi_sha256':hashlib.sha256(index).hexdigest(),
            'global_symbol_stream_sha256':hashlib.sha256(globals_data).hexdigest(),
            'coff_short_name_strlen_exceptions':len(exceptions),
            'symbol_framing':framing,'total_symbol_records':len(spans),
            'public_symbols':public_count,'hash_entries':hash_records,
            'nonempty_hash_buckets':buckets,'address_map_entries':public_count,
            'address_map_byte_offset':28+hash_bytes,
            'address_map_sha256':hashlib.sha256(index[28+hash_bytes:28+hash_bytes+address_bytes]).hexdigest(),
            'thunk_entries':nThunks,'thunk_targets_verified':thunk_targets,
            'section_map_entries':nSects,
            'psi_thunk_layout':'verified_read_only' if thunked else 'zero_thunk',
            'same_section_address_adjacent_entries':same_address,
            'zero_section_publics':zero_section_publics,
            'hash_entry_encoding':'original_global_symbol_offset_plus_one',
            'address_entry_encoding':'original_global_symbol_record_offset',
            'type_index_fields_in_psi':0,
            'producer_index_writer_authorized':False,
            'whole_pdb_dependency_closure_certified':False,
            'native_abi_certified':False,'seed_promotion_authorized':False,
            'explicit_holds':['NO_PSI_INDEX_REBUILD_OR_PRODUCER_RELOCATION_AUTHORIZATION',
                              'OTHER_PSI_PRODUCER_LAYOUTS_UNSUPPORTED',
                              'DUPLICATE_ADDRESS_SEMANTICS_NOT_INFERRED_FROM_ORDER',
                              'C11_C13_AND_IPI_REFERENCE_CLOSURE_UNCERTIFIED'] +
                            (['ZERO_SECTION_PUBLIC_NATIVE_MAPPING_UNCERTIFIED']
                             if zero_section_publics else [])}
