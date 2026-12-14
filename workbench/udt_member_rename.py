"""EXPERIMENTAL source-pinned variable-length existing LF_FIELDLIST member rename.

Allowed: one complete, unambiguous scalar LF_STRUCTURE/LF_CLASS with unique
LF_MEMBER-only fieldlist. Only 1..8 member names may change; TypeIndex universe,
owner size, member type, member offsets and geometry are retained. Physical
record bytes and sparse hash offsets are rebuilt with independent binary audit.
"""
import struct
from . import codeview
from .candidate_transaction import _HASH
from .errors import PdbError
from .complete_udt_correction import _members_exact
from .udt_member_rename_differential import compare_candidate_udt_member_rename
from .udt_member_edit import load_member_source, rebuild_member_streams, publish_member_edit


def _reject(reason):raise PdbError('UDT_MEMBER_RENAME_'+reason)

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
    plan = load_member_source(source, output, expected_source_sha256, type_index, name)
    field = plan.field_index
    original = plan.rows[field - 0x1000]
    altered = _serialize_fieldlist(original, changes)
    if len(altered) == len(original):
        _reject('NO_LENGTH_CHANGE_IN_THIS_MILESTONE')
    replacements = rebuild_member_streams(plan, altered)
    proof = publish_member_edit(plan, replacements,
        compare=lambda src, dst: compare_candidate_udt_member_rename(
            src, dst, type_index=type_index, name=name, renames=renames),
        proof_check=lambda p: p['fieldlist_byte_length_changed'],
        expected_count=plan.member_count, prefix='.wb-udt-member-rename-',
        changed_error='UDT_MEMBER_RENAME_PRECOMMIT_SHA256_CHANGED')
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
