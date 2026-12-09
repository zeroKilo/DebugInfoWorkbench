"""EXPERIMENTAL complete-UDT one-member split, fixed byte geometry.

Change one already complete plain scalar LF_MEMBER to two adjacent primitive
LF_MEMBER fields. The owner LF_STRUCTURE/LF_CLASS Count increases by one;
type indices, owner size, all other historical type records and streams remain.
External declaration and byte-layout evidence is required; never infer native ABI.
"""
import hashlib
import os
import struct
from pathlib import Path
from .util import file_sha256
from . import codeview, indexed_tpi, msf
from .candidate_transaction import _HASH
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_member_split_differential import compare_candidate_udt_member_split
from .editing import BUILTINS


def _fail(reason):raise PdbError('UDT_MEMBER_SPLIT_'+reason)
def _sha(path):return file_sha256(Path(path))


def _request(spec):
    if type(spec) is not dict or set(spec)!={'old_name','offset','old_type','parts'}:
        _fail('SPEC_FIELDS')
    old,off,typ,parts=(spec[k] for k in ('old_name','offset','old_type','parts'))
    allowed={k:v for k,v in BUILTINS.items() if k in
             ('int8','uint8','int16','uint16','int32','uint32','int64','uint64','float32','float64')}
    if (type(old) is not str or not old or '\x00' in old or len(old.encode('utf-8'))>128 or
        type(off) is not int or not 0<=off<0x8000 or type(typ) is not str or typ not in allowed or
        type(parts) not in (tuple,list) or len(parts)!=2 or allowed[typ][1] not in (2,4,8)):
        _fail('INVALID_OLD_MEMBER')
    result=[]
    for part in parts:
        if type(part) is not dict or set(part)!={'name','type'}:_fail('NEW_MEMBER_SCHEMA')
        name,kind=part['name'],part['type']
        if (type(name) is not str or not name or '\x00' in name or
                len(name.encode('utf-8'))>128 or type(kind) is not str or kind not in allowed):
            _fail('INVALID_NEW_MEMBER')
        result.append((name,*allowed[kind]))
    if (len({r[0] for r in result})!=2 or old in {r[0] for r in result} or
        sum(r[2] for r in result)!=allowed[typ][1] or
        off+allowed[typ][1]>0x8000):_fail('SPLIT_WIDTH_OR_NAME_COLLISION')
    return old,off,allowed[typ],result


def _member_bytes(name,ti,off):
    raw=struct.pack('<HHIH',codeview.LF_MEMBER,3,ti,off)+name.encode('utf-8')+b'\x00'
    pad=(-len(raw))%4
    return raw+bytes(range(0xf0+pad,0xf0,-1))


def publish_udt_member_split(source,output,*,expected_source_sha256,
                             type_index,name,split,evidence):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('SOURCE_HASH_INVALID')
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _fail('OWNER_INVALID')
    if (type(evidence) is not dict or set(evidence)!={'declaration','layout'} or
            any(type(v) is not str or not v.strip() or len(v.encode('utf-8'))>2048
                for v in evidence.values())):
        _fail('EXTERNAL_EVIDENCE_REQUIRED')
    old,off,oldtype,parts=_request(split)
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT')
    if _sha(source)!=expected_source_sha256:_fail('STALE_SOURCE_HASH')
    from .pdb import PDB
    with PDB(source) as prior:
        graph,_=prior.reference_graph_tpi()
        if prior.validate_reference_graph(graph)['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_GRAPH_INVALID')
        records=prior.tpi()['records']
        owner=inspect_source_udt(records,type_index)
        if owner['name']!=name:_fail('OWNER_NAME_MISMATCH')
        field=owner['field_list_index']
        owners=[r.index for r in records if r.kind in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION)
                and not r.forward and r.field_list==field]
        if owners!=[type_index]:_fail('SHARED_FIELDLIST')
        raw=prior.msf.read_stream(2)
        hs,aux=struct.unpack_from('<HH',raw,20)
        if aux!=0xffff:_fail('HASH_AUX_NOT_SUPPORTED')
        if hs!=0xffff:
            if not 5<=hs<len(prior.msf.streams):_fail('HASH_STREAM_UNSUPPORTED')
            hashed=prior.msf.read_stream(hs)
            rows=list(indexed_tpi.inspect(raw,hashed)['records'])
        else:
            if struct.unpack_from('<I',raw,4)[0]!=56:_fail('HASHLESS_HEADER')
            rows=[];pos=56
            while pos<len(raw):
                n=struct.unpack_from('<H',raw,pos)[0]+2
                if n<4 or n%4 or pos+n>len(raw):_fail('HASHLESS_RECORD_FRAMING')
                rows.append(raw[pos:pos+n]);pos+=n
            if len(rows)!=len(records):_fail('HASHLESS_COUNT')
        original=rows[field-0x1000];members=_members(original)
        if len(members)!=owner['source_member_count']:_fail('SOURCE_COUNT_MISMATCH')
        found=[m for m in members if m['name']==old and m['offset']==off]
        if len(found)!=1 or found[0]['type']!=oldtype[0]:_fail('SOURCE_FIELD_NOT_MATCHED')
        remaining_names={m['name'] for m in members if m is not found[0]}
        if any(p[0] in remaining_names for p in parts):_fail('OTHER_MEMBER_NAME_COLLISION')
        rawfields=original[4:];payload=[]
        for m in members:
            if m is found[0]:
                at=off
                for label,ti,width in parts:
                    payload.append(_member_bytes(label,ti,at));at+=width
            else:
                payload.append(rawfields[m['member_start']:m['next']])
        body=struct.pack('<H',0x1203)+b''.join(payload)
        if len(body)+2>65535 or (len(body)+2)%4:_fail('NEW_FIELDLIST_RECORD_LENGTH')
        newfield=struct.pack('<H',len(body))+body
        ownerraw=bytearray(rows[type_index-0x1000]);
        if len(ownerraw)<22 or struct.unpack_from('<H',ownerraw,4)[0]!=len(members):
            _fail('OWNER_RECORD_COUNT_MISMATCH')
        if len(members)>=65535:_fail('OWNER_MEMBER_COUNT_OVERFLOW')
        struct.pack_into('<H',ownerraw,4,len(members)+1)
        rows[type_index-0x1000]=bytes(ownerraw);rows[field-0x1000]=newfield
        if hs!=0xffff:
            newtpi,newhash=indexed_tpi.build(raw,hashed,rows,(type_index,field))
            changes={2:newtpi,hs:newhash}
        else:
            hdr=bytearray(raw[:56]);struct.pack_into('<I',hdr,16,sum(map(len,rows)))
            changes={2:bytes(hdr)+b''.join(rows)}
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb-udt-member-split-') as tx:
        candidate=tx.candidate
        msf.clone_with_replacements(source,candidate,changes)
        proof=compare_candidate_udt_member_split(source,candidate,type_index=type_index,
                                                 name=name,split=split)
        if proof['source_sha256']!=expected_source_sha256 or proof['new_member_count']!=proof['old_member_count']+1:
            _fail('INDEPENDENT_BINARY_PROOF_FAILED')
        with PDB(candidate) as obj:
            snap,_=obj.reference_graph_tpi()
            if obj.validate_reference_graph(snap)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_INVALID')
            from .types import TypeIndex
            idx=TypeIndex(obj.tpi()['records']);newowner=idx.get(type_index)
            if (newowner.size!=owner['size'] or newowner.field_list!=field or
                    len(idx.members(newowner, allow_nested=False)[0])!=len(members)+1):
                _fail('CANDIDATE_GEOMETRY_OR_COUNT_CHANGED')
        tx.publish(proof['candidate_sha256'], changed_error='UDT_MEMBER_SPLIT_PRECOMMIT_SOURCE_CANDIDATE_CHANGED', hash_function=_sha)
        return {'status':'validated_candidate_published',
                'operation':'EXPERIMENTAL_COMPLETE_UDT_ONE_SCALAR_MEMBER_SPLIT',
                'source_sha256':expected_source_sha256,'candidate_sha256':proof['candidate_sha256'],
                'type_index':type_index,'fieldlist_index':field,
                'old_member_count':proof['old_member_count'],'new_member_count':proof['new_member_count'],
                'old_fieldlist_record_bytes':proof['old_fieldlist_record_bytes'],
                'new_fieldlist_record_bytes':proof['new_fieldlist_record_bytes'],
                'changed_logical_streams':proof['changed_logical_streams'],
                'independent_full_tpi_hash_sparse_oracle':True,'original_indices_preserved':True,
                'atomic_no_overwrite':True,'native_abi_certified':False,'seed_promotion_authorized':False,
                'general_type_replacement_authorized':False}
