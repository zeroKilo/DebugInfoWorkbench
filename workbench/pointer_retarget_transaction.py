"""Pass 5g-b: fail-closed existing LF_POINTER referent candidate transaction.

Only a supported 12-byte pointer's four-byte indexed referent field is
changed; no type is appended, removed, reindexed or semantically certified.
"""
import os
import struct
import tempfile
from pathlib import Path

from . import indexed_tpi, msf
from .candidate_transaction import _sha, _HASH
from .errors import PdbError
from .pointer_retarget_differential import compare_pointer_retarget


def _fail(code):
    raise PdbError('POINTER_RETARGET_TRANSACTION_' + code)


def _selected_graph_link(graph,idx):
    nodes={n.id:n for n in graph.nodes}
    edges=[e for e in graph.edges if e.relation=='pointer_referent' and
           nodes[e.source_node].location.space=='tpi' and
           nodes[e.source_node].location.type_index==idx and e.state=='supported' and
           e.field_offset==4 and e.field_width==4 and e.byte_origin=='raw_record']
    if len(edges)!=1 or edges[0].target_node is None:
        _fail('POINTER_EDGE_NOT_UNIQUELY_SOURCE_BACKED')
    return nodes[edges[0].target_node].location.type_index


def publish_pointer_retarget(source,output,*,expected_source_sha256,pointer_index,
                             old_target_index,new_target_index,evidence):
    if type(expected_source_sha256)!=str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_HASH_PIN')
    if (any(type(i)!=int or not 0x1000<=i<=0xffffffff for i in
            (pointer_index,old_target_index,new_target_index)) or old_target_index==new_target_index):
        _fail('INVALID_TYPE_INDICES')
    if (not isinstance(evidence,(list,tuple)) or not 1<=len(evidence)<=8 or
            any(type(x)!=str or not x.strip() or len(x.encode('utf8'))>2048 for x in evidence)):
        _fail('EXTERNAL_SEMANTIC_EVIDENCE_REQUIRED')
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT_AND_LOCAL')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    with PDB(source) as src:
        graph,_=src.reference_graph_tpi()
        if src.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_NOT_PINNED')
        if _selected_graph_link(graph,pointer_index)!=old_target_index:
            _fail('WRONG_ORIGINAL_REFERENT')
        # Work exclusively with existing type identities, never a new index.
        records={r.index:r for r in src.tpi()['records']}
        if pointer_index not in records or old_target_index not in records or new_target_index not in records:
            _fail('TYPE_INDEX_NOT_FOUND')
        if (records[pointer_index].kind!=0x1002 or records[old_target_index].kind!=0x1001 or
            records[new_target_index].kind!=0x1001):
            _fail('UNSUPPORTED_POINTER_MODIFIER_FAMILY')
        raw=src.msf.read_stream(2)
        hs,aux=struct.unpack_from('<HH',raw,20)
        if hs==0xffff or aux!=0xffff or hs in (0,1,2,3,4) or hs>=len(src.msf.streams):
            _fail('INDEXED_V80_TPI_REQUIRED')
        hash_raw=src.msf.read_stream(hs)
        metadata=indexed_tpi.inspect(raw,hash_raw)
        first=src.tpi()['first_index']
        a=metadata['records'][pointer_index-first]
        old=metadata['records'][old_target_index-first]
        new=metadata['records'][new_target_index-first]
        if (len(a)!=12 or struct.unpack_from('<H',a,2)[0]!=0x1002 or
                struct.unpack_from('<I',a,4)[0]!=old_target_index or
                len(old)!=12 or len(new)!=12 or old[8:]!=new[8:] or
                struct.unpack_from('<H',old,2)[0]!=0x1001 or
                struct.unpack_from('<H',new,2)[0]!=0x1001):
            _fail('UNSUPPORTED_EXACT_RAW_RECORD_SHAPE')
        rows=list(metadata['records'])
        rows[pointer_index-first]=a[:4]+struct.pack('<I',new_target_index)+a[8:]
        # Existing graph identity hashes the raw record, not its TPI position;
        # a duplicate pointer byte sequence would yield duplicate graph evidence.
        if rows.count(rows[pointer_index-first])!=1:
            _fail('DUPLICATE_POINTER_RECORD_GRAPH_IDENTITY')
        new_tpi,new_hash=indexed_tpi.build(raw,hash_raw,rows,(pointer_index,))
    fd,tmp=tempfile.mkstemp(prefix='.wb5gb-',suffix='.pdb',dir=output.parent)
    os.close(fd);candidate=Path(tmp);candidate.unlink()
    published=False
    try:
        msf.clone_with_replacements(source,candidate,{2:new_tpi,hs:new_hash})
        differential=compare_pointer_retarget(source,candidate,pointer_index=pointer_index,
            old_target_index=old_target_index,new_target_index=new_target_index)
        if differential['source_sha256']!=expected_source_sha256 or not differential['exact_single_four_byte_type_slot_rewrite']:
            _fail('INDEPENDENT_DIFFERENTIAL_MISMATCH')
        with PDB(candidate) as dst:
            next_graph,_=dst.reference_graph_tpi()
            if dst.validate_reference_graph(next_graph)['source_sha256']!=differential['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_MISMATCH')
            if _selected_graph_link(next_graph,pointer_index)!=new_target_index:
                _fail('NEW_REFERENT_NOT_IN_CANDIDATE_GRAPH')
        if _sha(source)!=expected_source_sha256 or _sha(candidate)!=differential['candidate_sha256']:
            _fail('SOURCE_OR_CANDIDATE_CHANGED_BEFORE_PUBLICATION')
        os.link(candidate,output)
        published=True
        return dict(status='validated_candidate_published',scope='SINGLE_EXISTING_LF_POINTER_REFERENT_RETARGET',
            source_sha256=expected_source_sha256,candidate_sha256=differential['candidate_sha256'],
            pointer_type_index=pointer_index,old_target_index=old_target_index,
            new_target_index=new_target_index,changed_logical_streams=differential['changed_logical_streams'],
            source_graph_verified=True,candidate_graph_verified=True,
            exact_slot_and_hash_differential_passed=True,all_other_streams_preserved=True,
            atomic_no_overwrite_publication=True,no_type_index_relocation=True,
            full_graph_write_authorized=False,seed_promotion_authorized=False,
            native_type_semantics_certified=False,
            explicit_holds=['POINTER_TARGET_CHANGE_REQUIRES_EXTERNAL_SEMANTIC_EVIDENCE',
                'EXISTING_INDEXED_TPI_12_BYTE_POINTER_TO_MATCHING_MODIFIER_ONLY',
                'NOT_GENERAL_GRAPH_TRANSACTION_OR_CROSS_STREAM_INDEX_RELOCATION',
                'NATIVE_ABI_AND_THIRD_PARTY_IMPORTER_UNVERIFIED'])
    except BaseException:
        if published:output.unlink(missing_ok=True)
        raise
    finally:
        candidate.unlink(missing_ok=True)
