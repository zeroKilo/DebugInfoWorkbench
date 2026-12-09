"""WB-11: source-pinned read-only bounded indexed views of TPI/IPI records.

This is deliberately independent of full parse_tpi and never certifies TPI
producer hash streams, cross-stream dependencies or native type correctness.
The original MSF logical stream is inspected in fixed-size windows. Record
bodies are fetched and decoded only when their TypeIndex is requested.
"""
from array import array
import hashlib
import struct
from .codeview import decode_type
from .errors import PdbError
from .util import file_sha256

SCHEMA = 'pe_pdb_workbench.type_record_views.v1'

def _positive(name, value, cap):
    if type(value) is not int or not 1 <= value <= cap:
        raise PdbError('TYPE_VIEW_INVALID_BUDGET:' + name)
    return value


def _pin(value):
    if (type(value) is not str or len(value) != 64 or
            any(x not in '0123456789abcdef' for x in value)):
        raise PdbError('TYPE_VIEW_SOURCE_PIN_REQUIRED')
    return value


class TypeRecordViews:
    """Pinned geometry plus bounded on-demand reads of immutable source records."""

    def __init__(self, pdb, *, stream, expected_source_sha256,
                 max_source_bytes=256*1024*1024,
                 max_stream_bytes=128*1024*1024,
                 max_records=200000, window_bytes=64*1024):
        self.pdb=pdb
        self.stream=stream
        self.expected_source_sha256=_pin(expected_source_sha256)
        self.max_source_bytes=_positive('source', max_source_bytes, 1024*1024*1024)
        self.max_stream_bytes=_positive('stream', max_stream_bytes, 512*1024*1024)
        self.max_records=_positive('records', max_records, 2000000)
        self.window_bytes=_positive('window', window_bytes, 1024*1024)
        if stream not in ('TPI', 'IPI'):
            raise PdbError('TYPE_VIEW_INVALID_STREAM')
        self.stream_id=2 if stream == 'TPI' else 4
        self._verify_source()
        msf=pdb.msf
        if self.stream_id >= len(msf.streams):
            raise PdbError('TYPE_VIEW_MISSING_STREAM')
        stream_size=msf.stream_size(self.stream_id)
        if stream_size is None or stream_size < 56:
            raise PdbError('TYPE_VIEW_MISSING_HEADER')
        if stream_size > self.max_stream_bytes:
            raise PdbError('TYPE_VIEW_STREAM_SIZE_BUDGET')
        header=msf.read_stream_range(self.stream_id,0,56)
        version,head_size,first,end,byte_length=struct.unpack_from('<5I',header)
        if (head_size < 56 or head_size > stream_size or first > end or
                byte_length > stream_size-head_size):
            raise PdbError('TYPE_VIEW_INVALID_HEADER')
        record_count=end-first
        if record_count > self.max_records:
            raise PdbError('TYPE_VIEW_RECORD_COUNT_BUDGET')
        self.version=version
        self.header_size=head_size
        self.first_index=first
        self.end_index=end
        self.record_bytes=byte_length
        self.stream_size=stream_size
        self.offsets=array('I')
        self.lengths=array('I')
        self.kinds=array('H')
        self._index()
        self._verify_source()

    def _verify_source(self):
        if self.pdb.path.stat().st_size > self.max_source_bytes:
            raise PdbError('TYPE_VIEW_SOURCE_SIZE_BUDGET')
        if file_sha256(self.pdb.path) != self.expected_source_sha256:
            raise PdbError('TYPE_VIEW_STALE_SOURCE_SHA256')

    def _index(self):
        msf=self.pdb.msf
        cursor=self.header_size
        stop=cursor+self.record_bytes
        window_start=0
        window=b''
        for _ in range(self.end_index-self.first_index):
            if cursor+4>stop:
                raise PdbError('TYPE_VIEW_RECORD_COUNT_MISMATCH')
            if not window or not (window_start<=cursor and cursor+4<=window_start+len(window)):
                window_start=cursor
                window=msf.read_stream_range(self.stream_id,cursor,
                       min(stop-cursor,max(4,self.window_bytes)))
            length,kind=struct.unpack_from('<HH',window,cursor-window_start)
            if length<2 or length+2>stop-cursor:
                raise PdbError('TYPE_VIEW_MALFORMED_RECORD')
            self.offsets.append(cursor)
            self.lengths.append(length+2)
            self.kinds.append(kind)
            cursor+=length+2
        if cursor != stop:
            raise PdbError('TYPE_VIEW_RECORD_AREA_TRAILING_BYTES')

    def inspect(self, indices, *, include_raw=False, max_selected=32,
                max_output_bytes=1024*1024):
        """Return selected TypeIndex records with original offsets and hashes.

        Inspection is stateless in its output, has a fresh source-hash check,
        and never caches mutable caller-owned output dictionaries.
        """
        _positive('selected', max_selected, 10000)
        _positive('output', max_output_bytes, 16*1024*1024)
        if type(include_raw) is not bool:
            raise PdbError('TYPE_VIEW_INVALID_RAW_MODE')
        if type(indices) not in (tuple,list) or len(indices)>max_selected:
            raise PdbError('TYPE_VIEW_SELECTED_BUDGET')
        if any(type(i) is not int or i<self.first_index or i>=self.end_index for i in indices):
            raise PdbError('TYPE_VIEW_INDEX_OUT_OF_RANGE')
        if len(set(indices))!=len(indices):
            raise PdbError('TYPE_VIEW_DUPLICATE_INDEX')
        self._verify_source()
        output=[]
        size_budget=0
        for index in indices:
            slot=index-self.first_index
            offset=self.offsets[slot]
            length=self.lengths[slot]
            if length>max_output_bytes:
                raise PdbError('TYPE_VIEW_RECORD_BYTES_BUDGET')
            size_budget+=length*(2 if include_raw else 1)
            if size_budget>max_output_bytes:
                raise PdbError('TYPE_VIEW_OUTPUT_BYTES_BUDGET')
            raw=self.pdb.msf.read_stream_range(self.stream_id,offset,length)
            actual_length,kind=struct.unpack_from('<HH',raw)
            if actual_length+2!=length or kind!=self.kinds[slot]:
                raise PdbError('TYPE_VIEW_SOURCE_RECORD_CHANGED')
            record=decode_type(index,kind,raw[4:])
            result={'type_index':index,'stream_offset':offset,'raw_length':length,
                    'kind':kind,'record_sha256':hashlib.sha256(raw).hexdigest(),
                    'name':record.name,'size':record.size,'forward':record.forward,
                    'field_list':record.field_list}
            if include_raw:
                result['raw_hex']=raw.hex()
            output.append(result)
        self._verify_source()
        return {'schema':SCHEMA,'stream':self.stream,'stream_id':self.stream_id,
                'source_sha256':self.expected_source_sha256,
                'first_index':self.first_index,'end_index':self.end_index,
                'record_count':len(self.offsets),'record_area_length':self.record_bytes,
                'record_index_bytes':(self.offsets.buffer_info()[1]*self.offsets.itemsize+
                                     self.lengths.buffer_info()[1]*self.lengths.itemsize+
                                     self.kinds.buffer_info()[1]*self.kinds.itemsize),
                'records':output,'full_stream_materialized':False,
                'raw_payloads_cached':False,'records_decoded':len(output),
                'producer_hash_verified':False,'cross_stream_complete':False,
                'write_authorized':False,'seed_promotion_authorized':False}
