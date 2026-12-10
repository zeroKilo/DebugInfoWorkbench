"""Pass 4c: bounded, independent structural candidate-differential checks.

Read-only and operation-specific. These checks never certify ABI semantics,
source evidence, unmodeled producer indexes, transactional writes or promotion.
"""
import struct
from .errors import PdbError
from .candidate_differential import (_require, _pair, _tpi_append_or_replacement,
    _differential_module_header, _differential_symbol_record)


def _pair_tpi(source, candidate, *, replaced=(), max_streams=4096,
              max_type_bytes=64*1024*1024, max_records=200000,
              max_total_bytes=512*1024*1024):
    a,b,changed,sha_a,sha_b=_pair(source,candidate,max_streams,max_type_bytes,
                                   max_records,max_total_bytes)
    old,new,old_rows,new_rows,changes,mode,hs=_tpi_append_or_replacement(
        a,b,replaced=replaced,max_records=max_records)
    return a,b,changed,sha_a,sha_b,old,new,old_rows,new_rows,mode,hs

def _base_report(scope, sha_a, sha_b, changed, mode, old_rows, new_rows):
    return dict(status='validated_operation_differential',scope=scope,
                source_sha256=sha_a,candidate_sha256=sha_b,
                changed_logical_streams=sorted(changed), tpi_hash_mode=mode,
                source_type_count=len(old_rows),candidate_type_count=len(new_rows),
                candidate_structurally_consistent_in_scope=True,
                semantic_and_abi_certified=False,full_reference_closure=False,
                graph_write_authorized=False,seed_promotion_authorized=False,
                rollback_verified=False)

def compare_enum_forward_completion(source,candidate,*,type_index,enumerators,
                 max_streams=4096,max_type_bytes=64*1024*1024,
                 max_records=200000,max_total_bytes=512*1024*1024):
    """Exactly one LF_ENUM forward -> same-index complete LF_ENUM plus field list.

    The enumerator list is independent caller evidence, not inferred solely from
    the new record. Changes to an enum's underlying type or unique name fail.
    """
    from . import codeview,enum_diagnostics
    _require(type(type_index)==int and type_index>=0x1000,'INVALID_ENUM_INDEX')
    _require(isinstance(enumerators,(tuple,list)) and 0<len(enumerators)<=65535,
             'INVALID_ENUM_EXPECTATIONS')
    expected=[];seen=set()
    for item in enumerators:
        _require(isinstance(item,(tuple,list)) and len(item)==2 and
                 isinstance(item[0],str) and item[0] and '\0' not in item[0] and
                 type(item[1])==int and item[0] not in seen,'INVALID_ENUM_EXPECTATIONS')
        seen.add(item[0]);expected.append((item[0],item[1]))
    a,b,changed,ha,hb,old,new,old_rows,new_rows,mode,hs=_pair_tpi(
        source,candidate,replaced=(type_index,),max_streams=max_streams,
        max_type_bytes=max_type_bytes,max_records=max_records,max_total_bytes=max_total_bytes)
    _require(type_index<old['end_index'],'ENUM_INDEX_OUT_OF_RANGE')
    prior=old['records'][type_index-old['first_index']]
    after=new['records'][type_index-new['first_index']]
    initial=enum_diagnostics.decode_enum_header(prior)
    final=enum_diagnostics.decode_enum_header(after)
    _require(initial['forward'] and initial['properties'] in (0x80,0x280) and
             initial['count']==0 and initial['field_list']==0,'SOURCE_NOT_ENUM_FORWARD')
    _require(not final['forward'] and
             final['properties']==(initial['properties']&~0x80) and
             final['name']==initial['name'] and
             final['unique_name']==initial['unique_name'] and
             final['underlying']==initial['underlying'] and
             final['count']==len(expected),'ENUM_COMPLETION_IDENTITY_CHANGED')
    _require(final['field_list']>=old['end_index'] and
             final['field_list']<new['end_index'],'ENUM_FIELDLIST_NOT_APPENDED')
    field=new['records'][final['field_list']-new['first_index']]
    _require(field.kind==0x1203,'ENUM_FIELDLIST_WRONG_KIND')
    members,complete=codeview.parse_fieldlist(field.payload)
    _require(complete and len(members)==len(expected) and
             all(m.kind==0x1502 for m in members),
             'ENUM_FIELDLIST_UNSUPPORTED')
    _require([(m.name,m.offset) for m in members]==expected,
             'ENUM_VALUES_NOT_AS_EXPECTED')
    allowed={2}|({hs} if hs is not None else set())
    _require(changed==allowed,'UNEXPECTED_LOGICAL_STREAM_CHANGES')
    out=_base_report('ONE_SAME_INDEX_ENUM_FORWARD',ha,hb,changed,mode,old_rows,new_rows)
    out.update(completed_type_index=type_index,enum_name=final['name'],
               enumerator_count=len(expected),underlying_type_index=final['underlying'],
               field_list_type_index=final['field_list'],
               historical_records_preserved=len(old_rows)-1,
               explicit_holds=['ENUM_SOURCE_SEMANTICS_UNCERTIFIED',
                   'UNKNOWN_UNDERLYING_REPAIR_NOT_ADMITTED',
                   'NO_ARBITRARY_CROSS_STREAM_REINDEX',
                   'NO_GRAPH_WRITE_OR_ROLLBACK_CERTIFICATION'])
    return out

def compare_direct_procedure_type_patch(source,candidate,*,name,section,offset,
                 type_index,max_streams=4096,max_type_bytes=64*1024*1024,
                 max_records=200000,max_total_bytes=512*1024*1024):
    """Append signature types and patch exactly one untyped direct S_[GL]PROC32.

    Other historical TPI rows, symbol bytes and unrelated streams are immutable.
    Does not cover S_PROCREF-linked procedures or changing pre-existing type IDs.
    """
    from . import pdb as pdb_module,procedures
    _require(isinstance(name,str) and name and '\0' not in name and
             type(section)==int and 0<section<=65535 and
             type(offset)==int and 0<=offset<=0xffffffff and
             type(type_index)==int and type_index>=0x1000,
             'INVALID_PROCEDURE_EXPECTATION')
    a,b,changed,ha,hb,old,new,old_rows,new_rows,mode,hs=_pair_tpi(
        source,candidate,max_streams=max_streams,max_type_bytes=max_type_bytes,
        max_records=max_records,max_total_bytes=max_total_bytes)
    _require(old['end_index']<=type_index<new['end_index'],'PROCEDURE_TYPE_NOT_APPENDED')
    procedure=procedures.decode_type(type_index,{r.index:r for r in new['records']})
    _require(procedure.type_index==type_index,'INVALID_APPENDED_PROCEDURE')
    with pdb_module.PDB(source) as p:
        symbols_id=p.dbi()['symbol_stream']
    _require(symbols_id not in (0xffff,1,2,3,4) and symbols_id<len(a),
             'INVALID_DIRECT_SYMBOL_STREAM')
    original=a[symbols_id];candidate_symbols=b[symbols_id]
    _require(original is not None and candidate_symbols is not None and
             len(original)==len(candidate_symbols),'DIRECT_SYMBOL_SIZE_CHANGED')
    identity=(name,section,offset)
    matches=[r for r in procedures.direct_records(original)
             if (r.name,r.segment,r.offset)==identity]
    _require(len(matches)==1 and matches[0].type_index==0,'SOURCE_NOT_UNTYPED_DIRECT_PROCEDURE')
    slot=matches[0].type_field_offset
    _require(0<=slot<=len(original)-4,'DIRECT_TYPE_SLOT_OUT_OF_RANGE')
    expected=bytearray(original)
    struct.pack_into('<I',expected,slot,type_index)
    _require(candidate_symbols==bytes(expected),'DIRECT_SYMBOL_PATCH_NOT_EXACT')
    after_matches=[r for r in procedures.direct_records(candidate_symbols)
                   if (r.name,r.segment,r.offset)==identity]
    _require(len(after_matches)==1 and after_matches[0].type_index==type_index,
             'DIRECT_SYMBOL_READBACK_MISMATCH')
    allowed={2,symbols_id}|({hs} if hs is not None else set())
    _require(changed==allowed,'UNEXPECTED_LOGICAL_STREAM_CHANGES')
    out=_base_report('ONE_UNTYPED_DIRECT_PROCEDURE_TYPE_PATCH',ha,hb,
                     changed,mode,old_rows,new_rows)
    out.update(procedure_identity={'name':name,'section':section,'offset':offset},
               type_index=type_index,source_type_slot_zero=True,
               symbol_stream=symbols_id,source_type_slot_byte_offset=slot,
               explicit_holds=['PROCEDURE_ABI_AND_RANGE_UNCERTIFIED',
                               'OTHER_SYMBOL_TYPES_NOT_CERTIFIED',
                               'NO_GRAPH_WRITE_OR_ROLLBACK_CERTIFICATION'])
    return out

def compare_procedure_batch_association(source,candidate,*,associations,
                 max_streams=4096,max_type_bytes=64*1024*1024,
                 max_records=200000,max_total_bytes=512*1024*1024):
    """Exact canonical batch S_PUB32 -> module procedure/S_PROCREF differential.

    Each row: {name, section, offset, module_index, type_index, length}.
    The independent expected stream appends are reconstructed without using the
    public-procedure batch writer. Existing stream bytes remain immutable.
    """
    from . import pdb as pdb_module,procedures,module_symbols,gsi,public_procedures
    _require(isinstance(associations,(list,tuple)) and 1<=len(associations)<=256,
             'INVALID_BATCH_COUNT')
    canonical=[];ids=set()
    keys={'name','section','offset','module_index','type_index','length'}
    for row in associations:
        _require(isinstance(row,dict) and keys<=set(row),'INVALID_BATCH_ROW')
        name,section,offset,imod,typ,length=(row[k] for k in
            ('name','section','offset','module_index','type_index','length'))
        _require(isinstance(name,str) and name and '\0' not in name and
                 type(section)==int and 0<section<=65535 and
                 type(offset)==int and 0<=offset<=0xffffffff and
                 type(imod)==int and imod>=0 and
                 type(typ)==int and typ>=0x1000 and
                 type(length)==int and 0<length<=0xffffffff and
                 offset+length<=0x100000000,'INVALID_BATCH_ROW')
        identity=(name,section,offset)
        _require(identity not in ids,'DUPLICATE_BATCH_PUBLIC')
        ids.add(identity);canonical.append((identity,imod,typ,length))
    canonical.sort(key=lambda row:(row[0][1],row[0][2],row[0][0],row[1]))
    a,b,changed,ha,hb,old,new,old_rows,new_rows,mode,hs=_pair_tpi(
        source,candidate,max_streams=max_streams,max_type_bytes=max_type_bytes,
        max_records=max_records,max_total_bytes=max_total_bytes)
    _require(len(new_rows)>len(old_rows),'NO_APPENDED_PROCEDURE_TYPE')
    all_types={r.index:r for r in new['records']}
    for _,_,typ,_ in canonical:
        _require(old['end_index']<=typ<new['end_index'],'BATCH_TYPE_NOT_APPENDED')
        _require(procedures.decode_type(typ,all_types).type_index==typ,
                 'INVALID_BATCH_TYPE')
    with pdb_module.PDB(source) as pre,pdb_module.PDB(candidate) as post:
        _require(pre.dbi()==post.dbi(),'DBI_STREAM_LINKAGE_CHANGED')
        mods=module_symbols.modules(pre)
        dbi=bytearray(a[3]);global_id=pre.dbi()['symbol_stream']
        gsi_id=pre.dbi()['global_stream'];psi_id=pre.dbi()['public_stream']
        _require(all(x not in (0xffff,1,2,3,4) and x<len(a) for x in
                     (global_id,gsi_id,psi_id)) and len({global_id,gsi_id,psi_id})==3,
                 'INVALID_GLOBAL_STREAM_LAYOUT')
        _require(a[psi_id]==b[psi_id] and pre.publics()==post.publics(),
                 'PSI_OR_PUBLICS_CHANGED')
        pub_counts={}
        for p in pre.publics():
            key=(p.name,p.segment,p.offset)
            pub_counts[key]=pub_counts.get(key,0)+1
        expected_modules={}
        expected_trailers={}
        expected_globals=bytearray(a[global_id])
        appended=[];used_streams={}
        for identity,imod,typ,length in canonical:
            name,section,offset=identity
            _require(pub_counts.get(identity)==1,'BATCH_PUBLIC_NOT_UNIQUE')
            _require(imod<len(mods),'BATCH_MODULE_OUT_OF_RANGE')
            mod=mods[imod]
            msid=mod.stream
            _require(msid not in (0xffff,1,2,3,4,global_id,gsi_id,psi_id) and msid<len(a),
                     'BATCH_MODULE_STREAM_CONFLICT')
            _require(msid not in used_streams or used_streams[msid]==imod,
                     'BATCH_MODULE_ALIAS')
            used_streams[msid]=imod
            if msid not in expected_modules:
                _require(a[msid] is not None and len(a[msid])%4==0,
                         'BATCH_MODULE_STREAM_INVALID')
                desc=_differential_module_header(a[3],imod)
                region,trailer,_=public_procedures._split_line_free_module(a[msid],*struct.unpack_from('<III',a[3],desc+36))
                expected_modules[msid]=bytearray(region)
                expected_trailers[msid]=trailer
            stream=expected_modules[msid]
            modoff=len(stream)
            rawname=name.encode('utf-8')+b'\0'
            body=struct.pack('<6I',0,0,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname
            temp=_differential_symbol_record(procedures.S_GPROC32,body)
            scope_end=modoff+len(temp)
            body=struct.pack('<6I',0,scope_end,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname
            proc=_differential_symbol_record(procedures.S_GPROC32,body)
            end=_differential_symbol_record(6,b'')
            stream.extend(proc);stream.extend(end)
            desc=_differential_module_header(bytes(dbi),imod)
            original_size=struct.unpack_from('<I',dbi,desc+36)[0]
            _require(original_size+len(proc)+len(end)<=0xffffffff,'BATCH_DBI_COUNT_OVERFLOW')
            struct.pack_into('<I',dbi,desc+36,original_size+len(proc)+len(end))
            ref_off=len(expected_globals)
            _require(ref_off<=0xffffffff,'BATCH_GLOBAL_OFFSET_OVERFLOW')
            ref=_differential_symbol_record(module_symbols.S_PROCREF,
                    struct.pack('<IIH',0,modoff,imod+1)+rawname)
            expected_globals.extend(ref)
            appended.append((identity,imod,msid,modoff,ref_off,typ,length))
        _require(b[3]==bytes(dbi),'BATCH_DBI_REBUILD_MISMATCH')
        _require(b[global_id]==bytes(expected_globals),'BATCH_GLOBAL_APPEND_MISMATCH')
        for msid,expected in expected_modules.items():
            _require(b[msid]==bytes(expected)+expected_trailers[msid],'BATCH_MODULE_APPEND_MISMATCH')
        _require(b[gsi_id]==gsi.rebuild(bytes(expected_globals)),'BATCH_GSI_REBUILD_MISMATCH')
        old_refs=module_symbols.references(pre,require_public=False)
        new_refs=module_symbols.references(post,require_public=False)
        _require(new_refs[:len(old_refs)]==old_refs and
                 len(new_refs)==len(old_refs)+len(canonical),
                 'BATCH_REFERENCE_COUNT_MISMATCH')
        for row,rec in zip(appended,new_refs[len(old_refs):]):
            identity,imod,msid,modoff,ref_off,typ,length=row
            _require((rec.name,rec.section,rec.offset,rec.module_index,
                      rec.module_stream,rec.module_offset,rec.reference_offset,
                      rec.type_index,rec.length)==
                     (identity[0],identity[1],identity[2],imod,msid,modoff,ref_off,typ,length),
                     'BATCH_REFERENCE_READBACK_MISMATCH')
        allowed={2,3,global_id,gsi_id,*expected_modules}|({hs} if hs is not None else set())
        _require(changed==allowed,'UNEXPECTED_LOGICAL_STREAM_CHANGES')
    out=_base_report('CANONICAL_MULTI_PUBLIC_PROCEDURE_ASSOCIATION',ha,hb,
                     changed,mode,old_rows,new_rows)
    out.update(association_count=len(canonical),module_streams=sorted(expected_modules),
               wire_imods=sorted({imod+1 for _,imod,_,_ in canonical}),
               existing_publics_preserved=True,
               explicit_holds=['EXTERNAL_PUBLIC_RANGE_ABI_NOT_CERTIFIED',
                               'PRODUCER_SPECIFIC_PSI_LAYOUTS_HELD',
                               'NO_GENERAL_GRAPH_WRITE_OR_ROLLBACK_CERTIFICATION'])
    return out
