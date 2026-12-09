"""V12 Pass 09: source-qualified x86 parameter names for native S_LOCAL.

This creates only name/parameter-index evidence. No register, stack,
location-range, implicit receiver or Hex-Rays result is inferred. It shares
the same conservative source declaration parser as the accepted x64 feature.
"""
import hashlib
from . import fresh_parameter_names
from .errors import PdbError

SCHEMA='pe_pdb_workbench.x86_parameter_names.v1'


def _fail(message):
    raise PdbError('FRESH_X86_PARAMETER_'+message)


def preflight(document, functions, graph):
    """Admit an exact source-text/argument-index name plan for x86 functions."""
    if type(document) is not dict or set(document) != {'schema','sources','functions'}:
        _fail('SCHEMA_KEYS')
    if document['schema']!=SCHEMA:
        _fail('SCHEMA_UNSUPPORTED')
    if type(document['sources']) not in (tuple,list) or not 1<=len(document['sources'])<=256:
        _fail('SOURCE_COUNT')
    source_texts={}
    source_hashes={}
    for source in document['sources']:
        if type(source) is not dict or set(source)!={'id','text','sha256'}:
            _fail('SOURCE_KEYS')
        sid=source['id'];body=source['text'];digest=source['sha256']
        if type(sid) is not str or not sid.strip() or sid in source_texts:
            _fail('SOURCE_ID_INVALID')
        if type(body) is not str:
            _fail('SOURCE_BODY_INVALID')
        try:
            encoded=body.encode('utf8','strict')
        except UnicodeEncodeError:
            _fail('SOURCE_BODY_INVALID')
        if not 0<len(encoded)<=256*1024 or hashlib.sha256(encoded).hexdigest()!=digest:
            _fail('SOURCE_PIN_MISMATCH')
        source_texts[sid]=body
        source_hashes[sid]=digest
    catalog={row['id']:row for row in functions}
    if (type(document['functions']) not in (tuple,list) or
        not 1<=len(document['functions'])<=len(catalog)):
        _fail('FUNCTION_COUNT')
    accepted={};total=0
    for row in document['functions']:
        if type(row) is not dict or set(row)!={'function_id','source_id','declaration','names','evidence'}:
            _fail('FUNCTION_KEYS')
        fid=row['function_id']
        if type(fid) is not str or fid not in catalog or fid in accepted:
            _fail('FUNCTION_ID_INVALID')
        func=catalog[fid]
        sid=row['source_id']
        if type(sid) is not str or sid not in source_texts:
            _fail('SOURCE_ID_UNKNOWN')
        dec=row['declaration']
        if type(dec) is not str or len(dec)>8192 or dec not in source_texts[sid]:
            _fail('DECLARATION_SOURCE_MISMATCH')
        proof=row['evidence']
        if type(proof) not in (list,tuple) or not proof or any(type(x) is not str or not x.strip() for x in proof):
            _fail('FUNCTION_EVIDENCE_MISSING')
        # Same bounded grammar used by the existing x64 native PDB feature.
        declared=fresh_parameter_names._parts(dec,func['name'])
        signature=graph.read_signature(func['signature_index'])
        args=signature['parameters']
        if len(declared)!=len(args):
            _fail('SOURCE_ARGUMENT_COUNT_MISMATCH')
        if signature['is_member'] and 'this' in declared:
            _fail('IMPLICIT_RECEIVER_SHIFT')
        if type(row['names']) not in (list,tuple) or not 1<=len(row['names'])<=len(args):
            _fail('NAME_COUNT')
        done=set();spellings=set();items=[]
        for entry in row['names']:
            if type(entry) is not dict or set(entry)!={'index','name','location','evidence'}:
                _fail('NAME_KEYS')
            index=entry['index'];name=entry['name']
            if type(index) is not int or not 0<=index<len(args) or index in done:
                _fail('NAME_INDEX_INVALID')
            if type(name) is not str or name!=declared[index] or name in spellings or name=='this':
                _fail('NAME_SOURCE_INDEX_MISMATCH')
            if entry['location'] is not None:
                _fail('REGISTER_STACK_LOCATION_UNSUPPORTED')
            ev=entry['evidence']
            if type(ev) not in (tuple,list) or not ev or any(type(x) is not str or not x.strip() for x in ev):
                _fail('NAME_EVIDENCE_MISSING')
            done.add(index);spellings.add(name)
            items.append({'index':index,'name':name})
        accepted[fid]=sorted(items,key=lambda r:r['index'])
        total+=len(items)
    return {'schema':SCHEMA,'qualified_names':dict(sorted(accepted.items())),
            'parameter_name_count':total,'function_count':len(accepted),
            'source_sha256':dict(sorted(source_hashes.items())),
            'location_status':'NOT_PROVEN_NAME_ONLY',
            'automatic_IDA_name_import_accepted':False}
