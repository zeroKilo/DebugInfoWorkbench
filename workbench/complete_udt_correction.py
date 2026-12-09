"""EXPERIMENTAL source-pinned complete native UDT scalar-type corrections.

Only 1..8 same-width LF_MEMBER primitive TypeIndex slots inside ONE already
complete, gap-free LF_STRUCTURE / LF_CLASS are replaced at their existing byte
positions. Original type indices, UDT geometry and all unrelated streams stay
unchanged; caller evidence, not this serializer, establishes C++ semantics.
"""
import os
import struct
from pathlib import Path

from . import codeview, indexed_tpi, msf
from .candidate_transaction import _sha, _HASH
from .editing import BUILTINS
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .complete_udt_correction_differential import compare_complete_udt_correction


def _fail(reason):
    raise PdbError('COMPLETE_UDT_CORRECTION_' + reason)


def _normalized(corrections):
    if type(corrections) not in (list,tuple) or not 1<=len(corrections)<=8:
        _fail('CORRECTION_COUNT_BUDGET')
    valid={key:pair for key,pair in BUILTINS.items() if key!='bool8'}
    result=[];used=set()
    for raw in corrections:
        if type(raw) is not dict or set(raw)!={'name','offset','old_type','new_type'}:
            _fail('INVALID_CORRECTION_DECLARATION')
        label,off,old,new=(raw[k] for k in ('name','offset','old_type','new_type'))
        if type(label) is not str or not label or '\x00' in label or len(label.encode('utf-8'))>256 or label in used:
            _fail('DUPLICATE_OR_INVALID_MEMBER_NAME')
        if type(off) is not int or off<0 or type(old) is not str or type(new) is not str or old not in valid or new not in valid:
            _fail('UNSUPPORTED_MEMBER_INDEX_OR_TYPE')
        oldti,oldsize=valid[old];newti,newsize=valid[new]
        if oldti==newti or oldsize!=newsize:
            _fail('REPLACEMENT_MUST_CHANGE_TYPE_WITH_EQUAL_WIDTH')
        used.add(label);result.append((label,off,oldti,newti,old,new))
    return tuple(sorted(result,key=lambda r:(r[1],r[0])))


def _members_exact(raw):
    """Read the complete LF_MEMBER-only fieldlist and identify physical slots."""
    if len(raw)<12 or struct.unpack_from('<HH',raw)[1]!=0x1203:
        _fail('SOURCE_NOT_FIELDLIST')
    payload=raw[4:];pos=0;found=[]
    while pos<len(payload):
        if pos+10>len(payload):_fail('TRUNCATED_MEMBER_RECORD')
        kind,attrs,typ=struct.unpack_from('<HHI',payload,pos)
        if kind!=codeview.LF_MEMBER or attrs!=3:_fail('UNSUPPORTED_MEMBER_SHAPE')
        off,end=codeview.numeric_leaf(payload,pos+8)
        if type(off) is not int or off<0 or end<=pos+8:_fail('INVALID_MEMBER_OFFSET_LEAF')
        term=payload.find(b'\x00',end)
        if term<end:_fail('UNTERMINATED_MEMBER_NAME')
        try:name=payload[end:term].decode('utf-8','strict')
        except UnicodeError:_fail('INVALID_MEMBER_UTF8')
        pad=(-term-1)%4
        if payload[term+1:term+1+pad]!=bytes(range(0xf0+pad,0xf0,-1)):
            _fail('UNSUPPORTED_MEMBER_PADDING')
        found.append((name,off,typ,pos+8))  # complete-record TypeIndex slot
        pos=term+1+pad
    return found


def publish_complete_udt_correction(source,output,*,expected_source_sha256,
                                    type_index,name,corrections,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_SHA256')
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _fail('INVALID_COMPLETE_UDT_IDENTITY')
    if type(evidence) is not dict or set(evidence)!={'declaration','layout'} or any(
            type(value) is not str or not value.strip() or len(value.encode('utf-8'))>2048
            for value in evidence.values()):
        _fail('EXTERNAL_DECLARATION_AND_LAYOUT_EVIDENCE_REQUIRED')
    corrections=_normalized(corrections)
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT_AND_LOCAL')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    from .types import TypeIndex
    with PDB(source) as prior:
        graph,_=prior.reference_graph_tpi()
        if prior.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_INVALID')
        recordset=prior.tpi()['records']
        meta=inspect_source_udt(recordset,type_index)
        if meta['name']!=name:_fail('COMPLETE_UDT_NAME_MISMATCH')
        field_index=meta['field_list_index']
        owners=[r for r in recordset if r.kind in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION)
                and not r.forward and r.field_list==field_index]
        if len(owners)!=1 or owners[0].index!=type_index:
            _fail('FIELDLIST_NOT_UNIQUELY_OWNED')
        raw=prior.msf.read_stream(2)
        hs,aux=struct.unpack_from('<HH',raw,20)
        hashed=hs!=0xffff
        if aux!=0xffff:_fail('UNSUPPORTED_TPI_AUX_HASH_STREAM')
        if hashed:
            if hs in (0,1,2,3,4) or hs>=len(prior.msf.streams):
                _fail('HASH_STREAM_NOT_SUPPORTED')
            hashraw=prior.msf.read_stream(hs)
            records=indexed_tpi.inspect(raw,hashraw)['records']
        else:
            if hs!=0xffff:_fail('INVALID_HASHLESS_METADATA')
            header=struct.unpack_from('<I',raw,4)[0]
            if header!=56 or struct.unpack_from('<I',raw,8)[0]!=0x1000:
                _fail('UNSUPPORTED_HASHLESS_HEADER')
            records=[];pos=header
            for row in recordset:
                count=struct.unpack_from('<H',raw,pos)[0]+2
                if count<4 or count%4 or pos+count>len(raw):_fail('INVALID_HASHLESS_RECORD')
                records.append(raw[pos:pos+count]);pos+=count
            if pos!=len(raw):_fail('TRAILING_HASHLESS_DATA')
        target=records[field_index-0x1000]
        if target[4:]!=TypeIndex(recordset).get(field_index).payload:
            _fail('RAW_DECODED_FIELDLIST_DISAGREEMENT')
        members=_members_exact(target)
        old_members={(m[0],m[1]):m for m in members}
        if len(members)!=len(old_members):_fail('DUPLICATE_SOURCE_MEMBER')
        edits=[]
        for label,off,oldti,newti,old,new in corrections:
            found=old_members.get((label,off))
            if found is None or found[2]!=oldti:
                _fail('CORRECTION_NOT_MATCHED_TO_EXACT_SOURCE_MEMBER')
            edits.append((found[3],oldti,newti))
        modified=bytearray(target)
        for at,oldti,newti in edits:
            if struct.unpack_from('<I',modified,at)[0]!=oldti:_fail('STALE_MEMBER_TYPE_INDEX')
            struct.pack_into('<I',modified,at,newti)
        modified=bytes(modified)
        if modified==target:_fail('NO_CHANGE')
        rows=list(records);rows[field_index-0x1000]=modified
        if hashed:
            tpi,hashdata=indexed_tpi.build(raw,hashraw,rows,(field_index,))
            replacements={2:tpi,hs:hashdata}
        else:
            # Same length/indices: preserve the entire original hashless header.
            tpi=raw[:56]+b''.join(rows)
            if len(tpi)!=len(raw):_fail('HASHLESS_SIZE_CHANGED')
            replacements={2:tpi}
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb-complete-correction-') as tx:
        candidate=tx.candidate
        msf.clone_with_replacements(source,candidate,replacements)
        proof=compare_complete_udt_correction(source,candidate,type_index=type_index,
                      name=name,corrections=corrections)
        if proof['source_sha256']!=expected_source_sha256 or not proof['exact_record_byte_differential']:
            _fail('INDEPENDENT_DIFFERENTIAL_FAILED')
        with PDB(candidate) as updated:
            after,_=updated.reference_graph_tpi()
            if updated.validate_reference_graph(after)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_INVALID')
            corrected=inspect_source_udt(updated.tpi()['records'],type_index)
            if corrected['size']!=meta['size'] or corrected['field_list_index']!=field_index:
                _fail('CANDIDATE_LAYOUT_CHANGED')
        tx.publish(proof['candidate_sha256'], changed_error='COMPLETE_UDT_CORRECTION_SOURCE_OR_CANDIDATE_CHANGED_BEFORE_COMMIT', hash_function=_sha)
        return {'status':'validated_candidate_published',
                'operation':'EXPERIMENTAL_COMPLETE_UDT_SAME_INDEX_SCALAR_CORRECTION',
                'source_sha256':expected_source_sha256,'candidate_sha256':proof['candidate_sha256'],
                'original_type_index':type_index,'original_fieldlist_index':field_index,
                'corrected_member_count':len(corrections),'changed_logical_streams':proof['changed_logical_streams'],
                'exact_record_byte_differential':True,'source_and_candidate_graphs_verified':True,
                'atomic_no_overwrite':True,'native_abi_certified':False,'seed_promotion_authorized':False,
                'full_graph_relocation_authorized':False}
