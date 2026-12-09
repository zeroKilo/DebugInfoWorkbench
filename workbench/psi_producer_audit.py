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
from .gsi_producer_audit import _inspect_gsi, _name


def _require(cond, msg):
    if not cond:
        raise PdbError('PRODUCER_PSI_' + msg)


def _source_hash(path):
    h=hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(1<<20),b''):
            h.update(chunk)
    return h.hexdigest()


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
    hash_bytes,address_bytes,*extensions=struct.unpack_from('<7I',index,0)
    _require(not any(extensions),'UNSUPPORTED_THUNK_OR_SECTION_LAYOUT')
    _require(hash_bytes>=16+516 and address_bytes%4==0 and
             28+hash_bytes+address_bytes==len(index),'PSI_SECTION_GEOMETRY')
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
    try:
        hash_records,buckets=_inspect_gsi(hashed,
               {off:(v[0],v[1]) for off,v in publics.items()},max_publics)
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
    _require(_source_hash(pdb.path)==original,'SOURCE_CHANGED_DURING_AUDIT')
    return {'status':'source_psi_public_index_verified_read_only',
            'source_sha256':original,'psi_stream':psi_id,'global_symbol_stream':symbols_id,
            'psi_sha256':hashlib.sha256(index).hexdigest(),
            'global_symbol_stream_sha256':hashlib.sha256(globals_data).hexdigest(),
            'symbol_framing':framing,'total_symbol_records':len(spans),
            'public_symbols':public_count,'hash_entries':hash_records,
            'nonempty_hash_buckets':buckets,'address_map_entries':public_count,
            'address_map_byte_offset':28+hash_bytes,
            'address_map_sha256':hashlib.sha256(index[28+hash_bytes:]).hexdigest(),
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
