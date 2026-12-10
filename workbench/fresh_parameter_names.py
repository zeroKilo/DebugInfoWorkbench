"""WBCR-2: independently source-pinned, name-only CodeView argument locals.

An opt-in envelope over the unchanged v16 (or v1/v2/v3 IPI) catalog.
Names are scoped to the exact function and explicit *source* argument index,
never to a guessed machine register, implicit receiver or source location.
Only a candidate pilot is authorized; no decompiler lvar mapping is claimed.
"""
import hashlib
import json
import re
from pathlib import Path
from . import fresh_metadata as fm, fresh_ipi_metadata as ipi
from .errors import PdbError
from .metadata_primitives import unique_object

SCHEMA = 'pe_pdb_workbench.fresh_parameter_names.v1'
PROFILE = 'msf7_codeview_pe_x64_name_only_s_local'
MAX_BYTES = fm.MAX_CAPACITY_BYTES
MAX_SOURCE_BYTES = 256 * 1024
_IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')
_KEYWORDS = frozenset('alignas alignof auto bool break case char class const constexpr consteval constinit continue decltype default delete do double else enum explicit extern false float for friend goto if inline int long mutable namespace new noexcept nullptr operator private protected public register reinterpret_cast requires return short signed sizeof static static_assert static_cast struct switch template this thread_local throw true try typedef typename union unsigned using virtual void volatile wchar_t while'.split())

def _fail(code):
    raise PdbError('FRESH_PARAMETER_' + code)

def _keys(row, required):
    if type(row) is not dict or set(row) != set(required):
        _fail('SCHEMA_KEYS')

def stamp(payload):
    _keys(payload, ('schema', 'profile', 'metadata', 'sources', 'functions'))
    return {**payload, 'manifest': {
        'payload_sha256': hashlib.sha256(fm.canonical_bytes(payload)).hexdigest()}}

def load_document(path):
    path=Path(path)
    with path.open('rb') as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:_fail('BYTE_BUDGET')
    def unique(pairs):
        return unique_object(pairs, lambda _: _fail('DUPLICATE_JSON_KEY'))

    def invalid(_):_fail('INVALID_JSON_CONSTANT')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                          parse_constant=invalid)
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise PdbError('FRESH_PARAMETER_INVALID_JSON') from exc

def _parts(declaration, function_name, *, variadic=False):
    """Accept a deliberately narrow, unambiguous C++ declaration grammar.

    More complex declarations (e.g. nested callbacks, macros) must be held,
    not misinterpreted as source parameters. Defaults are stripped only at
    top level. The result is the exact declared argument-name sequence.
    """
    short=function_name.split('::')[-1]
    if not _IDENTIFIER.fullmatch(short):_fail('SOURCE_DECLARATION_UNSUPPORTED')
    if type(declaration) is not str or len(declaration)>8192:
        _fail('SOURCE_DECLARATION_UNSUPPORTED')
    occurrences=list(re.finditer(r'(?<![A-Za-z0-9_])'+re.escape(short)+r'\s*\(',declaration))
    if len(occurrences)!=1:_fail('SOURCE_DECLARATION_FUNCTION_MISMATCH')
    start=occurrences[0].end();depth=1;angle=0;square=0;end=None;args=[];last=start
    for i in range(start,len(declaration)):
        ch=declaration[i]
        if ch in ('"',"'",'\\'):_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch=='(':
            # Function-pointer or nested expression args require a real parser.
            _fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch==')':
            if angle or square:_fail('SOURCE_DECLARATION_UNSUPPORTED')
            depth-=1
            if depth==0:
                if declaration[last:i].strip():args.append(declaration[last:i].strip())
                elif args and variadic:_fail('SOURCE_DECLARATION_UNSUPPORTED')
                end=i
                break
        if ch=='<':angle+=1
        if ch=='>':
            angle-=1
            if angle<0:_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch=='[':square+=1
        if ch==']':
            square-=1
            if square<0:_fail('SOURCE_DECLARATION_UNSUPPORTED')
        if ch==',' and not angle and not square:
            part=declaration[last:i].strip()
            if not part:_fail('SOURCE_DECLARATION_UNSUPPORTED')
            args.append(part);last=i+1
    if end is None:_fail('SOURCE_DECLARATION_UNSUPPORTED')
    if variadic:
        if len(args)<2 or args[-1]!='...':_fail('SOURCE_VARIADIC_MARKER_MISMATCH')
        args.pop()
    results=[]
    for raw in args:
        if raw=='...':_fail('SOURCE_VARIADIC_UNSUPPORTED')
        core=raw.split('=',1)[0].strip()
        if not core or '...' in core or '(' in core or ')' in core:
            _fail('SOURCE_DECLARATION_UNSUPPORTED')
        match=re.search(r'([A-Za-z_][A-Za-z0-9_]*)\s*$',core)
        if match is None:_fail('SOURCE_UNNAMED_ARGUMENT')
        prefix=core[:match.start()].strip()
        if not prefix or match.group(1) in _KEYWORDS:
            _fail('SOURCE_UNNAMED_ARGUMENT')
        results.append(match.group(1))
    return results

def preflight(document, pe_path):
    return _preflight(document, pe_path)[0]

def _preflight(document, pe_path):
    """Return the public report and same-call nested admissions privately."""
    _keys(document, ('schema','profile','metadata','sources','functions','manifest'))
    if document['schema']!=SCHEMA or document['profile']!=PROFILE:
        _fail('UNSUPPORTED_PROFILE')
    _keys(document['manifest'],('payload_sha256',))
    payload={k:v for k,v in document.items() if k!='manifest'}
    raw=fm.canonical_bytes(payload)
    if len(raw)>MAX_BYTES:_fail('BYTE_BUDGET')
    digest=hashlib.sha256(raw).hexdigest()
    if document['manifest']['payload_sha256']!=digest:_fail('MANIFEST_HASH_DRIFT')
    original=document['metadata']
    if type(original) is not dict:_fail('BASE_REQUIRED')
    is_ipi=original.get('schema') in (ipi.SCHEMA,ipi.SCHEMA_EXPLICIT_PARTIAL,ipi.SCHEMA_FORWARD_STATIC)
    if is_ipi:
        admitted_ipi,admitted=ipi._preflight(original,pe_path)
        base=original['metadata']
        forward_static=admitted_ipi['forward_static_profile']
    else:
        base=original;forward_static=False;admitted_ipi=None
    if base.get('schema') not in fm.schemas_since(fm.SCHEMA_CAPACITY):_fail('BASE_V16_REQUIRED')
    if not is_ipi:
        admitted=fm.preflight(base,pe_path,_forward_static_member=forward_static)
    functions={row['id']:row for row in base['functions']}
    if (type(document['sources']) is not list or not document['sources'] or
            len(document['sources'])>1024):_fail('SOURCE_COUNT')
    sources={}
    for row in document['sources']:
        _keys(row,('id','text','sha256'))
        sid=fm._string(row['id'])
        if sid in sources:_fail('DUPLICATE_SOURCE')
        body=row['text']
        if type(body) is not str:_fail('SOURCE_TEXT_INVALID')
        try:encoded=body.encode('utf8','strict')
        except UnicodeEncodeError:_fail('SOURCE_TEXT_INVALID')
        if not encoded or len(encoded)>MAX_SOURCE_BYTES:_fail('SOURCE_TEXT_BUDGET')
        if hashlib.sha256(encoded).hexdigest()!=row['sha256']:_fail('SOURCE_SHA_MISMATCH')
        sources[sid]=body
    if type(document['functions']) is not list or not 1<=len(document['functions'])<=262144:
        _fail('FUNCTION_COUNT')
    qualified={}
    for row in document['functions']:
        _keys(row,('function_id','rva','source_id','declaration','source_argument_count','names','evidence'))
        fid=fm._string(row['function_id'])
        if fid in qualified:_fail('DUPLICATE_FUNCTION')
        func=functions.get(fid)
        if func is None:_fail('FUNCTION_ID_UNKNOWN')
        if type(row['rva']) is not int or row['rva']!=func['rva']:
            _fail('FUNCTION_RVA_MISMATCH')
        fm._evidence(row['evidence'])
        if row['source_id'] not in sources:_fail('SOURCE_ID_UNKNOWN')
        declaration=row['declaration']
        if type(declaration) is not str or declaration not in sources[row['source_id']]:
            _fail('SOURCE_DECLARATION_NOT_PRESENT')
        parameters=_parts(declaration,func['name'],variadic=func.get('variadic',False))
        count=len(func['parameters'])
        if (type(row['source_argument_count']) is not int or
                count!=row['source_argument_count'] or
                count!=len(parameters)):_fail('SOURCE_ARGUMENT_COUNT_MISMATCH')
        method=func.get('method')
        if method is not None and not method['is_static'] and 'this' in parameters:
            _fail('IMPLICIT_RECEIVER_SHIFT')
        if type(row['names']) is not list or not row['names'] or len(row['names'])>count:
            _fail('NAME_COUNT')
        indices=set();names=set();accepted=[]
        for item in row['names']:
            _keys(item,('index','name','parameter_type','location','evidence'))
            index=item['index'];name=item['name']
            if type(index) is not int or not 0<=index<count or index in indices:
                _fail('PARAMETER_INDEX_INVALID_OR_DUPLICATE')
            if name=='this' and method is not None and not method['is_static']:
                _fail('IMPLICIT_RECEIVER_SHIFT')
            if type(name) is not str:
                _fail('PARAMETER_NAME_INVALID')
            try:encoded_name=name.encode('utf-8','strict')
            except UnicodeEncodeError:_fail('PARAMETER_NAME_INVALID')
            if len(encoded_name)>256 or not _IDENTIFIER.fullmatch(name) or name in _KEYWORDS:
                _fail('PARAMETER_NAME_INVALID')
            if name in names:_fail('DUPLICATE_PARAMETER_NAME')
            if parameters[index]!=name:_fail('SOURCE_NAME_INDEX_MISMATCH')
            if fm.canonical_bytes(item['parameter_type'])!=fm.canonical_bytes(func['parameters'][index]):
                _fail('PARAMETER_TYPE_MISMATCH')
            # First experimental producer only emits NAME-ONLY S_LOCAL. No
            # asserted register, stack or live range is accepted or fabricated.
            if item['location'] is not None:_fail('UNSUPPORTED_LOCATION_EVIDENCE')
            fm._evidence(item['evidence'])
            names.add(name);indices.add(index)
            accepted.append({'index':index,'name':name,'parameter_type':item['parameter_type'],
                             'source_id':row['source_id'],'evidence':item['evidence'],
                             'location_status':'NOT_PROVEN_NAME_ONLY'})
        qualified[fid]=sorted(accepted,key=lambda r:r['index'])
    return {'base_metadata':base,'ipi_metadata':original if is_ipi else None,
            'qualified_names':dict(sorted(qualified.items())),
            'base_metadata_sha256':admitted['metadata_sha256'],
            'pe_sha256':admitted['pe_sha256'],
            'metadata_sha256':digest,
            'parameter_name_count':sum(map(len,qualified.values())),
            'function_count':len(qualified),
            'name_only_external_import_verified':False}, admitted, admitted_ipi
