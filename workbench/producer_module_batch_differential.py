"""Step 4E: independent binary differential for a bounded producer module batch.

Read-only; does not import the writer or Editor. In particular, a source-side
S_PROCREF is a module locator, *not* a writable TypeIndex field in GSI.
"""
import struct
from .candidate_operation_extra import _pair_tpi, _base_report
from .candidate_differential import _require
from . import module_symbols, procedures


def compare(source, candidate, *, associations, type_index,
            max_streams=4096, max_type_bytes=64*1024*1024,
            max_records=200000, max_total_bytes=512*1024*1024):
    from .pdb import PDB
    _require(type(type_index) is int and type_index>=0x1000, 'MODULE_BATCH_BAD_TYPE_INDEX')
    _require(isinstance(associations,(list,tuple)) and 2<=len(associations)<=4,
             'MODULE_BATCH_BAD_ROW_COUNT')
    required={'name','section','offset','module_index','reference_offset'}
    ids=[]
    for row in associations:
        _require(type(row) is dict and set(row)==required,
                 'MODULE_BATCH_BAD_ROW_SHAPE')
        name,sec,off,imod,ref=(row[k] for k in
            ('name','section','offset','module_index','reference_offset'))
        _require(type(name) is str and 0<len(name.encode('utf8'))<=1024 and '\0' not in name
                 and type(sec) is int and 0<sec<=65535 and type(off) is int and
                 0<=off<=0xffffffff and type(imod) is int and 0<=imod<=65534 and
                 type(ref) is int and 0<=ref<=0xffffffff,
                 'MODULE_BATCH_INVALID_ROW_VALUE')
        ids.append((name,sec,off,imod,ref))
    _require(len(set(ids))==len(ids),'MODULE_BATCH_DUPLICATE_IDENTITY')
    a,b,changed,ha,hb,old,new,old_rows,new_rows,mode,hs=_pair_tpi(
        source,candidate,max_streams=max_streams,max_type_bytes=max_type_bytes,
        max_records=max_records,max_total_bytes=max_total_bytes)
    _require(len(new_rows)==len(old_rows)+2 and type_index==old['end_index']+1,
             'MODULE_BATCH_TPI_APPEND_SHAPE')
    typemap={r.index:r for r in new['records']}
    _require(typemap[old['end_index']].kind==procedures.LF_ARGLIST and
             typemap[type_index].kind==procedures.LF_PROCEDURE,
             'MODULE_BATCH_TYPE_KINDS')
    decoded=procedures.decode_type(type_index,typemap)
    _require(not decoded.member and decoded.call==procedures.CV_CALL_NEAR_C and
             decoded.owner_type is None and decoded.this_type is None,
             'MODULE_BATCH_NON_PRIMITIVE_CALL')
    with PDB(source) as pre, PDB(candidate) as post:
        _require(pre.dbi()==post.dbi() and pre.info()['guid_bytes']==post.info()['guid_bytes'] and
                 pre.info()['age']==post.info()['age'], 'MODULE_BATCH_DBI_OR_IDENTITY_CHANGED')
        source_refs=module_symbols.references(pre,require_public=False)
        candidate_refs=module_symbols.references(post,require_public=False)
        _require(len(source_refs)==len(candidate_refs), 'MODULE_BATCH_REFERENCE_COUNT_CHANGED')
        pubcounts={}
        for p in pre.publics():
            k=(p.name,p.segment,p.offset)
            pubcounts[k]=pubcounts.get(k,0)+1
        _require(pre.publics()==post.publics(), 'MODULE_BATCH_PUBLICS_CHANGED')
        expected={}
        public_count=0
        used_slots=set()
        for name,sec,off,imod,ref_off in ids:
            eligible=[r for r in source_refs if (r.name,r.section,r.offset,
                       r.module_index,r.reference_offset)==(name,sec,off,imod,ref_off)]
            _require(len(eligible)==1 and eligible[0].type_index==0,
                     'MODULE_BATCH_MISSING_EXACT_UNTYPED_SOURCE')
            r=eligible[0]
            _require(r.module_stream>=5 and r.module_stream<len(a),
                     'MODULE_BATCH_INVALID_MODULE_STREAM')
            _require((r.module_stream,r.type_field_offset) not in used_slots,
                     'MODULE_BATCH_DUPLICATE_FIELD')
            used_slots.add((r.module_stream,r.type_field_offset))
            _require(pubcounts.get((name,sec,off),0)<=1,
                     'MODULE_BATCH_AMBIGUOUS_PUBLIC')
            public_count+=pubcounts.get((name,sec,off),0)
            if r.module_stream not in expected:
                _require(a[r.module_stream] is not None and b[r.module_stream] is not None,
                         'MODULE_BATCH_MISSING_MODULE_DATA')
                expected[r.module_stream]=bytearray(a[r.module_stream])
            old_data=expected[r.module_stream]
            pos=r.type_field_offset
            _require(0<=pos<=len(old_data)-4 and
                     struct.unpack_from('<I',old_data,pos)[0]==0,
                     'MODULE_BATCH_SOURCE_SLOT_NOT_ZERO')
            struct.pack_into('<I',old_data,pos,type_index)
        _require(public_count>=1,'MODULE_BATCH_NO_PUBLIC_ANCHOR')
        _require(len(expected)==1,'MODULE_BATCH_MULTI_MODULE_STREAM_UNVERIFIED')
        _require(not ({*expected.keys()} & {2,3,4,pre.dbi()['global_stream'],
                      pre.dbi()['public_stream'],pre.dbi()['symbol_stream']}),
                 'MODULE_BATCH_PRODUCER_STREAM_CONFLICT')
        expected_refs={(name,sec,off,imod,ref_off) for name,sec,off,imod,ref_off in ids}
        for before,after in zip(source_refs,candidate_refs):
            k=(before.name,before.section,before.offset,before.module_index,before.reference_offset)
            _require((before.name,before.section,before.offset,before.module_index,
                      before.module_stream,before.module_offset,before.reference_offset,
                      before.length,before.type_field_offset,before.record_kind,before.record_end)==
                     (after.name,after.section,after.offset,after.module_index,
                      after.module_stream,after.module_offset,after.reference_offset,
                      after.length,after.type_field_offset,after.record_kind,after.record_end),
                     'MODULE_BATCH_REFERENCE_METADATA_CHANGED')
            _require(after.type_index==(type_index if k in expected_refs else before.type_index),
                     'MODULE_BATCH_REFERENCE_TYPE_MISMATCH')
        _require(all(b[sid]==bytes(raw) for sid,raw in expected.items()),
                 'MODULE_BATCH_MODULE_BYTES_CHANGED')
        allowed={2,*expected.keys()}|({hs} if hs is not None else set())
        _require(changed==allowed,'MODULE_BATCH_UNEXPECTED_STREAMS')
        _require(all(a[i]==b[i] for i in range(len(a)) if i not in allowed),
                 'MODULE_BATCH_UNRELATED_STREAM_MUTATION')
    report=_base_report('SHARED_PRIMITIVE_PRODUCER_MODULE_S_PROCREF_BATCH',
                        ha,hb,changed,mode,old_rows,new_rows)
    report.update(association_count=len(ids),new_procedure_type_index=type_index,
                  module_streams=sorted(expected),public_anchor_count=public_count,
                  exact_module_byte_oracle_passed=True,
                  original_GSI_PSI_DBI_IPI_C13_preserved=True,
                  explicit_holds=['CALLER_EVIDENCE_DOES_NOT_CERTIFY_ABI',
                     'NO_PRODUCER_WIDE_REFERENCE_CLOSURE',
                     'NO_INDEX_REBUILD_OR_OLD_TYPE_RELOCATION',
                     'SOURCE_SYMBOLS_MUST_ALREADY_BE_BACKED_BY_S_PROCREF',
                     'NO_IDA_OR_SEED_PROMOTION'])
    return report
