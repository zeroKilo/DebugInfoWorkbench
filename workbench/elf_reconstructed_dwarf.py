"""V10-R02: fresh detached companion with an explicit symbol identity registry.

Original physical identities and recovered identities never share an external
namespace. The private synthetic registry is only a validator/encoder input;
it is not a claim that a symbol existed in a source ELF table.
"""
from copy import deepcopy
from dataclasses import replace
import hashlib
import struct

from .elf import inspect, _source_digest
from .metadata_primitives import canonical_utf8
from .elf_dwarf_metadata import (DwarfMetadataError, SCHEMA_R06B, PROFILE_R06B,
                                 _preflight_inventory)
from .elf_recovered_symbols import _admit_inventory, _section_mapping
from .elf_capacity import is_large, _admitted_catalog_digest
from .elf_dwarf_schema import _registry, _resolve
from .elf_dwarf_writer import _compile_dwarf, _pack_elf

SCHEMA = 'workbench.elf_dwarf.reconstructed_metadata.v1'
PROFILE = 'elf32_arm_eabi5_dwarf4_detached_recovered'
SCHEMA_R02C = 'workbench.elf_dwarf.reconstructed_metadata.v2'
PROFILE_R02C = 'elf32_arm_eabi5_dwarf4_detached_recovered_alias_extents'
SCHEMA_R02D = 'workbench.elf_dwarf.reconstructed_metadata.v3'
PROFILE_R02D = 'elf32_arm_eabi5_dwarf4_detached_recovered_alias_extents_build_id'
SCHEMA_R03A = 'workbench.elf_dwarf.reconstructed_metadata.v4'
PROFILE_R03A = 'elf32_arm_eabi5_dwarf4_detached_recovered_callables'
SCHEMA_R03B = 'workbench.elf_dwarf.reconstructed_metadata.v5'
PROFILE_R03B = 'elf32_arm_eabi5_dwarf4_detached_recovered_extended_types'
SCHEMA_R03C = 'workbench.elf_dwarf.reconstructed_metadata.v6'
PROFILE_R03C = 'elf32_arm_eabi5_dwarf4_detached_recovered_scoped_types'
SCHEMA_R03D = 'workbench.elf_dwarf.reconstructed_metadata.v7'
PROFILE_R03D = 'elf32_arm_eabi5_dwarf4_detached_recovered_function_contracts'
SCHEMA_R04A = 'workbench.elf_dwarf.reconstructed_metadata.v8'
PROFILE_R04A = 'elf32_arm_eabi5_dwarf4_detached_recovered_methods'
SCHEMA_R04B = 'workbench.elf_dwarf.reconstructed_metadata.v9'
PROFILE_R04B = 'elf32_arm_eabi5_dwarf4_detached_recovered_globals'
SCHEMA_R05A = 'workbench.elf_dwarf.reconstructed_metadata.v10'
PROFILE_R05A = 'elf32_arm_eabi5_dwarf4_detached_recovered_packed_bitfields'
SCHEMA_R05B1 = 'workbench.elf_dwarf.reconstructed_metadata.v11'
PROFILE_R05B1 = 'elf32_arm_eabi5_dwarf4_detached_recovered_union_bitfields'
SCHEMA_R05B2 = 'workbench.elf_dwarf.reconstructed_metadata.v12'
PROFILE_R05B2 = 'elf32_arm_eabi5_dwarf4_detached_recovered_base_overlaps'
SCHEMA_R06A = 'workbench.elf_dwarf.reconstructed_metadata.v13'
PROFILE_R06A = 'elf32_arm_eabi5_dwarf4_detached_recovered_typed_vptrs'
SCHEMA_R06_FULL = 'workbench.elf_dwarf.reconstructed_metadata.v14'
PROFILE_R06_FULL = 'elf32_arm_eabi5_dwarf4_detached_recovered_full_vtables'
SCHEMA_R07_ENTRY = 'workbench.elf_dwarf.reconstructed_metadata.v15'
PROFILE_R07_ENTRY = 'elf32_arm_eabi5_dwarf4_detached_recovered_entry_identities'

SCHEMA_TYPED_ENTRY_EXP = 'workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v1'
PROFILE_TYPED_ENTRY_EXP = 'elf32_arm_eabi5_dwarf4_detached_typed_entry_experimental'

# Strictly opt-in extension: anonymous aggregates and unnamed aggregate members.
SCHEMA_ANONYMOUS_EXP = 'workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v2'
PROFILE_ANONYMOUS_EXP = 'elf32_arm_eabi5_dwarf4_detached_typed_entry_anonymous_experimental'

# Strict extension: structured template type/value parameter identities.
SCHEMA_TEMPLATE_EXP = 'workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3'
PROFILE_TEMPLATE_EXP = 'elf32_arm_eabi5_dwarf4_detached_typed_entry_templates_experimental'

# Cumulative features; build-id presence is resolved per document.
_RECONSTRUCTED_SCHEMAS = _registry((
    (SCHEMA, PROFILE, (), ('schema', 'profile', 'symbols', 'original_ids', 'language', 'dwarf')),
    (SCHEMA_R02C, PROFILE_R02C, ('extended',), ('aliases', 'extent_supplements')),
    (SCHEMA_R02D, PROFILE_R02D, (), ('gnu_build_id',)),
    (SCHEMA_R03A, PROFILE_R03A, ('callables',), ()),
    (SCHEMA_R03B, PROFILE_R03B, ('extended_types',), ()),
    (SCHEMA_R03C, PROFILE_R03C, ('scoped',), ('scopes',)),
    (SCHEMA_R03D, PROFILE_R03D, ('function_contracts',), ('function_contracts',)),
    (SCHEMA_R04A, PROFILE_R04A, ('methods',), ()),
    (SCHEMA_R04B, PROFILE_R04B, ('globals_enabled',), ('objects',)),
    (SCHEMA_R05A, PROFILE_R05A, ('packed_bitfields',), ()),
    (SCHEMA_R05B1, PROFILE_R05B1, ('union_bitfields',), ()),
    (SCHEMA_R05B2, PROFILE_R05B2, ('base_overlaps',), ()),
    (SCHEMA_R06A, PROFILE_R06A, ('vtables_enabled',), ('vtables',)),
    (SCHEMA_R06_FULL, PROFILE_R06_FULL, ('full_vtables',), ('full_vtables',)),
    (SCHEMA_R07_ENTRY, PROFILE_R07_ENTRY, ('entry_enabled',), ('entry_identities', 'cu_metadata')),
    (SCHEMA_TYPED_ENTRY_EXP, PROFILE_TYPED_ENTRY_EXP, ('typed_entry_enabled',), ('typed_entry_only',)),
    (SCHEMA_ANONYMOUS_EXP, PROFILE_ANONYMOUS_EXP, ('anonymous_enabled',), ()),
    (SCHEMA_TEMPLATE_EXP, PROFILE_TEMPLATE_EXP, ('template_enabled',), ()),
))


def _schema_for(value):
    return _resolve(_RECONSTRUCTED_SCHEMAS, SCHEMA, value)


LANGUAGES = {'c11': 0x001d, 'c++': 0x0004}
_TABLE = '.r02_internal_registry'
_RESERVED = {'.symtab', '.strtab', '.shstrtab', '.debug_abbrev', '.debug_info', '.debug_str',
             '.gnu_debuglink', '.note.gnu.build-id'}


def _fail(code, path='document'):
    raise DwarfMetadataError('ELF_R02_'+code+' '+path)


def load_document(path):
    from .elf_capacity import load
    return load(path, reconstructed=True)


def _canonical(doc):
    return canonical_utf8(doc)


def _plan(document, source_path):
    schema = document.get('schema') if isinstance(document, dict) else None
    capability = _schema_for(schema)
    extended = capability.has('extended')
    callables = capability.has('callables')
    extended_types = capability.has('extended_types')
    scoped = capability.has('scoped')
    function_contracts = capability.has('function_contracts')
    methods = capability.has('methods')
    globals_enabled = capability.has('globals_enabled')
    packed_bitfields = capability.has('packed_bitfields')
    union_bitfields = capability.has('union_bitfields')
    base_overlaps = capability.has('base_overlaps')
    vtables_enabled = capability.has('vtables_enabled')
    full_vtables = capability.has('full_vtables')
    entry_enabled = capability.has('entry_enabled')
    typed_entry_enabled = capability.has('typed_entry_enabled')
    anonymous_enabled = capability.has('anonymous_enabled')
    template_enabled = capability.has('template_enabled')
    with_build_id = schema == SCHEMA_R02D or (callables and document.get('gnu_build_id') is not None)
    if not isinstance(document, dict) or set(document) != capability.fields:
        _fail('ENVELOPE_FIELDS_INVALID')
    if (document['schema'], document['profile']) != (capability.schema, capability.profile):
        _fail('PROFILE_OR_SCHEMA_UNSUPPORTED')
    language = document['language']
    if not isinstance(language,str) or language not in LANGUAGES:
        _fail('LANGUAGE_UNSUPPORTED','language')
    large = is_large(document['symbols'])
    inv = inspect(source_path)
    admitted = _admit_inventory(document['symbols'], source_path, inv)
    if admitted['status'] != 'READY_FOR_R02_SYMBOL_EMISSION':
        issue=admitted['issues'][0]
        _fail('SYMBOL_ADMISSION_REJECTED:'+issue['code'], issue['path'])
    _source_digest(source_path, expected_sha256=admitted['source']['sha256'])
    alloc = [s for s in inv.sections if s['index'] and s['flags'] & 2]
    # The common detached packer omits program headers and original bytes.
    # Refuse reserved-name collisions; no build association is invented.
    names = [s['name'] for s in alloc]
    reserved=_RESERVED-({'.note.gnu.build-id'} if with_build_id else set())
    if len(names)!=len(set(names)) or set(names)&reserved:
        _fail('ALLOC_SECTION_NAME_COLLISION')
    note_payloads={}; build_id_report=None
    if with_build_id:
        from .elf_build_id import preserve
        note_payloads,build_id_report=preserve(source_path,inv,document['gnu_build_id'])
    mapped={s['index']:i for i,s in enumerate(alloc,1)}
    original_by_id={s['id']:s for s in admitted['originals']}
    ids=document['original_ids']
    if (not isinstance(ids,list) or len(ids)>len(original_by_id) or
            not all(isinstance(k,str) for k in ids) or len(ids)!=len(set(ids))):
        _fail('ORIGINAL_SELECTION_INVALID','original_ids')
    selected=[];section_cache={}
    for rid in ids:
        o=original_by_id.get(rid)
        if o is None: _fail('ORIGINAL_ID_UNKNOWN',rid)
        if not o['defined'] or o['kind'] not in (1,2) or o['binding'] not in (0,1,2) or not o['name']:
            _fail('ORIGINAL_KIND_OR_STORAGE_UNSUPPORTED',rid)
        key=(o['section_index'],'function' if o['kind']==2 else 'object')
        if key not in section_cache: section_cache[key]=_section_mapping(inv,*key)
        mapping, error=section_cache[key]
        if error: _fail('ORIGINAL_'+error,rid)
        sec,seg=mapping
        a=o['code_address'];size=o['size'];alignment=2 if o['thumb'] else 4
        if (not sec['address']<=a<sec['address']+sec['size'] or
            a+max(1,size)>sec['address']+sec['size'] or a+max(1,size)>1<<32 or
            (o['kind']==2 and (a%alignment or size%alignment or a+alignment>sec['address']+sec['size']))):
            _fail('ORIGINAL_RANGE_OR_ISA_INVALID',rid)
        selected.append(dict(o, extent_known=bool(size), range_end=a+size if size else None,
                         isa=('thumb' if o['thumb'] else 'arm') if o['kind']==2 else 'data',
                         address=a,segment_index=seg['index'],
                         file_offset=None if sec['type']==8 else sec['offset']+a-sec['address']))
    for r in admitted['recovered']:
        selected.append(dict(r,kind=2 if r['kind']=='function' else 1,
                             size=r['size'] if r['size'] is not None else 0,
                             code_address=r['address'],thumb=r['isa']=='thumb',
                             raw_other=r['visibility'],defined=True))
    extensions={}
    if extended:
        from .elf_reconstructed_extents import extend
        extensions=extend(document,inv,admitted['originals'],selected)
    selected.sort(key=lambda s:(s['binding']!=0,s['id']))
    by_id={s['id']:s for s in selected}
    internal=[]; crosswalk=[]
    for i,s in enumerate(selected,1):
        # Original table & row survive in the public crosswalk, not the virtual index.
        internal.append(dict(s,table=_TABLE,symbol_index=i))
        crosswalk.append({k:s[k] for k in ('id','origin','name','name_utf8_hex','raw_value',
            'code_address','address','isa','size','extent_known','range_end','kind','binding','visibility',
            'raw_other','section_index','section_name','segment_index','file_offset','source_sha256')})
        if s['origin']=='original':
            crosswalk[-1].update({k:s[k] for k in ('table','table_section_index','symbol_index','raw_record_hex','name_offset')})
        else:crosswalk[-1]['evidence']=s['evidence']
        if s['origin']=='alias':crosswalk[-1]['alias_target_id']=s['alias_target_id']
        if s['id'] in extensions:crosswalk[-1]['extent_supplement']=extensions[s['id']]
        crosswalk[-1].update(companion_symbol_index=i,companion_section_index=mapped[s['section_index']],
                             typed_function_ids=[])
    # Only the private DWARF inventory sees the supplemented size.
    dwarf_registry=[dict(s,size=extensions[s['id']]['size']) if s['id'] in extensions else s for s in internal]
    internal_by_id={s['id']:s for s in dwarf_registry}
    xw_by_id={s['id']:s for s in crosswalk}
    d=document['dwarf']
    if d is None:
        d={'schema':SCHEMA_R06B,'profile':PROFILE_R06B,'source':admitted['source'],
           'units':[{'id':'unit','name':'metadata catalog'}],'types':[],'functions':[],'publics':[]}
    else:
        if not isinstance(d,dict) or set(d)!={'schema','profile','source','units','types','functions','publics'}:
            _fail('DWARF_CATALOG_FIELDS_INVALID','dwarf')
        if d['schema']!=SCHEMA_R06B or d['profile']!=PROFILE_R06B or d['publics']!=[]:
            _fail('DWARF_CATALOG_PROFILE_OR_PUBLICS_INVALID','dwarf')
        # Only function symbol references are rewritten below. Preserve the
        # historical deep-copy path; large catalogs lazily copy function rows.
        d=dict(d, functions=list(d['functions'])) if large and isinstance(d['functions'],list) else deepcopy(d)
    if not isinstance(d['units'], list) or len(d['units'])!=1:
        _fail('SINGLE_UNIT_REQUIRED','dwarf.units')
    if not isinstance(d['functions'],list):_fail('FUNCTIONS_INVALID','dwarf.functions')
    if not isinstance(d['types'],list):_fail('TYPES_INVALID','dwarf.types')
    # Refuse DIE identifier namespaces reserved by the existing encoder.
    for typ in d['types']:
        if base_overlaps and language!='c++' and isinstance(typ,dict) and isinstance(typ.get('bases'),list) and any(isinstance(b,dict) and 'overlap_layout' in b for b in typ['bases']):
            _fail('BASE_OVERLAPS_REQUIRE_CPP','dwarf.types')
        if callables and language!='c++' and isinstance(typ,dict) and typ.get('state')=='RETAIN_COMPLETE' and typ.get('kind')=='rvalue_reference':
            _fail('RVALUE_REFERENCE_REQUIRES_CPP','dwarf.types')
        if isinstance(typ,dict) and isinstance(typ.get('id'),str) and typ['id'].startswith(('function:','method_decl:','method_def:','this:')):
            _fail('RESERVED_TYPE_ID','dwarf.types')
    seen_def_ids=set();held=[];typed=[]
    typed_entry_contracts={}; typed_entry_keys=set(); used_entry_ids=set()
    if typed_entry_enabled:
        from .elf_dwarf_metadata import _evidence
        rows=document['typed_entry_only']
        if not isinstance(rows,list) or not rows or len(rows)>65536:
            _fail('TYPED_ENTRY_CONTRACTS_INVALID')
        for row in rows:
            if (not isinstance(row,dict) or set(row)!={'function_id','symbol_id','evidence'} or
                not isinstance(row['function_id'],str) or not row['function_id'] or
                not isinstance(row['symbol_id'],str) or not _evidence(row['evidence']) or
                row['function_id'] in typed_entry_contracts):
                _fail('TYPED_ENTRY_CONTRACT_INVALID')
            typed_entry_contracts[row['function_id']]=row
    from collections import Counter
    function_addresses=Counter(s['code_address'] for s in selected if s['kind']==2) if typed_entry_enabled else {}
    for i,fn in enumerate(d['functions']):
        p=f'dwarf.functions[{i}]'
        if not isinstance(fn,dict):_fail('FUNCTION_ROW_INVALID',p)
        if fn.get('state')=='HOLD':
            held.append(fn.get('id'));continue
        # R02 establishes address-defined free functions; method/owner
        # enhancements remain R04 and the old v7 service stays available.
        if fn.get('owner') is not None or fn.get('method') is not None:
            if not methods:_fail('METHOD_LINKAGE_HELD',p)
            if language!='c++':_fail('METHOD_CPP_REQUIRED',p)
            if not isinstance(fn.get('method'),dict):_fail('METHOD_METADATA_REQUIRED',p)
            if not vtables_enabled and set(fn['method']) & {'virtuality','vtable_slot','slot_evidence'}:_fail('VIRTUAL_METHOD_HELD',p)
        if fn.get('declaration_only',False):
            if 'symbol' in fn:_fail('DECLARATION_HAS_SYMBOL',p)
            continue
        ref=fn.get('symbol')
        if not isinstance(ref,dict) or set(ref)!={'id','name','raw_value'} or not isinstance(ref.get('id'),str):
            _fail('SYMBOL_ID_REFERENCE_INVALID',p)
        s=internal_by_id.get(ref['id'])
        if s is None:_fail('SYMBOL_ID_NOT_SELECTED',p)
        if ref['name']!=s['name'] or type(ref['raw_value']) is not int or ref['raw_value']!=s['raw_value']:
            _fail('SYMBOL_IDENTITY_MISMATCH',p)
        if s['origin']=='alias':_fail('ALIAS_TYPED_BODY_HELD',p)
        if s['kind']!=2:_fail('TYPED_FUNCTION_REQUIRES_KNOWN_CODE_EXTENT',p)
        contract=typed_entry_contracts.get(fn.get('id'))
        if s['size']==0:
            if contract is None:_fail('TYPED_FUNCTION_REQUIRES_KNOWN_CODE_EXTENT',p)
            if contract['symbol_id']!=s['id'] or s['origin']!='recovered' or function_addresses[s['code_address']]!=1:
                _fail('TYPED_ENTRY_IDENTITY_OR_ALIAS_INVALID',p)
            typed_entry_keys.add((_TABLE,s['symbol_index']))
            used_entry_ids.add(fn['id'])
        elif contract is not None:_fail('TYPED_ENTRY_REQUIRES_UNKNOWN_EXTENT',p)
        if s['id'] in seen_def_ids:_fail('DUPLICATE_TYPED_SYMBOL_ID',p)
        seen_def_ids.add(s['id'])
        # Input identity stays intact; transform a private copy only.
        if large:
            fn=dict(fn);d['functions'][i]=fn
        fn['symbol']={'table':_TABLE,'index':s['symbol_index'],'name':s['name'],'raw_value':s['raw_value']}
        typed.append({'function_id':fn.get('id'),'symbol_id':s['id'],'address':s['address'],'size':s['size']})
        xw_by_id[s['id']]['typed_function_ids'].append(fn.get('id'))
    if used_entry_ids!=set(typed_entry_contracts):_fail('TYPED_ENTRY_CONTRACT_COVERAGE')
    ranges=sorted((r['address'],r['address']+r['size']) for r in typed if r['size'])
    if typed_entry_enabled:
        from bisect import bisect_right
        starts=[a for a,b in ranges]
        for t in typed:
            if t['size']:continue
            i=bisect_right(starts,t['address'])-1
            if i>=0 and t['address']<ranges[i][1]:_fail('TYPED_ENTRY_INSIDE_TYPED_RANGE')
    if any(a[1]>b[0] for a,b in zip(ranges,ranges[1:])):
        _fail('TYPED_DEFINITION_OVERLAP_HELD','dwarf.functions')
    entry_plan=[]; entry_holds=[]
    if entry_enabled:
        import collections
        entries=document['entry_identities']
        if not isinstance(entries,list) or len(entries)>65536:
            _fail('ENTRY_IDENTITIES_INVALID','entry_identities')
        address_groups=collections.defaultdict(list)
        for s in selected:
            if s['kind']==2: address_groups[s['code_address']].append(s)
        seen_entry_ids=set()
        for i,row in enumerate(entries):
            where='entry_identities['+str(i)+']'
            expected={'symbol_id','name','entry_address','isa','section_index',
                      'section_vma','source_sha256','semantic_policy','address_attribute'}
            if not isinstance(row,dict) or set(row)!=expected:
                _fail('ENTRY_FIELDS_INVALID',where)
            sid=row['symbol_id']
            if not isinstance(sid,str) or sid in seen_entry_ids:
                _fail('ENTRY_DUPLICATE_OR_INVALID_ID',where)
            seen_entry_ids.add(sid)
            s=by_id.get(sid)
            if s is None or s['kind']!=2:
                _fail('ENTRY_SYMBOL_NOT_SELECTED_FUNCTION',where)
            section=inv.sections[s['section_index']]
            if (row['name']!=s['name'] or row['isa'] not in ('arm','thumb') or
                row['isa']!=s['isa'] or type(row['entry_address']) is not int or
                row['entry_address']!=s['address'] or
                type(row['section_index']) is not int or row['section_index']!=s['section_index'] or
                type(row['section_vma']) is not int or row['section_vma']!=section['address'] or
                row['source_sha256']!=inv.sha256):
                _fail('ENTRY_SOURCE_IDENTITY_MISMATCH',where)
            if row['semantic_policy']!='identity_only_noncertifying':
                _fail('ENTRY_SEMANTIC_POLICY_REQUIRED',where)
            if row['address_attribute'] not in ('entry_pc','low_pc'):
                _fail('ENTRY_ADDRESS_ATTRIBUTE_UNSUPPORTED',where)
            if s['size']!=0 or sid in seen_def_ids:
                _fail('ENTRY_REQUIRES_UNKNOWN_EXTENT_UNTYPED',where)
            alignment=2 if s['thumb'] else 4
            if (s['address']%alignment or s['address']+alignment>section['address']+section['size'] or
                s['raw_value'] != (s['address'] | (1 if s['thumb'] else 0))):
                _fail('ENTRY_ISA_OR_SECTION_INVALID',where)
            # An entry without independent known extent cannot establish an
            # authoritative alias. Hold *all* ambiguous aliases, never pick one.
            aliases=address_groups[s['code_address']]
            if s['origin']=='alias' or len(aliases)>1:
                entry_holds.append({'symbol_id':sid,'address':s['address'],
                                    'code':'ELF_R02_ENTRY_AMBIGUOUS_ALIAS_HOLD'})
                continue
            entry_plan.append({'symbol':s,'address_attribute':row['address_attribute'],
                               'semantic_policy':row['semantic_policy']})
    cu_plan=None
    if entry_enabled:
        cu=document['cu_metadata']
        if cu is not None:
            expected={'synthetic_name','ranges'}
            if not isinstance(cu,dict) or set(cu)!=expected:
                _fail('CU_METADATA_FIELDS_INVALID','cu_metadata')
            label=cu['synthetic_name']
            if label is not None:
                if (type(label) is not str or not label.startswith('reconstructed://') or
                    any(ord(c)<32 or ord(c)==127 for c in label) or
                    not 16 <= len(label.encode('utf-8')) <= 255):
                    _fail('CU_SYNTHETIC_NAME_INVALID','cu_metadata.synthetic_name')
            raw_ranges=cu['ranges']
            if typed_entry_keys and raw_ranges:_fail('TYPED_ENTRY_CU_RANGES_UNSUPPORTED')
            if not isinstance(raw_ranges,list) or len(raw_ranges)>65536:
                _fail('CU_RANGES_INVALID','cu_metadata.ranges')
            typed_by_id={x['symbol_id']:x for x in typed}
            verified=[]; seen=set()
            for i,segment in enumerate(raw_ranges):
                where='cu_metadata.ranges['+str(i)+']'
                if not isinstance(segment,dict) or set(segment)!={'symbol_id','start','end'}:
                    _fail('CU_RANGE_FIELDS_INVALID',where)
                sid=segment['symbol_id'];t=typed_by_id.get(sid)
                if (t is None or sid in seen or type(segment['start']) is not int or
                    type(segment['end']) is not int or t['address']!=segment['start'] or
                    t['address']+t['size']!=segment['end']):
                    _fail('CU_RANGE_NOT_SOURCE_VERIFIED',where)
                seen.add(sid);verified.append((t['address'],t['address']+t['size']))
            verified.sort()
            if any(a[1]>b[0] for a,b in zip(verified,verified[1:])):
                _fail('CU_RANGE_OVERLAP','cu_metadata.ranges')
            # A CU with explicit ranges must enclose every ranged function DIE
            # emitted in that CU. LLVM19 treats missing extents as a verifier
            # error, even when every submitted interval was independently true.
            if verified and seen != set(typed_by_id):
                _fail('CU_RANGES_MUST_COVER_ALL_TYPED_DEFINITIONS','cu_metadata.ranges')
            if verified and any(e['address_attribute']=='low_pc' and not any(
                    a<=e['symbol']['code_address']<b for a,b in verified) for e in entry_plan):
                _fail('CU_LOW_PC_ENTRY_OUTSIDE_RANGES','cu_metadata.ranges')
            cu_plan={'synthetic_name':label,'ranges':verified}
    vinv=replace(inv,symbols=tuple(dwarf_registry))
    report=_preflight_inventory(d,vinv,symbol_tables=(_TABLE,),callables=callables,extended_types=extended_types,receiver_only=methods,packed_bitfields=packed_bitfields,union_bitfields=union_bitfields,base_overlaps=base_overlaps,typed_entry_keys=typed_entry_keys,anonymous_aggregates=anonymous_enabled,template_types=template_enabled)
    if report['issues']:
        issue=report['issues'][0];_fail('DWARF_CATALOG_REJECTED:'+issue['code'],issue['path'])
    original_inventory=[dict(o,emission_state='SELECTED' if o['id'] in by_id else 'NOT_SELECTED')
                        for o in admitted['originals']]
    audit={'schema':SCHEMA,'profile':PROFILE,'source':admitted['source'],
           'metadata_sha256':_admitted_catalog_digest(document) if large else hashlib.sha256(_canonical(document)).hexdigest(),
           'status':'READY_FOR_RECONSTRUCTED_EMISSION','issues':[],
           'counts':{'original_physical':len(original_inventory),'original_selected':len(ids),
                     'original_not_selected':len(original_inventory)-len(ids),'recovered_selected':len(admitted['recovered']),
                     'typed_definitions':len(typed),'held_functions':len(held)},
           'original_inventory':original_inventory,'symbols':crosswalk,'typed_functions':typed,
           'held_function_ids':held,'held_type_ids':report['held_type_ids'],
           'auto_attachment_available':False,'language':language,
           'limitations':['Caller evidence is not independently certified','Only explicitly selected originals are emitted',
             'Unknown storage/code extent emits ELF st_size=0 and no typed definition',
             'Object types, recovered aliases, zero-size original extent supplements and method linkage held',
             'No runtime rebasing, source line, locals or fabricated association']}
    if extended:
        audit.update(schema=SCHEMA_R02C,profile=PROFILE_R02C,extent_supplements=list(extensions.values()))
        audit['counts'].update(aliases=len(document['aliases']),supplemented_extents=len(extensions))
        audit['limitations']=[x for x in audit['limitations'] if not x.startswith(('Object types,','Unknown storage/code extent'))]
        audit['limitations'].append('Unknown physical extent emits ELF st_size=0; typed definitions require a known or explicitly supplemented code extent')
        audit['limitations'].append('Object types, alternate entries, typed alias bodies and method linkage held')
        audit['limitations'].append('Supplemented DWARF extents never change physical st_size')
    if with_build_id:
        audit.update(schema=SCHEMA_R02D,profile=PROFILE_R02D,build_id=build_id_report)
        audit['limitations'].append('Original GNU build ID preserved; debugger discovery/automatic attachment not established')
    if callables:
        audit.update(schema=SCHEMA_R03A,profile=PROFILE_R03A)
        audit['limitations'].append('Callable type records are prototypes, not ABI certification; unknown prototypes and calling convention overrides held')
    if extended_types:
        audit.update(schema=SCHEMA_R03B,profile=PROFILE_R03B)
        audit['limitations'].append('Fixed positive array dimensions; limited UTF and complex encodings; void aliases and qualifiers have no storage')
    if scoped:
        from .elf_dwarf_scopes import plan
        contracts=None
        if function_contracts:
            from .elf_dwarf_function_contracts import plan as plan_functions
            contracts=plan_functions(document,d,methods=methods,forward_static_entry_ids=frozenset(used_entry_ids) if typed_entry_enabled else frozenset())
        scope_plan=plan(document,d,function_contracts=contracts)
        audit.update(schema=SCHEMA_R03C,profile=PROFILE_R03C,scope_counts={k:scope_plan[k] for k in ('namespace_count','nominal_count')},scope_identities=scope_plan['identities'])
        audit['limitations'].append('Explicit named C++ type scopes only; namespace functions and anonymous/template scopes held')
        if function_contracts:
            audit.update(schema=SCHEMA_R03D,profile=PROFILE_R03D,function_contracts=scope_plan['function_identities'])
            audit['limitations']=[x for x in audit['limitations'] if not x.startswith(('Callable type records','Explicit named C++ type scopes'))]
            audit['limitations'].append('Named namespace functions and evidenced fixed/variadic/C unprototyped signatures only; fully unknown signatures remain symbol-only; no ABI certification or arbitrary calling conventions')
        if methods:
            audit.update(schema=SCHEMA_R04A,profile=PROFILE_R04A,method_identities=scope_plan['method_identities'])
            audit['limitations']=[x.replace(' and method linkage held',' held') for x in audit['limitations']]
            audit['limitations'].append('Complete owners use class declarations; forward owners use receiver-only definitions without class children or invented sizes; virtual methods and forward static methods held')
    else:scope_plan=None
    if globals_enabled:
        from .elf_dwarf_globals import plan as plan_objects
        objects=plan_objects(document,d,inv,internal_by_id,scope_plan)
        for obj in objects:
            xw_by_id[obj['symbol_id']].setdefault('typed_object_ids',[]).append(obj['id'])
        scope_plan['objects']=objects
        audit.update(schema=SCHEMA_R04B,profile=PROFILE_R04B,typed_objects=objects)
        audit['counts']['typed_objects']=len(objects)
        audit['limitations']=[x.replace('Object types, alternate entries','Alternate entries') for x in audit['limitations']]
        audit['limitations'].append('Typed globals require exact known physical size and fixed link-time storage; TLS, reference objects, declarations, aliases and dynamic locations held')
    if packed_bitfields:
        packed_rows=[dict(type_id=t['id'],name=f['name'],type=f['type'],offset=f['offset'],data_bit_offset=f['data_bit_offset'],bit_size=f['bit_size'],evidence=f['evidence']) for t in d['types'] if t['state']=='RETAIN_COMPLETE' for f in t.get('fields',[]) if f.get('packed_bitfield') is True]
        audit.update(schema=SCHEMA_R05A,profile=PROFILE_R05A,packed_bitfields=packed_rows)
        audit['counts']['packed_bitfields']=len(packed_rows)
        audit['limitations'].append('Packed bitfields use evidenced absolute bit positions and first occupied byte; no inferred allocation-unit size; unions and base-tail overlaps held')
    if union_bitfields:
        overlays=[dict(type_id=t['id'],name=f['name'],type=f['type'],bit_size=f['bit_size'],data_bit_offset=f['data_bit_offset'],evidence=f['evidence']) for t in d['types'] if t['state']=='RETAIN_COMPLETE' and t['kind']=='union' for f in t.get('fields',[]) if 'bit_size' in f]
        audit.update(schema=SCHEMA_R05B1,profile=PROFILE_R05B1,union_bitfields=overlays)
        audit['counts']['union_bitfields']=len(overlays)
        audit['limitations']=[x.replace('unions and base-tail overlaps held','base-tail overlaps held') for x in audit['limitations']]
        audit['limitations'].append('Union bitfields have zero start bit and independently evidenced width; overlaps only within the union; arbitrary struct/class overlap held')
    if base_overlaps:
        rows=[dict(owner=t['id'],base=b['type'],offset=b['offset'],**b['overlap_layout']) for t in d['types'] if t['state']=='RETAIN_COMPLETE' for b in t.get('bases',[]) if 'overlap_layout' in b]
        audit.update(schema=SCHEMA_R05B2,profile=PROFILE_R05B2,base_overlaps=rows)
        audit['counts']['base_overlap_contracts']=len(rows)
        audit['limitations']=[x.replace('base-tail overlaps held','unverified base-tail overlaps held') for x in audit['limitations']]
        audit['limitations'].append('Direct leaf-base overlaps only: empty size-one bases or evidenced occupied prefix of ordinary scalar fields; nested bases/aggregate storage and polymorphic overlap owners held')
    if vtables_enabled:
        from .elf_dwarf_vtables import plan as plan_vtables
        tables=plan_vtables(document,d,inv,by_id,internal,source_path)
        scope_plan['typed_vptrs']={t['owner']:t for t in tables}
        audit.update(schema=SCHEMA_R06A,profile=PROFILE_R06A,vtables=tables)
        audit['counts'].update(typed_vptrs=len(tables),typed_vtable_slots=sum(len(t['slots']) for t in tables))
        audit['limitations']=[x.replace('virtual methods and forward static methods held','forward static methods held') for x in audit['limitations']]
        audit['limitations'].append('Single leaf primary vtable, null two-word header, exact original dynamic symbols and zero-addend ABS32 slot relocations only; address-point type excludes header; runtime resolution and complete table object typing held')
    if full_vtables:
        from .elf_dwarf_full_vtables import plan as plan_full_vtables
        full=plan_full_vtables(document,d,tables,objects,by_id)
        audit.update(schema=SCHEMA_R06_FULL,profile=PROFILE_R06_FULL,full_vtables=full)
        audit['counts']['full_vtable_objects']=len(full)
        audit['limitations']=[x.replace('runtime resolution and complete table object typing held','runtime resolution held') for x in audit['limitations']]
        audit['limitations'].append('Full primary table object is a reconstructed synthetic layout with signed offset-to-top and opaque null RTTI pointer; only the existing null-header ABI subset is admitted')
    if entry_enabled:
        audit.update(schema=SCHEMA_R07_ENTRY,profile=PROFILE_R07_ENTRY,
                     recovered_entry_identities=[{'symbol_id':e['symbol']['id'],
                         'name':e['symbol']['name'],'address':e['symbol']['code_address'],
                         'address_attribute':e['address_attribute'],
                         'semantic_policy':e['semantic_policy']} for e in entry_plan],
                     unresolved_aliases=entry_holds,
                     synthetic_cu_metadata=cu_plan,
                     physical_symbol_preservation='semantic_identity_only; raw source .symtab/.strtab bytes not promised')
        audit['counts'].update(physical_function_symbols=sum(s['kind']==2 for s in selected),
             recovered_entry_DIEs=len(entry_plan),typed_function_DIEs=report['counts'].get('typed_functions',len(typed)),
             identity_only_without_prototype=len(entry_plan),unresolved_aliases=len(entry_holds))
        audit['limitations'].append('Identity-only DIEs carry no verified return type, parameters, or function extent; DW_AT_type absence may be interpreted as void' if typed_entry_enabled else 'Entry-only DIEs carry no verified return type, parameters, or function extent; DW_AT_type absence may be interpreted as void')
    if typed_entry_enabled:
        audit.update(schema=SCHEMA_TYPED_ENTRY_EXP,profile=PROFILE_TYPED_ENTRY_EXP,
                     typed_entry_only=[dict(typed_entry_contracts[k]) for k in sorted(used_entry_ids)])
        audit['counts']['typed_entry_only_definitions']=len(used_entry_ids)
        if any(x.get('receiver_only') and x.get('method_kind')=='static' for x in audit.get('method_identities',[])):
            audit['limitations']=[x.replace('virtual methods and forward static methods held','virtual methods held; explicitly contracted forward static entry definitions supported').replace('; forward static methods held','; explicitly contracted forward static entry definitions supported') for x in audit['limitations']]
        audit['limitations']=[x for x in audit['limitations'] if not x.startswith('Unknown physical extent emits')]
        audit['limitations'].append('Opt-in typed entries have entry_pc only, ELF st_size=0, no code extent or parameter location asserted; caller evidence and importer support not certified')
    if anonymous_enabled:
        anon=[t['id'] for t in d['types'] if t.get('anonymous') is True]
        audit.update(schema=SCHEMA_ANONYMOUS_EXP,profile=PROFILE_ANONYMOUS_EXP,anonymous_aggregate_ids=anon)
        audit['counts']['anonymous_aggregates']=len(anon)
        audit['limitations']=[x.replace('anonymous/template scopes held','template scopes held') for x in audit['limitations']]
    if template_enabled:
        templates=[t['id'] for t in d['types'] if 'template' in t]
        audit.update(schema=SCHEMA_TEMPLATE_EXP,profile=PROFILE_TEMPLATE_EXP,structured_template_ids=templates)
        audit['counts']['structured_template_specializations']=len(templates)
        audit['limitations']=[x.replace('template scopes held','only explicit structured template specializations admitted') for x in audit['limitations']]
    if large:
        audit['symbol_capacity_profile']=admitted['profile']
    return vinv,d,internal,audit,note_payloads,scope_plan,entry_plan,cu_plan


def _checked_plan(document, source_path, *, producer=None):
    try:
        inv,d,selected,report,note_payloads,scope_plan,entry_plan,cu_plan=_plan(document,source_path)
        capability = _schema_for(report['schema'])
        debug,counts=_compile_dwarf(d,inv,language=LANGUAGES[report['language']],
            callables=capability.has('callables'), extended_types=capability.has('extended_types'),
            scopes=scope_plan,producer=producer,entry_identities=entry_plan,cu_metadata=cu_plan,
            typed_entry_ids=frozenset(x['function_id'] for x in report.get('typed_entry_only',())),
            anonymous_aggregates=capability.has('anonymous_enabled'),
            structured_templates=capability.has('template_enabled'))
        data,n,m=_pack_elf(inv,d,debug,selected_symbols=selected, note_payloads=note_payloads)
        return inv,data,counts,n,m,report
    except DwarfMetadataError:raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError, RecursionError, struct.error) as exc:
        raise DwarfMetadataError('ELF_R02_MALFORMED_METADATA: '+type(exc).__name__) from exc


def preflight(document,source_path):
    """Read-only validation; rejected plans publish no selected rows."""
    try:return _checked_plan(document,source_path)[-1]
    except DwarfMetadataError as exc:
        schema=document.get('schema') if isinstance(document,dict) else None
        chosen = _schema_for(schema)
        return {'schema':chosen.schema,'profile':chosen.profile,'status':'REJECTED','issues':[str(exc)],
                'symbols':[],'typed_functions':[]}


def build(document,source_path, *, producer=None):
    """Return fresh companion bytes and report; no source or donor writes."""
    inv,data,counts,n,m,report=_checked_plan(document,source_path,producer=producer)
    # Reconfirm source identity before presenting a result (no input writes).
    _source_digest(source_path,expected_sha256=inv.sha256)
    report.update(status='EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN',
                  companion_sha256=hashlib.sha256(data).hexdigest(),companion_bytes=len(data),
                  physical_symbols_written=n,original_alloc_sections_mapped=m,dwarf_counts=counts)
    if producer is not None:
        from .compiler_identity import checked_producer
        from . import __version__
        report['dwarf_producer']=checked_producer(producer)
        report['actual_generator']='PDB Workbench '+__version__
    return data,report
