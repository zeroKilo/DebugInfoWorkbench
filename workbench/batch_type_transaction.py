"""Experimental append-only batch for mutually dependent complete native UDTs.

No relocation or existing type replacements. The source is pinned by SHA-256;
all original logical streams except TPI and its existing indexed-hash stream
are preserved. Scalar primitive members, x64 pointers, acyclic by-value batch embeddings,
fixed-size arrays of these element families, integral bitfield storage,
and independently evidenced new integral enumerations are admitted. Pointers may be cyclic; embedded by-value arrays and members
must be acyclic. No existing PDB types are modified.

The caller supplies independently sourced declarations and evidence. This
service validates the shape/bytes of the *candidate*, never certifies the
original C++ source or an IDA import.
"""
import os
import tempfile
from pathlib import Path
from .errors import PdbError
from .candidate_transaction import _sha, _HASH
from .editing import Editor, Field, BitField, Base, BUILTINS, native_access_bits
from .batch_type_differential import compare_dependency_batch

MAX_STRUCTS=16
MAX_FIELDS=32
MAX_ARRAY_ELEMENTS=4096
MAX_ENUMS=16
MAX_ENUMERATORS=64
ENUM_UNDERLYING={name:pair for name,pair in BUILTINS.items() if name in
    ("int8","uint8","int16","uint16","int32","uint32","int64","uint64")}


def canonical_enums(enums):
    """Source-evidenced new enumeration declarations; never infer enum identities."""
    if type(enums) not in (tuple,list) or len(enums)>MAX_ENUMS:
        _fail("ENUM_COUNT_BUDGET")
    result=[];names=set()
    for raw in enums:
        if type(raw) is not dict or set(raw)!={"name","underlying","values","evidence"}:
            _fail("INVALID_ENUM_DECLARATION")
        name=_name(raw["name"])
        if name in names or name in BUILTINS:_fail("DUPLICATE_OR_BUILTIN_ENUM_NAME")
        names.add(name)
        underlying=raw["underlying"]
        if type(underlying) is not str or underlying not in ENUM_UNDERLYING:
            _fail("UNSUPPORTED_ENUM_UNDERLYING")
        values=raw["values"]
        if type(values) not in (tuple,list) or not 1<=len(values)<=MAX_ENUMERATORS:
            _fail("ENUMERATOR_COUNT_BUDGET")
        enumerators=[]; labels=set(); width=ENUM_UNDERLYING[underlying][1]*8
        signed=underlying.startswith("int")
        lower=-(1<<(width-1)) if signed else 0
        upper=(1<<(width-1))-1 if signed else (1<<width)-1
        for value in values:
            if type(value) not in (tuple,list) or len(value)!=2:
                _fail("INVALID_ENUMERATOR_DECLARATION")
            label=_name(value[0]); number=value[1]
            if label in labels or type(number) is not int or not lower<=number<=upper:
                _fail("DUPLICATED_OR_OUT_OF_RANGE_ENUMERATOR")
            labels.add(label);enumerators.append((label,number))
        result.append((name,underlying,tuple(enumerators),_evidence(raw["evidence"])))
    return tuple(sorted(result,key=lambda x:x[0]))


def _fail(code):
    raise PdbError('DEPENDENCY_BATCH_'+code)


def _name(value):
    if type(value) is not str or not value or '\0' in value or len(value.encode('utf-8'))>256:
        _fail('INVALID_NAME')
    return value


def _evidence(v):
    if not isinstance(v,(tuple,list)) or not 1<=len(v)<=8 or any(
        type(x) is not str or not x.strip() or len(x.encode('utf-8'))>2048 for x in v):
        _fail('EXTERNAL_LAYOUT_EVIDENCE_REQUIRED')
    return tuple(v)


def _element(raw):
    """Validate one array element without silently converting references."""
    if type(raw) is str:
        if raw not in BUILTINS:_fail('UNSUPPORTED_ARRAY_ELEMENT_PRIMITIVE')
        return ('primitive',raw)
    if type(raw) is dict and len(raw)==1:
        mode,target=next(iter(raw.items()))
        if mode=='source_by_value':
            if type(target) is not int or not 0x1000<=target<=0xffffffff:
                _fail('INVALID_EXISTING_SOURCE_INDEX')
            return (mode,target)
        if mode not in ('pointer_to','by_value','enum') or type(target) is not str:
            _fail('UNSUPPORTED_ARRAY_ELEMENT_REFERENCE')
        return (mode,_name(target))
    _fail('INVALID_ARRAY_ELEMENT')


def _declaration(raw):
    if type(raw) is str:
        if raw not in BUILTINS:_fail('UNSUPPORTED_PRIMITIVE_TYPE')
        return ('primitive',raw)
    if type(raw) is not dict or len(raw)!=1:
        _fail('UNSUPPORTED_FIELD_TYPE')
    mode,target=next(iter(raw.items()))
    if mode=='source_by_value':
        if type(target) is not int or not 0x1000<=target<=0xffffffff:
            _fail('INVALID_EXISTING_SOURCE_INDEX')
        return (mode,target)
    if mode in ('pointer_to','by_value','enum'):
        if type(target) is not str:_fail('UNSUPPORTED_FIELD_REFERENCE')
        return (mode,_name(target))
    if mode=='array_of':
        if type(target) is not dict or set(target)!={'element','count'}:
            _fail('INVALID_ARRAY_DECLARATION')
        count=target['count']
        if type(count) is not int or not 1<=count<=MAX_ARRAY_ELEMENTS:
            _fail('ARRAY_ELEMENT_BUDGET')
        return ('array',(_element(target['element']),count))
    if mode=='bitfield':
        if type(target) is not dict or set(target)!={'underlying','length','position'}:
            _fail('INVALID_BITFIELD_DECLARATION')
        primitive=target['underlying']
        if type(primitive) is not str or primitive not in BUILTINS or not primitive.startswith(('int','uint')):
            _fail('UNSUPPORTED_BITFIELD_STORAGE')
        length=target['length'];position=target['position']
        width=BUILTINS[primitive][1]
        if type(length) is not int or type(position) is not int or not 1<=length<=width*8 or not 0<=position<=width*8-length:
            _fail('INVALID_BITFIELD_GEOMETRY')
        return ('bitfield',(primitive,length,position))
    _fail('UNSUPPORTED_FIELD_TYPE')


def _references(declaration):
    mode,target=declaration
    if mode in ('pointer_to','by_value','enum','source_by_value'):
        yield mode,target
    elif mode=='array':
        yield target[0]


def canonical_specs(structures, enums=()):
    """Validated, canonical immutable declarations (independent of request order)."""
    if not isinstance(structures,(list,tuple)) or not 2<=len(structures)<=MAX_STRUCTS:
        _fail('STRUCTURE_COUNT_BUDGET')
    defined_enums=canonical_enums(enums)
    enum_names={x[0] for x in defined_enums}
    result=[];names=set()
    for raw in structures:
        if type(raw) is not dict or set(raw) not in ({'name','kind','size','fields','evidence'},
                                                    {'name','kind','size','fields','bases','evidence'}):
            _fail('INVALID_STRUCTURE_DECLARATION')
        name=_name(raw['name'])
        if name in BUILTINS or name in names or name in enum_names:
            _fail('DUPLICATE_OR_BUILTIN_NAME')
        names.add(name)
        kind=raw['kind']
        if type(kind) is not str or kind not in ('struct','class','union'):
            _fail('ONLY_STRUCT_CLASS_UNION_ADMITTED')
        size=raw['size']
        if type(size) is not int or not 1<=size<=65536:
            _fail('INVALID_COMPLETE_STRUCTURE_SIZE')
        ev=_evidence(raw['evidence'])
        fs=raw['fields']
        if not isinstance(fs,(tuple,list)) or not 1<=len(fs)<=MAX_FIELDS:
            _fail('MEMBER_COUNT_BUDGET')
        fields=[];seen=set()
        for f in fs:
            if type(f) is not dict or not {'name','type','offset'}<=set(f) or set(f)-{'name','type','offset','access'}:
                _fail('INVALID_FIELD_DECLARATION')
            native_access_bits(f.get('access','public'))
            label=_name(f['name']);off=f['offset']
            if label in seen or type(off) is not int or not 0<=off<size:
                _fail('INVALID_OR_DUPLICATED_FIELD')
            seen.add(label)
            fields.append((label,off,_declaration(f['type'])))
        raw_bases=raw.get('bases',())
        if type(raw_bases) not in (list,tuple) or len(raw_bases)>8:
            _fail('BASE_COUNT_BUDGET')
        if kind=='union' and raw_bases:_fail('UNION_WITH_BASES_UNSUPPORTED')
        bases=[];base_names=set()
        for base in raw_bases:
            if type(base) is not dict or not {'type','offset'}<=set(base) or set(base)-{'type','offset','access'}:
                _fail('INVALID_BASE_DECLARATION')
            native_access_bits(base.get('access','public'))
            base_type=_declaration(base['type'])
            if base_type[0] not in ('by_value','source_by_value'):
                _fail('BASE_MUST_BE_COMPLETE_UDT')
            off=base['offset']
            if type(off) is not int or off<0 or off>=size:
                _fail('INVALID_BASE_OFFSET')
            if base_type in base_names:_fail('DUPLICATE_BASE_TYPE')
            base_names.add(base_type); bases.append((off,base_type))
        bases=tuple(sorted(bases,key=lambda b:(b[0],str(b[1]))))
        if kind=='union' and any(f[1]!=0 or f[2][0]=='bitfield' for f in fields):
            _fail('UNION_ONLY_ZERO_OFFSET_ORDINARY_ARMS')
        result.append((name,kind,size,tuple(sorted(fields,key=lambda f:(f[1],f[0]))),ev,bases))
    result.sort(key=lambda s:s[0])
    for s in result:
        for mode,target in _spec_references(s):
                if mode=='enum':
                    if target not in enum_names:_fail('ENUM_REFERENCE_NOT_IN_BATCH')
                elif mode=='source_by_value':
                    continue  # Exact original source index is validated against pinned raw records.
                elif mode!='primitive' and target not in names:
                    _fail('REFERENCE_NOT_IN_BATCH')
        for _,(mode,target) in s[5]:
            if mode=='by_value' and next(x for x in result if x[0]==target)[1]=='union':
                _fail('UNION_CANNOT_BE_BASE')
    return tuple(result)


def _canonical_access_matrix(structures):
    """Access sidecar keyed by canonical UDT/member/base identity.

    The historical six-element canonical_specs layout is intentionally retained.
    Access is part of the original pinned request and checked independently
    against saved candidate bytes, never dropped or treated as inferred.
    """
    result = {}
    for spec in structures:
        result[spec['name']] = {
            'fields': {f['name']: f.get('access', 'public') for f in spec['fields']},
            'bases': {(next(iter(b['type'].items()))): b.get('access', 'public')
                      for b in spec.get('bases', ())},
        }
    return result

def _spec_references(spec):
    for _,_,decl in spec[3]:
        yield from _references(decl)
    for _,decl in spec[5]:
        yield decl


def _order_for_by_value(specs):
    pending={s[0]:s for s in specs}
    order=[];done=set()
    while pending:
        eligible=sorted(name for name,s in pending.items() if all(
            mode!='by_value' or target in done
            for mode,target in _spec_references(s)))
        if not eligible:_fail('BY_VALUE_DEPENDENCY_CYCLE')
        name=eligible[0];order.append(name);done.add(name);del pending[name]
    return order


def publish_dependency_batch(source,output,*,expected_source_sha256,structures,enums=(),
                             allow_transitive_source_udts=False,source_forward_mappings=None,
                             source_layout_witnesses=None,allow_source_tail_padding=False):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_SHA256_PIN')
    if type(allow_transitive_source_udts) is not bool or type(allow_source_tail_padding) is not bool:
        _fail('TRANSITIVE_OPTIONS_INVALID')
    if not allow_transitive_source_udts and (source_forward_mappings or source_layout_witnesses or allow_source_tail_padding):
        _fail('TRANSITIVE_ADMISSION_MUST_BE_OPTED_IN')
    specs=canonical_specs(structures,enums)
    access_matrix=_canonical_access_matrix(structures)
    enum_specs=canonical_enums(enums)
    enum_sizes={name:BUILTINS[underlying][1] for name,underlying,_,_ in enum_specs}
    order=_order_for_by_value(specs)
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('DESTINATION_MUST_BE_ABSENT_AND_DISTINCT')
    if _sha(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    from .typed_source_differential import inspect_source_udt
    source_udts={}
    source_indices=sorted({target for s in specs
                           for mode,target in _spec_references(s) if mode=='source_by_value'})
    with PDB(source) as src:
        graph,_=src.reference_graph_tpi()
        if src.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_VALIDATION_FAILED')
        originals=src.tpi()
        for source_index in source_indices:
            if source_index>=originals['end_index']:
                _fail('SOURCE_REFERENCE_MISSING_OR_FUTURE')
            try:
                source_udts[source_index]=(inspect_source_udt(originals['records'],source_index)
                    if not allow_transitive_source_udts else
                    __import__('workbench.transitive_source_layout',fromlist=['inspect_source_udt_closure']).inspect_source_udt_closure(
                        originals['records'],source_index,forward_mappings=source_forward_mappings,
                        layout_witnesses=source_layout_witnesses,
                        allow_tail_padding=allow_source_tail_padding))
            except PdbError as exc:
                _fail('EXISTING_UDT_NOT_SUPPORTED:'+str(exc))
    editor=Editor(source)
    first=editor.next_index
    specmap={s[0]:s for s in specs}
    indices={}
    enum_indices={}
    for name,underlying,values,_ in enum_specs:
        enum_indices[name]=editor.add_enum(name,values,underlying=underlying)
    for name,kind,_,_,_,_ in specs:
        indices[name]=editor.add_forward(name,kind=kind)
    targets=sorted({target for s in specs for mode,target in _spec_references(s) if mode=='pointer_to'})
    pointers={name:editor.add_pointer(indices[name]) for name in targets}
    arrays={}
    bitfield_count=0
    for name in order:
        _,kind,size,raw_fields,_,raw_bases=specmap[name]
        fields=[]
        bases=[]
        for off,(base_mode,base_target) in raw_bases:
            resolved=base_target if base_mode=='source_by_value' else indices[base_target]
            if base_mode=='by_value' and specmap[base_target][1]=='union':
                _fail('UNION_CANNOT_BE_BASE')
            bases.append(Base(resolved,off,access=access_matrix[name]['bases'][(base_mode,base_target)]))
        for label,off,(mode,target) in raw_fields:
            if mode=='bitfield':
                primitive,length,position=target
                fields.append(BitField(label,primitive,off,length,position,access=access_matrix[name]['fields'][label]))
                bitfield_count+=1
                continue
            if mode=='array':
                (element_mode,element_target),count=target
                element=(element_target if element_mode=='primitive' else
                         pointers[element_target] if element_mode=='pointer_to' else
                         enum_indices[element_target] if element_mode=='enum' else
                         element_target if element_mode=='source_by_value' else indices[element_target])
                array_idx=editor.add_array(element,count)
                arrays[(name,label)]=array_idx
                datatype=array_idx
            else:
                datatype=(target if mode=='primitive' else pointers[target] if mode=='pointer_to' else
                      enum_indices[target] if mode=='enum' else target if mode=='source_by_value' else indices[target])
            fields.append(Field(label,datatype,off,access=access_matrix[name]['fields'][label]))
        if editor.complete_forward(name,size,fields,bases=bases,allow_gaps=False)!=indices[name]:
            _fail('FORWARD_INDEX_CHANGED')
    if editor.replacements or editor.direct_links or editor.public_links or editor.module_links:
        _fail('UNEXPECTED_NON_APPEND_OPERATION')
    expected_count=2*len(specs)+2*len(enum_specs)+len(pointers)+len(arrays)+bitfield_count
    if len(editor.appends)!=expected_count or sorted(indices.values())!=list(range(first+2*len(enum_specs),first+2*len(enum_specs)+len(specs))):
        _fail('UNEXPECTED_GRAPH_ALLOCATION')
    fd,tmp=tempfile.mkstemp(prefix='.wb-batchtype-',suffix='.pdb',dir=output.parent)
    os.close(fd)
    candidate=Path(tmp)
    candidate.unlink()
    try:
        report=editor.save(candidate)
        if report.get('passed') is not True:
            _fail('CANDIDATE_EDITOR_VALIDATION_FAILED')
        proof=compare_dependency_batch(source,candidate,structures=structures,
            expected_indices=indices,expected_pointers=pointers,enums=enums,expected_enums=enum_indices,
            expected_source_udts=source_udts,
            allow_transitive_source_udts=allow_transitive_source_udts,
            source_forward_mappings=source_forward_mappings,source_layout_witnesses=source_layout_witnesses,
            allow_source_tail_padding=allow_source_tail_padding)
        if proof['source_sha256']!=expected_source_sha256 or proof['appended_records']!=expected_count:
            _fail('INDEPENDENT_DIFFERENTIAL_FAILED')
        with PDB(candidate) as check:
            graph,_=check.reference_graph_tpi()
            if check.validate_reference_graph(graph)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_VALIDATION_FAILED')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=proof['candidate_sha256']:
            _fail('CONCURRENT_SOURCE_OR_CANDIDATE_CHANGE')
        os.link(candidate,output)
        return dict(status='validated_candidate_published',
            operation='EXPERIMENTAL_APPEND_ONLY_DEPENDENT_UDT_BATCH',
            source_sha256=expected_source_sha256,candidate_sha256=proof['candidate_sha256'],
            new_type_indices=dict(sorted(indices.items())),
            enum_type_indices=dict(sorted(enum_indices.items())),enumeration_records=len(enum_specs),
            pointer_type_indices=dict(sorted(pointers.items())),
            array_type_indices={name+'::'+field:idx for (name,field),idx in sorted(arrays.items())},
            bitfield_records=bitfield_count,
            existing_source_type_indices=source_indices,
            source_type_provenance=[source_udts[index] for index in source_indices],
            transitive_source_admission=allow_transitive_source_udts,
            appended_type_records=expected_count,
            changed_logical_streams=proof['changed_logical_streams'],
            independent_differential_verified=True,source_and_candidate_graph_verified=True,
            historical_type_records_and_all_other_streams_preserved=True,
            atomic_no_overwrite_publication=True,
            native_abi_certified=False,full_graph_write_authorized=False,
            seed_promotion_authorized=False,stable_release_approved=False,
            explicit_holds=['NO_EXISTING_TYPE_REPLACEMENT_OR_TPI_IPI_RELOCATION',
                'NO_GENERAL_FIELDLIST_OR_VIRTUAL_INHERITANCE_WRITER',
                'NO_VIRTUAL_INHERITANCE_OR_COMPLEX_UNION_BITFIELD_BATCH',
                'EXISTING_SOURCE_UDT_ADVANCED_LAYOUTS_REQUIRE_EXPLICIT_TRANSITIVE_OPT_IN',
                'NO_ENUM_BITFIELD_STORAGE_OR_EXISTING_ENUM_TYPE_REPLACEMENT',
                'NATIVE_LAYOUT_SEMANTICS_REQUIRE_EXTERNAL_EVIDENCE',
                'NO_GSI_PSI_DBI_IPI_OR_C13_REBUILD'])
    finally:
        candidate.unlink(missing_ok=True)
