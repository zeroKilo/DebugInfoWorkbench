"""GW r0.3 Pass07: reusable CodeView leaf encoders, NOT a PDB writer.

A record byte sequence does not update TPI/IPI hashes, PSI/GSI/DBI indices,
module data, source-line records or PE mappings. No publishing API exists.
"""
import struct
from .errors import PdbError
from .codeview import LF_STRUCTURE, LF_CLASS, LF_MEMBER, LF_BCLASS, LF_ENUM

FIELDLIST=0x1203
ENUMERATE=0x1502
PUBLIC=0x110e
ACCESS={'private':1,'protected':2,'public':3}


def _fail(reason):raise PdbError('GENERIC_CODEC_'+reason)


def _uint(value,maxval,label):
    if type(value) is not int or not 0<=value<=maxval:_fail(label+'_INVALID')
    return value


def _name(value):
    if type(value) is not str or not value or '\0' in value:_fail('NAME_INVALID')
    try:raw=value.encode('utf-8')
    except UnicodeError:_fail('NAME_INVALID')
    if len(raw)>1024 or any(x<32 or x==127 for x in raw):_fail('NAME_INVALID')
    return raw+b'\0'


def _access(value):
    if type(value) is not str or value not in ACCESS:_fail('ACCESS_INVALID')
    return ACCESS[value]


def _numeric(value):
    # Unsigned offsets and positive UDT sizes only; no guessed negative offsets.
    _uint(value,0xffffffffffffffff,'NUMERIC')
    if value<0x8000:return struct.pack('<H',value)
    if value<=0xffff:return struct.pack('<HH',0x8002,value)
    if value<=0xffffffff:return struct.pack('<HI',0x8004,value)
    return struct.pack('<HQ',0x800a,value)


def _padding(n):
    needed=(-n)%4
    return bytes(range(0xf0+needed,0xf0,-1))


def _record(kind,payload):
    _uint(kind,0xffff,'LEAF')
    raw=struct.pack('<H',kind)+payload
    raw+=_padding(len(raw)+2)
    if len(raw)>0xffff:_fail('RECORD_BUDGET')
    return struct.pack('<H',len(raw))+raw


def member(name,type_index,offset,access='public'):
    _uint(type_index,0xffffffff,'TYPE_INDEX');_uint(offset,0xffffffffffffffff,'OFFSET')
    return struct.pack('<HHI',LF_MEMBER,_access(access),type_index)+_numeric(offset)+_name(name)


def base(type_index,offset,access='public'):
    _uint(type_index,0xffffffff,'TYPE_INDEX');_uint(offset,0xffffffffffffffff,'OFFSET')
    if type_index<0x1000:_fail('BASE_TYPE_NOT_UDT')
    return struct.pack('<HHI',LF_BCLASS,_access(access),type_index)+_numeric(offset)


def fieldlist(entries):
    if type(entries) not in (tuple,list) or not 1<=len(entries)<=64:_fail('FIELD_COUNT_BUDGET')
    result=b''
    for entry in entries:
        if type(entry) is not bytes or len(entry)<8:_fail('FIELD_BYTES_INVALID')
        result+=entry+_padding(len(result)+len(entry))
    return _record(FIELDLIST,result)


def udt(name,size,fieldlist_index,count,kind='structure'):
    if kind not in ('structure','class') or type(kind) is not str:_fail('UDT_KIND_INVALID')
    _uint(size,0xffffffffffffffff,'UDT_SIZE');_uint(fieldlist_index,0xffffffff,'FIELDLIST_INDEX')
    _uint(count,65535,'UDT_FIELD_COUNT')
    if size==0 or fieldlist_index<0x1000 or count==0:_fail('UDT_INCOMPLETE')
    leaf=LF_CLASS if kind=='class' else LF_STRUCTURE
    payload=struct.pack('<HHIII',count,0,fieldlist_index,0,0)+_numeric(size)+_name(name)
    return _record(leaf,payload)


def public(name,segment,offset,flags=0):
    _uint(segment,65535,'SEGMENT');_uint(offset,0xffffffff,'OFFSET')
    _uint(flags,3,'FLAGS')
    if segment==0:_fail('SEGMENT_ZERO')
    payload=struct.pack('<IIH',flags,offset,segment)+_name(name)
    raw=struct.pack('<H',PUBLIC)+payload
    raw+=b'\0'*((-len(raw)-2)%4)  # canonical packed S_PUB32 record geometry
    return struct.pack('<H',len(raw))+raw


def enum_entry(name,value):
    if type(value) is not int or not -(1<<63)<=value<1<<64:_fail('ENUM_VALUE_INVALID')
    if 0<=value<0x8000:numeric=struct.pack('<H',value)
    elif value<0:
        if value>=-128:numeric=struct.pack('<Hb',0x8000,value)
        elif value>=-32768:numeric=struct.pack('<Hh',0x8001,value)
        elif value>=-(1<<31):numeric=struct.pack('<Hi',0x8003,value)
        else:numeric=struct.pack('<Hq',0x8009,value)
    else:numeric=_numeric(value)
    return struct.pack('<HH',ENUMERATE,3)+numeric+_name(name)


def enum_udt(name,underlying_index,fieldlist_index,count):
    _uint(underlying_index,0xffffffff,'UNDERLYING_TYPE')
    _uint(fieldlist_index,0xffffffff,'FIELDLIST_INDEX');_uint(count,65535,'COUNT')
    if count==0 or fieldlist_index<0x1000:_fail('ENUM_INCOMPLETE')
    payload=struct.pack('<HHII',count,0,underlying_index,fieldlist_index)+_name(name)
    return _record(LF_ENUM,payload)


def indexed_tpi_append(original_tpi, original_hash, new_records, *, max_new_records=64):
    """Pure byte composer for already verified canonical indexed TPI V80 shape.

    Does not touch any PDB file or independently authorize any producer write.
    Caller still owes whole-PDB stream/index/original-prefix verification.
    """
    if (type(new_records) not in (list,tuple) or not 1<=len(new_records)<=max_new_records
            or type(max_new_records) is not int or max_new_records>256):
        _fail('INDEX_APPEND_BUDGET')
    from .indexed_tpi import inspect, build
    parent=inspect(original_tpi,original_hash)
    if len(original_tpi)>64*1024*1024 or len(original_hash)>64*1024*1024:
        _fail('INDEX_SOURCE_BYTES_BUDGET')
    rows=[]
    for row in new_records:
        if type(row) is not bytes or len(row)<4 or len(row)%4 or struct.unpack_from('<H',row)[0]+2!=len(row):
            _fail('INDEX_RECORD_FRAMING')
        rows.append(row)
    return build(original_tpi,original_hash,parent['records']+rows)
