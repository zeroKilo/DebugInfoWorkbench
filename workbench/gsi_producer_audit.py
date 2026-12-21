"""Bounded independent inspection of compiler-produced GSI global-symbol indexes.

This is intentionally separate from gsi.rebuild and canonical writer eligibility.
A validated producer index is *not* automatically an index we can regenerate.
"""
from collections import Counter
import struct

from .errors import PdbError
from . import codeview, procedures

_HEADER=(0xffffffff,0xf12f091a)
_BITMAP_WORDS=129
_BUCKETS=4096
_INDEXED_KINDS={0x1125:'S_PROCREF',0x1108:'S_UDT',
                0x1107:'S_CONSTANT',0x110d:'S_GDATA32',
                0x110c:'S_LDATA32',0x1113:'S_GTHREAD32',0x1127:'S_LPROCREF'}
_S_PUB32=0x110e


def _require(condition,code):
    if not condition:
        raise PdbError('PRODUCER_GSI_'+code)

def _name(body,offset):
    _require(0<=offset<len(body),'TRUNCATED_NAME')
    end=body.find(b'\0',offset)
    _require(end>offset,'MISSING_NAME')
    tail=body[end+1:]
    _require(tail in (b'', b'\xf1', b'\xf2\xf1', b'\xf3\xf2\xf1',
                      b'\x00', b'\x00\x00', b'\x00\x00\x00') and
             (not tail or (4+end+1+len(tail)) % 4 == 0),
             'NONZERO_RECORD_PADDING')
    return body[offset:end]

def _symbol_names(stream,max_symbols,*,direct_starts=(),local_refs=False):
    # Recognize both packed and four-byte-aligned global symbol records.
    try:
        spans=procedures._raw_spans(stream,1)
    except PdbError:
        spans=procedures._raw_spans(stream,4)
    _require(len(spans)<=max_symbols,'SYMBOL_COUNT_BUDGET')
    names={};counts=Counter();pub_count=0
    for start,end,kind in spans:
        body=stream[start+4:end]
        if kind==_S_PUB32:
            pub_count+=1
            continue
        if kind in (procedures.S_LPROC32, procedures.S_GPROC32) and start in direct_starts:
            continue
        _require(kind in _INDEXED_KINDS,'UNSUPPORTED_GLOBAL_SYMBOL_KIND')
        if kind in (0x1125,0x1127):
            _require(len(body)>=11,'TRUNCATED_PROCREF')
            # A compiler may legitimately use a nonzero reference type/offset.
            # The raw module identity is validated by the separate symbol graph.
            name=_name(body,10)
        elif kind==0x1108:
            _require(len(body)>=5,'TRUNCATED_UDT')
            name=_name(body,4)
        elif kind==0x1107:
            _require(len(body)>=7,'TRUNCATED_CONSTANT')
            value,pos=codeview.numeric_leaf(body,4)
            _require(value is not None,'UNSUPPORTED_NUMERIC_LEAF')
            name=_name(body,pos)
        else:
            # S_GDATA32, S_LDATA32 and S_GTHREAD32 share the same layout.
            _require(len(body)>=11,'TRUNCATED_GDATA32')
            name=_name(body,10)
        names[start]=(name,kind)
        counts[_INDEXED_KINDS[kind]]+=1
    return names,dict(sorted(counts.items())),pub_count,len(spans)

def _hash_v1(name):
    # Independent implementation of the CodeView case-insensitive V1 hash.
    acc=0
    n=len(name)
    for pos in range(0,n//4*4,4):
        acc^=int.from_bytes(name[pos:pos+4],'little')
    extra=name[n//4*4:]
    if len(extra)>=2:
        acc^=int.from_bytes(extra[:2],'little')
    if len(extra)&1:
        acc^=extra[-1]
    acc|=0x20202020
    acc^=acc>>11
    return (acc^(acc>>16))&0xffffffff

def _inspect_gsi(index,names,max_entries,*,canonical=False,bucket_exceptions=None):
    _require(index is not None and len(index)>=16+_BITMAP_WORDS*4,
             'MISSING_OR_TRUNCATED_GSI')
    sig,version,record_bytes,bucket_bytes=struct.unpack_from('<4I',index,0)
    _require((sig,version)==_HEADER,'UNSUPPORTED_HEADER')
    _require(record_bytes%8==0 and bucket_bytes>=_BITMAP_WORDS*4 and
             bucket_bytes%4==0 and 16+record_bytes+bucket_bytes==len(index),
             'INVALID_GSI_LENGTHS')
    count=record_bytes//8
    _require(count<=max_entries,'ENTRY_COUNT_BUDGET')
    bitmap=struct.unpack_from('<129I',index,16+record_bytes)
    _require(bitmap[-1] in (0,1),'RESERVED_BITMAP_BITS')
    if canonical:
        _require(bitmap[-1]==0,'RESERVED_BITMAP_BITS')
    buckets=[b for b in range(_BUCKETS) if bitmap[b//32]&(1<<(b%32))]
    bucket_off_bytes=bucket_bytes-_BITMAP_WORDS*4
    _require(bucket_off_bytes==len(buckets)*4,'BUCKET_OFFSET_COUNT')
    starts=list(struct.unpack_from('<%dI'%len(buckets),index,16+record_bytes+_BITMAP_WORDS*4)) if buckets else []
    _require((not starts and not count) or (starts and starts[0]==0 and
             all(x%12==0 for x in starts)),'BUCKET_OFFSET_ALIGNMENT')
    boundary=[x//12 for x in starts]+[count]
    _require(all(s<e<=count for s,e in zip(boundary,boundary[1:])),
             'BUCKET_BOUNDARIES')
    seen=set()
    for bucket,start,stop in zip(buckets,boundary,boundary[1:]):
        previous=None
        for idx in range(start,stop):
            offset,ref=struct.unpack_from('<II',index,16+idx*8)
            _require(offset>0 and offset-1 in names and offset not in seen,
                     'DANGLING_DUPLICATE_OR_NONCANONICAL_REFERENCE')
            # The second word is a compiler-written reference count. Only the
            # synthetic canonical profile requires the fixed value 1.
            if canonical:
                _require(ref==1,'DANGLING_DUPLICATE_OR_NONCANONICAL_REFERENCE')
            symbol_name,_kind=names[offset-1]
            allowed=None if bucket_exceptions is None else bucket_exceptions.get(offset-1)
            if allowed is None:
                _require(_hash_v1(symbol_name)%_BUCKETS==bucket,'WRONG_NAME_BUCKET')
            else:
                _require(bucket in allowed,'WRONG_NAME_BUCKET')
            if canonical:
                _require(symbol_name.isascii(),'UNQUALIFIED_NAME_ORDER')
                key=(len(symbol_name),symbol_name.lower(),offset)
                _require(previous is None or previous<key,'BUCKET_ORDER')
                previous=key
            seen.add(offset)
    _require(seen=={offset+1 for offset in names},'INCOMPLETE_INDEX_COVERAGE')
    return count,len(buckets)

def _inspect_shared_indexes(pdb, direct_starts, max_symbols, max_bytes):
    """Prove the two packed indexes exclude every separately verified direct record."""
    dbi=pdb.dbi()
    sid,pid,gid=(dbi[k] for k in ('symbol_stream','public_stream','global_stream'))
    _require(len({sid,pid,gid})==3 and all(5<=i<len(pdb.msf.streams) and
             pdb.msf.stream_size(i) is not None and pdb.msf.stream_size(i)<=max_bytes
             for i in (sid,pid,gid)), 'SHARED_STREAM_ROLES_OR_BUDGET')
    raw=pdb.msf.read_stream(sid)
    names,_,count,total=_symbol_names(raw,max_symbols,direct_starts=direct_starts)
    _require(direct_starts and len(names)+count+len(direct_starts)==total,'DIRECT_COVERAGE')
    entries,_=_inspect_gsi(pdb.msf.read_stream(gid),names,max_symbols,canonical=True)
    pubs={}
    for pos,end,kind in procedures._raw_spans(raw,1):
        _require(pos%4==end%4==0,'SHARED_ALIGNMENT')
        if kind==_S_PUB32:
            pubs[pos]=(_name(raw[pos+4:end],10),kind)
    psi=pdb.msf.read_stream(pid)
    _require(len(psi)>=28,'SHARED_PSI_HEADER')
    hashed=struct.unpack_from('<I',psi)[0]
    _inspect_gsi(psi[28:28+hashed],pubs,max_symbols,canonical=True)
    return dict(symbol_records=total,indexed_entries=entries,
                unindexed_direct_records=len(direct_starts))

def inspect(pdb,max_global_bytes=64*1024*1024,max_gsi_bytes=64*1024*1024,
            max_entries=50000,max_symbols=100000):
    """Validate observed compiler global index against original raw symbol bytes.

    `pdb` is an already open Workbench PDB. The report never authorizes
    canonical GSI rebuild, PSI rewrites, or candidate serialization.
    """
    for amount in (max_global_bytes,max_gsi_bytes,max_entries,max_symbols):
        _require(type(amount)==int and amount>0,'INVALID_BUDGET')
    dbi=pdb.dbi();sid=dbi['symbol_stream'];gid=dbi['global_stream']
    _require(sid!=0xffff and gid!=0xffff and sid not in (0,1,2,3,4) and
             gid not in (0,1,2,3,4) and sid!=gid,'INVALID_DBI_STREAM_IDS')
    msf=pdb.msf
    _require(sid<len(msf.streams) and gid<len(msf.streams),
             'STREAM_ID_OUT_OF_RANGE')
    symbols_length=msf.stream_size(sid)
    gsi_length=msf.stream_size(gid)
    _require(symbols_length is not None and gsi_length is not None and
             symbols_length<=max_global_bytes and gsi_length<=max_gsi_bytes,
             'STREAM_BUDGET')
    raw=msf.read_stream(sid);hashraw=msf.read_stream(gid)
    names,kinds,public_count,symbol_count=_symbol_names(raw,max_symbols)
    entries,buckets=_inspect_gsi(hashraw,names,max_entries)
    return {'status':'source_global_index_verified','scope':'PRODUCER_GSI_READ_ONLY',
            'global_stream':sid,'gsi_stream':gid,
            'indexed_entries':entries,'nonempty_hash_buckets':buckets,
            'symbol_records':symbol_count,'separate_public_records':public_count,
            'indexed_symbol_families':kinds,
            'source_index_consistent':True,'canonical_gsi_writer_compatible':False,
            'producer_rebuild_certified':False,'psi_semantics_certified':False,
            'graph_write_authorized':False,'seed_promotion_authorized':False,
            'explicit_holds':['MIXED_GLOBAL_FAMILIES_ARE_READ_ONLY',
               'OTHER_PRODUCER_GSI_LAYOUTS_NOT_CERTIFIED',
               'PSI_AND_UNMODELED_GLOBAL_SYMBOLS_NOT_COVERED',
               'NO_CANDIDATE_REBUILD_OR_ROLLBACK_AUTHORIZATION']}

def inspect_profile(pdb, *, max_type_bytes=64*1024*1024,
                    max_modules=100000, **budgets):
    """Bounded producer compatibility profile, without enabling any writers.

    Indexed TPI and IPI are inspected using the existing strict readback
    verifier. DBI module line substream extents are measured independently.
    PSI is deliberately a hold: this does not decode its address indexes.
    """
    from . import indexed_tpi, module_symbols
    _require(type(max_type_bytes)==int and max_type_bytes>0 and
             type(max_modules)==int and max_modules>0,
             'INVALID_BUDGET')
    gsi_report=inspect(pdb,**budgets)
    msf=pdb.msf
    type_meta={}
    for name,stream in (('TPI',2),('IPI',4)):
        raw=msf.read_stream(stream)
        _require(raw is not None and len(raw)>=56 and len(raw)<=max_type_bytes,
                 'TRUNCATED_OR_OVERSIZE_TYPE_STREAM')
        hs,aux=struct.unpack_from('<HH',raw,20)
        if hs==0xffff:
            _require(aux==0xffff,'UNSUPPORTED_HASHLESS_TYPE_AUX')
            type_meta[name]={'mode':'hashless','record_count':len(pdb.tpi()['records'] if stream==2 else pdb.ipi()['records'])}
        else:
            _require(hs<len(msf.streams),'TYPE_HASH_STREAM_OUT_OF_RANGE')
            meta=indexed_tpi.inspect(raw,msf.read_stream(hs))
            type_meta[name]={'mode':'indexed_v80','hash_stream':hs,
                             'record_count':meta['record_count'],
                             'sparse_entries':len(meta['offsets'])}
    dbi=msf.read_stream(3)
    _require(dbi is not None and len(dbi)>=64,'TRUNCATED_DBI')
    mod_bytes=struct.unpack_from('<I',dbi,24)[0]
    _require(64+mod_bytes<=len(dbi),'TRUNCATED_MODULE_DESCRIPTORS')
    p=64;stop=64+mod_bytes;modules=[]
    while p<stop:
        _require(p+64<=stop,'TRUNCATED_MODULE_DESCRIPTOR')
        _require(len(modules)<max_modules,'MODULE_COUNT_BUDGET')
        sid=struct.unpack_from('<H',dbi,p+34)[0]
        syms,c11,c13=struct.unpack_from('<III',dbi,p+36)
        first_end=dbi.find(b'\0',p+64,stop)
        _require(first_end>=0,'UNTERMINATED_MODULE_NAME')
        second_end=dbi.find(b'\0',first_end+1,stop)
        _require(second_end>=0,'UNTERMINATED_MODULE_OBJECT')
        next_pos=(second_end+4)&~3
        _require(next_pos<=stop and not any(dbi[second_end+1:next_pos]),
                 'MODULE_DESCRIPTOR_PADDING')
        if sid!=0xffff:
            _require(sid<len(msf.streams) and msf.stream_size(sid) is not None,
                     'MODULE_STREAM_OUT_OF_RANGE')
            observed=msf.stream_size(sid)
            _require(syms+c11+c13+4<=observed,'MODULE_PAYLOAD_EXTENT')
        else:
            _require(syms==c11==c13==0,'INVALID_ABSENT_MODULE')
            observed=None
        modules.append({'module_index':len(modules),'stream':sid,
                        'symbol_bytes':syms,'c11_line_bytes':c11,
                        'c13_line_bytes':c13,
                        'stream_size':observed})
        p=next_pos
    _require(p==stop,'MODULE_DESCRIPTOR_COUNT')
    _require(len(modules)==len(module_symbols.modules(pdb)),
             'MODULE_DESCRIPTOR_DISAGREEMENT')
    c13_count=sum(m['c13_line_bytes']>0 for m in modules)
    c11_count=sum(m['c11_line_bytes']>0 for m in modules)
    return {'status':'producer_compatibility_scoped_readback',
            'gsi':gsi_report,'type_streams':type_meta,
            'module_count':len(modules),
            'modules_with_c13_lines':c13_count,
            'modules_with_c11_lines':c11_count,
            'c13_total_bytes':sum(m['c13_line_bytes'] for m in modules),
            'canonical_module_append_eligible':False,
            'gsi_rebuild_authorized':False,'psi_semantics_certified':False,
            'graph_write_authorized':False,'seed_promotion_authorized':False,
            'explicit_holds':['NONCANONICAL_GLOBAL_SYMBOL_FAMILIES',
                'MODULE_LINE_SUBSTREAM_REBUILD_NOT_CERTIFIED',
                'PSI_ADDRESS_INDEX_AND_OTHER_PRODUCER_LAYOUTS_UNMODELED',
                'NO_BINARY_EMISSION_OR_ROLLBACK_CERTIFICATION']}
