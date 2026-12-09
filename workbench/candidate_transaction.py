"""Pass 5a: fail-closed atomic publication of one bounded TPI append candidate.

An already-existing, independently checked Editor provides candidate emission.
The separate append-only differential and source-backed TPI graph validator provide
readback evidence. This does NOT implement general graph serialization or commit.
"""
from pathlib import Path
import os
import hashlib
import re

from . import editing
from .errors import PdbError
from .candidate_lifecycle import CandidateTransaction

_HASH = re.compile(r'^[0-9a-f]{64}$')


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()


def publish_single_structure(source, output, *, expected_source_sha256, name, size, fields):
    """Create, verify and atomically publish an append-only structure candidate.

    Preconditions: immutable user-supplied pinned source, absent destination,
    one complete struct with 1..32 scalar primitive fields, no unproven gaps.
    No existing type may be edited; no symbol, DBI or IPI stream may change.
    On a failed pre-publication check the source and destination remain intact.
    Destination publication uses hard-link creation (atomic, no overwrite), so
    candidate and temp must reside on the same filesystem.
    """
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if not isinstance(expected_source_sha256, str) or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('TRANSACTION_INVALID_PINNED_HASH')
    if source == output or output.exists() or output.is_symlink():
        raise PdbError('TRANSACTION_OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if not output.parent.is_dir():
        raise PdbError('TRANSACTION_OUTPUT_PARENT_MISSING')
    if not isinstance(name, str) or not name or not isinstance(size, int) or isinstance(size, bool) or not 1<=size<=65536:
        raise PdbError('TRANSACTION_UNSUPPORTED_STRUCTURE_SPEC')
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32:
        raise PdbError('TRANSACTION_FIELD_BUDGET')
    safe_fields=[]
    for field in fields:
        if not isinstance(field,editing.Field) or field.type not in editing.BUILTINS or not isinstance(field.name,str):
            raise PdbError('TRANSACTION_PRIMITIVE_FIELDS_ONLY')
        if isinstance(field.offset,bool) or not isinstance(field.offset,int) or field.offset<0:
            raise PdbError('TRANSACTION_INVALID_FIELD_OFFSET')
        width=editing.BUILTINS[field.type][1]
        if field.size not in (None,width):
            raise PdbError('TRANSACTION_FIELD_WIDTH_MISMATCH')
        safe_fields.append(field)
    start_hash=_sha(source)
    if start_hash != expected_source_sha256:
        raise PdbError('TRANSACTION_STALE_SOURCE_HASH')

    # The source graph is independently checked against its raw record bytes.
    from .pdb import PDB
    with PDB(source) as before:
        before_graph,_=before.reference_graph_tpi()
        baseline=before.validate_reference_graph(before_graph)
        if baseline['source_sha256'] != expected_source_sha256:
            raise PdbError('TRANSACTION_SOURCE_GRAPH_NOT_CONSISTENT')
    # Allocate a temporary sibling; never use the requested output path to stage.
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb5a-') as tx:
        candidate=tx.candidate
        editor=editing.Editor(source)
        original_end=editor.next_index
        inserted=editor.add_structure(name,size,safe_fields,kind='struct',allow_gaps=False)
        writer_report=editor.save(candidate)
        if not writer_report.get('passed') or editor.replacements or editor.direct_links or editor.public_links or editor.module_links:
            raise PdbError('TRANSACTION_NON_APPEND_EDITOR_OPERATION')
        if inserted != original_end+1 or len(editor.appends)!=2:
            raise PdbError('TRANSACTION_UNEXPECTED_TYPE_ALLOCATION')
        with PDB(source) as before:
            differential=before.compare_candidate_tpi_append(candidate)
        if differential['appended_tpi_records'] != 2 or differential['source_sha256'] != expected_source_sha256:
            raise PdbError('TRANSACTION_DIFFERENTIAL_NOT_EXACT')
        with PDB(candidate) as after:
            candidate_graph,_=after.reference_graph_tpi()
            readback=after.validate_reference_graph(candidate_graph)
            got=after.tpi()['records']
            if readback['source_sha256'] != differential['candidate_sha256'] or got[-1].index!=inserted or got[-1].name!=name or got[-1].size!=size:
                raise PdbError('TRANSACTION_CANDIDATE_READBACK_FAILED')
        tx.publish(differential['candidate_sha256'], changed_error='TRANSACTION_CONCURRENT_CONTENT_CHANGE', hash_function=_sha)
        return {
            'status':'validated_candidate_published', 'scope':'SINGLE_PRIMITIVE_STRUCT_TPI_APPEND',
            'source_sha256':expected_source_sha256,
            'candidate_sha256':differential['candidate_sha256'],
            'new_type_index':inserted, 'new_type_name':name,
            'appended_type_records':2,
            'changed_logical_streams':[x['stream'] for x in differential['changed_logical_streams']],
            'source_graph_checked':True, 'candidate_graph_checked':True,
            'independent_append_differential_passed':True,
            'atomic_no_overwrite_publication':True,
            'full_graph_write_authorized':False,
            'seed_promotion_authorized':False,
            'explicit_holds':[
                'NOT_GENERAL_GRAPH_SERIALIZATION',
                'TYPE_FIELDS_REQUIRE_EXTERNAL_SEMANTIC_AND_ABI_EVIDENCE',
                'ONLY_SOURCE_BYTE_AND_CANDIDATE_TPI_GRAPH_CONSISTENCY_CHECKED',
                'NO_GSI_PSI_OR_IPI_REWRITE',
            ],
        }
