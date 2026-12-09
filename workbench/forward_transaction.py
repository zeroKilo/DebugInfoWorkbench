"""Pass 5b: narrowly admitted same-index forward UDT completion transaction.

Reuses the unchanged Editor, Pass 4b differential and Pass 3 graph validator.
A successful operation emits a *disposable candidate only*, not a SEED or
permission for broad graph-index remapping.
"""
from pathlib import Path
import os

from . import codeview, editing
from .candidate_transaction import _sha, _HASH
from .errors import PdbError
from .candidate_lifecycle import CandidateTransaction


def publish_forward_completion(source, output, *, expected_source_sha256,
                               name, type_index, size, fields):
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if not isinstance(expected_source_sha256,str) or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('FORWARD_TRANSACTION_INVALID_PINNED_HASH')
    if source == output or output.exists() or output.is_symlink():
        raise PdbError('FORWARD_TRANSACTION_OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if not output.parent.is_dir():
        raise PdbError('FORWARD_TRANSACTION_OUTPUT_PARENT_MISSING')
    if not isinstance(name,str) or not name or '\x00' in name or len(name.encode('utf-8'))>1024:
        raise PdbError('FORWARD_TRANSACTION_INVALID_NAME')
    if type(type_index) is not int or type_index<0x1000:
        raise PdbError('FORWARD_TRANSACTION_INVALID_TARGET_INDEX')
    if type(size) is not int or not 1<=size<=65536:
        raise PdbError('FORWARD_TRANSACTION_INVALID_SIZE')
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32:
        raise PdbError('FORWARD_TRANSACTION_FIELD_BUDGET')
    safe_fields=[]
    for field in fields:
        if (not isinstance(field,editing.Field) or not isinstance(field.type,str)
                or field.type not in editing.BUILTINS or not isinstance(field.name,str)
                or not field.name or '\x00' in field.name or len(field.name.encode('utf-8'))>1024
                or type(field.offset) is not int or field.offset<0):
            raise PdbError('FORWARD_TRANSACTION_ONLY_NAMED_PRIMITIVE_SCALARS')
        width=editing.BUILTINS[field.type][1]
        if field.size not in (None,width):
            raise PdbError('FORWARD_TRANSACTION_FIELD_WIDTH_MISMATCH')
        safe_fields.append(field)
    if _sha(source)!=expected_source_sha256:
        raise PdbError('FORWARD_TRANSACTION_STALE_SOURCE_HASH')

    from .pdb import PDB
    from .types import TypeIndex
    with PDB(source) as before:
        graph,_=before.reference_graph_tpi()
        validation=before.validate_reference_graph(graph)
        if validation['source_sha256']!=expected_source_sha256:
            raise PdbError('FORWARD_TRANSACTION_UNTRUSTED_SOURCE_GRAPH')
        records=before.tpi()['records']
        old_count=len(records)
        matching=[r for r in records if r.name==name]
        if (len(matching)!=1 or matching[0].index!=type_index
                or not matching[0].forward
                or matching[0].kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE)):
            raise PdbError('FORWARD_TRANSACTION_AMBIGUOUS_OR_NONFORWARD_IDENTITY')
        old=matching[0]
        # Pass 5b does not remap references held elsewhere. A known inbound
        # reference is a distinct operation requiring reference-closure proof.
        target=next((n for n in graph.nodes if n.location.space=='tpi' and
                     n.location.type_index==type_index),None)
        if target is None:
            raise PdbError('FORWARD_TRANSACTION_MISSING_GRAPH_TARGET')
        inbound=[e for e in graph.edges if e.target_node==target.id and e.source_node!=target.id]
        if inbound:
            raise PdbError('FORWARD_TRANSACTION_UPSTREAM_DEPENDENTS_REQUIRE_CLOSURE')
        original_end=before.tpi()['end_index']

    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb5b-') as tx:
        candidate=tx.candidate
        editor=editing.Editor(source)
        new_idx=editor.complete_forward(name,size,safe_fields,allow_gaps=False)
        if (new_idx!=type_index or len(editor.replacements)!=1 or
                type_index not in editor.replacements or len(editor.appends)!=1 or
                len(editor.operations)!=1 or editor.operations[0]['action']!='complete_forward' or
                editor.direct_links or editor.public_links or editor.module_links):
            raise PdbError('FORWARD_TRANSACTION_UNEXPECTED_EDITOR_OPERATIONS')
        writer_report=editor.save(candidate)
        if not writer_report.get('passed'):
            raise PdbError('FORWARD_TRANSACTION_WRITER_REJECTED')
        with PDB(source) as before:
            diff=before.compare_candidate_forward_completion(candidate,type_index=type_index)
        if (diff['source_sha256']!=expected_source_sha256 or
                diff['appended_records']!=1 or diff['completed_type_name']!=name or
                diff['completed_type_index']!=type_index or diff['native_size_declared']!=size or
                diff['source_tpi_records']!=old_count or diff['candidate_tpi_records']!=old_count+1):
            raise PdbError('FORWARD_TRANSACTION_DIFFERENTIAL_INCONSISTENT')
        with PDB(candidate) as after:
            candidate_graph,_=after.reference_graph_tpi()
            readback=after.validate_reference_graph(candidate_graph)
            final=after.type_find(name)
            if len(final)!=1 or final[0].index!=type_index or final[0].forward or final[0].kind!=old.kind:
                raise PdbError('FORWARD_TRANSACTION_TARGET_NOT_PRESERVED')
            complete=final[0]
            if complete.field_list!=original_end:
                raise PdbError('FORWARD_TRANSACTION_FIELDLIST_INDEX_NOT_APPENDED')
            members,parsed=TypeIndex.from_pdb(after).members(complete, allow_nested=False)
            if not parsed or len(members)!=len(safe_fields):
                raise PdbError('FORWARD_TRANSACTION_FIELDS_NOT_COMPLETE')
            expected=[(f.name,editing.BUILTINS[f.type][0],f.offset) for f in safe_fields]
            observed=[(m.name,m.type_index,m.offset) for m in members]
            if observed!=expected or any(m.kind!=codeview.LF_MEMBER for m in members):
                raise PdbError('FORWARD_TRANSACTION_FIELD_READBACK_MISMATCH')
            if readback['source_sha256']!=diff['candidate_sha256']:
                raise PdbError('FORWARD_TRANSACTION_CANDIDATE_GRAPH_CHANGED')
        tx.publish(diff['candidate_sha256'], changed_error='FORWARD_TRANSACTION_CONCURRENT_CONTENT_CHANGE', hash_function=_sha)
        return {'status':'validated_candidate_published',
                'scope':'SINGLE_PRIMITIVE_SAME_INDEX_UDT_FORWARD_COMPLETION',
                'source_sha256':expected_source_sha256,
                'candidate_sha256':diff['candidate_sha256'],
                'completed_type_index':type_index,'completed_type_name':name,
                'source_type_records':old_count,'candidate_type_records':old_count+1,
                'appended_type_records':1,
                'changed_logical_streams':diff['changed_logical_streams'],
                'source_graph_checked':True,'candidate_graph_checked':True,
                'independent_forward_differential_passed':True,
                'atomic_no_overwrite_publication':True,
                'full_graph_write_authorized':False,'seed_promotion_authorized':False,
                'explicit_holds':['NO_GENERAL_GRAPH_SERIALIZER',
                  'NATIVE_LAYOUT_REQUIRES_EXTERNAL_ABI_AND_SOURCE_EVIDENCE',
                  'INBOUND_DEPENDENTS_NOT_SUPPORTED',
                  'NO_IPI_DBI_GSI_PSI_OR_LINE_SUBSTREAM_REBUILD',
                  'NO_AUTOMATIC_SEED_OR_IDA_PROMOTION']}
