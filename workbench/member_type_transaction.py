"""Experimental source-pinned LF_MEMBER 32-bit signedness retarget transaction.

A deliberately bounded same-index writer, not a general graph serializer or
native ABI proof. Only signed/unsigned 32-bit primitive field type references
are admitted. All original non-TPI/hash logical streams must survive verbatim.
"""
import os
import struct
import tempfile
from pathlib import Path

from .errors import PdbError
from . import indexed_tpi, msf
from .candidate_transaction import _sha, _HASH
from .reference_graph import _fieldlist_slots
from .member_type_differential import compare_member_type_retarget


def _fail(tag):
    raise PdbError('MEMBER_TYPE_TRANSACTION_' + tag)


def _check_slot(record, offset, target):
    # The whole LF_FIELDLIST must be understood; a partial walk cannot certify
    # that the selected four-byte offset is a unique LF_MEMBER TypeIndex.
    if len(record)<12 or struct.unpack_from('<H',record,2)[0]!=0x1203:
        _fail('UNSUPPORTED_FIELDLIST_RECORD')
    slots, reason=_fieldlist_slots(record[4:], allow_nested=False)
    if reason is not None or any(kind=='field_continuation' for kind,_,_ in slots):
        _fail('INCOMPLETE_FIELDLIST_REFERENCE_GEOMETRY')
    matches=[s for s in slots if s==( 'field_member',offset,target)]
    if len(matches)!=1 or struct.unpack_from('<I',record,offset)[0]!=target:
        _fail('MEMBER_SLOT_NOT_UNIQUE_OR_SOURCE_BACKED')
    return slots


def publish_member_type_retarget(source, output, *, expected_source_sha256,
                                 fieldlist_index, member_type_byte_offset,
                                 old_type_index, new_type_index, evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_PIN')
    if type(fieldlist_index) is not int or fieldlist_index<0x1000 or fieldlist_index>0xffffffff:
        _fail('INVALID_FIELDLIST_INDEX')
    if type(member_type_byte_offset) is not int or member_type_byte_offset<8:
        _fail('INVALID_MEMBER_TYPE_BYTE_OFFSET')
    # CV T_INT4 / T_UINT4. Same-size storage; semantic evidence is external.
    if type(old_type_index) is not int or type(new_type_index) is not int or \
       {old_type_index,new_type_index}!={0x74,0x75}:
        _fail('ONLY_SIGNED_UNSIGNED_INT32_RETARGET_ADMITTED')
    if not isinstance(evidence,(tuple,list)) or not 1<=len(evidence)<=8 or \
       any(type(x) is not str or not x.strip() or len(x.encode('utf8'))>2048 for x in evidence):
        _fail('EXTERNAL_MEMBER_SEMANTIC_EVIDENCE_REQUIRED')
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if output==source or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT_AND_LOCAL')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    with PDB(source) as src:
        graph,_=src.reference_graph_tpi()
        if src.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_INVALID_OR_STALE')
        nodes={n.id:n for n in graph.nodes}
        owners=[e for e in graph.edges if e.relation=='udt_fieldlist_index' and \
                e.state=='supported' and e.target_node is not None and \
                nodes[e.target_node].location.type_index==fieldlist_index]
        if len(owners)!=1 or nodes[owners[0].source_node].record_kind not in ('0x1504','0x1505'):
            _fail('NOT_EXACTLY_ONE_CLASS_OR_STRUCTURE_OWNER')
        raw=src.msf.read_stream(2)
        hs,aux=struct.unpack_from('<HH',raw,20)
        if hs in (0,1,2,3,4,0xffff) or aux!=0xffff or hs>=len(src.msf.streams):
            _fail('INDEXED_V80_TPI_REQUIRED')
        hash_raw=src.msf.read_stream(hs)
        meta=indexed_tpi.inspect(raw,hash_raw)
        pos=fieldlist_index-0x1000
        if pos<0 or pos>=len(meta['records']):_fail('FIELDLIST_INDEX_ABSENT')
        original=meta['records'][pos]
        _check_slot(original,member_type_byte_offset,old_type_index)
        rows=list(meta['records'])
        rows[pos]=(original[:member_type_byte_offset]+struct.pack('<I',new_type_index)+
                   original[member_type_byte_offset+4:])
        _check_slot(rows[pos],member_type_byte_offset,new_type_index)
        if rows.count(rows[pos])!=1:
            _fail('DUPLICATE_FIELDLIST_RECORD_GRAPH_IDENTITY')
        new_tpi,new_hash=indexed_tpi.build(raw,hash_raw,rows,(fieldlist_index,))
    fd,tmp=tempfile.mkstemp(prefix='.wbmember-',suffix='.pdb',dir=output.parent)
    os.close(fd)
    candidate=Path(tmp)
    candidate.unlink()
    try:
        msf.clone_with_replacements(source,candidate,{2:new_tpi,hs:new_hash})
        diff=compare_member_type_retarget(source,candidate,
            fieldlist_index=fieldlist_index,member_type_byte_offset=member_type_byte_offset,
            old_type_index=old_type_index,new_type_index=new_type_index)
        if diff['source_sha256']!=expected_source_sha256 or not diff['exact_member_slot_verified']:
            _fail('INDEPENDENT_DIFFERENTIAL_MISMATCH')
        with PDB(candidate) as check:
            newer,_=check.reference_graph_tpi()
            if check.validate_reference_graph(newer)['source_sha256']!=diff['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_MISMATCH')
            newrecords=indexed_tpi.inspect(check.msf.read_stream(2),check.msf.read_stream(hs))['records']
            _check_slot(newrecords[fieldlist_index-0x1000],member_type_byte_offset,new_type_index)
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=diff['candidate_sha256']:
            _fail('CHANGED_SOURCE_OR_CANDIDATE_BEFORE_PUBLICATION')
        os.link(candidate,output)
        return dict(status='validated_candidate_published',
            operation='EXPERIMENTAL_SAME_INDEX_LF_MEMBER_INT32_SIGNEDNESS',
            source_sha256=expected_source_sha256,candidate_sha256=diff['candidate_sha256'],
            fieldlist_index=fieldlist_index,member_type_byte_offset=member_type_byte_offset,
            old_type_index=old_type_index,new_type_index=new_type_index,
            changed_logical_streams=diff['changed_logical_streams'],
            independent_differential_verified=True,source_candidate_graph_verified=True,
            atomic_no_overwrite_publication=True,source_unchanged=True,
            native_abi_certified=False,full_graph_write_authorized=False,
            seed_promotion_authorized=False,stable_release_approved=False)
    finally:
        candidate.unlink(missing_ok=True)
