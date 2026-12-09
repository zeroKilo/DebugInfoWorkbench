"""Pass 5d: pinned, atomic, direct S_[GL]PROC32 primitive signature candidate.

This is one bounded existing symbol's zero type-index slot, NOT an ABI
certificate or a general cross-module S_PROCREF association writer.
"""
from pathlib import Path
import os

from . import editing, procedures
from .candidate_transaction import _sha, _HASH
from .errors import PdbError
from .candidate_lifecycle import CandidateTransaction

_SUPPORTED=set(editing.BUILTINS)


def publish_direct_procedure_type_patch(source, output, *, expected_source_sha256,
                                        name, section, offset, return_type,
                                        parameters=(), evidence=()):
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if not isinstance(expected_source_sha256,str) or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('DIRECT_TRANSACTION_INVALID_PINNED_HASH')
    if source==output or output.exists() or output.is_symlink():
        raise PdbError('DIRECT_TRANSACTION_OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if not output.parent.is_dir():
        raise PdbError('DIRECT_TRANSACTION_OUTPUT_PARENT_MISSING')
    if (not isinstance(name,str) or not name or '\0' in name or
        len(name.encode('utf-8'))>1024 or type(section) is not int or
        not 0<section<=65535 or type(offset) is not int or not 0<=offset<=0xffffffff):
        raise PdbError('DIRECT_TRANSACTION_INVALID_SYMBOL_IDENTITY')
    if return_type not in _SUPPORTED | {'void'} or type(return_type) is not str:
        raise PdbError('DIRECT_TRANSACTION_PRIMITIVE_RETURN_ONLY')
    if (not isinstance(parameters,(list,tuple)) or not 0<=len(parameters)<=16 or
            any(type(x) is not str or x not in _SUPPORTED for x in parameters)):
        raise PdbError('DIRECT_TRANSACTION_PRIMITIVE_PARAMETERS_ONLY')
    if (not isinstance(evidence,(list,tuple)) or not 1<=len(evidence)<=8 or
            any(type(x) is not str or not x.strip() or len(x.encode('utf-8'))>2048
                for x in evidence)):
        raise PdbError('DIRECT_TRANSACTION_MISSING_EXTERNAL_EVIDENCE')
    if _sha(source)!=expected_source_sha256:
        raise PdbError('DIRECT_TRANSACTION_STALE_SOURCE_HASH')

    from .pdb import PDB
    identity=(name,section,offset)
    with PDB(source) as before:
        graph,_=before.reference_graph_tpi()
        validated=before.validate_reference_graph(graph)
        if validated['source_sha256']!=expected_source_sha256:
            raise PdbError('DIRECT_TRANSACTION_SOURCE_GRAPH_MISMATCH')
        original_end=before.tpi()['end_index']
        original_count=len(before.tpi()['records'])
        symbol_stream=before.dbi()['symbol_stream']
        if symbol_stream in (0xffff,1,2,3,4):
            raise PdbError('DIRECT_TRANSACTION_UNSUPPORTED_SYMBOL_STREAM')
        records=procedures.direct_records(before.msf.read_stream(symbol_stream))
        matching=[r for r in records if (r.name,r.segment,r.offset)==identity]
        if len(matching)!=1 or matching[0].type_index!=0:
            raise PdbError('DIRECT_TRANSACTION_AMBIGUOUS_OR_ALREADY_TYPED_SYMBOL')
        original_symbol_kind=matching[0].kind
        old_type_slot=matching[0].type_field_offset

    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb5d-') as tx:
        candidate=tx.candidate
        editor=editing.Editor(source)
        typ=editor.add_procedure_type(return_type,tuple(parameters),evidence=tuple(evidence))
        editor.link_direct_procedure(name,section,offset,typ)
        if (typ!=original_end+1 or len(editor.appends)!=2 or editor.replacements or
                len(editor.operations)!=2 or
                [x['action'] for x in editor.operations]!=
                     ['add_procedure_type','link_direct_procedure'] or
                len(editor.direct_links)!=1 or editor.public_links or editor.module_links or
                editor.direct_links[0]['field_offset']!=old_type_slot):
            raise PdbError('DIRECT_TRANSACTION_UNEXPECTED_EDITOR_OPERATIONS')
        result=editor.save(candidate)
        if not result.get('passed'):
            raise PdbError('DIRECT_TRANSACTION_WRITER_REJECTED')
        with PDB(source) as before:
            diff=before.compare_candidate_direct_procedure_type_patch(candidate,
                     name=name,section=section,offset=offset,type_index=typ)
        if (diff['source_sha256']!=expected_source_sha256 or
                diff['type_index']!=typ or
                diff['symbol_stream']!=symbol_stream or
                diff['source_type_slot_byte_offset']!=old_type_slot or
                diff['source_type_count']!=original_count or
                diff['candidate_type_count']!=original_count+2):
            raise PdbError('DIRECT_TRANSACTION_DIFFERENTIAL_NOT_EXACT')
        with PDB(candidate) as after:
            candidate_graph,_=after.reference_graph_tpi()
            checked=after.validate_reference_graph(candidate_graph)
            typemap={r.index:r for r in after.tpi()['records']}
            decoded=procedures.decode_type(typ,typemap)
            expected_ret=(3 if return_type=='void' else editing.BUILTINS[return_type][0])
            expected_args=tuple(editing.BUILTINS[x][0] for x in parameters)
            if (decoded.member or decoded.call!=procedures.CV_CALL_NEAR_C or
                    decoded.return_type!=expected_ret or decoded.parameters!=expected_args or
                    decoded.owner_type is not None or decoded.this_type is not None or
                    checked['source_sha256']!=diff['candidate_sha256'] or
                    len(typemap)!=original_count+2 or
                    typemap[original_end].kind!=procedures.LF_ARGLIST or
                    typemap[typ].kind!=procedures.LF_PROCEDURE):
                raise PdbError('DIRECT_TRANSACTION_SIGNATURE_READBACK_MISMATCH')
            actual=procedures.direct_records(after.msf.read_stream(symbol_stream))
            found=[r for r in actual if (r.name,r.segment,r.offset)==identity]
            if (len(found)!=1 or found[0].type_index!=typ or
                    found[0].kind!=original_symbol_kind or
                    found[0].type_field_offset!=old_type_slot):
                raise PdbError('DIRECT_TRANSACTION_SYMBOL_READBACK_MISMATCH')
        tx.publish(diff['candidate_sha256'], changed_error='DIRECT_TRANSACTION_CONCURRENT_CONTENT_CHANGE', hash_function=_sha)
        return {'status':'validated_candidate_published',
                'scope':'ONE_UNTYPED_DIRECT_PROCEDURE_PRIMITIVE_SIGNATURE',
                'source_sha256':expected_source_sha256,
                'candidate_sha256':diff['candidate_sha256'],
                'symbol_name':name,'section':section,'offset':offset,
                'symbol_kind':original_symbol_kind,'symbol_stream':symbol_stream,
                'original_type_slot_offset':old_type_slot,
                'new_procedure_type_index':typ,'new_argument_list_index':original_end,
                'return_type_index':expected_ret,'parameter_type_indices':list(expected_args),
                'appended_type_records':2,'changed_logical_streams':diff['changed_logical_streams'],
                'source_graph_checked':True,'candidate_graph_checked':True,
                'independent_direct_procedure_differential_passed':True,
                'signature_readback_checked':True,'atomic_no_overwrite_publication':True,
                'full_graph_write_authorized':False,'seed_promotion_authorized':False,
                'explicit_holds':['NATIVE_FUNCTION_ABI_AND_RANGE_NOT_CERTIFIED',
                    'EXTERNAL_PROTOTYPE_EVIDENCE_NOT_INDEPENDENTLY_ADJUDICATED',
                    'PRIMITIVE_C_NEAR_SIGNATURE_ONLY_NO_METHOD_OWNERS',
                    'NO_S_PROCREF_OR_MODULE_PROCEDURE_ASSOCIATION',
                    'NO_GENERAL_GRAPH_SERIALIZER_OR_GSI_PSI_DBI_C13_REBUILD',
                    'NO_AUTOMATIC_SEED_OR_IDA_PROMOTION']}
