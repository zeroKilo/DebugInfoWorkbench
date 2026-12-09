"""EXPERIMENTAL source-pinned append-only LF_STRUCTURE with existing UDT fields.

Phase A WBCR-1 support: exact-index existing complete, plain scalar-member
LF_STRUCTURE/LF_CLASS used *by value* in one new 1..32-field, gap-free struct.
No name-based lookup, source index remap, existing type edits, or ABI claims.
"""
import os
import tempfile
from pathlib import Path

from .candidate_transaction import _sha,_HASH
from .editing import Editor,Field,BUILTINS
from .errors import PdbError
from .typed_source_differential import inspect_source_udt,compare_typed_source_append


def _fail(code):
    raise PdbError('TYPED_SOURCE_APPEND_'+code)


def _evidence(evidence):
    if type(evidence) is not dict or set(evidence)!={'declaration','layout'} or any(
            type(value) is not str or not value.strip() or len(value.encode('utf-8'))>2048
            for value in evidence.values()):
        _fail('EXTERNAL_DECLARATION_AND_LAYOUT_EVIDENCE_REQUIRED')
    return {key:evidence[key] for key in sorted(evidence)}


def publish_typed_source_append(source,output,*,expected_source_sha256,name,size,fields,evidence):
    """Publish a fully verified disposable candidate; failures cannot overwrite output."""
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_HASH_PIN')
    evidence=_evidence(evidence)
    if type(name) is not str or not name or '\0' in name or len(name.encode('utf-8'))>256:
        _fail('INVALID_NEW_STRUCTURE_NAME')
    if type(size) is not int or not 1<=size<=65536:
        _fail('INVALID_NEW_STRUCTURE_SIZE')
    if type(fields) not in (list,tuple) or not 1<=len(fields)<=32:
        _fail('FIELD_COUNT_BUDGET')
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('DESTINATION_MUST_BE_ABSENT_AND_DISTINCT')
    if _sha(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    with PDB(source) as p:
        graph,_=p.reference_graph_tpi()
        if p.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_VALIDATION_FAILED')
        tpi=p.tpi()
        declared_index=tpi['end_index']
        if any(r.name==name for r in tpi['records']):
            _fail('NEW_TYPE_NAME_ALREADY_EXISTS')
        actual_source_udts={}
        safe=[];spans=[];names=set()
        for f in fields:
            if type(f) is not Field or type(f.name) is not str or not f.name or '\0' in f.name or f.name in names:
                _fail('INVALID_OR_DUPLICATE_MEMBER_NAME')
            names.add(f.name)
            if type(f.offset) is not int or f.offset<0:
                _fail('INVALID_MEMBER_OFFSET')
            if type(f.type) is str and f.type in BUILTINS:
                width=BUILTINS[f.type][1]
            elif type(f.type) is int and f.type>=0x1000:
                if f.type>=declared_index:
                    _fail('SOURCE_REFERENCE_MISSING_OR_FUTURE')
                try:
                    meta=inspect_source_udt(tpi['records'],f.type)
                except PdbError as exc:
                    _fail('EXISTING_UDT_NOT_SUPPORTED:'+str(exc))
                actual_source_udts[f.type]=meta
                width=meta['size']
            else:
                _fail('UNSUPPORTED_FIELD_TYPE')
            if f.size is not None and (type(f.size) is not int or f.size!=width):
                _fail('DECLARED_MEMBER_WIDTH_MISMATCH')
            if f.offset+width>size:
                _fail('FIELD_OUT_OF_BOUNDS')
            spans.append((f.offset,f.offset+width))
            safe.append(f)
        if not actual_source_udts:
            _fail('REQUIRES_EXISTING_COMPLETE_UDT_FIELD')
        cursor=0
        for start,end in sorted(spans):
            if start!=cursor:
                _fail('FIELD_GAP_OR_OVERLAP')
            cursor=end
        if cursor!=size:
            _fail('STRUCTURE_LAYOUT_NOT_COMPLETE')
    fd,temp=tempfile.mkstemp(prefix='.wb-typedsource-',suffix='.pdb',dir=output.parent)
    os.close(fd)
    candidate=Path(temp)
    candidate.unlink()
    try:
        editor=Editor(source)
        if editor.next_index!=declared_index:
            _fail('SOURCE_CHANGED_BEFORE_EDITOR')
        result=editor.add_structure(name,size,safe,kind='struct',allow_gaps=False)
        if result!=declared_index+1 or len(editor.appends)!=2 or editor.replacements or editor.direct_links or editor.module_links or editor.public_links:
            _fail('EDITOR_NOT_EXACT_TWO_RECORD_APPEND')
        report=editor.save(candidate)
        if report.get('passed') is not True:
            _fail('CANDIDATE_EDITOR_VALIDATION_FAILED')
        proof=compare_typed_source_append(source,candidate,name=name,size=size,
            fields=safe,expected_new_index=result,expected_source_udts=actual_source_udts)
        if proof['source_sha256']!=expected_source_sha256 or proof['appended_type_records']!=2:
            _fail('INDEPENDENT_DIFFERENTIAL_FAILED')
        with PDB(candidate) as p:
            graph,_=p.reference_graph_tpi()
            if p.validate_reference_graph(graph)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_VALIDATION_FAILED')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=proof['candidate_sha256']:
            _fail('SOURCE_OR_CANDIDATE_CHANGED_DURING_VERIFICATION')
        os.link(candidate,output)
        return {'status':'validated_candidate_published',
            'operation':'EXPERIMENTAL_EXISTING_COMPLETE_UDT_APPEND',
            'source_sha256':expected_source_sha256,
            'candidate_sha256':proof['candidate_sha256'],
            'new_type_index':result,'new_type_name':name,
            'source_type_indices':sorted(actual_source_udts),
            'source_type_provenance':[actual_source_udts[k] for k in sorted(actual_source_udts)],
            'external_evidence':evidence,
            'appended_type_records':2,
            'changed_logical_streams':proof['changed_logical_streams'],
            'independent_raw_type_and_layout_differential_passed':True,
            'source_and_candidate_graphs_verified':True,
            'source_original_records_and_other_streams_preserved':True,
            'atomic_no_overwrite_publication':True,
            'read_only':False,'candidate_emitted':True,'source_layout_supported':True,
            'native_abi_certified':False,'external_importer_tested':False,
            'seed_promotion_authorized':False,
            'explicit_holds':['ONLY_ONE_APPEND_ONLY_STRUCT','SOURCE_UDT_MUST_HAVE_GAP_FREE_SCALAR_MEMBERS',
                'NO_SOURCE_FORWARD_BY_VALUE','NO_SOURCE_UDT_REPLACEMENT_OR_RELOCATION',
                'NO_GSI_PSI_DBI_IPI_OR_C13_REWRITE','NO_NATIVE_ABI_OR_EXTERNAL_IMPORT_CERTIFICATION']}
    finally:
        candidate.unlink(missing_ok=True)
