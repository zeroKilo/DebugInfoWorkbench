"""Independent V5-10 MSF/TPI/IPI candidate differential, synthetic-only profile.

Generic code: names, TypeIndices, file hashes and source provenance belong to
caller-supplied evidence, not hardcoded project rules. This checks serialized
bytes, not native ABI or arbitrary producer closure.
"""
import hashlib
from pathlib import Path
import struct
import zlib

from . import codeview
from .errors import PdbError
from .msf import MSF
from .util import file_sha256

PROFILE = 'SYNTHETIC_COMPILER_INDEXED_NONEMPTY_IPI_V1'
MAX_SOURCE_BYTES = 256 * 1024


def _require(test, reason):
    if not test:
        raise PdbError('SYNTH_IPI_FORWARD_DIFF_' + reason)


def _records(data):
    _require(data is not None and len(data)>=56, 'MISSING_TYPE_HEADER')
    version, head, first, end, length = struct.unpack_from('<5I', data)
    _require((version, head, first)==(20040203,56,0x1000), 'BAD_TYPE_HEADER')
    _require(end>=first and head+length==len(data), 'BAD_TYPE_EXTENT')
    pos=head;records=[]
    for _ in range(end-first):
        _require(pos+4<=len(data), 'TRUNCATED_TYPE_RECORD')
        n=struct.unpack_from('<H',data,pos)[0]+2
        _require(n>=4 and n%4==0 and pos+n<=len(data), 'BAD_TYPE_RECORD')
        records.append(data[pos:pos+n]);pos+=n
    _require(pos==len(data), 'TYPE_RECORD_TRAILING_BYTES')
    return records


def _expected_forward(name, kind):
    _require(kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE),'UNSUPPORTED_UDT_KIND')
    # Independent manual CodeView serialization, not editing._structure().
    encoded=name.encode('utf-8')
    payload=struct.pack('<HHIIIH',0,0x80,0,0,0,0)+encoded+b'\0'
    leaf=struct.pack('<H',kind)+payload
    pad=(-len(leaf)-2)%4
    leaf+=bytes(range(0xf0+pad,0xf0,-1))
    return struct.pack('<H',len(leaf))+leaf


def _raw_indexed_hash(stream, hashes, records):
    _require(stream is not None and hashes is not None, 'MISSING_HASH_STREAM')
    _require(len(stream)>=56,'BAD_HASHED_TYPE_HEADER')
    hs,aux=struct.unpack_from('<HH',stream,20)
    key,buckets=struct.unpack_from('<II',stream,24)
    hv,hl,io,il,adj,al=struct.unpack_from('<6i',stream,32)
    _require(hs not in (0xffff,0,1,2,3,4) and aux==0xffff and key==4 and
             0x1000<=buckets<=0x40000 and hv==0 and hl==4*len(records) and
             io==hl and il>=8 and il%8==0 and adj in (hl,hl+il) and al==0,
             'UNSUPPORTED_INDEXED_HEADER')
    _require(len(hashes)==hl+il, 'HASH_STREAM_LENGTH')
    values=list(struct.unpack_from('<%dI'%len(records),hashes,0))
    _require(all(0<=x<buckets for x in values), 'HASH_BUCKET_OUT_OF_RANGE')
    offsets=list(struct.iter_unpack('<II',hashes[io:io+il]))
    expected=[];p=0
    for i,raw in enumerate(records):
        if not expected or (p+len(raw))//8192>p//8192:
            expected.append((0x1000+i,p))
        p+=len(raw)
    _require(offsets==expected,'HASH_INDEX_OFFSETS')
    return hs,buckets,values


def _profile(profile,source_sha256):
    _require(type(profile) is dict and set(profile)=={
        'name','source_sha256','ipi_udt_source_type_indices','compiler_fixture_provenance'},
        'INVALID_PROFILE_SHAPE')
    _require(profile['name']==PROFILE and profile['source_sha256']==source_sha256,
             'UNADMITTED_PRODUCER_PROFILE')
    proof=profile['compiler_fixture_provenance']
    _require(type(proof) is str and 24<=len(proof.strip())<=2048,
             'SYNTHETIC_PROVENANCE_REQUIRED')
    locs=profile['ipi_udt_source_type_indices']
    _require(type(locs) in (list,tuple) and 1<=len(locs)<=64 and
             all(type(i) is int and i>=0x1000 for i in locs),
             'IPI_SOURCE_LOCATION_PROFILE_REQUIRED')
    return locs


def compare(source,candidate,*,targets,expected_source_sha256,producer_profile):
    """Exact changed-stream, indexed-hash and unchanged-IPI raw readback."""
    source=Path(source);candidate=Path(candidate)
    _require(source.resolve()!=candidate.resolve(),'SAME_SOURCE_OUTPUT')
    _require(type(expected_source_sha256) is str and
             len(expected_source_sha256)==64 and
             file_sha256(source)==expected_source_sha256,
             'SOURCE_PROFILE_NOT_PINNED')
    _require(source.stat().st_size<=MAX_SOURCE_BYTES,'SYNTHETIC_SIZE_BUDGET')
    expected_locations=_profile(producer_profile,expected_source_sha256)
    _require(type(targets) in (tuple,list) and 1<=len(targets)<=4,
             'INVALID_TARGET_COUNT')
    selected={}
    for target in targets:
        _require(type(target) is dict and set(target)=={
            'type_index','kind','name','raw_record_sha256'},'INVALID_TARGET_SHAPE')
        idx=target['type_index']
        _require(type(idx) is int and idx>=0x1000 and idx not in selected and
                 type(target['kind']) is int and target['kind'] in
                 (codeview.LF_CLASS,codeview.LF_STRUCTURE) and
                 type(target['name']) is str and bool(target['name']) and
                 len(target['name'].encode('utf-8'))<=256 and '\x00' not in target['name'] and
                 type(target['raw_record_sha256']) is str and
                 len(target['raw_record_sha256'])==64,
                 'INVALID_TARGET_ROW')
        selected[idx]=target
    candidate_sha=file_sha256(candidate)
    with MSF(source) as old, MSF(candidate) as new:
        _require(len(old.streams)==len(new.streams) and
                 len(old.streams)<=64,'STREAM_DIRECTORY_CHANGED')
        before_tpi=old.read_stream(2);after_tpi=new.read_stream(2)
        original=_records(before_tpi);changed=_records(after_tpi)
        _require(len(original)==len(changed) and len(original)<=128,
                 'TYPE_INDEX_COUNT_CHANGED')
        _require(before_tpi[:16]==after_tpi[:16] and
                 before_tpi[20:56]==after_tpi[20:56], 'TPI_HEADER_CHANGED')
        _require(struct.unpack_from('<I',after_tpi,16)[0]==sum(map(len,changed)),
                 'CANDIDATE_TPI_BYTE_LENGTH')
        old_hid=struct.unpack_from('<H',before_tpi,20)[0]
        _require(old_hid>=5 and old_hid<len(old.streams),'INVALID_TPI_HASH_STREAM')
        source_hs, source_buckets, before_hashes = _raw_indexed_hash(
            before_tpi,old.read_stream(old_hid),original)
        candidate_hs,candidate_buckets,after_hashes=_raw_indexed_hash(
            after_tpi,new.read_stream(old_hid),changed)
        _require(source_hs==candidate_hs==old_hid and
                 source_buckets==candidate_buckets,'TPI_HASH_GEOMETRY_CHANGED')
        for i,(a,b) in enumerate(zip(original,changed)):
            idx=i+0x1000
            if idx in selected:
                entry=selected[idx]
                _require(hashlib.sha256(a).hexdigest()==entry['raw_record_sha256'],
                         'TARGET_ORIGINAL_RAW_HASH')
                _require(struct.unpack_from('<H',a,2)[0]==entry['kind'],
                         'TARGET_ORIGINAL_LEAF')
                _require(a!=b and b==_expected_forward(entry['name'],entry['kind']),
                         'TARGET_NOT_EXACT_EMPTY_FORWARD:0x%x'%idx)
                # A forward UDT uses the CodeView CRC record hash policy.
                new_hash=(zlib.crc32(b,0xffffffff)^0xffffffff)%source_buckets
                _require(after_hashes[i]==new_hash,'TARGET_HASH_MISMATCH')
            else:
                _require(a==b,'UNRELATED_TYPE_RECORD_CHANGED:0x%x'%idx)
                _require(before_hashes[i]==after_hashes[i],
                         'UNRELATED_HASH_CHANGED:0x%x'%idx)
        before_ipi=old.read_stream(4);after_ipi=new.read_stream(4)
        _require(before_ipi==after_ipi,'IPI_BYTES_CHANGED')
        ipi_records=_records(before_ipi)
        _require(1<=len(ipi_records)<=128,'IPI_COUNT_BUDGET')
        old_ihid=struct.unpack_from('<H',before_ipi,20)[0]
        _require(old_ihid>=5 and old_ihid<len(old.streams) and
                 old_ihid!=old_hid,'INVALID_IPI_HASH_STREAM')
        ipi_hs,_,ipi_hash_values=_raw_indexed_hash(
            before_ipi,old.read_stream(old_ihid),ipi_records)
        _require(ipi_hs==old_ihid,'IPI_INDEXED_HASH_ID')
        from .reference_graph import _ipi_slots
        source_locations=[]
        for raw in ipi_records:
            kind=struct.unpack_from('<H',raw,2)[0]
            slots=_ipi_slots(kind,raw)
            _require(slots is not None,'IPI_UNPARSED_RECORD_LEAF')
            for relation,offset,space,index,uncertain in slots:
                _require(not uncertain and offset+4<=len(raw) and
                         struct.unpack_from('<I',raw,offset)[0]==index,
                         'IPI_UNCERTAIN_OR_INVALID_EDGE')
                if relation=='udt_source_type':
                    source_locations.append(index)
                    _require(index not in selected,'IPI_SOURCE_LOCATION_TARGET_CONVERTED')
        _require(source_locations==list(expected_locations),'IPI_SOURCE_LINES_UNEXPECTED')
        different=[]
        for i in range(len(old.streams)):
            if old.read_stream(i)!=new.read_stream(i):different.append(i)
        _require(different==[2,old_hid],'CHANGED_STREAM_ALLOWLIST')
        _require(old.read_stream(1)==new.read_stream(1),'PDB_IDENTITY_CHANGED')
    _require(file_sha256(source)==expected_source_sha256,'SOURCE_CHANGED_DURING_COMPARE')
    _require(file_sha256(candidate)==candidate_sha,'CANDIDATE_CHANGED_DURING_COMPARE')
    return {'status':'validated_disposable_synthetic_candidate',
            'profile':PROFILE,'source_sha256':expected_source_sha256,
            'candidate_sha256':candidate_sha,'converted_type_indices':sorted(selected),
            'changed_logical_streams':[2,old_hid],
            'ipi_records_byte_identical':len(ipi_records),
            'ipi_udt_source_line_targets':source_locations,
            'ipi_hash_stream_byte_identical':True,
            'all_unselected_type_indices_preserved':True,
            'producer_semantic_proof':'CALLER_ATTESTED_SYNTHETIC_FIXTURE_ONLY',
            'general_original_producer_compatible':False,
            'native_abi_certified':False,'seed_promotion_authorized':False}
