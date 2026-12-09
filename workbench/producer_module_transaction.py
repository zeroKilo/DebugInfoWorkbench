"""Pass 5f: atomic, source-pinned, producer-preserving module type-slot patch.

No compiler GSI/PSI/DBI/C13 writer is introduced: original producer streams
remain unchanged. Only an existing exact public-backed untyped module slot
and two newly authored primitive CodeView TPI records may differ.
"""
from pathlib import Path
import os
import tempfile
from .candidate_transaction import _sha, _HASH
from . import editing, module_symbols, procedures
from .errors import PdbError


def publish_producer_module_type_slot(source,output,*,expected_source_sha256,
                                      name,section,offset,return_type,parameters=(),
                                      evidence=()):
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if type(expected_source_sha256)!=str or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('PRODUCER_MODULE_TRANSACTION_INVALID_PINNED_HASH')
    if output==source or output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise PdbError('PRODUCER_MODULE_TRANSACTION_OUTPUT_MUST_BE_NEW_LOCAL_FILE')
    if (type(name)!=str or not name or '\0' in name or len(name.encode('utf8'))>1024 or
        type(section)!=int or not 0<section<=65535 or type(offset)!=int or
        not 0<=offset<=0xffffffff):
        raise PdbError('PRODUCER_MODULE_TRANSACTION_INVALID_SYMBOL')
    if type(return_type)!=str or return_type not in set(editing.BUILTINS)|{'void'}:
        raise PdbError('PRODUCER_MODULE_TRANSACTION_PRIMITIVE_RETURN_ONLY')
    if (not isinstance(parameters,(tuple,list)) or len(parameters)>16 or
        any(type(x)!=str or x not in editing.BUILTINS for x in parameters)):
        raise PdbError('PRODUCER_MODULE_TRANSACTION_PRIMITIVE_PARAMETERS_ONLY')
    if (not isinstance(evidence,(tuple,list)) or not 1<=len(evidence)<=8 or
        any(type(x)!=str or not x.strip() or len(x.encode('utf8'))>2048 for x in evidence)):
        raise PdbError('PRODUCER_MODULE_TRANSACTION_EXTERNAL_EVIDENCE_REQUIRED')
    if _sha(source)!=expected_source_sha256:
        raise PdbError('PRODUCER_MODULE_TRANSACTION_STALE_SOURCE_HASH')
    from .pdb import PDB
    identity=(name,section,offset)
    with PDB(source) as pre:
        profile=pre.inspect_producer_compatibility()
        source_refs=module_symbols.references(pre,require_public=False)
        selected=[r for r in source_refs if (r.name,r.section,r.offset)==identity]
        public_identities={(r.name,r.segment,r.offset) for r in pre.publics()}
        if (len(selected)!=1 or selected[0].type_index!=0 or identity not in public_identities):
            raise PdbError('PRODUCER_MODULE_TRANSACTION_NO_UNIQUE_UNTYPED_PUBLIC_REFERENCE')
        source_graph,_=pre.reference_graph_tpi()
        verified=pre.validate_reference_graph(source_graph)
        if verified['source_sha256']!=expected_source_sha256:
            raise PdbError('PRODUCER_MODULE_TRANSACTION_SOURCE_GRAPH_NOT_PINNED')
        previous_type_count=len(pre.tpi()['records'])
        first_append=pre.tpi()['end_index']
        selected_ref=selected[0]
    fd,tmp=tempfile.mkstemp(prefix='.wb5f-',suffix='.pdb',dir=output.parent)
    os.close(fd);candidate=Path(tmp);candidate.unlink()
    published=False
    try:
        editor=editing.Editor(source)
        new_type=editor.add_procedure_type(return_type,tuple(parameters),evidence=tuple(evidence))
        editor.associate_verified_procedure(name,section,offset,new_type,
                                            evidence=tuple(evidence),targeted_public=True)
        if (new_type!=first_append+1 or len(editor.appends)!=2 or editor.replacements or
            [o['action'] for o in editor.operations]!=
              ['add_procedure_type','associate_verified_procedure'] or
            len(editor.module_links)!=1 or editor.direct_links or editor.public_links or
            editor.module_links[0]['field_offset']!=selected_ref.type_field_offset):
            raise PdbError('PRODUCER_MODULE_TRANSACTION_UNEXPECTED_EDITOR_MUTATIONS')
        writer_report=editor.save(candidate)
        if not writer_report.get('passed'):
            raise PdbError('PRODUCER_MODULE_TRANSACTION_WRITER_REJECTED')
        with PDB(source) as pre:
            diff=pre.compare_candidate_producer_module_type_slot(candidate,
                name=name,section=section,offset=offset,type_index=new_type)
        if (diff['source_sha256']!=expected_source_sha256 or
            diff['source_type_count']!=previous_type_count or
            diff['candidate_type_count']!=previous_type_count+2 or
            diff['module_stream']!=selected_ref.module_stream or
            diff['module_type_slot_offset']!=selected_ref.type_field_offset):
            raise PdbError('PRODUCER_MODULE_TRANSACTION_DIFFERENTIAL_MISMATCH')
        with PDB(candidate) as post:
            graph,_=post.reference_graph_tpi()
            graph_validation=post.validate_reference_graph(graph)
            decoded=procedures.decode_type(new_type,{r.index:r for r in post.tpi()['records']})
            expected_return=(3 if return_type=='void' else editing.BUILTINS[return_type][0])
            expected_parameters=tuple(editing.BUILTINS[x][0] for x in parameters)
            if (graph_validation['source_sha256']!=diff['candidate_sha256'] or
                decoded.member or decoded.return_type!=expected_return or
                decoded.parameters!=expected_parameters or
                decoded.call!=procedures.CV_CALL_NEAR_C):
                raise PdbError('PRODUCER_MODULE_TRANSACTION_SIGNATURE_OR_GRAPH_MISMATCH')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=diff['candidate_sha256']:
            raise PdbError('PRODUCER_MODULE_TRANSACTION_CONCURRENT_CONTENT_CHANGE')
        os.link(candidate,output)
        published=True
        return dict(status='validated_candidate_published',
            scope='EXACT_PRODUCER_S_PROCREF_MODULE_TYPE_SLOT',
            source_sha256=expected_source_sha256,candidate_sha256=diff['candidate_sha256'],
            procedure_identity=diff['procedure_identity'],
            new_procedure_type_index=new_type,new_argument_list_index=first_append,
            old_module_procedure_count=len(source_refs),
            changed_logical_streams=diff['changed_logical_streams'],
            preserved_mixed_gsi_psi_dbi_c13=True,source_graph_verified=True,
            candidate_graph_verified=True,independent_differential_passed=True,
            atomic_no_overwrite_publication=True,
            full_graph_write_authorized=False,seed_promotion_authorized=False,
            explicit_holds=['NATIVE_PROTOTYPE_ABI_AND_RANGE_NOT_CERTIFIED',
                'ONLY_PREEXISTING_UNTYPED_EXACT_PUBLIC_S_PROCREF_SLOT',
                'COMPILER_GLOBAL_INDEX_C13_PSI_REBUILD_STILL_UNSUPPORTED',
                'NO_WIDER_GRAPH_SERIALIZATION_OR_SEED_PROMOTION'])
    except BaseException:
        if published:
            output.unlink(missing_ok=True)
        raise
    finally:
        candidate.unlink(missing_ok=True)
