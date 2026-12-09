"""Independent read-only physical CodeView verifier for bounded typed VMT appends.

No imports of Editor or writer modules.  Validates raw new pointer, LF_MEMBER,
LF_FIELDLIST and LF_STRUCTURE bytes and old logical-stream preservation.
This cannot establish native ABI correctness or external importer behavior.
"""
import struct
from .errors import PdbError
from .candidate_differential import compare_tpi_append
from .msf import MSF


def _fail(code):
    raise PdbError('TYPED_VMT_DIFFERENTIAL_' + code)


def _rows(path):
    with MSF(path) as msf:
        raw = msf.read_stream(2)
    if raw is None or len(raw) < 56:
        _fail('NO_TPI')
    head,first,end,byte_count = struct.unpack_from('<4I',raw,4)
    if not 56<=head<=len(raw) or first!=0x1000 or end<first or end-first>200000:
        _fail('UNSUPPORTED_TPI_HEADER')
    if head+byte_count!=len(raw):
        _fail('TPI_BYTE_COUNT')
    pos=head
    result={}
    for idx in range(first,end):
        if pos+4>len(raw):
            _fail('TRUNCATED_RECORD')
        width,kind=struct.unpack_from('<HH',raw,pos)
        if width<2 or pos+width+2>len(raw):
            _fail('MALFORMED_RECORD')
        result[idx]=(kind,raw[pos+4:pos+width+2])
        pos+=width+2
    if pos!=len(raw):
        _fail('UNDECLARED_TPI_BYTES')
    return result


def _numeric(raw, pos):
    if pos+2>len(raw):
        _fail('TRUNCATED_NUMERIC')
    value=struct.unpack_from('<H',raw,pos)[0]
    if value>=0x8000:
        _fail('UNSUPPORTED_NUMERIC_LEAF')
    return value,pos+2


def _name(raw,pos):
    end=raw.find(b'\0',pos)
    if end<pos:
        _fail('UNTERMINATED_NAME')
    try:
        decoded=raw[pos:end].decode('utf-8','strict')
    except UnicodeDecodeError:
        _fail('INVALID_NAME_ENCODING')
    return decoded,end+1


def _pad(raw,pos):
    count=(-pos)%4
    if raw[pos:pos+count]!=bytes(range(0xf0+count,0xf0,-1)):
        _fail('NONCANONICAL_PADDING')
    return pos+count


def compare_typed_vmt_batch(source,candidate,*,tables,expected_indices):
    """Verify exact append order and bytes independently from the editor.

    Each table has one fresh pointer per slot, followed by one field list and
    one complete structure. The entire original TPI and every other logical
    stream except the appropriate indexed hash stream are preserved.
    """
    proof=compare_tpi_append(source,candidate)
    previous=_rows(source)
    current=_rows(candidate)
    cursor=max(previous)+1 if previous else 0x1000
    expected_count=sum(len(table['slots'])+2 for table in tables)
    if proof['appended_tpi_records']!=expected_count:
        _fail('APPENDED_RECORD_COUNT')
    if len(current)-len(previous)!=expected_count:
        _fail('RECORD_COUNT')
    if {i:current[i] for i in previous}!=previous:
        _fail('ORIGINAL_TYPE_CHANGED')
    if len(tables)!=len(expected_indices):
        _fail('TABLE_COUNT_MISMATCH')
    result=[]
    for table,expected in zip(tables,expected_indices):
        pointer_indices=[]
        for slot in table['slots']:
            if cursor not in current:
                _fail('MISSING_POINTER')
            kind,payload=current[cursor]
            if kind!=0x1002 or payload!=struct.pack('<II',slot['signature_index'],0x1000c):
                _fail('INCORRECT_CALLABLE_POINTER')
            pointer_indices.append(cursor)
            cursor+=1
        fieldlist_index=cursor
        kind,payload=current[cursor]
        if kind!=0x1203:
            _fail('MISSING_FIELDLIST')
        pos=0
        for slot,ptr_idx in zip(table['slots'],pointer_indices):
            if pos+8>len(payload):
                _fail('TRUNCATED_MEMBER')
            member_kind,attributes,ty=struct.unpack_from('<HHI',payload,pos)
            if (member_kind,attributes,ty)!=(0x150d,3,ptr_idx):
                _fail('MEMBER_POINTER_OR_LEAF')
            offset,pos=_numeric(payload,pos+8)
            name,pos=_name(payload,pos)
            if (offset,name)!=(slot['offset'],slot['name']):
                _fail('MEMBER_OFFSET_OR_NAME')
            pos=_pad(payload,pos)
        if pos!=len(payload):
            _fail('UNDECLARED_MEMBER_BYTES')
        cursor+=1
        if cursor!=expected:
            _fail('TABLE_TYPE_INDEX')
        kind,payload=current[cursor]
        if kind!=0x1505 or len(payload)<19:
            _fail('TABLE_NOT_COMPLETE_STRUCTURE')
        member_count,props,field,derived,shape=struct.unpack_from('<HHIII',payload)
        if (member_count,props,field,derived,shape)!=(len(table['slots']),0,fieldlist_index,0,0):
            _fail('TABLE_HEADER')
        size,pos=_numeric(payload,16)
        name,pos=_name(payload,pos)
        pos=_pad(payload,pos)
        if pos!=len(payload) or size!=8*len(table['slots']) or name!=table['name']:
            _fail('TABLE_SIZE_NAME_OR_TRAILING_BYTES')
        result.append({'name':name,'index':cursor,'owner_index':table['owner_index'],
                       'pointer_type_indices':pointer_indices,'fieldlist_index':fieldlist_index,
                       'size':size,'slot_count':len(pointer_indices)})
        cursor+=1
    if cursor!=max(current)+1:
        _fail('UNDECLARED_EXTRA_TYPES')
    return {'status':'PASS','source_sha256':proof['source_sha256'],
            'candidate_sha256':proof['candidate_sha256'],
            'changed_logical_streams':[x['stream'] for x in proof['changed_logical_streams']],
            'appended_tpi_records':expected_count,'tables':result,
            'original_type_records_preserved':True,'unrelated_streams_preserved':True,
            'native_abi_certified':False,'external_importer_tested':False,
            'seed_promotion_authorized':False}
