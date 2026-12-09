"""Source-pinned, bounded *diagnostic* interpretation of original producer stream geometry.

Never runs an editor, reconstructs GSI/PSI, or admits a writer by itself.
"""
import hashlib
import struct
from .errors import PdbError


def inspect(pdb, *, max_source_bytes=256*1024*1024, max_type_bytes=64*1024*1024):
    if (type(max_source_bytes) is not int or max_source_bytes < 1 or
            type(max_type_bytes) is not int or max_type_bytes < 56):
        raise PdbError('PRODUCER_GEOMETRY_INVALID_LIMIT')
    path=pdb.path
    if path.stat().st_size>max_source_bytes:
        raise PdbError('PRODUCER_GEOMETRY_SOURCE_SIZE_BUDGET')
    def filehash():
        h=hashlib.sha256()
        with path.open('rb') as fp:
            for part in iter(lambda:fp.read(1<<20),b''):h.update(part)
        return h.hexdigest()
    before=filehash();msf=pdb.msf
    dbi=pdb.dbi()
    stream_count=len(msf.streams)
    inspected={}
    for label,stream in (('TPI',2),('IPI',4)):
        raw=msf.read_stream(stream)
        if raw is None or len(raw)<56 or len(raw)>max_type_bytes:
            raise PdbError('PRODUCER_GEOMETRY_TYPE_STREAM_EXTENT')
        version,header_size,first,end,record_bytes=struct.unpack_from('<5I',raw)
        hash_stream,aux=struct.unpack_from('<HH',raw,20)
        vals=struct.unpack_from('<II6i',raw,24)
        if header_size<56 or header_size+record_bytes>len(raw) or first>end:
            raise PdbError('PRODUCER_GEOMETRY_TYPE_HEADER_INVALID')
        status='HASHLESS' if hash_stream==0xffff else 'HASH_STREAM_PRESENT'
        holds=[]
        hs_size=None
        if hash_stream!=0xffff:
            if hash_stream>=stream_count or msf.stream_size(hash_stream) is None:
                status='HASH_STREAM_OUT_OF_RANGE'
                holds.append('PRODUCER_'+label+'_HASH_STREAM_OUT_OF_RANGE')
            else:
                hs_size=msf.stream_size(hash_stream)
        inspected[label]={
            'stream_id':stream,'stream_bytes':len(raw),'header_version':version,
            'header_size':header_size,'first_type_index':first,'end_type_index':end,
            'record_count':end-first,'declared_record_bytes':record_bytes,
            'declared_hash_stream':hash_stream,'hash_aux_stream':aux,
            'declared_hash_buckets':vals[1],
            'declared_hash_substreams':dict(zip(
                ('values_offset','values_bytes','sparse_offset','sparse_bytes','adjustment_offset','adjustment_bytes'),vals[2:])),
            'hash_stream_size':hs_size,'status':status,'explicit_holds':holds,
        }
    from . import gsi_producer_audit
    try:
        gsi=gsi_producer_audit.inspect(pdb)
        gsi_status='SOURCE_GLOBAL_INDEX_VERIFIED'
        gsi_hold=None
    except PdbError as exc:
        gsi={}
        gsi_status='UNSUPPORTED_OR_MALFORMED_PROFILE'
        gsi_hold=str(exc)
    from . import indexed_tpi
    tpi_sparse=None
    try:
        tpi_sparse=pdb.inspect_tpi_sparse_offsets(max_type_bytes=max_type_bytes)
    except PdbError as exc:
        tpi_sparse={'status':'HELD','reason':str(exc),'writer_admission':False}
    after=filehash()
    if before!=after:
        raise PdbError('PRODUCER_GEOMETRY_SOURCE_CHANGED')
    return {'status':'READ_ONLY_PRODUCER_GEOMETRY', 'source_sha256':before,
            'source_size':path.stat().st_size, 'msf_stream_count':stream_count,
            'dbi_global_index_stream':dbi['global_stream'],
            'dbi_public_index_stream':dbi['public_stream'],
            'dbi_symbol_records_stream':dbi['symbol_stream'],
            'dbi_global_stream_size':msf.stream_size(dbi['global_stream']) if dbi['global_stream']<stream_count else None,
            'dbi_symbol_stream_size':msf.stream_size(dbi['symbol_stream']) if dbi['symbol_stream']<stream_count else None,
            'types':inspected,'gsi_status':gsi_status,'gsi_hold':gsi_hold,
            'gsi_indexed_entries':gsi.get('indexed_entries'),
            'tpi_sparse_readonly':tpi_sparse,
            'writer_admission':False,'candidate_publication_authorized':False,
            'explicit_holds':['PROFILE_DIAGNOSTICS_NOT_BINARY_PRODUCER_CERTIFICATION',
                              'GSI_PSI_DBI_C13_REBUILD_NOT_AUTHORIZED']}
