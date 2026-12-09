"""Pass 5c: bounded same-index LF_ENUM forward-completion transaction.

Uses the established candidate writer and independent Pass 4c differential.
A successful operation emits a disposable candidate only. Native/source/ABI
semantics and general graph mutation remain outside this byte-level contract.
"""
from pathlib import Path
import os

from . import codeview, editing, enum_diagnostics
from .candidate_transaction import _sha, _HASH
from .errors import PdbError
from .candidate_lifecycle import CandidateTransaction


def publish_enum_forward_completion(source, output, *, expected_source_sha256,
                                    name, type_index, enumerators, underlying, evidence):
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if not isinstance(expected_source_sha256,str) or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('ENUM_TRANSACTION_INVALID_PINNED_HASH')
    if source==output or output.exists() or output.is_symlink():
        raise PdbError('ENUM_TRANSACTION_OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if not output.parent.is_dir():
        raise PdbError('ENUM_TRANSACTION_OUTPUT_PARENT_MISSING')
    if not isinstance(name,str) or not name or '\0' in name or len(name.encode('utf-8'))>1024:
        raise PdbError('ENUM_TRANSACTION_INVALID_NAME')
    if type(type_index) is not int or type_index<0x1000:
        raise PdbError('ENUM_TRANSACTION_INVALID_TARGET_INDEX')
    if not isinstance(enumerators,(tuple,list)) or not 1<=len(enumerators)<=32:
        raise PdbError('ENUM_TRANSACTION_ENUMERATOR_BUDGET')
    expected=[];seen=set()
    for pair in enumerators:
        if not isinstance(pair,(tuple,list)) or len(pair)!=2:
            raise PdbError('ENUM_TRANSACTION_INVALID_ENUMERATOR')
        label,value=pair
        if (not isinstance(label,str) or not label or '\0' in label or
                len(label.encode('utf-8'))>1024 or label in seen or type(value) is not int):
            raise PdbError('ENUM_TRANSACTION_INVALID_ENUMERATOR')
        seen.add(label);expected.append((label,value))
    if (not isinstance(underlying,str) or underlying not in editing.BUILTINS or
            underlying not in {'int8','uint8','int16','uint16','int32','uint32',
                               'int64','uint64','char','cv_char','cv_uchar',
                               'cv_short','cv_ushort','cv_long','cv_ulong',
                               'cv_quad','cv_uquad'}):
        raise PdbError('ENUM_TRANSACTION_INVALID_UNDERLYING')
    if not isinstance(evidence,dict) or not {'source','enumerators'}<=set(evidence):
        raise PdbError('ENUM_TRANSACTION_MISSING_EVIDENCE')
    if any(not isinstance(evidence[k],str) or not evidence[k].strip() or
           len(evidence[k].encode('utf-8'))>2048 for k in ('source','enumerators')):
        raise PdbError('ENUM_TRANSACTION_MISSING_EVIDENCE')
    # Explicit external references are retained as evidence, not certified here.
    safe_evidence={'source':evidence['source'],'enumerators':evidence['enumerators']}
    if _sha(source)!=expected_source_sha256:
        raise PdbError('ENUM_TRANSACTION_STALE_SOURCE_HASH')

    from .pdb import PDB
    with PDB(source) as before:
        graph,_=before.reference_graph_tpi()
        source_validation=before.validate_reference_graph(graph)
        if source_validation['source_sha256']!=expected_source_sha256:
            raise PdbError('ENUM_TRANSACTION_SOURCE_GRAPH_CHANGED')
        records=before.tpi()['records']
        old_count=len(records);old_end=before.tpi()['end_index']
        matches=[r for r in records if r.name==name]
        if (len(matches)!=1 or matches[0].index!=type_index or
                matches[0].kind!=codeview.LF_ENUM or not matches[0].forward):
            raise PdbError('ENUM_TRANSACTION_AMBIGUOUS_OR_NONFORWARD_IDENTITY')
        prior=enum_diagnostics.decode_enum_header(matches[0])
        if (prior['properties'] not in (0x80,0x280) or prior['count']!=0 or
                prior['field_list']!=0):
            raise PdbError('ENUM_TRANSACTION_UNSUPPORTED_OR_UNMATCHED_FORWARD')
        if prior['underlying']!=editing.BUILTINS[underlying][0]:
            raise PdbError('ENUM_TRANSACTION_UNDERLYING_MISMATCH')
        target=next((n for n in graph.nodes if n.location.space=='tpi' and
                     n.location.type_index==type_index),None)
        if target is None:
            raise PdbError('ENUM_TRANSACTION_GRAPH_TARGET_MISSING')
        # Unlike Pass 5b, stable enum type index+underlying permits existing
        # (unchanged) owner reference records; semantics/ABI remain held.
        inbound_count=sum(e.target_node==target.id and e.source_node!=target.id
                          for e in graph.edges)
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb5c-') as tx:
        candidate=tx.candidate
        editor=editing.Editor(source)
        new_index=editor.complete_enum_forward(name,expected,underlying,safe_evidence)
        if (new_index!=type_index or len(editor.replacements)!=1 or
                type_index not in editor.replacements or len(editor.appends)!=1 or
                len(editor.operations)!=1 or
                editor.operations[0]['action']!='complete_enum_forward' or
                editor.direct_links or editor.public_links or editor.module_links):
            raise PdbError('ENUM_TRANSACTION_UNEXPECTED_EDITOR_OPERATIONS')
        written=editor.save(candidate)
        if not written.get('passed'):
            raise PdbError('ENUM_TRANSACTION_WRITER_REJECTED')
        with PDB(source) as before:
            diff=before.compare_candidate_enum_forward_completion(candidate,
                             type_index=type_index,enumerators=expected)
        if (diff['source_sha256']!=expected_source_sha256 or
                diff['completed_type_index']!=type_index or
                diff['enum_name']!=name or
                diff['underlying_type_index']!=prior['underlying'] or
                diff['field_list_type_index']!=old_end or
                diff['enumerator_count']!=len(expected) or
                diff['source_type_count']!=old_count or
                diff['candidate_type_count']!=old_count+1):
            raise PdbError('ENUM_TRANSACTION_DIFFERENTIAL_INCONSISTENT')
        with PDB(candidate) as after:
            candidate_graph,_=after.reference_graph_tpi()
            verified=after.validate_reference_graph(candidate_graph)
            new_records=after.tpi()['records']
            found=[r for r in new_records if r.name==name]
            if len(found)!=1 or found[0].index!=type_index or found[0].kind!=codeview.LF_ENUM:
                raise PdbError('ENUM_TRANSACTION_CANDIDATE_IDENTITY_CHANGED')
            final=enum_diagnostics.decode_enum_header(found[0])
            if (final['forward'] or final['count']!=len(expected) or
                    final['properties']!=(prior['properties']&~0x80) or
                    final['underlying']!=prior['underlying'] or
                    final['field_list']!=old_end or
                    final['unique_name']!=prior['unique_name']):
                raise PdbError('ENUM_TRANSACTION_ENUM_HEADER_READBACK_MISMATCH')
            field=next((r for r in new_records if r.index==old_end),None)
            if field is None or field.kind!=editing.LF_FIELDLIST:
                raise PdbError('ENUM_TRANSACTION_FIELDLIST_NOT_APPENDED')
            entries,ok=codeview.parse_fieldlist(field.payload)
            if (not ok or len(entries)!=len(expected) or
                    any(x.kind!=editing.LF_ENUMERATE for x in entries) or
                    [(x.name,x.offset) for x in entries]!=expected):
                raise PdbError('ENUM_TRANSACTION_ENUMERATOR_READBACK_MISMATCH')
            if verified['source_sha256']!=diff['candidate_sha256']:
                raise PdbError('ENUM_TRANSACTION_CANDIDATE_GRAPH_CHANGED')
        tx.publish(diff['candidate_sha256'], changed_error='ENUM_TRANSACTION_CONCURRENT_CONTENT_CHANGE', hash_function=_sha)
        return {'status':'validated_candidate_published',
                'scope':'ONE_SAME_INDEX_ENUM_FORWARD_COMPLETION',
                'source_sha256':expected_source_sha256,
                'candidate_sha256':diff['candidate_sha256'],
                'completed_type_index':type_index,'completed_type_name':name,
                'underlying_type_index':prior['underlying'],
                'original_unique_name':prior['unique_name'],
                'enumerator_count':len(expected),'inbound_type_references_preserved':inbound_count,
                'source_type_records':old_count,'candidate_type_records':old_count+1,
                'appended_type_records':1,'changed_logical_streams':diff['changed_logical_streams'],
                'source_graph_checked':True,'candidate_graph_checked':True,
                'independent_enum_differential_passed':True,
                'atomic_no_overwrite_publication':True,
                'full_graph_write_authorized':False,'seed_promotion_authorized':False,
                'explicit_holds':['NO_GENERAL_GRAPH_SERIALIZER',
                   'ENUM_NATIVE_SEMANTICS_REQUIRE_INDEPENDENT_SOURCE_EVIDENCE',
                   'INBOUND_OWNER_NATIVE_ABI_NOT_CERTIFIED',
                   'UNKNOWN_OR_REPAIRED_UNDERLYING_TYPES_NOT_SUPPORTED',
                   'NO_IPI_DBI_GSI_PSI_OR_C13_REBUILD',
                   'NO_AUTOMATIC_SEED_OR_IDA_PROMOTION']}
