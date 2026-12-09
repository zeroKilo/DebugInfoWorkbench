"""V5-10: bounded, source-pinned *synthetic* nonempty-IPI forward conversion.

Generic mechanics only. The caller supplies an exact compiler fixture profile,
original TypeIndices and raw record hashes. Source039 / R010B's malformed IPI
producer is not accepted by the indexed-IPI-only profile, regardless of a
caller assertion. No general producer closure or native ABI certification.
"""
from pathlib import Path
import hashlib
import re
import struct

from . import codeview, indexed_tpi, editing, msf
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .util import file_sha256
from .synthetic_ipi_forward_differential import (
    PROFILE, MAX_SOURCE_BYTES, compare, _profile, _records)

_SHA=re.compile(r'[0-9a-f]{64}\Z')


def _require(ok, reason):
    if not ok:
        raise PdbError('SYNTH_IPI_FORWARD_WRITE_'+reason)


def publish(source,output,*,expected_source_sha256,producer_profile,targets,evidence):
    """Write 1–4 candidate-only UDT forwards in proven bounded synthetic scope."""
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    _require(type(expected_source_sha256) is str and _SHA.fullmatch(expected_source_sha256),
             'BAD_SOURCE_PIN')
    _require(source!=output and not output.exists() and not output.is_symlink() and
             output.parent.is_dir(),'OUTPUT_MUST_BE_ABSENT')
    _require(source.stat().st_size<=MAX_SOURCE_BYTES,'SYNTHETIC_SOURCE_SIZE_BUDGET')
    _require(file_sha256(source)==expected_source_sha256,'STALE_SOURCE_PIN')
    expected_locations=_profile(producer_profile,expected_source_sha256)
    _require(type(evidence) is str and 24<=len(evidence.strip())<=2048,
             'EXTERNAL_SYNTHETIC_EVIDENCE_REQUIRED')
    _require(type(targets) in (tuple,list) and 1<=len(targets)<=4,
             'TARGET_BUDGET')
    selected={}
    for t in targets:
        _require(type(t) is dict and set(t)=={
            'type_index','kind','name','raw_record_sha256'},'TARGET_ROW_SHAPE')
        i=t['type_index']
        _require(type(i) is int and i>=0x1000 and i not in selected and
                 type(t['kind']) is int and t['kind'] in
                 (codeview.LF_CLASS,codeview.LF_STRUCTURE) and
                 type(t['name']) is str and 1<=len(t['name'].encode('utf-8'))<=256 and
                 '\x00' not in t['name'],'TARGET_INDEX_NAME_OR_DUPLICATE')
        _require(type(t['raw_record_sha256']) is str and _SHA.fullmatch(t['raw_record_sha256']),
                 'TARGET_RECORD_PIN')
        selected[i]=t
    from .pdb import PDB
    with PDB(source) as original:
        raw_tpi=original.msf.read_stream(2);raw_ipi=original.msf.read_stream(4)
        _require(len(original.msf.streams)<=64 and raw_ipi is not None,
                 'UNSUPPORTED_PRODUCER_DIRECTORY')
        tpi_hid=struct.unpack_from('<H',raw_tpi,20)[0]
        ipi_hid=struct.unpack_from('<H',raw_ipi,20)[0]
        _require(tpi_hid>=5 and ipi_hid>=5 and tpi_hid!=ipi_hid and
                 tpi_hid<len(original.msf.streams) and ipi_hid<len(original.msf.streams),
                 'UNSUPPORTED_PRODUCER_HASH_STREAMS')
        records=original.tpi()['records'];ipi=original.ipi()['records']
        _require(len(records)<=128 and 1<=len(ipi)<=128,
                 'SYNTHETIC_TYPE_COUNT_BUDGET')
        original_hash=original.msf.read_stream(tpi_hid)
        source_meta=indexed_tpi.inspect(raw_tpi,original_hash)
        indexed_tpi.inspect(raw_ipi,original.msf.read_stream(ipi_hid))
        rows=list(source_meta['records'])
        # A complete TPI/IPI graph is required for all known leaves. Any
        # producer-specific function scope hold cannot support this profile.
        graph,summary=original.reference_graph_types()
        _require(not summary['counts'].get('ipi_unparsed_leaf_records',0),
                 'UNPARSED_IPI_LEAVES')
        ipi_rows=__import__('workbench.reference_graph',fromlist=['_raw_rows'])._raw_rows(raw_ipi,original.ipi())
        ipi_locations=[]
        from .reference_graph import _ipi_slots
        for _,_,kind,raw,_ in ipi_rows:
            slots=_ipi_slots(kind,raw)
            _require(slots is not None,'IPI_UNSUPPORTED_LEAF')
            for relation,off,space,target,scope_hold in slots:
                _require(not scope_hold and off+4<=len(raw) and
                         struct.unpack_from('<I',raw,off)[0]==target,
                         'IPI_UNCERTIFIED_SCOPE_OR_PHYSICAL_SLOT')
                if relation=='udt_source_type':ipi_locations.append(target)
        _require(ipi_locations==list(expected_locations),
                 'IPI_SOURCE_LOCATION_INVENTORY_MISMATCH')
        for idx,t in selected.items():
            _require(idx-0x1000<len(rows),'TARGET_TYPE_INDEX_NOT_FOUND')
            raw=rows[idx-0x1000]
            _require(hashlib.sha256(raw).hexdigest()==t['raw_record_sha256'],
                     'TARGET_SOURCE_RECORD_CHANGED')
            rec=records[idx-0x1000]
            _require(rec.kind==t['kind'] and not rec.forward and
                     rec.name==t['name'] and isinstance(rec.size,int) and rec.size>0 and
                     rec.field_list>=0x1000 and
                     struct.unpack_from('<H',rec.payload,2)[0]==0,
                     'TARGET_NOT_CANONICAL_COMPLETE_UDT')
            _require(sum(bool(r.name==rec.name and r.kind==rec.kind) for r in records)==1,
                     'TARGET_SAME_NAME_ALIAS_AMBIGUOUS')
            target_node=next((n for n in graph.nodes if n.location.space=='tpi' and
                             n.location.type_index==idx),None)
            _require(target_node is not None and
                     not any(e.target_node==target_node.id and e.source_node!=target_node.id
                             for e in graph.edges),
                     'TARGET_HAS_INBOUND_TYPE_REFERENCES')
            # Do not convert a type with an IPI source-line association.
            _require(idx not in ipi_locations,'IPI_SOURCE_LOCATION_TARGET_CONVERTED')
            rows[idx-0x1000]=editing._structure(t['name'],0,0,0,
                                      rec.kind,forward=True)
        updated_tpi,updated_tpi_hash=indexed_tpi.build(raw_tpi,original_hash,
                                                       rows,selected)
    with CandidateTransaction(source,output,expected_source_sha256,
                              prefix='.v5-10-ipi-') as tx:
        msf.clone_with_replacements(source,tx.candidate,
                                    {2:updated_tpi,tpi_hid:updated_tpi_hash})
        validated=compare(source,tx.candidate,targets=list(selected.values()),
                          expected_source_sha256=expected_source_sha256,
                          producer_profile=producer_profile)
        tx.publish(validated['candidate_sha256'],
                   changed_error='SYNTH_IPI_FORWARD_SOURCE_OR_CANDIDATE_DRIFT')
    return {'status':'validated_synthetic_candidate_published',
            'profile':PROFILE,'source_sha256':expected_source_sha256,
            'candidate_sha256':validated['candidate_sha256'],
            'converted_type_indices':sorted(selected),
            'independent_saved_pdb_differential':True,
            'unchanged_nonempty_ipi_verified':True,
            'changed_logical_streams':validated['changed_logical_streams'],
            'atomic_no_overwrite_publication':True,
            'general_producer_writer_authorized':False,
            'original_game_abi_certified':False,
            'seed_promotion_authorized':False,
            'explicit_holds':['SOURCE039_AND_R010B_UNSUPPORTED',
                 'IPI_REPAIR_NOT_IMPLEMENTED','UNATTESTED_PRODUCERS_NOT_ADMITTED',
                 'EXTERNAL_WINDOWS_IDA_AND_NATIVE_ABI_NOT_CERTIFIED']}
