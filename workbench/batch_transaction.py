"""Pass 5e: pinned, fail-closed, canonical multi-public procedure candidate.

One shared primitive LF_PROCEDURE signature, 2..100 separately evidenced
S_PUB32 identities, line-free modules and canonical PSI/GSI only. The existing
Editor writes a temporary candidate; an independent symbol/DBI/GSI/MSF
operation differential must accept it before no-overwrite publication.
"""
from pathlib import Path
import os
import tempfile

from . import editing, procedures
from .candidate_transaction import _sha, _HASH
from .errors import PdbError

_ALLOWED = set(editing.BUILTINS)
_EVIDENCE_KEYS = ('prototype', 'range', 'abi')


def _validated_rows(rows):
    if not isinstance(rows, (tuple,list)) or not 2 <= len(rows) <= 100:
        raise PdbError('BATCH_TRANSACTION_INVALID_ROW_COUNT')
    clean=[];seen=set()
    required={'name','section','offset','module_index','length','evidence'}
    for row in rows:
        if not isinstance(row,dict) or set(row)!=required:
            raise PdbError('BATCH_TRANSACTION_INVALID_ROW_KEYS')
        name,section,offset,imod,length=(row[k] for k in ('name','section','offset','module_index','length'))
        if (type(name) is not str or not name or '\0' in name or
            len(name.encode('utf-8'))>1024 or type(section) is not int or
            not 0<section<=65535 or type(offset) is not int or
            not 0<=offset<=0xffffffff or type(imod) is not int or not 0<=imod<=65534 or
            type(length) is not int or not 0<length<=0xffffffff or
            offset+length>0x100000000):
            raise PdbError('BATCH_TRANSACTION_INVALID_ROW_IDENTITY_OR_RANGE')
        identity=(name,section,offset)
        if identity in seen:raise PdbError('BATCH_TRANSACTION_DUPLICATE_IDENTITY')
        seen.add(identity)
        evidence=row['evidence']
        if (not isinstance(evidence,dict) or set(evidence)!=set(_EVIDENCE_KEYS) or
            any(type(evidence[k]) is not str or not evidence[k].strip() or
                len(evidence[k].encode('utf-8'))>2048 for k in _EVIDENCE_KEYS)):
            raise PdbError('BATCH_TRANSACTION_MISSING_EXACT_EXTERNAL_EVIDENCE')
        clean.append(dict(row))
    # Overlapping declared code ranges are unconditionally held across modules.
    intervals=sorted((r['section'],r['offset'],r['offset']+r['length'],r['name']) for r in clean)
    for a,b in zip(intervals,intervals[1:]):
        if a[0]==b[0] and a[2]>b[1]:
            raise PdbError('BATCH_TRANSACTION_OVERLAPPING_DECLARED_RANGES')
    clean.sort(key=lambda r:(r['section'],r['offset'],r['name'],r['module_index']))
    return clean


def publish_procedure_batch_association(source, output, *, expected_source_sha256,
                                         associations, return_type, parameters=(),
                                         signature_evidence=()):
    """Publish one verified shared-signature batch; never alter original PDB.

    The entire source is pinned to its SHA256. On failure the destination is
    absent and staging files are removed. An existing destination is never
    overwritten. Not a general producer-compatible GSI/PSI/C13 serializer.
    """
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        raise PdbError('BATCH_TRANSACTION_INVALID_PINNED_HASH')
    if source==output or output.exists() or output.is_symlink():
        raise PdbError('BATCH_TRANSACTION_OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if not output.parent.is_dir():
        raise PdbError('BATCH_TRANSACTION_OUTPUT_PARENT_MISSING')
    clean=_validated_rows(associations)
    if type(return_type) is not str or return_type not in _ALLOWED|{'void'}:
        raise PdbError('BATCH_TRANSACTION_PRIMITIVE_RETURN_ONLY')
    if (not isinstance(parameters,(tuple,list)) or len(parameters)>16 or
        any(type(p) is not str or p not in _ALLOWED for p in parameters)):
        raise PdbError('BATCH_TRANSACTION_PRIMITIVE_PARAMETERS_ONLY')
    if (not isinstance(signature_evidence,(tuple,list)) or
        not 1<=len(signature_evidence)<=8 or
        any(type(x) is not str or not x.strip() or len(x.encode('utf-8'))>2048
            for x in signature_evidence)):
        raise PdbError('BATCH_TRANSACTION_MISSING_SIGNATURE_EVIDENCE')
    if _sha(source)!=expected_source_sha256:
        raise PdbError('BATCH_TRANSACTION_STALE_SOURCE_HASH')

    from .pdb import PDB
    from . import module_symbols
    with PDB(source) as before:
        snap,_=before.reference_graph_tpi()
        source_check=before.validate_reference_graph(snap)
        if source_check['source_sha256']!=expected_source_sha256:
            raise PdbError('BATCH_TRANSACTION_SOURCE_GRAPH_MISMATCH')
        old_count=len(before.tpi()['records'])
        old_end=before.tpi()['end_index']
        source_refs=module_symbols.references(before,require_public=False)
        old_public_keys={(p.name,p.segment,p.offset) for p in before.publics()}
        historical_name_holds=sum((r.name,r.section,r.offset) not in old_public_keys
                                  for r in source_refs)

    fd,tmp=tempfile.mkstemp(prefix='.wb5e-',suffix='.pdb',dir=output.parent)
    os.close(fd);candidate=Path(tmp);candidate.unlink()
    published=False
    try:
        editor=editing.Editor(source)
        typ=editor.add_procedure_type(return_type,tuple(parameters),evidence=tuple(signature_evidence))
        writer_requests=[dict(name=r['name'],segment=r['section'],offset=r['offset'],
            module_index=r['module_index'],length=r['length'],evidence=dict(r['evidence']),
            procedure_index=typ) for r in clean]
        assessment=editor.assess_public_procedure_batch(writer_requests)
        if (assessment['status']!='ready_to_link' or assessment['ready_count']!=len(clean)):
            reasons=[{'row':r.get('row'),'reason':r.get('reason',r['status'])}
                     for r in assessment.get('rows',[]) if r['status']!='ready_to_link']
            raise PdbError('BATCH_TRANSACTION_PRODUCER_OR_EVIDENCE_HOLD: '+str(reasons))
        editor.associate_public_procedure_batch(writer_requests)
        if (typ!=old_end+1 or len(editor.appends)!=2 or editor.replacements or
            len(editor.operations)!=len(clean)+1 or
            [x['action'] for x in editor.operations]!=
              ['add_procedure_type']+['associate_public_procedure']*len(clean) or
            len(editor.public_links)!=len(clean) or editor.module_links or editor.direct_links):
            raise PdbError('BATCH_TRANSACTION_UNEXPECTED_EDITOR_OPERATIONS')
        written=editor.save(candidate)
        if not written.get('passed'):
            raise PdbError('BATCH_TRANSACTION_WRITER_REJECTED')
        expected=[dict(name=r['name'],section=r['section'],offset=r['offset'],
            module_index=r['module_index'],type_index=typ,length=r['length']) for r in clean]
        with PDB(source) as before:
            diff=before.compare_candidate_procedure_batch_association(candidate,
                                                                       associations=expected)
        if (diff['source_sha256']!=expected_source_sha256 or
            diff['association_count']!=len(clean) or
            diff['source_type_count']!=old_count or
            diff['candidate_type_count']!=old_count+2):
            raise PdbError('BATCH_TRANSACTION_DIFFERENTIAL_NOT_EXACT')
        with PDB(candidate) as after:
            snap,_=after.reference_graph_tpi()
            graph_check=after.validate_reference_graph(snap)
            typs={r.index:r for r in after.tpi()['records']}
            decoded=procedures.decode_type(typ,typs)
            expected_ret=3 if return_type=='void' else editing.BUILTINS[return_type][0]
            expected_params=tuple(editing.BUILTINS[p][0] for p in parameters)
            if (graph_check['source_sha256']!=diff['candidate_sha256'] or
                len(typs)!=old_count+2 or typs[old_end].kind!=procedures.LF_ARGLIST or
                typs[typ].kind!=procedures.LF_PROCEDURE or
                decoded.member or decoded.call!=procedures.CV_CALL_NEAR_C or
                decoded.return_type!=expected_ret or decoded.parameters!=expected_params or
                decoded.owner_type is not None or decoded.this_type is not None):
                raise PdbError('BATCH_TRANSACTION_TYPE_READBACK_MISMATCH')
            # The independent differential checks the immutable legacy prefix,
            # producer indexes and each NEW exact public. Never demand that an
            # unchanged historical S_PROCREF match a decorated S_PUB32 name.
            refs=module_symbols.references(after,require_public=False)
            public_counts={}
            for pub in after.publics():
                key=(pub.name,pub.segment,pub.offset)
                public_counts[key]=public_counts.get(key,0)+1
            expected_ids={(r['name'],r['section'],r['offset'],r['module_index'],
                          typ,r['length']) for r in clean}
            observed={(r.name,r.section,r.offset,r.module_index,r.type_index,r.length)
                      for r in refs[len(source_refs):]}
            if (len(refs)!=len(source_refs)+len(clean) or
                len(observed)!=len(clean) or observed!=expected_ids or
                any(public_counts[(r['name'],r['section'],r['offset'])]!=1 for r in clean)):
                raise PdbError('BATCH_TRANSACTION_REFERENCES_READBACK_MISMATCH')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=diff['candidate_sha256']:
            raise PdbError('BATCH_TRANSACTION_CONCURRENT_CONTENT_CHANGE')
        os.link(candidate,output)
        published=True
        return dict(status='validated_candidate_published',
            scope='CANONICAL_MULTI_PUBLIC_SHARED_PRIMITIVE_SIGNATURE',
            source_sha256=expected_source_sha256,candidate_sha256=diff['candidate_sha256'],
            association_count=len(clean),module_streams=diff['module_streams'],
            wire_imods=diff['wire_imods'],new_procedure_type_index=typ,
            new_argument_list_index=old_end,return_type_index=expected_ret,
            parameter_type_indices=list(expected_params),appended_type_records=2,
            changed_logical_streams=diff['changed_logical_streams'],
            original_reference_count=len(source_refs),
            legacy_name_mismatch_preserved=historical_name_holds,
            new_exact_public_identities_verified=len(clean),
            source_graph_checked=True,candidate_graph_checked=True,
            independent_batch_differential_passed=True,
            exact_reference_readback_checked=True,
            atomic_no_overwrite_publication=True,
            full_graph_write_authorized=False,seed_promotion_authorized=False,
            explicit_holds=['EXTERNAL_PROTOTYPE_RANGE_AND_ABI_NOT_INDEPENDENTLY_CERTIFIED',
                'SHARED_PRIMITIVE_NEAR_C_SIGNATURE_ONLY',
                'CANONICAL_PSI_GSI_AND_LINE_FREE_MODULES_ONLY',
                'NONCANONICAL_GSI_PSI_AND_C13_MODULE_LAYOUTS_NOT_ADMITTED',
                'NO_GENERAL_CROSS_STREAM_TYPE_REINDEX_OR_GRAPH_WRITER',
                'NO_AUTOMATIC_SEED_OR_IDA_PROMOTION'])
    except BaseException:
        if published:output.unlink(missing_ok=True)
        raise
    finally:
        candidate.unlink(missing_ok=True)
