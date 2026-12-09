"""WB-16 Phase 6: optional, append-only typed VMT table batch candidate.

A table is a complete gap-free structure containing only x64 method pointers
whose original LF_MFUNCTION receiver has exactly the caller-evidenced owner
TypeIndex. Existing original type records are never edited/reindexed.
Compiler fixture acceptance is not native/IDA ABI certification.
"""
import re
from pathlib import Path
from .errors import PdbError
from .util import file_sha256
from .candidate_lifecycle import CandidateTransaction
from . import editing, codeview, procedures
from .typed_vmt_differential import compare_typed_vmt_batch

_HASH=re.compile(r'^[0-9a-f]{64}$')


def _fail(code):
    raise PdbError('TYPED_VMT_'+code)


def _name(value):
    if (type(value) is not str or not value or '\0' in value or
            len(value.encode('utf-8'))>256):
        _fail('INVALID_NAME')
    return value


def _normalize(tables):
    if type(tables) not in (tuple,list) or not 1<=len(tables)<=4:
        _fail('TABLE_COUNT_BUDGET')
    normalized=[]; names=set();total=0
    for table in tables:
        if type(table) is not dict or set(table)!={'name','owner_index','owner_name','slots','evidence'}:
            _fail('INVALID_TABLE_SPEC')
        name=_name(table['name']); owner_name=_name(table['owner_name'])
        if name in names:
            _fail('DUPLICATE_TABLE_NAME')
        names.add(name)
        owner=table['owner_index']
        if type(owner) is not int or not 0x1000<=owner<=0xffffffff:
            _fail('INVALID_OWNER_INDEX')
        evidence=table['evidence']
        if type(evidence) is not dict or set(evidence)!={'declaration','layout','slot_order','owner_identity'}:
            _fail('EXACT_EXTERNAL_EVIDENCE_REQUIRED')
        if any(type(v) is not str or not v.strip() or len(v.encode('utf-8'))>2048
               for v in evidence.values()):
            _fail('EXTERNAL_EVIDENCE_EMPTY_OR_OVERSIZED')
        slots=table['slots']
        if type(slots) not in (tuple,list) or not 1<=len(slots)<=16:
            _fail('SLOT_COUNT_BUDGET')
        total+=len(slots)
        if total>32:
            _fail('TOTAL_SLOTS_BUDGET')
        safe=[];seen=set()
        for n,slot in enumerate(slots):
            if type(slot) is not dict or set(slot)!={'name','offset','signature_index'}:
                _fail('INVALID_SLOT_SPEC')
            label=_name(slot['name'])
            if label in seen:
                _fail('DUPLICATE_SLOT_NAME')
            seen.add(label)
            offset=slot['offset'];idx=slot['signature_index']
            if type(offset) is not int or offset!=n*8 or offset>=0x8000:
                _fail('SLOT_ORDER_GAP_OR_OVERLAP')
            if type(idx) is not int or not 0x1000<=idx<=0xffffffff:
                _fail('INVALID_SIGNATURE_INDEX')
            safe.append({'name':label,'offset':offset,'signature_index':idx})
        normalized.append({'name':name,'owner_name':owner_name,'owner_index':owner,
                           'slots':safe,'evidence':{k:evidence[k] for k in sorted(evidence)}})
    return normalized


def _check_original_signatures(tables,source_records,original_end):
    mapping={r.index:r for r in source_records}
    existing_names={r.name for r in source_records if r.name}
    for table in tables:
        if table['name'] in existing_names:
            _fail('TABLE_NAME_ALREADY_PRESENT')
        rec=mapping.get(table['owner_index'])
        if (rec is None or rec.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE)
                or rec.forward or rec.name!=table['owner_name']):
            _fail('OWNER_IDENTITY_NOT_EXACT_COMPLETE')
        if len([r for r in source_records if r.name==table['owner_name'] and not r.forward])!=1:
            _fail('DUPLICATE_COMPLETE_OWNER_IDENTITY')
        for slot in table['slots']:
            idx=slot['signature_index']
            if idx>=original_end or idx not in mapping or mapping[idx].kind!=procedures.LF_MFUNCTION:
                _fail('SIGNATURE_NOT_ORIGINAL_MFUNCTION')
            try:
                proto=procedures.decode_type(idx,mapping)
            except PdbError as exc:
                _fail('UNSUPPORTED_OR_INVALID_METHOD_SIGNATURE:'+str(exc))
            if not proto.member or proto.owner_forward or proto.owner_type!=table['owner_index']:
                _fail('METHOD_RECEIVER_OWNER_MISMATCH')


def publish_typed_vmt_batch(source,output,*,expected_source_sha256,tables):
    """Atomically publish a compiler-level typed VMT candidate or fail closed."""
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_PIN')
    specs=_normalize(tables)
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('DESTINATION_MUST_BE_ABSENT')
    if file_sha256(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    from .pdb import PDB
    with PDB(source) as before:
        rows=before.tpi()['records']
        end=before.tpi()['end_index']
        _check_original_signatures(specs,rows,end)
        graph,_=before.reference_graph_tpi()
        if before.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_NOT_VERIFIED')
    with CandidateTransaction(source,output,expected_source_sha256,prefix='.wbtypedvmt-') as tx:
        editor=editing.Editor(source)
        generated=[];indices=[]
        for table in specs:
            fields=[];ptr=[]
            for slot in table['slots']:
                idx=editor.add_callable_pointer(slot['signature_index'])
                ptr.append(idx)
                fields.append(editing.Field(slot['name'],idx,slot['offset']))
            udt=editor.add_structure(table['name'],len(fields)*8,fields,kind='struct',allow_gaps=False)
            indices.append(udt)
            generated.append({'name':table['name'],'index':udt,'pointer_indices':ptr})
        if editor.replacements or editor.direct_links or editor.public_links or editor.module_links:
            _fail('UNEXPECTED_EDITOR_MUTATION')
        result=editor.save(tx.candidate)
        if result.get('passed') is not True:
            _fail('EDITOR_CANDIDATE_NOT_VALIDATED')
        proof=compare_typed_vmt_batch(source,tx.candidate,tables=specs,expected_indices=indices)
        if proof['source_sha256']!=expected_source_sha256:
            _fail('INDEPENDENT_SOURCE_PIN_MISMATCH')
        with PDB(tx.candidate) as candidate:
            snapshot,_=candidate.reference_graph_tpi()
            if candidate.validate_reference_graph(snapshot)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_NOT_VERIFIED')
        tx.publish(proof['candidate_sha256'],changed_error='TYPED_VMT_CONCURRENT_SOURCE_OR_CANDIDATE_MUTATION')
        return {'status':'validated_candidate_published',
                'scope':'SOURCE_PINNED_1_TO_4_EXISTING_METHOD_TYPED_VMT_TABLES',
                'source_sha256':expected_source_sha256,
                'candidate_sha256':proof['candidate_sha256'],
                'changed_logical_streams':proof['changed_logical_streams'],
                'appended_tpi_records':proof['appended_tpi_records'],
                'tables':proof['tables'],
                'independent_raw_differential_passed':True,
                'source_and_candidate_graph_checked':True,
                'atomic_no_overwrite_publication':True,
                'full_graph_write_authorized':False,
                'native_abi_certified':False,'external_importer_tested':False,
                'seed_promotion_authorized':False,
                'explicit_holds':['ONLY_ORIGINAL_COMPLETE_METHOD_OWNER_AND_EXISTING_MFUNCTION',
                                  'EXTERNAL_SLOT_DECLARATION_AND_IDENTITY_EVIDENCE_NOT_SEMANTICALLY_CERTIFIED',
                                  'NO_EXISTING_TPI_IPI_GSI_PSI_DBI_REWRITE',
                                  'ORIGINAL_GAME_AND_IDA_IMPORT_NOT_CERTIFIED']}
