"""GW11 bounded enum/near64 function leaf construction (NOT a PDB writer).

Pure CodeView byte encoders; no producer or application PDB write admission.
Signedness, widths, pointer ownership and original public identity must also be
verified against a saved candidate by an independent oracle.
"""
import struct
from .errors import PdbError
from .generic_leaf_codec import _record, enum_entry, enum_udt, fieldlist

INTEGRALS = {'int8':(0x68,1,True),'uint8':(0x69,1,False),
             'int16':(0x72,2,True),'uint16':(0x73,2,False),
             'int32':(0x74,4,True),'uint32':(0x75,4,False),
             'int64':(0x76,8,True),'uint64':(0x77,8,False)}


def _fail(message):
    raise PdbError('GENERIC_FAMILY_CODEC_'+message)


def enum_definition(name, underlying, enumerators, field_index):
    """Encode enum fieldlist and definition; check *underlying* integer width."""
    if type(underlying) is not str or underlying not in INTEGRALS:
        _fail('UNDERLYING_UNSUPPORTED')
    if type(enumerators) not in (tuple,list) or not 1<=len(enumerators)<=64:
        _fail('ENUMERATOR_BUDGET')
    code,width,signed=INTEGRALS[underlying]
    lo=-(1<<(width*8-1)) if signed else 0
    hi=(1<<(width*8-1))-1 if signed else (1<<(width*8))-1
    names=set();entries=[]
    for item in enumerators:
        if type(item) not in (tuple,list) or len(item)!=2:
            _fail('ENUMERATOR_ROW_INVALID')
        label,value=item
        if type(label) is not str or label.casefold() in names:
            _fail('ENUMERATOR_DUPLICATE_OR_INVALID')
        if type(value) is not int or not lo<=value<=hi:
            _fail('ENUMERATOR_EXCEEDS_UNDERLYING_WIDTH')
        names.add(label.casefold());entries.append(enum_entry(label,value))
    return fieldlist(entries),enum_udt(name,code,field_index,len(entries))


def argument_list(indices):
    if type(indices) not in (tuple,list) or len(indices)>32:
        _fail('ARGUMENT_BUDGET')
    if any(type(x) is not int or not 0<=x<=0xffffffff for x in indices):
        _fail('ARGUMENT_INDEX_INVALID')
    return _record(0x1201,struct.pack('<I',len(indices))+b''.join(struct.pack('<I',x) for x in indices))


def near64_member_function(return_index,owner_index,this_pointer_index,
                           argument_list_index,count):
    """Nonstatic near64 LF_MFUNCTION with explicit receiver; no inference."""
    values=(return_index,owner_index,this_pointer_index,argument_list_index)
    if any(type(x) is not int or not 0<=x<=0xffffffff for x in values):
        _fail('METHOD_INDEX_INVALID')
    if min(owner_index,this_pointer_index,argument_list_index)<0x1000:
        _fail('METHOD_COMPLEX_REFERENCE_REQUIRED')
    if type(count) is not int or not 0<=count<=32:
        _fail('METHOD_ARGUMENT_COUNT')
    return _record(0x1009,struct.pack('<IIIBBHIi',return_index,owner_index,
                                     this_pointer_index,0,0,count,
                                     argument_list_index,0))


def near64_procedure(return_index,argument_list_index,count):
    if (type(return_index) is not int or not 0<=return_index<=0xffffffff or
            type(argument_list_index) is not int or argument_list_index<0x1000 or
            argument_list_index>0xffffffff or type(count) is not int or not 0<=count<=32):
        _fail('PROCEDURE_SIGNATURE_INVALID')
    return _record(0x1008,struct.pack('<IBBHI',return_index,0,0,count,argument_list_index))
