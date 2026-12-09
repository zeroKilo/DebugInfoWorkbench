"""GW11 independent saved-byte enum/function-family inspection.

Does not use generic_family_codec or an editor to decode saved type records.
This bounded original-prefix/PSI/DBI check is specific to the admitted fixture.
"""
import struct
from pathlib import Path
from .errors import PdbError
from .pdb import PDB
from .msf import MSF
from .util import file_sha256
from .reference_graph import _raw_rows
from . import module_symbols


def _fail(message):raise PdbError('GW11_FAMILY_ORACLE_'+message)


def _record_kind(raw,expected):
    if type(raw) is not bytes or len(raw)<4 or struct.unpack_from('<H',raw)[0]+2!=len(raw):
        _fail('MALFORMED_RECORD')
    if struct.unpack_from('<H',raw,2)[0]!=expected:_fail('RECORD_KIND_CHANGED')
    return raw[4:]


def _name(b,start):
    end=b.find(b'\0',start)
    if end<=start:_fail('BAD_UTF8_NAME')
    try:text=b[start:end].decode('utf8','strict')
    except UnicodeError:_fail('BAD_UTF8_NAME')
    return text,end+1


def _numeric(b,at):
    if at+2>len(b):_fail('NUMERIC_TRUNCATED')
    typ=struct.unpack_from('<H',b,at)[0];at+=2
    if typ<0x8000:return typ,at
    kinds={0x8000:'b',0x8001:'h',0x8002:'H',0x8003:'i',0x8004:'I',0x8009:'q',0x800a:'Q'}
    fmt=kinds.get(typ)
    if fmt is None:_fail('NUMERIC_KIND_UNSUPPORTED')
    size=struct.calcsize('<'+fmt)
    if at+size>len(b):_fail('NUMERIC_TRUNCATED')
    return struct.unpack_from('<'+fmt,b,at)[0],at+size


def _pad(b,at):
    count=(-at)%4
    if b[at:at+count]!=bytes(range(0xf0+count,0xf0,-1)):
        _fail('FIELD_PADDING_INCORRECT')
    return at+count


def decode_enumerators(raw, expected_count):
    p=_record_kind(raw,0x1203);pos=0;found=[]
    for _ in range(expected_count):
        if pos+4>len(p):_fail('ENUMERATOR_TRUNCATED')
        leaf,attrs=struct.unpack_from('<HH',p,pos)
        if leaf!=0x1502 or attrs!=3:_fail('ENUMERATOR_KIND_OR_ACCESS')
        value,pos=_numeric(p,pos+4)
        name,pos=_name(p,pos)
        found.append((name,value))
        pos=_pad(p,pos)
    if pos!=len(p):_fail('ENUMERATOR_EXTRA_BYTES')
    return found


def verify_fixture(source,candidate,*,source_sha256,enum_name,enum_underlying,
                   enumerators,owner_index,method_name,method_section,
                   method_offset,method_return,method_arguments):
    """Independent physical check for one saved enum + member function candidate."""
    if file_sha256(source)!=source_sha256:_fail('SOURCE_SHA_CHANGED')
    with MSF(source) as old,MSF(candidate) as new:
        if len(old.streams)!=len(new.streams):_fail('STREAM_COUNT_CHANGED')
        changes=[i for i in range(len(old.streams))
                 if old.read_stream(i)!=new.read_stream(i)]
        if changes!=[2,3,5,6,8]:_fail('STREAM_CHANGE_ALLOWLIST')
        if old.read_stream(1)!=new.read_stream(1):_fail('PDB_IDENTITY_CHANGED')
    with PDB(source) as before,PDB(candidate) as after:
        old_records=[(idx,raw) for idx,_,_,raw,_ in _raw_rows(before.msf.read_stream(2),before.tpi())]
        new_records={idx:raw for idx,_,_,raw,_ in _raw_rows(after.msf.read_stream(2),after.tpi())}
        old_end=before.tpi()['end_index']
        if any(new_records.get(i)!=raw for i,raw in old_records):_fail('ORIGINAL_TYPE_CHANGED')
        if after.tpi()['end_index']!=old_end+5:_fail('APPENDED_TYPE_COUNT')
        # The original public record and its position must not be modified.
        source_pubs=[(p.name,p.segment,p.offset,p.flags) for p in before.publics()]
        candidate_pubs=[(p.name,p.segment,p.offset,p.flags) for p in after.publics()]
        if source_pubs!=candidate_pubs:_fail('LEGACY_PUBLIC_IDENTITY_CHANGED')
        if (method_name,method_section,method_offset) not in [p[:3] for p in source_pubs]:
            _fail('METHOD_ORIGINAL_PUBLIC_NOT_PRESENT')
        fld=_record_kind(new_records[old_end],0x1203)
        ep=_record_kind(new_records[old_end+1],0x1507)
        if len(ep)<14:_fail('ENUM_HEADER_TRUNCATED')
        count,properties,underlying,fieldindex=struct.unpack_from('<HHII',ep)
        ename,end=_name(ep,12)
        if (count!=len(enumerators) or properties or underlying!=enum_underlying
                or fieldindex!=old_end or ename!=enum_name or
                _pad(ep,end)!=len(ep)):
            _fail('ENUM_DEFINITION_MISMATCH')
        if decode_enumerators(new_records[old_end],count)!=list(map(tuple,enumerators)):
            _fail('ENUM_VALUES_MISMATCH')
        args=_record_kind(new_records[old_end+2],0x1201)
        if len(args)<4 or struct.unpack_from('<I',args)[0]!=len(method_arguments):
            _fail('ARGUMENT_COUNT')
        if args[4:]!=b''.join(struct.pack('<I',x) for x in method_arguments):
            _fail('ARGUMENT_TYPES_CHANGED')
        # This pointer must be x64, eight bytes, plain Owner* with no guessed qualifier.
        pointer=_record_kind(new_records[old_end+3],0x1002)
        if len(pointer)!=8 or struct.unpack('<II',pointer)!=(owner_index,0x1000c):
            _fail('RECEIVER_POINTER_INVALID')
        method=_record_kind(new_records[old_end+4],0x1009)
        if len(method)!=24 or struct.unpack('<IIIBBHIi',method)!=(
                method_return,owner_index,old_end+3,0,0,len(method_arguments),old_end+2,0):
            _fail('METHOD_SIGNATURE_MISMATCH')
        refs=module_symbols.references(after,require_public=True)
        matching=[r for r in refs if (r.name,r.section,r.offset)==
                  (method_name,method_section,method_offset)]
        if len(matching)!=1:_fail('METHOD_PUBLIC_ASSOCIATION_MISSING')
        # module_symbols references contain the exact public and backing module record.
        if len(refs)!=1:_fail('UNEXPECTED_EXTRA_PROCEDURE_ASSOCIATIONS')
        if matching[0].type_index!=old_end+4:
            _fail('METHOD_ASSOCIATION_TYPE_INDEX')
    if file_sha256(source)!=source_sha256:_fail('SOURCE_CHANGED_AFTER_ORACLE')
    return {'status':'VERIFIED_SAVED_FIXTURE_ENUM_AND_METHOD',
            'source_sha256':source_sha256,'candidate_sha256':file_sha256(candidate),
            'original_types_unchanged':len(old_records),'appended_types':5,
            'changed_logical_streams':changes,'original_public_symbols_preserved':len(source_pubs),
            'enum_values':len(enumerators),'method_arguments':len(method_arguments),
            'native_abi_certified':False,'original_producer_admitted':False}
