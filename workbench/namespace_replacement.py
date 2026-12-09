"""Fail-closed, same-slot TPI namespace replacement for indexed MSF7 PDBs.

A complete, independently authored graph is mapped bijectively onto every
existing type slot. No TPI/ IPI index relocation or namespace compaction occurs.
Only explicitly decoded CodeView reference shapes can be rewritten. External
IPI, DBI, module, and symbol streams remain byte-identical. This is a candidate
serializer, NOT ABI, source, or third-party importer certification.
"""
from pathlib import Path
import struct
from .errors import PdbError
from . import codeview, indexed_tpi, msf
from .util import file_sha256

UDT_KINDS={codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION,codeview.LF_ENUM}
SUPPORT={0x000a,0x1001,0x1002,0x1008,0x1009,0x1201,0x1203,0x1205,
         0x1503,*UDT_KINDS}


def _read_tpi(value):
    if isinstance(value,(bytes,bytearray)):
        return bytes(value)
    if hasattr(value,'tpi_bytes'):
        return bytes(value.tpi_bytes)
    return Path(value).read_bytes()


def _pad_to(payload,pos):
    while pos<len(payload) and payload[pos]>=0xf0:
        pos+=1
    return pos


def _end_name(payload,pos):
    if pos<0 or pos>=len(payload):raise PdbError('truncated_fieldlist_name')
    end=payload.find(b'\x00',pos)
    if end<0:raise PdbError('unterminated_fieldlist_name')
    return end+1


def _field_refs(payload):
    """TypeIndex byte positions inside a bounded field-list payload."""
    pos=0;refs=[]
    while pos<len(payload):
        pos=_pad_to(payload,pos)
        if pos==len(payload):break
        if pos+2>len(payload):raise PdbError('truncated_fieldlist_leaf')
        kind=struct.unpack_from('<H',payload,pos)[0]
        if kind==codeview.LF_MEMBER:
            if pos+8>len(payload):raise PdbError('truncated_fieldlist_member')
            refs.append(pos+4)
            _,end=codeview.numeric_leaf(payload,pos+8)
            if end<=pos+8:raise PdbError('unsupported_fieldlist_member_offset')
            pos=_end_name(payload,end)
        elif kind==0x150e:  # LF_STMEMBER
            if pos+8>len(payload):raise PdbError('truncated_fieldlist_static_member')
            refs.append(pos+4);pos=_end_name(payload,pos+8)
        elif kind==codeview.LF_BCLASS:
            if pos+8>len(payload):raise PdbError('truncated_fieldlist_base')
            refs.append(pos+4)
            val,end=codeview.numeric_leaf(payload,pos+8)
            if val is None:raise PdbError('unsupported_fieldlist_base_offset')
            pos=end
        elif kind in (codeview.LF_VBCLASS,codeview.LF_IVBCLASS):
            if pos+12>len(payload):raise PdbError('truncated_fieldlist_virtual_base')
            refs.extend((pos+4,pos+8))
            val,end=codeview.numeric_leaf(payload,pos+12)
            if val is None:raise PdbError('unsupported_fieldlist_virtual_base_offset')
            val,end=codeview.numeric_leaf(payload,end)
            if val is None:raise PdbError('unsupported_fieldlist_virtual_base_index')
            pos=end
        elif kind==codeview.LF_VFUNCTAB:
            if pos+8>len(payload) or struct.unpack_from('<H',payload,pos+2)[0]:
                raise PdbError('unsupported_fieldlist_vfunctab')
            refs.append(pos+4);pos+=8
        elif kind==0x1502:  # LF_ENUMERATE
            if pos+4>len(payload):raise PdbError('truncated_fieldlist_enumerator')
            val,end=codeview.numeric_leaf(payload,pos+4)
            if val is None:raise PdbError('unsupported_fieldlist_enumerator_value')
            pos=_end_name(payload,end)
        else:
            raise PdbError('unsupported_fieldlist_leaf:0x%x'%kind)
    return refs


def _type_refs(raw):
    if len(raw)<4 or len(raw)%4 or struct.unpack_from('<H',raw)[0]+2!=len(raw):
        raise PdbError('malformed_namespace_record')
    kind=struct.unpack_from('<H',raw,2)[0]
    if kind not in SUPPORT:raise PdbError('unsupported_namespace_leaf:0x%x'%kind)
    p=raw[4:];length=len(p)
    if kind==0x000a:
        from . import repair
        r=codeview.decode_type(0x1000,kind,p)
        repair._validate_vtshape(r)
        return []
    if kind in (0x1001,0x1002,0x1205):
        if length<8 or (kind==0x1002 and length!=8):raise PdbError('unsupported_type_reference_length')
        return [0]
    if kind==0x1503:
        if length<10:raise PdbError('truncated_array_record')
        size,pos=codeview.numeric_leaf(p,8)
        if size is None or _end_name(p,pos)>length:raise PdbError('unsupported_array_extent')
        return [0,4]
    if kind==0x1008:
        if length!=12:raise PdbError('unsupported_procedure_record_length')
        return [0,8]
    if kind==0x1009:
        if length!=24:raise PdbError('unsupported_member_procedure_record_length')
        return [0,4,8,16]
    if kind==0x1201:
        if length<4:raise PdbError('malformed_arglist')
        n=struct.unpack_from('<I',p)[0]
        if n>65535 or length!=4+4*n:raise PdbError('unsupported_arglist_length')
        return list(range(4,length,4))
    if kind==0x1203:return _field_refs(p)
    if kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE):
        if length<18:raise PdbError('truncated_udt_record')
        return [4,8,12]
    if kind==codeview.LF_UNION:
        if length<10:raise PdbError('truncated_union_record')
        return [4]
    if kind==codeview.LF_ENUM:
        if length<14:raise PdbError('truncated_enum_record')
        return [4,8]
    raise PdbError('unsupported_namespace_reference_shape')


def _rewrite(raw,mapping,source_index_count):
    refs=_type_refs(raw)
    updated=bytearray(raw)
    for at in refs:
        idx=struct.unpack_from('<I',updated,4+at)[0]
        if idx==0:continue
        if idx<0x1000:continue  # CodeView primitive type or special identity
        if idx>=0x1000+source_index_count:
            raise PdbError('dangling_fresh_type_index:0x%x'%idx)
        if idx not in mapping:raise PdbError('unmapped_fresh_type_index:0x%x'%idx)
        struct.pack_into('<I',updated,4+at,mapping[idx])
    return bytes(updated)


def _raw_records(tpi):
    data=codeview.parse_tpi(tpi)
    if data['first_index']!=0x1000:raise PdbError('unsupported_namespace_index_base')
    pos=struct.unpack_from('<I',tpi,4)[0]
    rows=[]
    for _ in data['records']:
        length=struct.unpack_from('<H',tpi,pos)[0]+2
        rows.append(tpi[pos:pos+length]);pos+=length
    if pos!=len(tpi):raise PdbError('trailing_namespace_tpi_data')
    return data,rows


def _udt_unique_name(record):
    """Extract CV unique identity without inventing one for unnamed records."""
    if record.kind not in UDT_KINDS:return None
    props=struct.unpack_from('<H',record.payload,2)[0]
    if not props&0x200:return None
    if record.kind==codeview.LF_ENUM:pos=12
    elif record.kind==codeview.LF_UNION:_,pos=codeview.numeric_leaf(record.payload,8)
    else:_,pos=codeview.numeric_leaf(record.payload,16)
    if pos is None:raise PdbError('unsupported_udt_size_encoding')
    end=record.payload.find(b'\x00',pos)
    if end<0:raise PdbError('malformed_udt_name')
    uniqueend=record.payload.find(b'\x00',end+1)
    if uniqueend<=end+1:raise PdbError('malformed_unique_udt_identity')
    return record.payload[end+1:uniqueend]


def _proof(evidence,changed):
    if not isinstance(evidence,dict):raise PdbError('namespace_evidence_dictionary_required')
    for key in ('source','abi','mapping'):
        if not isinstance(evidence.get(key),str) or not evidence[key].strip():
            raise PdbError('missing_namespace_evidence:'+key)
    per=evidence.get('indices')
    if not isinstance(per,dict):raise PdbError('per_index_namespace_evidence_required')
    for i in changed:
        note=per.get(i,per.get(hex(i)))
        if not isinstance(note,str) or not note.strip():
            raise PdbError('missing_changed_type_evidence:0x%x'%i)


def _plan(source,graph,mapping,evidence):
    from .pdb import PDB
    from . import indexed_tpi
    if not isinstance(mapping,dict):raise PdbError('explicit_one_to_one_type_index_mapping_required')
    with PDB(source) as pdb:
        # IPI is not edited or relocated; require its original framing to parse
        # before allowing any TPI namespace candidate.
        pdb.ipi()
        old_tpi=pdb.msf.read_stream(2)
        hs=struct.unpack_from('<H',old_tpi,20)[0]
        if hs==0xffff:raise PdbError('namespace_replacement_requires_supported_indexed_TPI')
        original_hash=pdb.msf.read_stream(hs)
        indexed_tpi.inspect(old_tpi,original_hash)
        parsed_old,old_rows=_raw_records(old_tpi)
    parsed_new,new_rows=_raw_records(_read_tpi(graph))
    original_indices={r.index for r in parsed_old['records']}
    fresh_indices={r.index for r in parsed_new['records']}
    if (len(original_indices)!=len(fresh_indices) or set(mapping)!=fresh_indices or
            set(mapping.values())!=original_indices or
            any(type(k)!=int or type(v)!=int for k,v in mapping.items())):
        raise PdbError('namespace_mapping_must_bijectively_cover_every_old_and_fresh_type_slot')
    original_by={r.index:r for r in parsed_old['records']}
    new_by={r.index:r for r in parsed_new['records']}
    rewritten={}
    for src_idx,dst_idx in mapping.items():
        new=new_by[src_idx];old=original_by[dst_idx]
        if new.kind!=old.kind:raise PdbError('namespace_kind_changed_at:0x%x'%dst_idx)
        if new.name!=old.name or new.forward!=old.forward or new.size!=old.size:
            raise PdbError('namespace_identity_or_size_changed_at:0x%x'%dst_idx)
        if new.kind in UDT_KINDS:
            # Same-name identities may still have distinct unique names or
            # producer properties. Never change their identity implicitly.
            if struct.unpack_from('<H',new.payload,2)[0]!=struct.unpack_from('<H',old.payload,2)[0]:
                raise PdbError('namespace_udt_properties_changed_at:0x%x'%dst_idx)
            if _udt_unique_name(new)!=_udt_unique_name(old):
                raise PdbError('namespace_unique_identity_changed_at:0x%x'%dst_idx)
        if new.kind==codeview.LF_ENUM:
            if struct.unpack_from('<I',new.payload,4)[0]!=struct.unpack_from('<I',old.payload,4)[0]:
                raise PdbError('namespace_enum_underlying_changed_at:0x%x'%dst_idx)
        rewritten[dst_idx]=_rewrite(new_rows[src_idx-0x1000],mapping,len(new_rows))
    dest_rows=[rewritten[r.index] for r in parsed_old['records']]
    changed=[r.index for r,row in zip(parsed_old['records'],dest_rows)
             if row!=old_rows[r.index-0x1000]]
    _proof(evidence,changed)
    tpi,hashdata=indexed_tpi.build(old_tpi,original_hash,dest_rows,changed)
    return {'candidate_tpi':tpi,'candidate_hash':hashdata,'hash_stream_index':hs,
            'changed_indices':changed,'original_count':len(old_rows),'fresh_count':len(new_rows),
            'mapping':dict(sorted(mapping.items())),'tpi_mode':'indexed_v80_full_slot_preserving',
            'changed_streams':[2,hs],'candidate_only':True,
            'ipi_relocated':False,'external_index_relocated':False}


def assess_namespace_replacement(source,graph,mapping,*,evidence):
    """Pure fail-closed assessment; never writes source or candidate PDB."""
    try:
        plan=_plan(source,graph,mapping,evidence)
        return {k:v for k,v in plan.items() if k not in ('candidate_tpi','candidate_hash')} | {'status':'ready','holds':[]}
    except (PdbError,ValueError,TypeError,UnicodeError,struct.error,OSError) as exc:
        return {'status':'held','holds':[{'reason':str(exc)}],
                'candidate_only':True,'ipi_relocated':False,'external_index_relocated':False}


def validate_namespace_candidate(source,candidate,plan):
    """Independent raw-MSF identity, changed-stream and full TPI graph readback."""
    from .pdb import PDB
    from . import indexed_tpi
    errors=[]
    try:
        with PDB(source) as old,PDB(candidate) as new:
            a,b=old.info(),new.info()
            old.ipi();new.ipi()
            if any(a[k]!=b[k] for k in ('version','signature','age','guid_bytes')):
                errors.append('pdb_identity_changed')
            if len(old.msf.streams)!=len(new.msf.streams):errors.append('stream_directory_changed')
            changed=[]
            for i in range(min(len(old.msf.streams),len(new.msf.streams))):
                if old.msf.read_stream(i)!=new.msf.read_stream(i):changed.append(i)
            if set(changed)-{2,plan['hash_stream_index']}:
                errors.append('unexpected_non_tpi_stream_change:'+str(changed))
            if new.msf.read_stream(2)!=plan['candidate_tpi'] or new.msf.read_stream(plan['hash_stream_index'])!=plan['candidate_hash']:
                errors.append('candidate_tpi_or_hash_not_expected')
            actual=indexed_tpi.inspect(new.msf.read_stream(2),new.msf.read_stream(plan['hash_stream_index']))
            oldmeta=indexed_tpi.inspect(old.msf.read_stream(2),old.msf.read_stream(plan['hash_stream_index']))
            if len(actual['records'])!=len(oldmeta['records']):errors.append('type_index_count_changed')
            for j,(before,after) in enumerate(zip(oldmeta['records'],actual['records'])):
                if before!=after and j+0x1000 not in plan['changed_indices']:
                    errors.append('unapproved_changed_type:0x%x'%(j+0x1000))
                # A candidate must parse every embedded TypeIndex with no dangling graph edges.
                for at in _type_refs(after):
                    v=struct.unpack_from('<I',after,4+at)[0]
                    if v>=0x1000 and v>=0x1000+len(actual['records']):
                        errors.append('dangling_type_index:0x%x'%(j+0x1000))
            if old.publics()!=new.publics():errors.append('publics_changed')
            if old.symbol_record_count()!=new.symbol_record_count():errors.append('symbol_count_changed')
    except Exception as exc:
        errors.append(type(exc).__name__+':'+str(exc))
    return {'passed':not errors,'errors':errors,
            'changed_indices':plan['changed_indices'],
            'allowed_streams':plan['changed_streams'],
            'changed_streams':changed if 'changed' in locals() else [],
            'source_sha256':file_sha256(source),
            'candidate_sha256':file_sha256(candidate) if Path(candidate).is_file() else None,
            'candidate_only':True,'importer_verified':False,'abi_certified':False}


def replace_namespace(source,graph,mapping,candidate,*,evidence):
    """Write and independently read back a disposable same-index namespace candidate.

    `mapping` maps every fresh 0x1000+ type index onto one original type index.
    Named UDT identity, original type count and native size must remain fixed.
    This is NOT compaction/reindexing or cross-stream IPI/symbol remapping.
    """
    candidate=Path(candidate);source=Path(source)
    if candidate.resolve()==source.resolve():raise PdbError('cannot_overwrite_source_PDB')
    if candidate.exists():raise PdbError('candidate_destination_already_exists')
    plan=_plan(source,graph,mapping,evidence)
    try:
        msf.clone_with_replacements(source,candidate,{2:plan['candidate_tpi'],
            plan['hash_stream_index']:plan['candidate_hash']})
        report=validate_namespace_candidate(source,candidate,plan)
        if not report['passed']:raise PdbError('namespace_candidate_validation_failed:'+str(report['errors']))
        report.update({'status':'candidate_only','mapping_count':len(plan['mapping']),
                       'changed_streams':report['changed_streams'],
                       'tpi_mode':plan['tpi_mode']})
        return report
    except Exception:
        candidate.unlink(missing_ok=True)
        raise
