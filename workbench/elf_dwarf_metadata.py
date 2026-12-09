"""Experimental v8-R02 read-only ELF/DWARF metadata preflight.

No DWARF data is generated here.  This module deliberately refuses to invent
unknown layouts, ABI facts, function lengths, source locations, or load bases.
"""
from collections import defaultdict
import hashlib
import json
import re
from pathlib import Path

from .elf import inspect, ElfError
from .errors import WorkbenchError
from .metadata_primitives import canonical_utf8, unique_object
from .elf_dwarf_schema import _registry, _resolve

SCHEMA = 'workbench.elf_dwarf.fresh_metadata.v1'
PROFILE = 'elf32_arm_eabi5_dwarf4_detached'
SCHEMA_R04A = 'workbench.elf_dwarf.fresh_metadata.v2'
PROFILE_R04A = 'elf32_arm_eabi5_dwarf4_detached_access_bases'
SCHEMA_R04B = 'workbench.elf_dwarf.fresh_metadata.v3'
PROFILE_R04B = 'elf32_arm_eabi5_dwarf4_detached_access_bases_bitfields'
SCHEMA_R04C = 'workbench.elf_dwarf.fresh_metadata.v4'
PROFILE_R04C = 'elf32_arm_eabi5_dwarf4_detached_cxx_methods'
SCHEMA_R04C2 = 'workbench.elf_dwarf.fresh_metadata.v5'
PROFILE_R04C2 = 'elf32_arm_eabi5_dwarf4_detached_cxx_virtual_slots'
SCHEMA_R05B = 'workbench.elf_dwarf.fresh_metadata.v6'
PROFILE_R05B = 'elf32_arm_eabi5_dwarf4_detached_exact_enum_identity'
SCHEMA_R06B = 'workbench.elf_dwarf.fresh_metadata.v7'
PROFILE_R06B = 'elf32_arm_eabi5_dwarf4_detached_verified_forward_kinds'

_FRESH_SCHEMAS = _registry((
    (SCHEMA, PROFILE, (), ()),
    (SCHEMA_R04A, PROFILE_R04A, ('r04a',), ()),
    (SCHEMA_R04B, PROFILE_R04B, ('r04b',), ()),
    (SCHEMA_R04C, PROFILE_R04C, ('r04c',), ()),
    (SCHEMA_R04C2, PROFILE_R04C2, ('r04c2',), ()),
    (SCHEMA_R05B, PROFILE_R05B, ('r05b',), ()),
    (SCHEMA_R06B, PROFILE_R06B, ('r06b',), ()),
))


def _schema_for(value):
    return _resolve(_FRESH_SCHEMAS, SCHEMA, value)

ACCESS = frozenset(('public','protected','private'))
MAX_METADATA = 32 * 1024 * 1024
MAX_TYPES = 100_000
MAX_FUNCTIONS = 262_144
MAX_PUBLICS = 262_144
MAX_UNITS = 256
STATES = frozenset(('RETAIN_COMPLETE', 'EMIT_TRUE_EMPTY_FORWARD', 'HOLD'))
NATIVE = frozenset(('struct', 'class', 'union'))
BASIC = frozenset(('base', 'enum'))
INDIRECT = frozenset(('pointer', 'reference'))
DERIVED = frozenset(('array', 'typedef','const'))
KINDS = NATIVE | BASIC | INDIRECT | DERIVED

class DwarfMetadataError(WorkbenchError):
    pass


def _object_no_duplicates(pairs):
    def reject(key):
        raise DwarfMetadataError('DWARF_R02_DUPLICATE_JSON_KEY: ' + key)
    return unique_object(pairs, reject)


def load_document(path):
    path = Path(path)
    if path.stat().st_size > MAX_METADATA:
        raise DwarfMetadataError('DWARF_R02_METADATA_TOO_LARGE')
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_object_no_duplicates,
                          parse_constant=lambda value: (_ for _ in ()).throw(
                              DwarfMetadataError('DWARF_R02_NONFINITE_NUMBER: '+value)))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise DwarfMetadataError('DWARF_R02_INVALID_JSON: ' + str(exc)) from exc


def _positive(x):
    return type(x) is int and x > 0


def _nonnegative(x):
    return type(x) is int and x >= 0


def _identifier(x):
    return isinstance(x, str) and 0 < len(x) <= 160 and not any(ch.isspace() for ch in x)


_NAME_CONTROLS = re.compile(r"[\x00-\x1f]")
_LONG_NAME_CONTROLS = re.compile(r"[\x00-\x1f\x7f]")


def _name(x):
    return isinstance(x,str) and 0 < len(x.strip()) <= 255 and not (_NAME_CONTROLS.search(x) if type(x) is str else any(ord(c)<32 for c in x))


def _long_name(x):
    return (isinstance(x,str) and bool(x.strip()) and
            not (_LONG_NAME_CONTROLS.search(x) if type(x) is str else any(ord(c)<32 or ord(c)==127 for c in x)) and
            len(x.encode('utf-8', 'strict'))<=4096)


def _evidence(x):
    return isinstance(x, list) and len(x) > 0 and all(isinstance(v, str) and v.strip() and len(v) <= 512 for v in x)


def preflight(document, source_path):
    """Produce a deterministic read-only crosswalk and all detected metadata errors.

    Fail-closed errors are reported, never auto-corrected.  HOLD nodes remain
    represented as held IDs, not admitted complete types.  The ELF source is
    inspected as original bytes and is not modified.
    """
    return _preflight_inventory(document, inspect(source_path))


def _preflight_inventory(document, inv, *, symbol_tables=('.dynsym', '.symtab'), callables=False, extended_types=False, receiver_only=False, packed_bitfields=False, union_bitfields=False, base_overlaps=False, typed_entry_keys=frozenset(),anonymous_aggregates=False,template_types=False):
    """Internal validator shared with the opt-in R02 reconstructed registry."""
    errors = []
    name_ok = _long_name if callables else _name
    extended_kinds = {'subroutine','volatile','restrict','rvalue_reference'} if callables else set()
    def issue(code, at, detail=''):
        if len(errors) < 500:
            errors.append({'code':code, 'path':at, 'detail':str(detail)[:160]})

    if not isinstance(document, dict):
        raise DwarfMetadataError('DWARF_R02_DOCUMENT_NOT_OBJECT')
    for key in document:
        if key not in ('schema','profile','source','units','types','functions','publics'):
            issue('UNSUPPORTED_METADATA_FIELD',str(key))
    schema = document.get('schema')
    capability = _schema_for(schema)
    r06b = capability.has('r06b')
    r05b = capability.has('r05b')
    r04c2 = capability.has('r04c2')
    r04c = capability.has('r04c')
    r04b = capability.has('r04b')
    r04a = capability.has('r04a')
    if schema != capability.schema:
        issue('SCHEMA_UNSUPPORTED','schema')
    if document.get('profile') != capability.profile:
        issue('PROFILE_UNSUPPORTED','profile')
    source = document.get('source', {})
    if not isinstance(source, dict):
        source = {}; issue('SOURCE_NOT_OBJECT','source')
    actual = inv.summary()
    source_required = {'sha256':inv.sha256, 'file_size':inv.file_size,
                       'elf_class':32, 'endianness':'little', 'elf_type':3,
                       'machine':40, 'abi_flags':inv.abi_flags,
                       'section_header_sha256':inv.section_header_sha256,
                       'program_header_sha256':inv.program_header_sha256}
    for extra in set(source)-set(source_required):
        issue('UNSUPPORTED_SOURCE_FIELD','source.'+extra)
    for k, value in source_required.items():
        if type(source.get(k)) is not type(value) or source.get(k) != value:
            issue('SOURCE_IDENTITY_MISMATCH','source.'+k)

    units = document.get('units', [])
    types = document.get('types', [])
    functions = document.get('functions', [])
    publics = document.get('publics', [])
    for label, rows, cap in (('units',units,MAX_UNITS),('types',types,MAX_TYPES),
                             ('functions',functions,MAX_FUNCTIONS),('publics',publics,MAX_PUBLICS)):
        if not isinstance(rows,list) or len(rows)>cap:
            issue('COLLECTION_INVALID',label)
    if any(not isinstance(rows,list) or len(rows)>cap for rows,cap in
           ((units,MAX_UNITS),(types,MAX_TYPES),(functions,MAX_FUNCTIONS),(publics,MAX_PUBLICS))):
        units,types,functions,publics=[],[],[],[]

    def identities(rows,label):
        identities = {}
        for i,row in enumerate(rows):
            p=f'{label}[{i}]'
            if not isinstance(row,dict):
                issue('ROW_NOT_OBJECT',p); continue
            ident=row.get('id')
            if not _identifier(ident): issue('INVALID_ID',p+'.id'); continue
            if ident in identities: issue('DUPLICATE_ID',p+'.id',ident)
            else: identities[ident]=row
        return identities

    unit_by_id=identities(units,'units')
    type_by_id=identities(types,'types')
    func_by_id=identities(functions,'functions')
    public_by_id=identities(publics,'publics')
    for id_,row in unit_by_id.items():
        for extra in set(row)-{'id','name'}:issue('UNSUPPORTED_UNIT_FIELD','units.'+id_+'.'+extra)
        if not _name(row.get('name')):
            issue('UNIT_LABEL_REQUIRED','units.'+id_+'.name')

    symbol_by_key={(s['table'],s['symbol_index']):s for s in inv.symbols}
    symbol_seen=defaultdict(list)
    def symbol_ref(ref,path,kind):
        if not isinstance(ref,dict) or set(ref) - {'table','index','raw_value','name'}:
            issue('SYMBOL_REFERENCE_INVALID',path);return None
        table=ref.get('table'); index=ref.get('index')
        if table not in symbol_tables or not _nonnegative(index):
            issue('SYMBOL_REFERENCE_INVALID',path);return None
        key=(table,index)
        s=symbol_by_key.get(key)
        if s is None:
            issue('SYMBOL_NOT_FOUND',path);return None
        if s['kind'] != kind or not s['defined']:
            issue('SYMBOL_TYPE_OR_DEFINITION_MISMATCH',path);return None
        if type(ref.get('raw_value')) is not int or ref['raw_value'] != s['raw_value']:
            issue('SYMBOL_RAW_VALUE_MISMATCH',path)
        if ref.get('name') != s['name']:
            issue('SYMBOL_NAME_MISMATCH',path)
        symbol_seen[key].append(path)
        return s

    depends=defaultdict(list)
    admitted=[]; held=[]; forwards=[]
    def get_type(tid):
        return type_by_id.get(tid) if isinstance(tid,str) else None

    def transparent_leaf(tid):
        # Only for the opt-in profile. Stop on invalid/cyclic chains;
        # the ordinary reference and cycle checks diagnose those separately.
        seen=set();node=get_type(tid)
        while node and node.get('kind') in ('typedef','const','volatile','restrict'):
            if node.get('id') in seen:return None
            seen.add(node.get('id'));node=get_type(node.get('target'))
        return node

    def bitfield_storage_type(node):
        # Resolve *only* typedefs. Keep the declared reference in the
        # metadata/DIE; this leaf is solely for validating physical storage.
        # Existing graph checks also diagnose invalid targets and cycles.
        seen=set()
        while node and node.get('kind')=='typedef':
            ident=node['id']
            if ident in seen or node.get('state')!='RETAIN_COMPLETE':return None
            seen.add(ident)
            target=get_type(node.get('target'))
            if (not target or target.get('state')!='RETAIN_COMPLETE' or
                    not _positive(node.get('size')) or
                    not _positive(target.get('size')) or node['size']!=target['size']):
                return None
            node=target
        return node

    def check_signature_target(tid,path):
        check_target(tid,path)
        if callables:
            leaf=transparent_leaf(tid)
            if leaf and leaf.get('kind')=='array':
                issue('SIGNATURE_ARRAY_REQUIRES_ADJUSTED_TYPE',path)

    def check_target(tid,path,byvalue=True):
        if not isinstance(tid,str) or tid not in type_by_id:
            issue('UNKNOWN_TYPE',path,tid);return
        if not byvalue and type_by_id[tid].get('state') == 'HOLD':
            issue('HELD_TARGET_UNAVAILABLE',path,tid)
        if byvalue:
            depends[curid].append(tid)
            state=type_by_id[tid].get('state')
            if state != 'RETAIN_COMPLETE' or (callables and not _positive(type_by_id[tid].get('size'))):
                issue('INCOMPLETE_BY_VALUE',path,tid)

    def simple_scalar_field(f):
        # Bounded leaf layout: no nested by-value aggregates, repeated empty
        # subobjects, bitfield storage inference or reference member ABI.
        if not isinstance(f,dict) or 'bit_size' in f or 'data_bit_offset' in f:
            return False
        leaf=transparent_leaf(f.get('type'))
        return bool(leaf and leaf.get('kind') in ('base','enum','pointer') and
                    _positive(leaf.get('size')) and _nonnegative(f.get('offset')))

    def leaf_base(t):
        return bool(t and t.get('state')=='RETAIN_COMPLETE' and
                    t.get('kind') in ('struct','class') and not t.get('bases') and
                    'vfptr' not in t and isinstance(t.get('fields'),list) and
                    all(simple_scalar_field(f) for f in t['fields']))

    def occupied_base(base,bt,bp):
        full=bt['size']
        if not base_overlaps or 'overlap_layout' not in base:return full
        m=base['overlap_layout']
        if (not isinstance(m,dict) or set(m)!={'kind','occupied_size','evidence'} or
                not _evidence(m.get('evidence')) or not _nonnegative(m.get('occupied_size'))):
            issue('BASE_OVERLAP_CONTRACT_INVALID',bp);return full
        if not leaf_base(bt):
            issue('BASE_OVERLAP_LEAF_REQUIRED',bp);return full
        n=m['occupied_size']
        if m['kind']=='empty_base':
            if full!=1 or bt['fields'] or n!=0:
                issue('EMPTY_BASE_LAYOUT_INVALID',bp);return full
        elif m['kind']=='tail_padding':
            if not bt['fields']:
                issue('BASE_TAIL_OCCUPANCY_INVALID',bp);return full
            occupied=max(f['offset']+transparent_leaf(f['type'])['size'] for f in bt['fields'])
            if n!=occupied or not 0<n<full:
                issue('BASE_TAIL_OCCUPANCY_INVALID',bp);return full
        else:
            issue('BASE_OVERLAP_KIND_UNSUPPORTED',bp);return full
        return n

    for curid,row in type_by_id.items():
        p='types.'+curid
        kind=row.get('kind'); state=row.get('state')
        if not isinstance(kind,str) or kind not in KINDS | extended_kinds:issue('TYPE_KIND_UNSUPPORTED',p+'.kind');continue
        if not isinstance(state,str) or state not in STATES:issue('TYPE_STATE_INVALID',p+'.state');continue
        if not _evidence(row.get('evidence')):
            issue('EVIDENCE_REQUIRED',p+'.evidence')
        common={'id','kind','state','name','evidence'}
        anonymous=anonymous_aggregates and row.get('anonymous') is True
        if anonymous:
            if kind not in NATIVE or state!='RETAIN_COMPLETE' or 'name' in row:
                issue('ANONYMOUS_TYPE_INVALID',p)
            if not _evidence(row.get('anonymous_evidence')):
                issue('ANONYMOUS_TYPE_EVIDENCE_REQUIRED',p+'.anonymous_evidence')
        elif anonymous_aggregates and ('anonymous' in row or 'anonymous_evidence' in row):
            issue('ANONYMOUS_TYPE_MARKER_INVALID',p)
        if anonymous:common|={'anonymous','anonymous_evidence'}
        if template_types and 'template' in row:
            template=row['template']
            if kind not in ('struct','class') or state=='HOLD' or anonymous:
                issue('TEMPLATE_OWNER_INVALID',p)
            if not _name(row.get('name')) or not isinstance(row.get('name'),str) or not row['name'].isidentifier():
                issue('TEMPLATE_BASE_NAME_INVALID',p+'.name')
            if not isinstance(template,dict) or set(template)!={'arguments','evidence'} or not _evidence(template['evidence']):
                issue('TEMPLATE_CONTRACT_INVALID',p+'.template')
            else:
                args=template['arguments'];seen_parameters=set()
                if not isinstance(args,list) or not 1<=len(args)<=16:
                    issue('TEMPLATE_ARGUMENTS_INVALID',p+'.template.arguments')
                else:
                    for ix,arg in enumerate(args):
                        ap=f'{p}.template.arguments[{ix}]'
                        if not isinstance(arg,dict) or arg.get('kind') not in ('type','value') or not _evidence(arg.get('evidence')):
                            issue('TEMPLATE_ARGUMENT_INVALID',ap);continue
                        allowed={'kind','name','type','evidence'}|({'value'} if arg['kind']=='value' else set())
                        if set(arg)!=allowed or not isinstance(arg.get('name'),str) or not arg['name'].isidentifier():
                            issue('TEMPLATE_ARGUMENT_FIELDS_INVALID',ap);continue
                        if arg['name'] in seen_parameters:issue('DUPLICATE_TEMPLATE_PARAMETER',ap)
                        seen_parameters.add(arg['name'])
                        check_target(arg['type'],ap+'.type',byvalue=False)
                        if arg['kind']=='value':
                            base=get_type(arg['type'])
                            if base is not None and base.get('kind')=='enum':base=get_type(base.get('underlying'))
                            if not base or base.get('kind')!='base' or base.get('encoding') not in ('signed','unsigned','signed_char','unsigned_char') or type(arg['value']) is not int:
                                issue('TEMPLATE_VALUE_TYPE_INVALID',ap);continue
                            bits=8*base['size'];signed=base['encoding'] in ('signed','signed_char')
                            if bits>64 or not (-2**(bits-1) if signed else 0)<=arg['value']<(2**(bits-1) if signed else 2**bits):
                                issue('TEMPLATE_VALUE_OUT_OF_RANGE',ap)
            common.add('template')
        elif 'template' in row:
            issue('TEMPLATE_SCHEMA_REQUIRED',p+'.template')
        specific={
          'base':{'size','encoding'},
          'enum':{'size','underlying','enumerators','enum_class'} if r05b else {'size','underlying','enumerators'},
          'struct':{'size','layout_evidence','fields','bases','vfptr'} if r04c2 else {'size','layout_evidence','fields','bases'},
          'class':{'size','layout_evidence','fields','bases','vfptr'} if r04c2 else {'size','layout_evidence','fields','bases'},
          'union':{'size','layout_evidence','fields','bases'},
          'pointer':{'size','target'},
          'reference':{'size','target'},
          'array':{'size','element','count','dimensions','index_type'} if extended_types else {'size','element','count'},
          'typedef':{'size','target'},
          'const':{'size','target'},
          'volatile':{'size','target'}, 'restrict':{'size','target'},
          'rvalue_reference':{'size','target'},
          'subroutine':{'return_type','parameters','variadic'},
        }[kind]
        if state == 'HOLD':
            allowed = common | {'hold_reason'}
        elif state == 'EMIT_TRUE_EMPTY_FORWARD':
            allowed=common | ({'forward_kind_evidence'} if r06b else set())
        else:allowed=common | specific
        for extra in set(row)-allowed:
            issue('UNSUPPORTED_TYPE_FIELD',p+'.'+extra)
        if kind=='const' and not r04c: issue('CONST_R04C_REQUIRED',p+'.kind')
        if state == 'HOLD':
            held.append(curid);continue
        if state == 'EMIT_TRUE_EMPTY_FORWARD':
            forwards.append(curid)
            if r06b and not _evidence(row.get('forward_kind_evidence')):
                issue('FORWARD_KIND_EVIDENCE_REQUIRED',p+'.forward_kind_evidence')
            if kind not in NATIVE | frozenset(('enum',)) or not name_ok(row.get('name')):
                issue('INVALID_FORWARD',p)
            if any(k in row for k in ('size','fields','enumerators','target','element','bases')):
                issue('FORWARD_HAS_COMPLETE_PAYLOAD',p)
            continue
        admitted.append(curid)
        size=row.get('size')
        storage_optional = callables and kind in ('subroutine','typedef','const','volatile') and 'size' not in row
        if not storage_optional and (not _positive(size) or size>0x7fffffff):
            issue('TYPE_SIZE_INVALID',p+'.size');continue
        if (kind in NATIVE | frozenset(('enum',)) or (callables and kind in ('base','typedef'))) and not (anonymous or name_ok(row.get('name'))):
            issue('TYPE_NAME_REQUIRED',p+'.name')
        if kind == 'base':
            encoding=row.get('encoding')
            permitted_encodings=('signed','unsigned','float','boolean','char','signed_char','unsigned_char') if r04b else ('signed','unsigned','float','boolean','char')
            if extended_types:permitted_encodings += ('utf','complex_float')
            if encoding not in permitted_encodings:
                issue('BASE_ENCODING_INVALID',p+'.encoding')
            if extended_types:
                sizes={'signed':(1,2,4,8),'unsigned':(1,2,4,8),'float':(4,8),'boolean':(1,),
                       'char':(1,), 'signed_char':(1,), 'unsigned_char':(1,), 'utf':(2,4),'complex_float':(8,16)}
                if isinstance(encoding,str) and encoding in sizes and size not in sizes[encoding]:
                    issue('BASE_SIZE_UNSUPPORTED',p+'.size')
            elif size not in (1,2,4,8):issue('BASE_SIZE_UNSUPPORTED',p+'.size')
            if encoding in ('signed_char','unsigned_char') and size!=1:issue('CHAR_SIZE_MISMATCH',p+'.size')
        elif kind == 'enum':
            if r05b and type(row.get('enum_class')) is not bool:
                issue('ENUM_SCOPED_IDENTITY_REQUIRED',p+'.enum_class')
            underlying=row.get('underlying')
            check_target(underlying,p+'.underlying')
            if isinstance(underlying,str) and underlying in type_by_id:
                base=type_by_id[underlying]
                if base.get('kind')!='base' or base.get('size')!=size:
                    issue('ENUM_UNDERLYING_MISMATCH',p+'.underlying')
                if extended_types and base.get('encoding') not in ('signed','unsigned','signed_char','unsigned_char','utf'):
                    issue('ENUM_UNDERLYING_ENCODING_UNSUPPORTED',p+'.underlying')
            enumerators=row.get('enumerators')
            if not isinstance(enumerators,list) or not enumerators:
                issue('ENUMERATORS_REQUIRED',p+'.enumerators')
            else:
                enames=set()
                for j,e in enumerate(enumerators):
                    ep=f'{p}.enumerators[{j}]'
                    if not isinstance(e,dict) or not _identifier(e.get('name')) or type(e.get('value')) is not int:
                        issue('ENUMERATOR_INVALID',ep);continue
                    for extra in set(e)-{'name','value'}:issue('UNSUPPORTED_ENUMERATOR_FIELD',ep+'.'+extra)
                    if e['name'] in enames:issue('DUPLICATE_ENUMERATOR',ep)
                    enames.add(e['name'])
                    if isinstance(underlying,str) and underlying in type_by_id:
                        b=type_by_id[underlying]
                        bits=(b.get('size',0)*8 if _positive(b.get('size')) else 0); signed=(b.get('encoding') in ('signed','signed_char') if r05b else b.get('encoding')=='signed')
                        if 0<bits<=64 and not ((-2**(bits-1) if signed else 0) <= e['value'] < (2**(bits-1) if signed else 2**bits)):
                            issue('ENUMERATOR_OUT_OF_RANGE',ep)
        elif kind in INDIRECT or (callables and kind=='rvalue_reference'):
            if not (callables and kind=='pointer' and 'target' in row and row['target'] is None):
                check_target(row.get('target'),p+'.target',byvalue=False)
                if callables:
                    leaf=transparent_leaf(row.get('target'))
                    if leaf and leaf.get('kind') in ('reference','rvalue_reference'):
                        issue('INDIRECT_REFERENCE_TARGET_UNSUPPORTED',p+'.target')
                    if extended_types and kind!='pointer' and leaf is None and get_type(row.get('target')) is not None:
                        issue('REFERENCE_VOID_OR_UNRESOLVED_TARGET',p+'.target')
            if size != 4:issue('POINTER_SIZE_NOT_ARM32',p+'.size')
        elif callables and kind=='subroutine':
            if 'name' in row or 'size' in row or 'return_type' not in row or type(row.get('variadic')) is not bool:
                issue('CALLABLE_CONTRACT_INVALID',p)
            if row.get('return_type') is not None:check_signature_target(row['return_type'],p+'.return_type')
            params=row.get('parameters')
            if not isinstance(params,list) or len(params)>1024 or (row.get('variadic') and not params):
                issue('CALLABLE_PARAMETERS_INVALID',p+'.parameters')
            else:
                for j,param in enumerate(params):
                    check_signature_target(param,f'{p}.parameters[{j}]')
        elif callables and kind in ('typedef','const','volatile','restrict'):
            target=row.get('target')
            explicit_void=extended_types and kind in ('typedef','const','volatile') and 'target' in row and target is None
            if explicit_void:
                if 'size' in row:issue('VOID_WRAPPER_HAS_STORAGE',p+'.size')
            else:check_target(target,p+'.target',byvalue=False)
            t=get_type(target)
            if t:
                # Dependency edges through transparent wrappers are mandatory even
                # for incomplete types; pointer edges break storage recursion.
                depends[curid].append(target)
                if t.get('size')!=size or ('size' in row and size is None):
                    issue('QUALIFIED_SIZE_MISMATCH',p+'.size')
                # Inspect transparent chains without unbounded recursion.
                seen={curid};leaf=t
                while leaf and leaf.get('kind') in ('typedef','const','volatile','restrict'):
                    if leaf.get('id') in seen:break
                    seen.add(leaf.get('id'));leaf=get_type(leaf.get('target'))
                if kind in ('const','volatile') and leaf and leaf.get('kind') in ('subroutine','reference','rvalue_reference'):
                    issue('QUALIFIER_TARGET_UNSUPPORTED',p+'.target')
                if kind=='restrict' and (not leaf or leaf.get('kind')!='pointer'):
                    issue('RESTRICT_TARGET_UNSUPPORTED',p+'.target')
                if kind=='restrict' and leaf and leaf.get('kind')=='pointer':
                    pointee=get_type(leaf.get('target'));chain=set()
                    while pointee and pointee.get('kind') in ('typedef','const','volatile','restrict'):
                        if pointee.get('id') in chain:break
                        chain.add(pointee.get('id'));pointee=get_type(pointee.get('target'))
                    if pointee and pointee.get('kind') in ('subroutine','reference','rvalue_reference'):
                        issue('RESTRICT_TARGET_UNSUPPORTED',p+'.target')
        elif kind in ('typedef','const'):
            check_target(row.get('target'),p+'.target')
            t=get_type(row.get('target'))
            if t and t.get('size') != size:issue('QUALIFIED_SIZE_MISMATCH' if kind=='const' else 'TYPEDEF_SIZE_MISMATCH',p+'.size')
            if kind=='const' and t and t.get('kind') not in ('class','struct'):
                issue('CONST_TARGET_UNSUPPORTED',p+'.target')
        elif kind == 'array':
            check_target(row.get('element'),p+'.element')
            count=row.get('count')
            if extended_types and 'dimensions' in row:
                dims=row['dimensions']
                if 'count' in row or not isinstance(dims,list) or not 1<=len(dims)<=16 or not all(_positive(n) and n<=0x7fffffff for n in dims):
                    issue('ARRAY_DIMENSIONS_INVALID',p+'.dimensions'); count=None
                else:
                    count=1
                    for n in dims:
                        count*=n
                        if count>0x7fffffff:
                            issue('ARRAY_DIMENSION_PRODUCT_LIMIT',p+'.dimensions');count=None;break
                    leaf=transparent_leaf(row.get('element'))
                    if leaf and leaf.get('kind') in ('array','reference','rvalue_reference'):
                        issue('ARRAY_ELEMENT_KIND_UNSUPPORTED',p+'.element')
            elif not _positive(count): issue('ARRAY_COUNT_INVALID',p+'.count')
            if extended_types and 'index_type' in row:
                ix=row['index_type'];check_target(ix,p+'.index_type')
                it=get_type(ix)
                if not it or it.get('kind')!='base' or it.get('encoding') not in ('signed','unsigned'):
                    issue('ARRAY_INDEX_TYPE_UNSUPPORTED',p+'.index_type')
                elif _positive(it.get('size')) and it['size']<=8:
                    dims=row.get('dimensions',[count])
                    maximum=(1 << (8*it['size']-(it['encoding']=='signed')))-1
                    if isinstance(dims,list) and any(_positive(n) and n-1>maximum for n in dims):
                        issue('ARRAY_INDEX_RANGE_UNREPRESENTABLE',p+'.index_type')
            if extended_types:
                leaf=transparent_leaf(row.get('element'))
                if leaf and leaf.get('kind') in ('reference','rvalue_reference'):
                    issue('ARRAY_ELEMENT_KIND_UNSUPPORTED',p+'.element')
            t=get_type(row.get('element'))
            if t and _positive(t.get('size')) and _positive(count) and size!=t['size']*count:
                issue('ARRAY_SIZE_MISMATCH',p+'.size')
        elif kind in NATIVE:
            if row.get('layout_evidence') != 'SOURCE_VERIFIED':
                issue('LAYOUT_UNVERIFIED',p+'.layout_evidence')
            bases=[]
            if not r04a and 'bases' in row:
                issue('BASE_LAYOUT_R04_REQUIRED',p+'.bases')
            elif r04a and 'bases' in row:
                supplied=row['bases']
                if kind=='union':
                    issue('UNION_BASES_FORBIDDEN',p+'.bases')
                elif not isinstance(supplied,list) or len(supplied)>8:
                    issue('BASES_INVALID',p+'.bases')
                else:
                    used_types=set()
                    special=base_overlaps and any(isinstance(b,dict) and 'overlap_layout' in b for b in supplied)
                    if special and ('vfptr' in row or not isinstance(row.get('fields'),list) or
                            not all(simple_scalar_field(f) for f in row['fields']) or
                            not all(isinstance(b,dict) and leaf_base(get_type(b.get('type'))) for b in supplied)):
                        issue('BASE_OVERLAP_OWNER_LAYOUT_UNSUPPORTED',p)
                    for k,base in enumerate(supplied):
                        bp=f'{p}.bases[{k}]'
                        if not isinstance(base,dict):
                            issue('BASE_INVALID',bp);continue
                        for extra in set(base)-({'type','offset','access','virtual','evidence','overlap_layout'} if base_overlaps else {'type','offset','access','virtual','evidence'}):
                            issue('UNSUPPORTED_BASE_ATTRIBUTE',bp+'.'+extra)
                        if base.get('virtual') is not False:
                            issue('VIRTUAL_BASE_UNSUPPORTED',bp+'.virtual')
                        if base.get('access') not in ACCESS:
                            issue('BASE_ACCESS_REQUIRED',bp+'.access')
                        if not _evidence(base.get('evidence')):
                            issue('EVIDENCE_REQUIRED',bp+'.evidence')
                        if not _nonnegative(base.get('offset')):
                            issue('BASE_OFFSET_INVALID',bp+'.offset');continue
                        tid=base.get('type')
                        check_target(tid,bp+'.type')
                        bt=get_type(tid)
                        if bt and (bt.get('kind') not in ('struct','class') or
                                   bt.get('state')!='RETAIN_COMPLETE'):
                            issue('NONCLASS_OR_INCOMPLETE_BASE',bp+'.type')
                        if isinstance(tid,str):
                            if tid in used_types:issue('DUPLICATE_DIRECT_BASE',bp+'.type')
                            used_types.add(tid)
                        if bt and _positive(bt.get('size')):
                            a=base['offset'];full_end=a+bt['size']
                            if full_end>size:issue('BASE_OUT_OF_BOUNDS',bp)
                            b=a+occupied_base(base,bt,bp)
                            if b>a:
                                if any(a<prev_b and b>prev_a for prev_a,prev_b in bases):
                                    issue('BASE_OVERLAP',bp)
                                bases.append((a,b))
            vfptr=row.get('vfptr') if r04c2 else None
            if vfptr is not None:
                if not isinstance(vfptr,dict) or set(vfptr)-{'offset','size','evidence'}:
                    issue('VFPTR_INVALID',p+'.vfptr')
                elif (not _nonnegative(vfptr.get('offset')) or vfptr.get('size')!=4 or
                      vfptr['offset']%4!=0 or vfptr['offset']+4>size):
                    issue('VFPTR_LAYOUT_INVALID',p+'.vfptr')
                elif not _evidence(vfptr.get('evidence')):
                    issue('VFPTR_EVIDENCE_REQUIRED',p+'.vfptr.evidence')
                else:
                    a=vfptr['offset'];b=a+4
                    if any(a<previous_b and b>previous_a for previous_a,previous_b in bases):
                        issue('VFPTR_BASE_OVERLAP',p+'.vfptr')
            fields=row.get('fields')
            if not isinstance(fields,list):issue('FIELDS_REQUIRED',p+'.fields');continue
            # Bit intervals are physical occupancy. Separate base types may
            # share a storage unit without overlapping bit values. An ordinary
            # by-value field, however, occupies its entire byte range.
            bit_spans=[];names=set()
            for base_a,base_b in bases:
                bit_spans.append((base_a*8,base_b*8,'base'))
            if (isinstance(vfptr,dict) and _nonnegative(vfptr.get('offset')) and
                    vfptr.get('size')==4 and vfptr['offset']+4<=size):
                bit_spans.append((vfptr['offset']*8,(vfptr['offset']+4)*8,'vfptr'))
            for j,f in enumerate(fields):
                fp=f'{p}.fields[{j}]'
                if not isinstance(f,dict):issue('FIELD_INVALID',fp);continue
                allowed={'name','type','offset','evidence','access'} if r04a else {'name','type','offset','evidence'}
                if r04b:allowed|={'bit_size','data_bit_offset'}
                unnamed=anonymous_aggregates and f.get('anonymous_member') is True
                if unnamed:
                    allowed.add('anonymous_member')
                    target=get_type(f.get('type'))
                    if ('name' in f or target is None or target.get('kind') not in NATIVE or
                        target.get('anonymous') is not True or target.get('state')!='RETAIN_COMPLETE' or
                        not _evidence(f.get('evidence'))):
                        issue('UNNAMED_AGGREGATE_MEMBER_INVALID',fp)
                    if 'bit_size' in f or 'data_bit_offset' in f or 'packed_bitfield' in f:
                        issue('UNNAMED_AGGREGATE_BITFIELD_FORBIDDEN',fp)
                elif anonymous_aggregates and 'anonymous_member' in f:
                    issue('UNNAMED_MEMBER_MARKER_INVALID',fp)
                if packed_bitfields:allowed.add('packed_bitfield')
                for extra in set(f)-allowed:
                    issue('UNSUPPORTED_FIELD_ATTRIBUTE',fp+'.'+extra)
                if r04a and f.get('access') not in ACCESS:
                    issue('MEMBER_ACCESS_REQUIRED',fp+'.access')
                fname=f.get('name')
                if not unnamed and (not _name(fname) or (isinstance(fname,str) and fname in names)):
                    issue('FIELD_NAME_INVALID',fp+'.name')
                if isinstance(fname,str):names.add(fname)
                if not _evidence(f.get('evidence')):
                    issue('EVIDENCE_REQUIRED',fp+'.evidence')
                if not _nonnegative(f.get('offset')):
                    issue('FIELD_OFFSET_INVALID',fp+'.offset');continue
                if kind == 'union' and f['offset'] != 0 and 'bit_size' not in f:
                    issue('UNION_FIELD_NOT_ZERO',fp+'.offset')
                is_bitfield=('bit_size' in f or 'data_bit_offset' in f)
                packed=packed_bitfields and f.get('packed_bitfield') is True
                if packed_bitfields and 'packed_bitfield' in f and (not packed or not is_bitfield):
                    issue('PACKED_BITFIELD_MARKER_INVALID',fp);continue
                if is_bitfield and not r04b:
                    issue('BITFIELD_R04_REQUIRED',fp);continue
                check_target(f.get('type'),fp+'.type')
                t=get_type(f.get('type'))
                if not t or not _positive(t.get('size')):continue
                storage_bits=t['size']*8
                if is_bitfield:
                    if kind=='union' and not union_bitfields:
                        issue('UNION_BITFIELD_UNSUPPORTED',fp);continue
                    if kind=='union' and (f['offset']!=0 or f.get('data_bit_offset')!=0):
                        issue('UNION_BITFIELD_NOT_ZERO',fp);continue
                    bits=f.get('bit_size')
                    offset=f.get('data_bit_offset')
                    if not _positive(bits) or bits>storage_bits:
                        issue('BITFIELD_WIDTH_INVALID',fp+'.bit_size');continue
                    if not _nonnegative(offset):
                        issue('BITFIELD_POSITION_INVALID',fp+'.data_bit_offset');continue
                    t=bitfield_storage_type(t)
                    if not t or t.get('kind')!='base' or t.get('encoding') not in ('signed','unsigned','signed_char','unsigned_char'):
                        issue('BITFIELD_TYPE_UNSUPPORTED',fp+'.type');continue
                    if t['size'] not in ((1,2,4,8) if packed else (1,2,4)):
                        issue('BITFIELD_STORAGE_WIDTH_UNSUPPORTED',fp+'.type');continue
                    if packed:
                        # A packed member has no independently asserted natural allocation unit.
                        # offset denotes the first occupied byte; DWARF uses the absolute bit offset.
                        if f['offset']!=offset//8:
                            issue('PACKED_BITFIELD_BYTE_OFFSET_MISMATCH',fp+'.offset');continue
                    else:
                        if f['offset']%t['size']:
                            issue('BITFIELD_STORAGE_ALIGNMENT_INVALID',fp+'.offset');continue
                        if f['offset']+t['size']>size:
                            issue('BITFIELD_STORAGE_OUT_OF_BOUNDS',fp+'.offset');continue
                        if f['offset']*8>offset or offset+bits>(f['offset']+t['size'])*8:
                            issue('BITFIELD_STORAGE_MISMATCH',fp);continue
                    a=offset;b=offset+bits
                    if b>size*8:issue('BITFIELD_OUT_OF_BOUNDS',fp)
                    if kind!='union':
                        if any(a<bb and b>aa for aa,bb,_ in bit_spans):
                            issue('BITFIELD_OVERLAP',fp)
                        bit_spans.append((a,b,'bitfield'))
                    continue
                a=f['offset']*8;b=a+storage_bits
                if b>size*8:issue('FIELD_OUT_OF_BOUNDS',fp)
                if kind!='union':
                    if any(a<bb and b>aa for aa,bb,_ in bit_spans):
                        issue('BASE_FIELD_OVERLAP' if any(a<bb and b>aa and label=='base'
                                                         for aa,bb,label in bit_spans)
                              else 'FIELD_OVERLAP',fp)
                    bit_spans.append((a,b,'field'))
    if callables:
        # An unnamed cycle of wrapper types alone cannot describe a C/C++ type.
        # Stop at native or subroutine nodes, which can anchor recursive graphs.
        wrappers=INDIRECT | {'rvalue_reference','typedef','const','volatile','restrict'}
        done=set()
        for start in admitted:
            cur=start;trail=set()
            while cur in type_by_id and cur not in done:
                row=type_by_id[cur]
                if row.get('kind') not in wrappers or row.get('state')!='RETAIN_COMPLETE':break
                if cur in trail:
                    issue('UNANCHORED_TYPE_CYCLE','types.'+start);break
                trail.add(cur);target=row.get('target')
                if not isinstance(target,str):break
                cur=target
            done.update(trail)
    # By-value graph cycle detection with an iterative walk (no recursion depth risk).
    pending={k:0 for k in admitted}
    out=defaultdict(list)
    for owner,targets in depends.items():
        for target in targets:
            if owner in pending and target in pending:
                pending[owner]+=1;out[target].append(owner)
    ready=[key for key,n in pending.items() if n==0]
    for key in ready:
        for dependent in out[key]:
            pending[dependent]-=1
            if pending[dependent]==0:ready.append(dependent)
    if any(n>0 for n in pending.values()):
        issue('BY_VALUE_CYCLE','types',','.join(sorted(k for k,n in pending.items() if n>0)[:8]))

    function_crosswalk=[]
    method_signatures=set()
    virtual_slots=defaultdict(set)
    for id_,row in func_by_id.items():
        p='functions.'+id_
        if not isinstance(row.get('state'),str) or row.get('state') not in STATES:
            issue('FUNCTION_STATE_INVALID',p+'.state');continue
        if row['state']=='HOLD':
            if not _evidence(row.get('evidence')):issue('EVIDENCE_REQUIRED',p+'.evidence')
            continue
        if not _evidence(row.get('evidence')):issue('EVIDENCE_REQUIRED',p+'.evidence')
        permitted={'id','state','unit','name','return_type','parameters','symbol','evidence','declaration_only','owner'}
        if r04c:permitted.add('method')
        for extra in set(row)-permitted:
            issue('UNSUPPORTED_FUNCTION_FIELD',p+'.'+extra)
        if row.get('unit') not in unit_by_id:issue('FUNCTION_UNIT_UNKNOWN',p+'.unit')
        if not name_ok(row.get('name')):issue('FUNCTION_NAME_INVALID',p+'.name')
        if row['state'] == 'EMIT_TRUE_EMPTY_FORWARD':
            issue('FUNCTION_FORWARD_STATE_UNSUPPORTED',p+'.state');continue
        declaration_only=row.get('declaration_only',False)
        if type(declaration_only) is not bool:issue('DECLARATION_FLAG_INVALID',p+'.declaration_only');continue
        owner=row.get('owner')
        if owner is not None:
            if not isinstance(owner,str) or owner not in type_by_id or type_by_id[owner].get('kind') not in ('class','struct'):
                issue('METHOD_OWNER_INVALID',p+'.owner')
            elif r04c and type_by_id[owner].get('state')!='RETAIN_COMPLETE' and not (receiver_only and type_by_id[owner].get('state')=='EMIT_TRUE_EMPTY_FORWARD'):
                issue('METHOD_OWNER_INCOMPLETE',p+'.owner')
            elif not r04c and type_by_id[owner].get('state')=='HOLD':
                issue('METHOD_OWNER_HELD',p+'.owner')
        method=row.get('method')
        if r04c:
            if owner is None and method is not None:issue('METHOD_OWNER_REQUIRED',p+'.method')
            if owner is not None:
                if not isinstance(method,dict):
                    issue('METHOD_METADATA_REQUIRED',p+'.method')
                else:
                    allowed_method={'kind','const','access','this_type','evidence'}
                    if r04c2:allowed_method|={'virtuality','vtable_slot','slot_evidence'}
                    for extra in set(method)-allowed_method:
                        issue('UNSUPPORTED_METHOD_ATTRIBUTE',p+'.method.'+extra)
                    if method.get('kind') not in ('instance','static'):
                        issue('METHOD_KIND_INVALID',p+'.method.kind')
                    if type(method.get('const')) is not bool:
                        issue('METHOD_CONST_REQUIRED',p+'.method.const')
                    if method.get('access') not in ACCESS:
                        issue('METHOD_ACCESS_INVALID',p+'.method.access')
                    if not _evidence(method.get('evidence')):
                        issue('METHOD_EVIDENCE_REQUIRED',p+'.method.evidence')
                    if method.get('kind')=='static':
                        if method.get('const') is not False or 'this_type' in method:
                            issue('STATIC_METHOD_THIS_FORBIDDEN',p+'.method')
                    if r04c2:
                        virtuality=method.get('virtuality')
                        if virtuality is not None:
                            if virtuality!='virtual':
                                issue('VIRTUALITY_UNSUPPORTED',p+'.method.virtuality')
                            if method.get('kind')!='instance':
                                issue('VIRTUAL_STATIC_METHOD_UNSUPPORTED',p+'.method.kind')
                            slot=method.get('vtable_slot')
                            if not _nonnegative(slot) or slot>1024:
                                issue('VIRTUAL_SLOT_INVALID',p+'.method.vtable_slot')
                            elif slot in virtual_slots[owner]:
                                issue('DUPLICATE_VIRTUAL_SLOT',p+'.method.vtable_slot')
                            else:virtual_slots[owner].add(slot)
                            if not _evidence(method.get('slot_evidence')):
                                issue('VIRTUAL_SLOT_EVIDENCE_REQUIRED',p+'.method.slot_evidence')
                            owning=get_type(owner)
                            if owning is not None and not isinstance(owning.get('vfptr'),dict):
                                issue('VIRTUAL_VFPTR_EVIDENCE_REQUIRED',p+'.owner')
                            if owning is not None and owning.get('bases'):
                                issue('VIRTUAL_METHOD_WITH_BASES_UNSUPPORTED',p+'.owner')
                        elif any(k in method for k in ('vtable_slot','slot_evidence')):
                            issue('NONVIRTUAL_SLOT_FORBIDDEN',p+'.method')
                    if method.get('kind')=='instance':
                        thisid=method.get('this_type')
                        thistype=get_type(thisid)
                        if thistype is None or thistype.get('kind')!='pointer' or thistype.get('size')!=4 or thistype.get('state')!='RETAIN_COMPLETE':
                            issue('METHOD_THIS_POINTER_REQUIRED',p+'.method.this_type')
                        else:
                            target=get_type(thistype.get('target'))
                            intended=owner
                            if method.get('const') is True:
                                if target is None or target.get('kind')!='const' or target.get('target')!=owner:
                                    issue('METHOD_THIS_CONST_MISMATCH',p+'.method.this_type')
                            elif thistype.get('target')!=intended:
                                issue('METHOD_THIS_OWNER_MISMATCH',p+'.method.this_type')

        curid='function:'+id_
        ret=row.get('return_type')
        if ret is not None:
            check_signature_target(ret,p+'.return_type')
        params=row.get('parameters')
        if not isinstance(params,list):issue('PARAMETERS_INVALID',p+'.parameters');continue
        for j,param in enumerate(params):
            if not isinstance(param,dict):issue('PARAMETER_INVALID',f'{p}.parameters[{j}]');continue
            for extra in set(param)-{'name','type'}:
                issue('UNSUPPORTED_PARAMETER_ATTRIBUTE',f'{p}.parameters[{j}].'+extra)
            if 'name' in param and not _name(param['name']):issue('PARAMETER_NAME_INVALID',f'{p}.parameters[{j}].name')
            check_signature_target(param.get('type'),f'{p}.parameters[{j}].type')
        if r04c and owner is not None and isinstance(method,dict) and isinstance(params,list):
            sig=(owner,row.get('name'),method.get('kind'),method.get('const'),
                 tuple(x.get('type') if isinstance(x,dict) else None for x in params))
            if sig in method_signatures:issue('DUPLICATE_METHOD_SIGNATURE',p+'.parameters')
            method_signatures.add(sig)
        if declaration_only:
            if 'symbol' in row:issue('DECLARATION_HAS_SYMBOL',p+'.symbol')
            continue
        sym=symbol_ref(row.get('symbol'),p+'.symbol',2)
        if sym is None:continue
        sec=inv.sections[sym['section_index']]
        # The definition's exact source symbol dictates the low PC and range.
        if (not (sec['flags'] & 0x4) or (sym['size']==0 and (sym['table'],sym['symbol_index']) not in typed_entry_keys) or
            not (sec['address']<=sym['code_address']<sec['address']+sec['size']) or
            sym['code_address']+sym['size']>sec['address']+sec['size'] or
            sym['code_address']+sym['size']>0x100000000):
            issue('FUNCTION_SECTION_OR_RANGE_INVALID',p+'.symbol')
        function_crosswalk.append({'id':id_,'table':sym['table'],'index':sym['symbol_index'],
                                   'raw_value':sym['raw_value'],'code_address':sym['code_address'],
                                   'thumb':sym['thumb'],'size':sym['size'],'name':sym['name']})

    public_crosswalk=[]
    for id_,row in public_by_id.items():
        p='publics.'+id_
        if not _evidence(row.get('evidence')):issue('EVIDENCE_REQUIRED',p+'.evidence')
        for extra in set(row)-{'id','symbol','evidence'}:
            issue('UNSUPPORTED_PUBLIC_FIELD',p+'.'+extra)
        ref=row.get('symbol')
        if not isinstance(ref,dict):issue('SYMBOL_REFERENCE_INVALID',p+'.symbol');continue
        table=ref.get('table');idx=ref.get('index')
        if not isinstance(table,str) or not _nonnegative(idx):
            issue('SYMBOL_REFERENCE_INVALID',p+'.symbol');continue
        key=(table,idx)
        s=symbol_by_key.get(key)
        if s is None or s['kind'] not in (1,2) or not s['defined']:
            issue('PUBLIC_SYMBOL_UNSUPPORTED',p+'.symbol');continue
        selected=symbol_ref(ref,p+'.symbol',s['kind'])
        if selected:
            public_crosswalk.append({'id':id_,'table':s['table'],'index':s['symbol_index'],
                                     'raw_value':s['raw_value'],'name':s['name'],'kind':s['kind']})

    # A single physical public may also have a typed function, but two typed
    # definitions or two public IDs cannot claim one physical identity.
    for key,paths in symbol_seen.items():
        same=[path for path in paths if path.startswith('functions.')]
        pub=[path for path in paths if path.startswith('publics.')]
        if len(same)>1 or len(pub)>1:issue('DUPLICATE_PHYSICAL_SYMBOL','symbols',str(key))
    canonical=canonical_utf8(document)
    errors.sort(key=lambda e:(e['path'],e['code'],e['detail']))
    status=('REJECTED' if errors else
            'READY_WITH_HELDS' if held or any(r.get('state')=='HOLD' for r in functions) else
            'PREFLIGHT_VALID' if admitted and func_by_id else 'VALID_EMPTY_OR_PARTIAL_CATALOG')
    return {'status':status, 'schema':document.get('schema'),'profile':document.get('profile'),
            'metadata_sha256':hashlib.sha256(canonical).hexdigest(),
            'source_sha256':inv.sha256,
            'counts':{'units':len(unit_by_id),'complete_types':len(admitted),
                      'true_empty_forwards':len(forwards),'held_types':len(held),
                      'functions':len(func_by_id),'functions_bound':len(function_crosswalk),
                      'physical_publics':len(public_crosswalk),'issues':len(errors)},
            'complete_type_ids':sorted(admitted),'forward_type_ids':sorted(forwards),
            'held_type_ids':sorted(held),'function_crosswalk':sorted(function_crosswalk,key=lambda r:r['id']),
            'public_crosswalk':sorted(public_crosswalk,key=lambda r:r['id']),
            'issues':errors,'writer_available':False}
