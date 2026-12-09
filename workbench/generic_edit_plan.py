"""GW r0.3 Pass 01: immutable, source-pinned generic edit intents and READ-ONLY plans.

No CodeView records are authored, no producer is admitted to write, and no PDB
candidate can be emitted by this module. Later passes may consume independently
revalidated plans, but a plan itself is never a write capability/token.
"""
from dataclasses import dataclass
import hashlib
import json
import re
from pathlib import Path
from .errors import PdbError
from .util import file_sha256
from . import codeview

SCHEMA = 'pe_pdb_workbench.generic_edit_plan.v1'
INTENT_KINDS = ('udt_add', 'udt_forward_complete', 'udt_complete_forward',
                'public_append', 'enum_add', 'method_associate')
SHA = re.compile(r'^[0-9a-f]{64}$')
IDENT = re.compile(r'^[A-Za-z][A-Za-z0-9_.-]{0,63}$')
PROFILES = ('UNPROFILED', 'EXTERNAL_READ_ONLY', 'COMPILER_SYNTHETIC_UNCERTIFIED')
BUDGET_MAX_INTENTS = 256


def _fail(reason):
    raise PdbError('GENERIC_EDIT_' + reason)


def _require(condition, reason):
    if not condition:
        _fail(reason)


def _sha(value, label):
    _require(type(value) is str and SHA.fullmatch(value) is not None, label+'_SHA256_REQUIRED')
    return value


def _name(value, label, max_bytes=512):
    _require(type(value) is str and value != '' and '\0' not in value, label+'_NAME_INVALID')
    try:
        data=value.encode('utf-8', 'strict')
    except UnicodeError:
        _fail(label+'_NAME_ENCODING')
    _require(len(data)<=max_bytes and not any(ord(c)<32 or ord(c)==127 for c in value), label+'_NAME_INVALID')
    return value


def _integer(value, label, lo=0, hi=0xffffffff):
    _require(type(value) is int and lo<=value<=hi, label+'_INTEGER_INVALID')
    return value


def _object(value, required, optional=(), label='ROW'):
    _require(type(value) is dict, label+'_OBJECT_REQUIRED')
    _require(set(required)<=set(value) and set(value)<=set(required)|set(optional), label+'_SHAPE_INVALID')
    return value


def _list(value,label, lo=0,hi=64):
    _require(type(value) in (list,tuple) and lo<=len(value)<=hi,label+'_BUDGET')
    return value


def _canonical(value):
    """Canonical, strict JSON. Prohibit floats, binary objects and non-string keys."""
    def inspect(x,depth=0):
        _require(depth<=20,'JSON_DEPTH_BUDGET')
        if x is None or type(x) in (str,bool,int):
            if type(x) is int:
                _require(-(2**63)<=x<2**64,'JSON_INTEGER_BUDGET')
            if type(x) is str:
                try:x.encode('utf-8','strict')
                except UnicodeError:_fail('JSON_INVALID_UNICODE')
            return
        if type(x) in (tuple,list):
            _require(len(x)<=4096,'JSON_LIST_BUDGET')
            for y in x:inspect(y,depth+1)
            return
        if type(x) is dict:
            _require(len(x)<=4096,'JSON_DICT_BUDGET')
            for k,v in x.items():
                _require(type(k) is str,'JSON_NONSTRING_KEY')
                inspect(k,depth+1);inspect(v,depth+1)
            return
        _fail('JSON_UNSUPPORTED_TYPE')
    inspect(value)
    return json.dumps(value,sort_keys=True,ensure_ascii=False,
                      separators=(',',':'),allow_nan=False).encode('utf-8')


def _ref(value,label):
    """Typed TPI references or unresolved new intent IDs (never IPI as a TPI type)."""
    if type(value) is str:
        _require(value in ('void','bool','char','int8','uint8','int16','uint16',
                           'int32','uint32','int64','uint64','float','double'),label+'_PRIMITIVE_UNKNOWN')
        return
    _require(type(value) is dict,label+'_REF_REQUIRED')
    if set(value)=={'intent_id'}:
        _require(type(value['intent_id']) is str and IDENT.fullmatch(value['intent_id']) is not None,
                 label+'_INTENT_REF_INVALID')
        return
    _object(value,('namespace','index'),label=label+'_REF')
    _require(value['namespace']=='TPI',label+'_CROSS_NAMESPACE_REF')
    _integer(value['index'],label+'_TYPE_INDEX',0x1000)


def _fields(value,label='FIELDS'):
    for field in _list(value,label,lo=1,hi=64):
        _object(field,('name','offset','type'),('access',),label='FIELD')
        _name(field['name'],'FIELD')
        _integer(field['offset'],'FIELD_OFFSET')
        _ref(field['type'],'FIELD_TYPE')
        if 'access' in field:
            _require(type(field['access']) is str and field['access'] in ('public','protected','private'),
                     'FIELD_ACCESS_INVALID')
    folded=[f['name'].casefold() for f in value]
    _require(len(folded)==len(set(folded)),'FIELD_DUPLICATE_NAME')


def _target(value):
    _object(value,('namespace','index','record_sha256','kind','name'),label='TARGET')
    _require(value['namespace']=='TPI','TARGET_CROSS_NAMESPACE_REF')
    _integer(value['index'],'TARGET_INDEX',0x1000)
    _sha(value['record_sha256'],'TARGET_RECORD')
    _require(type(value['kind']) is int and value['kind'] in (codeview.LF_CLASS,codeview.LF_STRUCTURE),
             'TARGET_KIND_INVALID')
    _name(value['name'],'TARGET')


def _identity(value):
    _object(value,('name','segment','offset','flags'),label='PUBLIC')
    _name(value['name'],'PUBLIC',max_bytes=1024)
    _integer(value['segment'],'PUBLIC_SEGMENT',1,0xffff)
    _integer(value['offset'],'PUBLIC_OFFSET')
    _integer(value['flags'],'PUBLIC_FLAGS')
    _require(value['flags'] & ~0x3 == 0,'PUBLIC_FLAGS_UNSUPPORTED')


def _validate_kind(kind,data):
    if kind=='udt_add':
        _object(data,('name','udt_kind','size','fields'),('bases',),label='UDT_ADD')
        _name(data['name'],'UDT')
        _require(data['udt_kind'] in ('class','structure') and type(data['udt_kind']) is str,
                 'UDT_KIND_INVALID')
        _integer(data['size'],'UDT_SIZE',1)
        _fields(data['fields'])
        for base in _list(data.get('bases',[]),'BASES',hi=16):
            _object(base,('type','offset'),('access',),label='BASE')
            _ref(base['type'],'BASE_TYPE')
            _integer(base['offset'],'BASE_OFFSET')
            if 'access' in base:
                _require(type(base['access']) is str and base['access'] in ('public','protected','private'),
                         'BASE_ACCESS_INVALID')
    elif kind=='udt_forward_complete':
        _object(data,('target','size','fields'),('bases',),label='FORWARD_COMPLETE')
        _target(data['target'])
        _integer(data['size'],'UDT_SIZE',1)
        _fields(data['fields'])
        for base in _list(data.get('bases',[]),'BASES',hi=16):
            _object(base,('type','offset'),('access',),label='BASE')
            _ref(base['type'],'BASE_TYPE');_integer(base['offset'],'BASE_OFFSET')
            if 'access' in base:
                _require(type(base['access']) is str and base['access'] in ('public','protected','private'),
                         'BASE_ACCESS_INVALID')
    elif kind=='udt_complete_forward':
        _object(data,('target',),label='COMPLETE_FORWARD')
        _target(data['target'])
    elif kind=='public_append':
        _object(data,('public',),('pe_location',),label='PUBLIC_APPEND')
        _identity(data['public'])
        if 'pe_location' in data:
            loc=data['pe_location']
            _object(loc,('section_index','rva'),('va',),label='PE_LOCATION')
            _integer(loc['section_index'],'PE_SECTION',1,0xffff)
            _integer(loc['rva'],'PE_RVA')
            if 'va' in loc:_integer(loc['va'],'PE_VA',0,2**64-1)
    elif kind=='enum_add':
        _object(data,('name','underlying','enumerators'),label='ENUM_ADD')
        _name(data['name'],'ENUM')
        _require(type(data['underlying']) is str and data['underlying'] in
                 ('int8','uint8','int16','uint16','int32','uint32','int64','uint64'),
                 'ENUM_UNDERLYING_INVALID')
        names=[]
        for row in _list(data['enumerators'],'ENUMERATORS',lo=1,hi=256):
            _object(row,('name','value'),label='ENUMERATOR')
            names.append(_name(row['name'],'ENUMERATOR'))
            _integer(row['value'],'ENUM_VALUE',-(2**63),2**64-1)
        _require(len(set(n.casefold() for n in names))==len(names),'ENUM_DUPLICATE_NAME')
    elif kind=='method_associate':
        _object(data,('public','module_index','receiver','return_type','arguments'),label='METHOD')
        _identity(data['public'])
        _integer(data['module_index'],'METHOD_MODULE_INDEX',0,0xffff)
        _ref(data['receiver'],'METHOD_RECEIVER')
        _ref(data['return_type'],'METHOD_RETURN')
        for ref in _list(data['arguments'],'METHOD_ARGUMENTS',hi=64):_ref(ref,'METHOD_ARG')
    else:
        _fail('UNKNOWN_INTENT_KIND')


@dataclass(frozen=True)
class EditIntent:
    """Typed immutable intent, stored only as canonical JSON bytes."""
    intent_id: str
    kind: str
    _data: bytes

    @classmethod
    def from_mapping(cls,row):
        _object(row,('intent_id','kind','data'),label='INTENT')
        intent_id=row['intent_id'];kind=row['kind']
        _require(type(intent_id) is str and IDENT.fullmatch(intent_id) is not None,
                 'INTENT_ID_INVALID')
        _require(type(kind) is str and kind in INTENT_KINDS,'UNKNOWN_INTENT_KIND')
        _validate_kind(kind,row['data'])
        return cls(intent_id,kind,_canonical(row['data']))

    def to_dict(self):
        return {'intent_id':self.intent_id,'kind':self.kind,
                'data':json.loads(self._data)}


@dataclass(frozen=True)
class EditPlan:
    """Immutable snapshot of a read-only plan: canonical bytes, no caller-owned dicts."""
    _body: bytes
    plan_sha256: str

    def to_dict(self):
        result=json.loads(self._body)
        result['plan_sha256']=self.plan_sha256
        return result

    @classmethod
    def from_dict(cls,document):
        _require(type(document) is dict and 'plan_sha256' in document,'PLAN_SHAPE_INVALID')
        pin=_sha(document['plan_sha256'],'PLAN')
        body={key:value for key,value in document.items() if key!='plan_sha256'}
        frozen=_canonical(body)
        _require(hashlib.sha256(frozen).hexdigest()==pin,'PLAN_DIGEST_MISMATCH')
        _require(body.get('schema')==SCHEMA and body.get('writer_admission') is False and
                 body.get('candidate_publication_authorized') is False and
                 body.get('status')=='HELD_READ_ONLY_PLAN','PLAN_UNSAFE_STATE')
        return cls(frozen,pin)


@dataclass(frozen=True)
class ProducerRegistry:
    """Immutable per-operation *declaration* registry; not producer admission.

    Pass 05 may add independently certified adapters; a task's assertion alone
    never elevates an operation from HELD to writable.
    """
    _profile_json: bytes

    @classmethod
    def from_mapping(cls, profile, source_sha256):
        if profile is None:
            profile={'family':'UNPROFILED','source_sha256':None,'operations':[]}
        _object(profile,('family','source_sha256','operations'),label='PRODUCER_PROFILE')
        _name(profile['family'],'PRODUCER_FAMILY',max_bytes=128)
        if profile['source_sha256'] is not None:
            _sha(profile['source_sha256'],'PRODUCER')
            _require(profile['source_sha256']==source_sha256,'PRODUCER_SOURCE_PIN_MISMATCH')
        operations=_list(profile['operations'],'PRODUCER_OPS',hi=6)
        _require(all(type(k) is str and k in INTENT_KINDS for k in operations) and
                 len(set(operations))==len(operations),'PRODUCER_OPERATIONS_INVALID')
        return cls(_canonical(profile))

    def assess(self, intent):
        profile=json.loads(self._profile_json)
        selected=intent.kind in profile['operations']
        return {'intent_id':intent.intent_id,'kind':intent.kind,
                'status':('HELD_PRODUCER' if selected else 'HELD_UNPROFILED'),
                'write_admitted':False,
                'reason':('PROFILE_DECLARATION_IS_NOT_INDEPENDENT_PRODUCER_ADMISSION'
                          if selected else 'OPERATION_PRODUCER_NOT_CERTIFIED')}

    def to_dict(self):
        return json.loads(self._profile_json)


def build_plan(pdb, *, expected_source_sha256, intents, source_evidence,
               producer_profile=None, pe_path=None, expected_pe_sha256=None,
               max_intents=64, max_source_bytes=256*1024*1024):
    """Source/record-pinned *read-only* plan for a supported existing MSF PDB."""
    _sha(expected_source_sha256,'SOURCE')
    _require(type(source_evidence) is str and 24<=len(source_evidence.strip())<=2048,
             'SOURCE_EVIDENCE_REQUIRED')
    _integer(max_intents,'MAX_INTENTS',1,BUDGET_MAX_INTENTS)
    _integer(max_source_bytes,'MAX_SOURCE_BYTES',1,1024*1024*1024)
    source=Path(pdb.path)
    _require(source.stat().st_size<=max_source_bytes,'SOURCE_SIZE_BUDGET')
    _require(file_sha256(source)==expected_source_sha256,'STALE_SOURCE_SHA256')
    _require(type(intents) in (tuple,list) and 1<=len(intents)<=max_intents,'INTENTS_BUDGET')
    parsed=tuple(EditIntent.from_mapping(x.to_dict() if type(x) is EditIntent else x) for x in intents)
    ids=[x.intent_id for x in parsed]
    _require(len(set(ids))==len(ids),'INTENT_DUPLICATE_ID')
    for x in parsed:
        # An immutable intent could only have been made via our constructor in
        # legitimate calls; validate its canonical data regardless, fail closed.
        _validate_kind(x.kind,json.loads(x._data))
        _require(x._data==_canonical(json.loads(x._data)),'INTENT_NONCANONICAL')
    # Track names/identities independently of producer-specific collision checks.
    names=[];targets=[];new_names=[]
    for x in parsed:
        d=json.loads(x._data)
        if x.kind in ('udt_add','enum_add'):
            names.append(('type',d['name'].casefold()))
            new_names.append(x.intent_id)
        if x.kind in ('udt_forward_complete','udt_complete_forward'):
            targets.append(d['target'])
        if x.kind=='public_append':
            names.append(('public',d['public']['name'].casefold()))
    _require(len(set(names))==len(names),'INTENT_DUPLICATE_NAME')
    indices=[t['index'] for t in targets]
    _require(len(indices)==len(set(indices)),'INTENT_DUPLICATE_TARGET')
    for x in parsed:
        d=json.loads(x._data)
        refs=[]
        if x.kind in ('udt_add','udt_forward_complete'):
            refs=[f['type'] for f in d['fields']]+[b['type'] for b in d.get('bases',[])]
        elif x.kind=='method_associate':refs=[d['receiver'],d['return_type']]+d['arguments']
        for r in refs:
            if type(r) is dict and set(r)=={'intent_id'}:
                _require(r['intent_id'] in new_names and r['intent_id']!=x.intent_id,
                         'INTENT_UNRESOLVED_NEW_TYPE_REF')
    if pe_path is None:
        _require(expected_pe_sha256 is None,'PE_PIN_WITHOUT_SOURCE')
        pe_info=None
    else:
        _sha(expected_pe_sha256,'PE')
        pe_path=Path(pe_path)
        _require(pe_path.is_file(),'PE_SOURCE_ABSENT')
        _require(pe_path.stat().st_size<=max_source_bytes,'PE_SIZE_BUDGET')
        _require(file_sha256(pe_path)==expected_pe_sha256,'STALE_PE_SHA256')
        pe_info={'sha256':expected_pe_sha256,'bytes':pe_path.stat().st_size,
                 'section_binding':'HELD_NOT_INDEPENDENTLY_PROVEN'}
    if any(x.kind=='public_append' and 'pe_location' in json.loads(x._data)
           for x in parsed):
        _require(pe_info is not None,'PE_LOCATION_REQUIRES_PINNED_PE')
    registry=ProducerRegistry.from_mapping(producer_profile,expected_source_sha256)
    if producer_profile is not None:
        _require(registry.to_dict()['source_sha256'] is not None,'PRODUCER_SOURCE_PIN_MISMATCH')
    # Cross-check every physical original target against independently indexed
    # source TPI slots. This does NOT certify references or graph closure.
    pinned=[]
    if targets:
        observed=pdb.inspect_type_record_views(stream='TPI',indices=indices,
                expected_source_sha256=expected_source_sha256,
                max_source_bytes=max_source_bytes,max_selected=max_intents,
                max_output_bytes=16*1024*1024)
        for target,rec in zip(targets,observed['records']):
            _require(target['index']==rec['type_index'] and
                     target['kind']==rec['kind'] and target['name']==rec['name'] and
                     target['record_sha256']==rec['record_sha256'],
                     'TARGET_SOURCE_RECORD_MISMATCH')
            # This is not a dependency or producer admissibility test.
            pinned.append({'namespace':'TPI','type_index':target['index'],
                           'raw_record_sha256':target['record_sha256'],
                           'leaf_kind':target['kind'],'name':target['name'],
                           'original_forward':rec['forward']})
            if any(x.kind=='udt_forward_complete' and json.loads(x._data)['target']['index']==target['index'] for x in parsed):
                _require(rec['forward'] is True,'TARGET_NOT_EMPTY_FORWARD')
            if any(x.kind=='udt_complete_forward' and json.loads(x._data)['target']['index']==target['index'] for x in parsed):
                _require(rec['forward'] is False,'TARGET_NOT_COMPLETE')
    _require(file_sha256(source)==expected_source_sha256,'SOURCE_CHANGED_DURING_PLAN')
    if pe_info is not None:
        _require(file_sha256(pe_path)==expected_pe_sha256,'PE_CHANGED_DURING_PLAN')
    body={'schema':SCHEMA,'status':'HELD_READ_ONLY_PLAN',
          'source':{'sha256':expected_source_sha256,'bytes':source.stat().st_size},
          'pe':pe_info,'source_evidence':source_evidence,
          'intents':[x.to_dict() for x in parsed],
          'original_record_pins':pinned,
          'producer_profile':registry.to_dict(),
          'operation_gates':[registry.assess(x) for x in parsed],
          'limits':{'max_intents':max_intents,'max_source_bytes':max_source_bytes},
          'explicit_holds':['DEPENDENCY_GRAPH_NOT_CERTIFIED','PRODUCER_WRITER_NOT_CERTIFIED',
                            'PLANNING_ONLY_NO_CANDIDATE'],
          'writer_admission':False,'candidate_publication_authorized':False,
          'original_source_unchanged':True,'native_abi_certified':False,
          'windows_importer_certified':False}
    frozen=_canonical(body)
    return EditPlan(frozen,hashlib.sha256(frozen).hexdigest())
