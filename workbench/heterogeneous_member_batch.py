"""V5-03: source-pinned heterogeneous LF_MFUNCTION/S_PROCREF batch.

This is intentionally NOT a generic module/producer rewrite. Only 1–4 new
nonstatic near64 member methods with primitive return/parameter types, exact
original class/structure owner indices, known source S_PUB32 identities, and
canonical line-free producer streams are admitted. A separate physical oracle
checks type topology and legacy symbol preservation before atomic publication.
"""
import re
from pathlib import Path

from . import editing, procedures, module_symbols
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .util import file_sha256

_PIN = re.compile(r'^[0-9a-f]{64}$')
_KEYS = {'name', 'section', 'offset', 'module_index', 'length', 'evidence',
         'owner_index', 'owner_name', 'this_const', 'return_type',
         'parameters', 'signature_evidence'}


def _fail(reason):
    raise PdbError('HETEROGENEOUS_MEMBER_BATCH_' + reason)


def _text(value, max_bytes=2048):
    return (type(value) is str and bool(value.strip()) and '\0' not in value and
            len(value.encode('utf-8')) <= max_bytes)


def normalize(rows):
    """Validate fixed-width source contracts; return reproducible canonical order."""
    if type(rows) not in (list, tuple) or not 1 <= len(rows) <= 4:
        _fail('ROW_COUNT_BUDGET')
    clean=[]; identities=set()
    for item in rows:
        if type(item) is not dict or set(item) != _KEYS:
            _fail('ROW_KEYS')
        name=item['name']
        owner_name=item['owner_name']
        if not _text(name, 1024) or not _text(owner_name, 256):
            _fail('INVALID_NAME')
        section,offset,mod,length=(item[k] for k in
                                   ('section','offset','module_index','length'))
        if (type(section) is not int or not 0 < section <= 65535 or
                type(offset) is not int or not 0 <= offset <= 0xffffffff or
                type(mod) is not int or not 0 <= mod <= 65534 or
                type(length) is not int or not 0 < length <= 0xffffffff or
                offset+length > 0x100000000):
            _fail('INVALID_SECTION_OFFSET_MODULE_RANGE')
        identity=(name,section,offset)
        if identity in identities:
            _fail('DUPLICATE_PUBLIC_IDENTITY')
        identities.add(identity)
        owner=item['owner_index']
        if type(owner) is not int or not 0x1000 <= owner <= 0xffffffff:
            _fail('INVALID_OWNER_INDEX')
        if type(item['this_const']) is not bool:
            _fail('INVALID_RECEIVER_QUALIFIER')
        ret=item['return_type'];params=item['parameters']
        if type(ret) is not str or ret not in set(editing.BUILTINS)|{'void'}:
            _fail('PRIMITIVE_RETURN_ONLY')
        if (type(params) not in (list,tuple) or len(params)>8 or
                any(type(p) is not str or p not in editing.BUILTINS for p in params)):
            _fail('PRIMITIVE_PARAMETERS_ONLY')
        evidence=item['evidence']
        if (type(evidence) is not dict or set(evidence)!={'prototype','range','abi'} or
                any(not _text(v) for v in evidence.values())):
            _fail('MISSING_EXACT_ASSOCIATION_EVIDENCE')
        signature_evidence=item['signature_evidence']
        if (type(signature_evidence) not in (list,tuple) or
                not 1 <= len(signature_evidence) <= 8 or
                any(not _text(v) for v in signature_evidence)):
            _fail('MISSING_SIGNATURE_EVIDENCE')
        clean.append(dict(item,parameters=tuple(params),
                          signature_evidence=tuple(signature_evidence),
                          evidence={k:evidence[k] for k in sorted(evidence)}))
    clean.sort(key=lambda x:(x['section'],x['offset'],x['name'],x['module_index']))
    for a,b in zip(clean,clean[1:]):
        if a['section']==b['section'] and a['offset']+a['length']>b['offset']:
            _fail('OVERLAPPING_DECLARED_RANGES')
    return clean


def publish(source,output,*,expected_source_sha256,associations):
    """Create a disposable, source-pinned candidate or refuse without side effects."""
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if type(expected_source_sha256) is not str or not _PIN.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_PIN')
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('DESTINATION_MUST_BE_ABSENT')
    clean=normalize(associations)
    if file_sha256(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    from .pdb import PDB
    from .heterogeneous_member_differential import compare
    with PDB(source) as before:
        tpi=before.tpi()
        old_end=tpi['end_index']
        old_count=len(tpi['records'])
        src_records={r.index:r for r in tpi['records']}
        old_refs=module_symbols.references(before,require_public=False)
        old_public_keys={(p.name,p.segment,p.offset) for p in before.publics()}
        historical_mismatch=sum((r.name,r.section,r.offset) not in old_public_keys
                                for r in old_refs)
        graph,_=before.reference_graph_tpi()
        if before.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_MISMATCH')
        # Forward-only owner acceptance is performed by the same strict V5-02
        # decoder, but its source index and name are separately pinned here.
        for row in clean:
            owner=src_records.get(row['owner_index'])
            if (owner is None or owner.kind not in (0x1504,0x1505) or
                    owner.name!=row['owner_name']):
                _fail('OWNER_INDEX_NAME_OR_KIND_MISMATCH')
            same=[r for r in tpi['records'] if r.name==row['owner_name'] and
                  r.kind in (0x1504,0x1505) and r.forward==owner.forward]
            if len(same)!=1:
                _fail('AMBIGUOUS_OWNER_NAME')
    editor=editing.Editor(source)
    staged=[]
    for row in clean:
        before=editor.next_index
        idx=editor.add_procedure_type(row['return_type'],row['parameters'],
                                      owner=row['owner_index'],
                                      this_const=row['this_const'],
                                      evidence=row['signature_evidence'])
        method=procedures.decode_type(idx,editor.by_index)
        if (not method.member or method.owner_type!=row['owner_index'] or
                method.receiver_const!=row['this_const'] or
                method.call!=procedures.CV_CALL_NEAR_C or
                method.parameters!=tuple(editing.BUILTINS[p][0] for p in row['parameters']) or
                method.return_type!=(3 if row['return_type']=='void' else
                                    editing.BUILTINS[row['return_type']][0]) or
                idx-before!=(3 if row['this_const'] else 2)):
            _fail('NEW_METHOD_TYPE_STAGING_MISMATCH')
        staged.append(dict(row,type_index=idx))
    writer_rows=[dict(name=r['name'],segment=r['section'],offset=r['offset'],
                      module_index=r['module_index'],length=r['length'],
                      evidence=r['evidence'],procedure_index=r['type_index']) for r in staged]
    assessment=editor.assess_public_procedure_batch(writer_rows)
    if assessment['status']!='ready_to_link' or assessment['ready_count']!=len(clean):
        holds=[(x.get('row'),x.get('reason',x.get('status'))) for x in assessment.get('rows',[])
               if x.get('status')!='ready_to_link']
        _fail('PRODUCER_OR_PUBLIC_HOLD:'+str(holds))
    editor.associate_public_procedure_batch(writer_rows)
    expected_operations=[]
    for row in clean:
        if row['this_const']:
            expected_operations.append('add_modifier')
        expected_operations.extend(('add_pointer','add_procedure_type'))
    expected_operations.extend(['associate_public_procedure']*len(clean))
    if (editor.replacements or len(editor.public_links)!=len(clean) or
            editor.module_links or editor.direct_links or
            [x['action'] for x in editor.operations]!=expected_operations):
        _fail('UNEXPECTED_EDITOR_OPERATION')
    with CandidateTransaction(source,output,expected_source_sha256,prefix='.wb-v5-03-') as tx:
        written=editor.save(tx.candidate)
        if not written.get('passed'):
            _fail('EDITOR_VALIDATION_FAILED')
        # Read-only oracle reconstructs every symbol/module/index stream, and
        # independently decodes the literal LF_MFUNCTION field layout.
        report=compare(source,tx.candidate,associations=staged)
        if (report['source_sha256']!=expected_source_sha256 or
                report['source_type_count']!=old_count or
                report['candidate_type_count']!=old_count+sum(4 if r['this_const'] else 3 for r in clean)):
            _fail('INDEPENDENT_TYPE_COUNT_OR_SOURCE_MISMATCH')
        tx.publish(report['candidate_sha256'],
                   changed_error='HETEROGENEOUS_MEMBER_BATCH_CONCURRENT_CHANGE')
    return dict(status='validated_candidate_published',
                scope='BOUNDED_HETEROGENEOUS_NEAR64_MEMBER_ASSOCIATION',
                source_sha256=expected_source_sha256,
                candidate_sha256=report['candidate_sha256'],
                association_count=len(clean),
                types=[dict(name=r['name'],type_index=r['type_index'],
                            owner_index=r['owner_index'],this_const=r['this_const']) for r in staged],
                changed_logical_streams=report['changed_logical_streams'],
                original_reference_count=len(old_refs),
                legacy_name_mismatch_preserved=historical_mismatch,
                independent_stream_and_method_differential=True,
                atomic_no_overwrite_publication=True,full_graph_write_authorized=False,
                seed_promotion_authorized=False,
                explicit_holds=['ORIGINAL_GAME_NATIVE_ABI_AND_IDA_IMPORT_UNTESTED',
                                'CANONICAL_PSI_GSI_AND_LINE_FREE_MODULE_ONLY',
                                'PRIMITIVE_RETURN_AND_ARGUMENT_TYPES_ONLY',
                                'NO_GENERAL_CROSS_STREAM_OR_PRODUCER_WRITER'])
