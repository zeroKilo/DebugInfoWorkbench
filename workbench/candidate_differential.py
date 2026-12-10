"""Pass 4a: independent, read-only MSF and TPI-append candidate differential.

This is a *bounded* structural readback verifier, deliberately separate from
all CodeView writers and graph edit authorization. No writes or mutations.
"""
import hashlib
import struct
from pathlib import Path

from .errors import PdbError
from .msf import MSF
from .codeview import parse_tpi
from . import indexed_tpi


def _require(ok, code):
    if not ok:
        raise PdbError('CANDIDATE_DIFFERENTIAL_' + code)

def _hashfile(path):
    digest=hashlib.sha256()
    with open(path,'rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):
            digest.update(data)
    return digest.hexdigest()

def _stream_hash(msf, index):
    if msf.stream_size(index) is None:
        return None
    digest=hashlib.sha256()
    for data in msf.iter_stream_chunks(index):
        digest.update(data)
    return digest.hexdigest()

def _raw_rows(raw, max_records):
    parsed=parse_tpi(raw)
    _require(parsed['first_index']==0x1000,'UNSUPPORTED_TYPE_INDEX_BASE')
    count=parsed['end_index']-parsed['first_index']
    _require(count<=max_records,'TYPE_RECORD_BUDGET')
    pos=struct.unpack_from('<I',raw,4)[0]
    rows=[]
    for _ in range(count):
        length=struct.unpack_from('<H',raw,pos)[0]+2
        rows.append(raw[pos:pos+length]);pos+=length
    _require(pos==struct.unpack_from('<I',raw,4)[0]+struct.unpack_from('<I',raw,16)[0],
             'RECORD_SPAN_MISMATCH')
    return parsed, rows

def compare_tpi_append(source, candidate, *, require_changes=True, max_streams=4096,
                       max_type_bytes=64*1024*1024, max_records=200000):
    """Validate a candidate that only appends TPI records, including V80 hashes.

    The result is a *structural differential*, not a proof that new types are
    ABI-correct, reachable in every index, or safe for promotion.
    Raises PdbError on unsupported layout or any unexpected change.
    """
    if Path(source).resolve()==Path(candidate).resolve():
        raise PdbError('CANDIDATE_DIFFERENTIAL_SAME_PATH')
    if any(type(n)!=int or n<1 for n in (max_streams,max_type_bytes,max_records)):
        raise PdbError('CANDIDATE_DIFFERENTIAL_INVALID_BUDGET')
    original_hash=_hashfile(source)
    candidate_hash=_hashfile(candidate)
    with MSF(source) as before, MSF(candidate) as after:
        _require(len(before.streams)==len(after.streams),'STREAM_COUNT_CHANGED')
        _require(len(before.streams)<=max_streams,'STREAM_COUNT_BUDGET')
        _require(len(before.streams)>4,'MISSING_STANDARD_STREAMS')
        # Compare stream *content*, not MSF page allocation; a rebuilt MSF may
        # validly move every physical page while retaining all logical data.
        differences=[]
        for index in range(len(before.streams)):
            a_size=before.stream_size(index);b_size=after.stream_size(index)
            a_hash=_stream_hash(before,index);b_hash=_stream_hash(after,index)
            if a_size!=b_size or a_hash!=b_hash:
                differences.append({'stream':index,'source_size':a_size,
                                    'candidate_size':b_size,
                                    'source_sha256':a_hash,'candidate_sha256':b_hash})
        changed={d['stream'] for d in differences}
        _require(before.stream_size(1)==after.stream_size(1) and
                 _stream_hash(before,1)==_stream_hash(after,1),'PDB_IDENTITY_CHANGED')
        # A full identity-stream comparison also guards all its named-stream
        # and producer extension data, not only the 28-byte GUID/age header.
        for index in (2,4):
            n=before.stream_size(index);m=after.stream_size(index)
            _require(n is not None and m is not None and n<=max_type_bytes and m<=max_type_bytes,
                     'TYPE_STREAM_BUDGET')
        raw_before=before.read_stream(2);raw_after=after.read_stream(2)
        original,src_rows=_raw_rows(raw_before,max_records)
        modified,dst_rows=_raw_rows(raw_after,max_records)
        _require(original['version']==modified['version'],'TPI_VERSION_CHANGED')
        _require(modified['end_index']>=original['end_index'],'TPI_RECORDS_REMOVED')
        _require(dst_rows[:len(src_rows)]==src_rows,'HISTORICAL_TPI_RECORD_CHANGED')
        new_rows=dst_rows[len(src_rows):]
        _require(not require_changes or bool(new_rows),'NO_APPENDED_TYPES')
        _require((2 in changed)==bool(new_rows),'TPI_CHANGE_INCONSISTENT')
        old_hs,old_aux=struct.unpack_from('<HH',raw_before,20)
        new_hs,new_aux=struct.unpack_from('<HH',raw_after,20)
        _require((old_hs,old_aux)==(new_hs,new_aux),'TPI_HASH_STREAM_ID_CHANGED')
        indexed=old_hs!=0xffff
        if indexed:
            _require(old_aux==0xffff and old_hs not in (1,2,3,4),
                     'UNSUPPORTED_TPI_HASH_LAYOUT')
            _require(old_hs<len(before.streams),'HASH_STREAM_OUT_OF_RANGE')
            old_meta=indexed_tpi.inspect(raw_before,before.read_stream(old_hs))
            new_meta=indexed_tpi.inspect(raw_after,after.read_stream(new_hs))
            _require(old_meta['bucket_count']==new_meta['bucket_count'],
                     'BUCKET_COUNT_CHANGED')
            _require(new_meta['hashes'][:len(old_meta['hashes'])]==old_meta['hashes'],
                     'HISTORICAL_TPI_HASH_CHANGED')
            recomputed=[indexed_tpi.record_hash(row,new_meta['bucket_count']) for row in new_rows]
            _require(new_meta['hashes'][len(old_meta['hashes']):]==recomputed,
                     'APPENDED_TPI_HASH_MISMATCH')
            allowed={2,old_hs} if new_rows else set()
            _require((old_hs in changed)==bool(new_rows),'HASH_STREAM_CHANGE_INCONSISTENT')
        else:
            _require(old_aux==0xffff,'UNSUPPORTED_HASHLESS_LAYOUT')
            allowed={2} if new_rows else set()
        _require(changed==allowed,'UNEXPECTED_LOGICAL_STREAM_CHANGES:' +
                 ','.join(map(str,sorted(changed^allowed))))
        # Verify source hash after reading to detect in-place source changes
        # during a comparison; the operation itself never writes any bytes.
        _require(_hashfile(source)==original_hash,'SOURCE_CHANGED_DURING_CHECK')
        _require(_hashfile(candidate)==candidate_hash,'CANDIDATE_CHANGED_DURING_CHECK')
    return {
        'status':'validated_tpi_append_differential',
        'scope':'TPI_APPEND_ONLY',
        'source_sha256':original_hash,'candidate_sha256':candidate_hash,
        'logical_stream_count':len(before.streams),
        'changed_logical_streams':differences,
        'preserved_logical_stream_count':len(before.streams)-len(differences),
        'historical_tpi_records_byte_identical':len(src_rows),
        'appended_tpi_records':len(new_rows),
        'tpi_hash_mode':'indexed_v80' if indexed else 'hashless',
        'source_tpi_end_index':original['end_index'],
        'candidate_tpi_end_index':modified['end_index'],
        'source_stream_identity_preserved':True,
        'ipi_and_dbi_streams_preserved':True,
        'tpi_index_hash_metadata_structurally_verified':True if indexed else None,
        'candidate_structurally_consistent_in_scope':True,
        'complete_cross_stream_reference_closure':False,
        'compiler_semantics_verified':False,'gsi_psi_rebuild_certified':False,
        'third_party_import_verified':False,'rollback_verified':False,
        'graph_write_authorized':False,'seed_promotion_authorized':False,
        'explicit_holds':[
            'NOT_A_GENERAL_TYPE_REPLACEMENT_OR_REINDEX_VALIDATOR',
            'NEW_TYPES_NOT_SEMANTICALLY_OR_ABI_CERTIFIED',
            'FULL_CROSS_STREAM_REFERENCE_CLOSURE_UNPROVEN',
            'GSI_PSI_AND_PRODUCER_SPECIFIC_METADATA_UNMODELED',
            'NO_GRAPH_TRANSACTION_OR_ATOMIC_ROLLBACK_CERTIFICATION',
        ],
    }

def _pair(source, candidate, max_streams, max_type_bytes, max_records, max_total_bytes=512*1024*1024):
    """Read logical MSF streams once; keep the source/candidate comparison bounded."""
    if Path(source).resolve()==Path(candidate).resolve():
        raise PdbError('CANDIDATE_DIFFERENTIAL_SAME_PATH')
    if any(type(x)!=int or x<1 for x in (max_streams,max_type_bytes,max_records,max_total_bytes)):
        raise PdbError('CANDIDATE_DIFFERENTIAL_INVALID_BUDGET')
    source_hash=_hashfile(source);candidate_hash=_hashfile(candidate)
    with MSF(source) as a,MSF(candidate) as b:
        _require(len(a.streams)==len(b.streams) and len(a.streams)>4,'STREAM_COUNT_CHANGED')
        _require(len(a.streams)<=max_streams,'STREAM_COUNT_BUDGET')
        # Bound total materialization *before* reading any stream. The append-only
        # comparator remains chunk-streamed for larger PDBs.
        for msf in (a,b):
            present=[msf.stream_size(i) for i in range(len(msf.streams))]
            _require(sum(size for size in present if size is not None)<=max_total_bytes,
                     'TOTAL_STREAM_BYTES_BUDGET')
        # Absent/null streams retain their identity. Physical MSF page placement is irrelevant.
        streams_a=[a.read_stream(i) for i in range(len(a.streams))]
        streams_b=[b.read_stream(i) for i in range(len(b.streams))]
    _require(streams_a[1]==streams_b[1],'PDB_IDENTITY_CHANGED')
    _require(all(len(x)<=max_type_bytes for x in (streams_a[2],streams_b[2]) if x is not None),
             'TYPE_STREAM_BUDGET')
    changed={i for i,(x,y) in enumerate(zip(streams_a,streams_b)) if x!=y}
    _require(_hashfile(source)==source_hash,'SOURCE_CHANGED_DURING_CHECK')
    _require(_hashfile(candidate)==candidate_hash,'CANDIDATE_CHANGED_DURING_CHECK')
    return streams_a,streams_b,changed,source_hash,candidate_hash

def _tpi_append_or_replacement(a,b,*,replaced=(),max_records=200000):
    """Exact raw-record preservation and indexed V80 hash/sparse-offset rebuild.

    Allowed existing replacements must be supplied explicitly. This checks *all*
    historical records, not just decoded type names, and never writes to PDBs.
    """
    from .codeview import parse_tpi
    old,old_rows=_raw_rows(a[2],max_records)
    new,new_rows=_raw_rows(b[2],max_records)
    _require(new['version']==old['version'] and old['first_index']==new['first_index'],
             'TPI_FORMAT_CHANGED')
    _require(len(new_rows)>=len(old_rows),'TPI_RECORDS_REMOVED')
    changed_existing={old['first_index']+i for i,(x,y) in enumerate(zip(old_rows,new_rows)) if x!=y}
    _require(changed_existing==set(replaced),'UNEXPECTED_HISTORICAL_TYPE_CHANGES')
    old_hs,old_aux=struct.unpack_from('<HH',a[2],20)
    new_hs,new_aux=struct.unpack_from('<HH',b[2],20)
    _require((old_hs,old_aux)==(new_hs,new_aux),'TPI_HASH_STREAM_ID_CHANGED')
    if old_hs!=0xffff:
        _require(old_aux==0xffff and old_hs not in (1,2,3,4) and old_hs<len(a),
                 'UNSUPPORTED_INDEXED_HASH_STREAM')
        old_meta=indexed_tpi.inspect(a[2],a[old_hs]);new_meta=indexed_tpi.inspect(b[2],b[old_hs])
        _require(new_meta['bucket_count']==old_meta['bucket_count'],'TPI_BUCKET_COUNT_CHANGED')
        expected_tpi,expected_hash=indexed_tpi.build(a[2],a[old_hs],new_rows,changed_existing)
        _require(b[2]==expected_tpi and b[old_hs]==expected_hash,
                 'INDEXED_TPI_REBUILD_MISMATCH')
        hash_mode='indexed_v80';hash_stream=old_hs
    else:
        _require(old_aux==0xffff,'UNSUPPORTED_HASHLESS_LAYOUT')
        header=bytearray(a[2][:struct.unpack_from('<I',a[2],4)[0]])
        struct.pack_into('<II',header,12,old['first_index']+len(new_rows),sum(map(len,new_rows)))
        _require(b[2]==bytes(header)+b''.join(new_rows),'HASHLESS_TPI_REBUILD_MISMATCH')
        hash_mode='hashless';hash_stream=None
    return old,new,old_rows,new_rows,changed_existing,hash_mode,hash_stream

def compare_forward_completion(source,candidate,*,type_index,max_streams=4096,
                               max_type_bytes=64*1024*1024,max_records=200000,
                               max_total_bytes=512*1024*1024):
    """Bounded same-index LF_CLASS/LF_STRUCTURE forward completion differential.

    Not an ABI/layout certification, generic type replacement, or edit permit.
    """
    from . import codeview
    _require(type(type_index)==int and type_index>=0x1000,'INVALID_TARGET_INDEX')
    a,b,changed,source_hash,candidate_hash=_pair(source,candidate,max_streams,
                                                  max_type_bytes,max_records,max_total_bytes)
    old,new,old_rows,new_rows,changed_old,mode,hs=_tpi_append_or_replacement(
        a,b,replaced=(type_index,),max_records=max_records)
    _require(type_index<old['end_index'],'TARGET_OUT_OF_RANGE')
    prior=old['records'][type_index-old['first_index']]
    after=new['records'][type_index-new['first_index']]
    _require(prior.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE) and prior.forward,
             'SOURCE_NOT_UDT_FORWARD')
    _require(after.kind==prior.kind and after.name==prior.name and prior.name and
             not after.forward and after.size is not None and after.size>0,
             'INVALID_FORWARD_COMPLETION')
    # A forward and completion must retain their original named identity and
    # compiler-provided unique name (if present); no silent property change.
    old_props=struct.unpack_from('<H',prior.payload,2)[0]
    new_props=struct.unpack_from('<H',after.payload,2)[0]
    _require(old_props in (0x80,0x280) and new_props==(old_props & ~0x80),
             'UDT_PROPERTIES_CHANGED')
    def suffix(r):
        _,p=codeview.numeric_leaf(r.payload,16)
        return r.payload[p:r.payload.find(b'\0',p)+1] if r.name else None
    _require(suffix(prior)==suffix(after),'UDT_IDENTITY_CHANGED')
    if old_props&0x200:
        def unique(r):
            _,p=codeview.numeric_leaf(r.payload,16)
            start=r.payload.find(b'\0',p)+1
            return r.payload[start:r.payload.find(b'\0',start)+1]
        _require(unique(prior)==unique(after),'UDT_UNIQUE_NAME_CHANGED')
    _require(after.field_list==0 or (after.field_list is not None and
             0x1000<=after.field_list<new['end_index']),
             'INVALID_COMPLETED_FIELDLIST')
    if after.field_list:
        field=new['records'][after.field_list-new['first_index']]
        _require(field.kind==0x1203,'COMPLETED_FIELDLIST_WRONG_KIND')
    allowed={2}|({hs} if hs is not None else set())
    _require(changed==allowed,'UNEXPECTED_LOGICAL_STREAM_CHANGES')
    return {'status':'validated_forward_completion_differential','scope':'SAME_INDEX_UDT_FORWARD_COMPLETION',
            'source_sha256':source_hash,'candidate_sha256':candidate_hash,
            'completed_type_index':type_index,'completed_type_name':after.name,
            'native_size_declared':after.size,'source_tpi_records':len(old_rows),
            'candidate_tpi_records':len(new_rows),'appended_records':len(new_rows)-len(old_rows),
            'preserved_historical_records':len(old_rows)-1,'tpi_hash_mode':mode,
            'changed_logical_streams':sorted(changed),'same_index_identity_preserved':True,
            'candidate_structurally_consistent_in_scope':True,
            'compiler_semantics_verified':False,'native_layout_verified':False,
            'complete_cross_stream_reference_closure':False,'graph_write_authorized':False,
            'seed_promotion_authorized':False,
            'explicit_holds':['UDT_LAYOUT_ABI_UNCERTIFIED','FIELDLIST_SEMANTICS_NOT_INDEPENDENTLY_CERTIFIED',
                'CROSS_STREAM_REFERENCES_UNMODELED','NO_GRAPH_WRITE_OR_ROLLBACK_AUTHORIZATION']}

def _differential_symbol_record(kind, payload):
    """Independent symbol-frame reconstruction; not the writer's encoder."""
    full=struct.pack('<HH',len(payload)+2,kind)+payload
    full+=b'\0'*((-len(full))%4)
    _require(len(full)<=65535,'SYMBOL_RECORD_TOO_LARGE')
    return struct.pack('<H',len(full)-2)+full[2:]

def _differential_module_header(dbi, ordinal):
    """Locate a DBI module descriptor without using the writer's cursor helper."""
    _require(len(dbi)>=64,'DBI_TOO_SHORT')
    length=struct.unpack_from('<I',dbi,24)[0]
    stop=64+length;_require(stop<=len(dbi),'DBI_MODULE_SUBSTREAM_TRUNCATED')
    pos=64
    for _ in range(ordinal+1):
        _require(pos+64<=stop,'DBI_ORDINAL_NOT_FOUND')
        header=pos;cursor=pos+64
        for _ in range(2):
            end=dbi.find(b'\0',cursor,stop)
            _require(end>=0,'DBI_MODULE_NAME_UNTERMINATED')
            cursor=end+1
        pos=(cursor+3)&~3
        _require(pos<=stop and not any(dbi[cursor:pos]),'DBI_MODULE_PADDING_INVALID')
    return header

def compare_procedure_association(source,candidate,*,name,section,offset,module_index,
                                  type_index,length,max_streams=4096,
                                  max_type_bytes=64*1024*1024,max_records=200000,
                                  max_total_bytes=512*1024*1024):
    """Bounded single S_PUB32 -> S_GPROC32/S_PROCREF association differential.

    Inputs are independent caller expectations. The writer's staged bytes/links
    are *not* trusted. Existing public identities and PSI must remain unchanged.
    """
    from . import module_symbols,procedures,gsi,pdb as pdb_module,public_procedures
    _require(isinstance(name,str) and bool(name) and '\0' not in name and
             type(section)==int and 0<section<=0xffff and
             type(offset)==int and 0<=offset<=0xffffffff and
             type(module_index)==int and module_index>=0 and
             type(type_index)==int and type_index>=0x1000 and
             type(length)==int and 0<length<=0xffffffff and offset+length<=0x100000000,
             'INVALID_ASSOCIATION_EXPECTATION')
    a,b,changed,source_hash,candidate_hash=_pair(source,candidate,max_streams,
                                                  max_type_bytes,max_records,max_total_bytes)
    old,new,old_rows,new_rows,changed_old,mode,hs=_tpi_append_or_replacement(
        a,b,max_records=max_records)
    _require(len(new_rows)>len(old_rows),'NO_NEW_PROCEDURE_TYPES')
    _require(type_index>=old['end_index'] and type_index<new['end_index'],
             'PROCEDURE_TYPE_NOT_APPENDED')
    declared={r.index:r for r in new['records']}
    result=procedures.decode_type(type_index,declared)
    _require(result.type_index==type_index,'INVALID_PROCEDURE_TYPE')
    with pdb_module.PDB(source) as pre,pdb_module.PDB(candidate) as post:
        _require(pre.dbi()==post.dbi(),'DBI_STREAM_LINKAGE_CHANGED')
        modlist=module_symbols.modules(pre)
        _require(module_index<len(modlist),'MODULE_INDEX_OUT_OF_RANGE')
        module=modlist[module_index]
        global_stream=pre.dbi()['symbol_stream'];gsi_stream=pre.dbi()['global_stream'];psi_stream=pre.dbi()['public_stream']
        msid=module.stream
        _require(len({2,3,global_stream,gsi_stream,psi_stream,msid})==6 and
                 0xffff not in (global_stream,gsi_stream,psi_stream,msid),
                 'CONFLICTING_OR_MISSING_STREAM_IDS')
        expected={2,3,global_stream,gsi_stream,msid}|({hs} if hs is not None else set())
        _require(changed==expected,'UNEXPECTED_LOGICAL_STREAM_CHANGES')
        _require(a[psi_stream]==b[psi_stream],'PSI_CHANGED')
        _require(pre.publics()==post.publics() and
                 len([r for r in pre.publics() if (r.name,r.segment,r.offset)==(name,section,offset)])==1,
                 'PUBLIC_IDENTITY_CHANGED_OR_AMBIGUOUS')
        descriptor=_differential_module_header(a[3],module_index)
        region,trailer,_=public_procedures._split_line_free_module(a[msid],*struct.unpack_from('<III',a[3],descriptor+36))
        new_descriptor=_differential_module_header(b[3],module_index)
        new_region,new_trailer,_=public_procedures._split_line_free_module(b[msid],*struct.unpack_from('<III',b[3],new_descriptor+36))
        _require(b[global_stream].startswith(a[global_stream]) and
                 new_region.startswith(region) and new_trailer==trailer,'EXISTING_SYMBOL_BYTES_OR_TRAILER_CHANGED')
        added_ref=b[global_stream][len(a[global_stream]):]
        added_mod=new_region[len(region):]
        _require(len(added_ref)>=14 and len(added_mod)>=44,
                 'MISSING_APPENDED_PROCEDURE_RECORD')
        # Independently reconstruct the exact two S_GPROC32/S_END frames and
        # S_PROCREF byte records, including one-based wire imod and scope end.
        expected_proc=_differential_symbol_record(procedures.S_GPROC32,
            struct.pack('<6I',0,len(region)+len(_differential_symbol_record(
                procedures.S_GPROC32,struct.pack('<6I',0,0,0,length,0,length)+
                struct.pack('<IIHB',type_index,offset,section,0)+name.encode()+b'\0')),0,
                length,0,length)+struct.pack('<IIHB',type_index,offset,section,0)+name.encode()+b'\0')
        _require(added_mod==expected_proc+_differential_symbol_record(6,b''),
                 'APPENDED_MODULE_PROCEDURE_NOT_EXACT')
        expected_ref=_differential_symbol_record(module_symbols.S_PROCREF,
            struct.pack('<IIH',0,len(region),module_symbols.encode_imod(module_index))+name.encode()+b'\0')
        _require(added_ref==expected_ref,'APPENDED_GLOBAL_PROCREF_NOT_EXACT')
        dbi_old=a[3];dbi_after=bytearray(dbi_old)
        descriptor=_differential_module_header(dbi_old,module_index)
        old_count=struct.unpack_from('<I',dbi_after,descriptor+36)[0]
        _require(old_count+len(added_mod)<=0xffffffff,'MODULE_SYMBOL_SIZE_OVERFLOW')
        struct.pack_into('<I',dbi_after,descriptor+36,old_count+len(added_mod))
        _require(bytes(dbi_after)==b[3],'UNEXPECTED_DBI_CHANGE')
        _require(b[gsi_stream]==gsi.rebuild(b[global_stream]),'GSI_REBUILD_MISMATCH')
        old_refs=module_symbols.references(pre,require_public=False)
        new_refs=module_symbols.references(post,require_public=False)
        _require(len(new_refs)==len(old_refs)+1 and new_refs[:len(old_refs)]==old_refs,
                 'PROCEDURE_REFERENCES_CHANGED')
        appended=new_refs[-1]
        _require((appended.name,appended.section,appended.offset,appended.module_index,
                  appended.module_stream,appended.module_offset,appended.reference_offset,
                  appended.type_index,appended.length)==
                 (name,section,offset,module_index,msid,len(region),len(a[global_stream]),
                  type_index,length),'PROCEDURE_ASSOCIATION_READBACK_MISMATCH')
    return {'status':'validated_procedure_association_differential',
            'scope':'SINGLE_PUBLIC_TO_MODULE_PROCEDURE_ASSOCIATION',
            'source_sha256':source_hash,'candidate_sha256':candidate_hash,
            'public_identity':{'name':name,'section':section,'offset':offset},
            'normalized_module_index':module_index,'wire_imod':module_index+1,
            'type_index':type_index,'procedure_length':length,
            'source_tpi_records':len(old_rows),'candidate_tpi_records':len(new_rows),
            'appended_records':len(new_rows)-len(old_rows),'historical_tpi_records_byte_identical':len(old_rows),
            'tpi_hash_mode':mode,'changed_logical_streams':sorted(changed),
            'public_and_psi_preserved':True,'gsi_and_module_records_structurally_verified':True,
            'compiler_semantics_verified':False,'native_procedure_range_verified':False,
            'complete_cross_stream_reference_closure':False,'graph_write_authorized':False,
            'seed_promotion_authorized':False,
            'explicit_holds':['EXTERNAL_PROCEDURE_RANGE_AND_ABI_EVIDENCE_UNCERTIFIED',
              'OTHER_GLOBAL_SYMBOL_FAMILIES_NOT_CERTIFIED','NO_GRAPH_WRITE_OR_ROLLBACK_AUTHORIZATION']}
