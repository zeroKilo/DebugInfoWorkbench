"""GW r0.3 Pass12: bounded, deterministic metadata catalog -> read-only intents.

A catalog describes *requested* edits, not compiler/native ABI evidence or writer
admission. In particular, the importer never permits an original producer edit.
"""
import hashlib
import json
from pathlib import Path
from .errors import PdbError
from .generic_edit_plan import _canonical, EditIntent
from .util import file_sha256

SCHEMA = 'pe_pdb_workbench.generic_catalog.v1'
PLAN_SCHEMA = 'pe_pdb_workbench.generic_catalog_plan.v1'
KINDS = ('types', 'enums', 'publics', 'methods')


def _fail(code):
    raise PdbError('GW12_CATALOG_' + code)


def _shape(value, required, optional=()):
    if type(value) is not dict or not set(required) <= set(value) or not set(value) <= set(required) | set(optional):
        _fail('INVALID_SCHEMA')


def _items(rows, maximum):
    if type(rows) is not list or len(rows) > maximum:
        _fail('ITEM_BUDGET')
    return rows


def _reference(value):
    if type(value) is dict and set(value) == {'catalog_id'}:
        identifier = value['catalog_id']
        if type(identifier) is not str or not identifier:
            _fail('INVALID_CATALOG_REFERENCE')
        return {'intent_id': identifier}
    return value


def normalize(catalog, *, expected_source_sha256, max_intents=50, max_catalog_bytes=512*1024):
    """Validate and normalize entries independent of their arrival order.

    Uses the preexisting EditIntent grammar and plan to validate primitive,
    type-index, field and public-symbol shapes. New-type dependency cycles are
    detected by plan_edit_dependencies, never silently rearranged here.
    """
    if type(max_intents) is not int or not 1 <= max_intents <= 256 or type(max_catalog_bytes) is not int or not 512 <= max_catalog_bytes <= 8*1024*1024:
        _fail('INVALID_LIMIT')
    _shape(catalog, ('schema','source_sha256','source_evidence',*KINDS))
    if catalog['schema'] != SCHEMA:
        _fail('UNKNOWN_SCHEMA')
    if type(catalog['source_sha256']) is not str or catalog['source_sha256'] != expected_source_sha256:
        _fail('SOURCE_PIN_MISMATCH')
    canonical = _canonical(catalog)
    if len(canonical) > max_catalog_bytes:
        _fail('CATALOG_BYTE_BUDGET')
    all_rows=[]
    for family in KINDS:
        all_rows.extend((family,item) for item in _items(catalog[family],max_intents))
    if not 1 <= len(all_rows) <= max_intents:
        _fail('TOTAL_INTENT_BUDGET')
    intents=[]
    for family,item in all_rows:
        if family == 'types':
            _shape(item, ('id','name','udt_kind','size','fields'),('bases',))
            fields=[];bases=[]
            for f in _items(item['fields'],64):
                _shape(f,('name','offset','type'),('access',))
                fields.append(dict(f,type=_reference(f['type'])))
            for b in _items(item.get('bases',[]),16):
                _shape(b,('type','offset'),('access',))
                bases.append(dict(b,type=_reference(b['type'])))
            data={'name':item['name'],'udt_kind':item['udt_kind'],
                  'size':item['size'],'fields':fields}
            if bases:data['bases']=bases
            kind='udt_add'
        elif family == 'enums':
            _shape(item,('id','name','underlying','enumerators'))
            data={'name':item['name'],'underlying':item['underlying'],
                  'enumerators':item['enumerators']}
            # Check signedness/width during planning, before any saved write.
            # Keep this validation independent of producer-specific writer admission.
            widths={'int8':(8,True),'uint8':(8,False),
                    'int16':(16,True),'uint16':(16,False),
                    'int32':(32,True),'uint32':(32,False),
                    'int64':(64,True),'uint64':(64,False)}
            geometry=widths.get(item['underlying']) if type(item['underlying']) is str else None
            if geometry is None:_fail('ENUM_UNDERLYING_UNSUPPORTED')
            bits,signed=geometry
            lo=-(1<<(bits-1)) if signed else 0
            hi=(1<<(bits-1))-1 if signed else (1<<bits)-1
            if type(item['enumerators']) is not list:_fail('INVALID_ENUMERATOR_LIST')
            for e in item['enumerators']:
                if (type(e) is not dict or type(e.get('value')) is not int or
                        not lo<=e['value']<=hi):
                    _fail('ENUM_VALUE_EXCEEDS_DECLARED_WIDTH')
            kind='enum_add'
        elif family == 'publics':
            _shape(item,('id','name','segment','offset','flags'))
            data={'public':{k:item[k] for k in ('name','segment','offset','flags')}}
            kind='public_append'
        else:
            _shape(item,('id','public','module_index','receiver','return_type','arguments'))
            data={'public':item['public'],'module_index':item['module_index'],
                  'receiver':_reference(item['receiver']),
                  'return_type':_reference(item['return_type']),
                  'arguments':[_reference(a) for a in _items(item['arguments'],64)]}
            kind='method_associate'
        normalized=EditIntent.from_mapping({'intent_id':item['id'],'kind':kind,'data':data}).to_dict()
        intents.append(normalized)
    intents.sort(key=lambda r:r['intent_id'])
    ids=[r['intent_id'] for r in intents]
    if len(ids)!=len(set(ids)):
        _fail('DUPLICATE_ID')
    names=[(r['kind'],r['data']['name'].casefold()) for r in intents if r['kind'] in ('udt_add','enum_add')]
    if len(names)!=len(set(names)):
        _fail('DUPLICATE_TYPE_NAME')
    digest=hashlib.sha256(_canonical({'schema':SCHEMA,'source_sha256':expected_source_sha256,
                                    'source_evidence':catalog['source_evidence'],
                                    'intents':intents})).hexdigest()
    return {'source_sha256':expected_source_sha256,'source_evidence':catalog['source_evidence'],
            'intents':intents,'catalog_sha256':digest,'intent_count':len(intents),
            'kind_counts':{kind:sum(r['kind']==kind for r in intents)
                           for kind in ('udt_add','enum_add','public_append','method_associate')},
            'authorizes_writing':False}


def decode_json_file(path, *, max_catalog_bytes=512*1024):
    path=Path(path)
    if path.stat().st_size>max_catalog_bytes:
        _fail('CATALOG_BYTE_BUDGET')
    def unique(pairs):
        output={}
        for key,value in pairs:
            if key in output:_fail('JSON_DUPLICATE_KEY')
            output[key]=value
        return output
    try:
        document=json.loads(path.read_bytes().decode('utf-8','strict'),object_pairs_hook=unique,
                            parse_constant=lambda x:_fail('JSON_NONFINITE'))
    except (UnicodeError,ValueError) as exc:
        _fail('INVALID_JSON')
    return document


def plan_catalog_edits(pdb, *, catalog, expected_source_sha256, max_intents=50,
                       max_catalog_bytes=512*1024, max_source_bytes=256*1024*1024,
                       producer_profile=None):
    normalized=normalize(catalog,expected_source_sha256=expected_source_sha256,
                         max_intents=max_intents,max_catalog_bytes=max_catalog_bytes)
    args={'expected_source_sha256':expected_source_sha256,
          'intents':normalized['intents'],'source_evidence':normalized['source_evidence'],
          'max_intents':max_intents,'max_source_bytes':max_source_bytes,
          'producer_profile':producer_profile}
    base=pdb.plan_edit(**args)
    dependencies=pdb.plan_edit_dependencies(**args)
    if file_sha256(pdb.path)!=expected_source_sha256:
        _fail('SOURCE_CHANGED_DURING_PLAN')
    return {'schema':PLAN_SCHEMA,'status':'HELD_READ_ONLY_CATALOG_PLAN',
            'source_sha256':expected_source_sha256,'catalog_sha256':normalized['catalog_sha256'],
            'intent_count':normalized['intent_count'],'kind_counts':normalized['kind_counts'],
            'normalized_intents':normalized['intents'],'base_plan':base,
            'dependency_plan':dependencies,'execution_order':dependencies['intent_execution_order'],
            'catalog_admission':False,'original_producer_admitted':False,
            'candidate_publication_authorized':False,
            'explicit_holds':sorted(set(dependencies['explicit_holds']) | {
                'CATALOG_METADATA_IS_NOT_NATIVE_ABI_EVIDENCE',
                'CATALOG_INTENTS_REQUIRE_SEPARATE_PRODUCER_ADMISSION'}),
            'native_abi_certified':False,'windows_importer_certified':False}
