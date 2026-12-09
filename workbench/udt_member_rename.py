"""EXPERIMENTAL source-pinned variable-length existing LF_FIELDLIST member rename.

Allowed: one complete, unambiguous scalar LF_STRUCTURE/LF_CLASS with unique
LF_MEMBER-only fieldlist. Only 1..8 member names may change; TypeIndex universe,
owner size, member type, member offsets and geometry are retained. Physical
record bytes and sparse hash offsets are rebuilt with independent binary audit.
"""
import hashlib
import os
import struct
from pathlib import Path
from .util import file_sha256
from . import codeview,indexed_tpi,msf
from .candidate_transaction import _HASH
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .complete_udt_correction import _members_exact
from .udt_member_rename_differential import compare_candidate_udt_member_rename


def _reject(reason):raise PdbError('UDT_MEMBER_RENAME_'+reason)


def _sha(path):return file_sha256(Path(path))


def _rename_params(renames):
    if type(renames) not in (list,tuple) or not 1<=len(renames)<=8:
        _reject('COUNT_BUDGET')
    mapped={};new_names=set()
    for item in renames:
        if type(item) is not dict or set(item)!={'old_name','new_name','offset'}:
            _reject('INVALID_DECLARATION')
        old,new,off=(item[x] for x in ('old_name','new_name','offset'))
        if (type(old) is not str or type(new) is not str or not old or not new or
            '\0' in old or '\0' in new or old==new or type(off) is not int or off<0 or
            len(old.encode('utf-8'))>128 or len(new.encode('utf-8'))>128):
            _reject('INVALID_RENAME_OR_OFFSET')
        if (old,off) in mapped or new in new_names:_reject('DUPLICATE_RENAME')
        mapped[(old,off)]=new;new_names.add(new)
    return mapped


def _serialize_fieldlist(original,changes):
    rows=_members_exact(original)
    if len(rows)!=len({r[0] for r in rows}):_reject('DUPLICATE_SOURCE_NAMES')
    data=original[4:];pos=0;pieces=[];matched=set();names=[]
    for old,off,typ,slot in rows:
        if pos+10>len(data):_reject('TRUNCATED_SOURCE')
        _,start=codeview.numeric_leaf(data,pos+8)
        n0=data.find(b'\0',start)
        if start<=pos+8 or n0<start:_reject('NAME_SOURCE_INVALID')
        rawprefix=data[pos:start]
        new=changes.get((old,off),old)
        if (old,off) in changes:matched.add((old,off))
        names.append(new)
        component=rawprefix+new.encode('utf-8')+b'\0'
        pad=(-len(component))%4
        pieces.append(component+bytes(range(0xf0+pad,0xf0,-1)))
        pos=n0+1+(-n0-1)%4
    if matched!=set(changes):_reject('SOURCE_MEMBER_NOT_MATCHED')
    if len(names)!=len(set(names)):_reject('FINAL_NAME_COLLISION')
    body=struct.pack('<H',0x1203)+b''.join(pieces)
    if len(body)+2>0xffff or (len(body)+2)%4:_reject('NEW_RECORD_LENGTH_INVALID')
    return struct.pack('<H',len(body))+body


def publish_udt_member_rename(source,output,*,expected_source_sha256,type_index,name,renames,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _reject('INVALID_SOURCE_HASH')
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _reject('INVALID_OWNER')
    if (type(evidence) is not dict or set(evidence)!={'declaration','layout'} or
            any(type(v) is not str or not v.strip() or len(v.encode('utf-8'))>2048 for v in evidence.values())):
        _reject('EXTERNAL_DECLARATION_AND_LAYOUT_EVIDENCE_REQUIRED')
    changes=_rename_params(renames)
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _reject('OUTPUT_MUST_BE_ABSENT_AND_DISTINCT')
    if _sha(source)!=expected_source_sha256:_reject('STALE_SOURCE_SHA256')
    from .pdb import PDB
    with PDB(source) as prior:
        before,_=prior.reference_graph_tpi()
        if prior.validate_reference_graph(before)['source_sha256']!=expected_source_sha256:
            _reject('SOURCE_GRAPH_INVALID')
        recset=prior.tpi()['records']
        owner=inspect_source_udt(recset,type_index)
        if owner['name']!=name:_reject('OWNER_NAME_MISMATCH')
        field=owner['field_list_index']
        unique=[r.index for r in recset if r.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION)
                and not r.forward and r.field_list==field]
        if unique!=[type_index]:_reject('SHARED_FIELDLIST')
        tpi=prior.msf.read_stream(2)
        hs,aux=struct.unpack_from('<HH',tpi,20)
        if aux!=0xffff:_reject('HASH_AUX_UNSUPPORTED')
        if hs!=0xffff:
            if hs<5 or hs>=len(prior.msf.streams):_reject('HASH_STREAM_UNSUPPORTED')
            hashes=prior.msf.read_stream(hs)
            rows=list(indexed_tpi.inspect(tpi,hashes)['records'])
        else:
            if struct.unpack_from('<I',tpi,4)[0]!=56:_reject('HASHLESS_HEADER_UNSUPPORTED')
            pos=56;rows=[]
            while pos<len(tpi):
                count=struct.unpack_from('<H',tpi,pos)[0]+2
                if count<4 or count%4 or pos+count>len(tpi):_reject('INVALID_HASHLESS_RECORD')
                rows.append(tpi[pos:pos+count]);pos+=count
            if len(rows)!=len(recset):_reject('HASHLESS_COUNT_MISMATCH')
        original=rows[field-0x1000]
        if original[4:]!=next(r for r in recset if r.index==field).payload:
            _reject('SOURCE_FIELDLIST_BYTES_NOT_DECODED')
        altered=_serialize_fieldlist(original,changes)
        if len(altered)==len(original):_reject('NO_LENGTH_CHANGE_IN_THIS_MILESTONE')
        rows[field-0x1000]=altered
        if hs!=0xffff:
            new_tpi,new_hash=indexed_tpi.build(tpi,hashes,rows,(field,))
            replacements={2:new_tpi,hs:new_hash}
        else:
            head=bytearray(tpi[:56]);struct.pack_into('<I',head,16,sum(map(len,rows)))
            replacements={2:bytes(head)+b''.join(rows)}
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb-udt-member-rename-') as tx:
        candidate=tx.candidate
        msf.clone_with_replacements(source,candidate,replacements)
        proof=compare_candidate_udt_member_rename(source,candidate,type_index=type_index,name=name,renames=renames)
        if proof['source_sha256']!=expected_source_sha256 or not proof['fieldlist_byte_length_changed']:
            _reject('BINARY_PROOF_MISMATCH')
        with PDB(candidate) as new:
            snap,_=new.reference_graph_tpi()
            if new.validate_reference_graph(snap)['source_sha256']!=proof['candidate_sha256']:
                _reject('CANDIDATE_GRAPH_INVALID')
            current=inspect_source_udt(new.tpi()['records'],type_index)
            if (current['size']!=owner['size'] or current['field_list_index']!=field or
                    current['source_member_count']!=owner['source_member_count']):
                _reject('OWNER_LAYOUT_OR_MEMBER_COUNT_CHANGED')
        tx.publish(proof['candidate_sha256'], changed_error='UDT_MEMBER_RENAME_PRECOMMIT_SHA256_CHANGED', hash_function=_sha)
        return {'status':'validated_candidate_published','operation':'EXPERIMENTAL_SAME_INDEX_VARIABLE_LENGTH_UDT_MEMBER_RENAME',
                'source_sha256':expected_source_sha256,'candidate_sha256':proof['candidate_sha256'],
                'original_type_index':type_index,'original_fieldlist_index':field,
                'renamed_member_count':len(changes),'old_fieldlist_record_bytes':proof['old_fieldlist_record_bytes'],
                'new_fieldlist_record_bytes':proof['new_fieldlist_record_bytes'],
                'changed_logical_streams':proof['changed_logical_streams'],
                'independent_full_tpi_hash_sparse_differential':True,
                'original_type_indices_preserved':True,'atomic_no_overwrite':True,
                'native_abi_certified':False,'seed_promotion_authorized':False,
                'general_existing_type_replacement_authorized':False}
