"""EXPERIMENTAL source-pinned complete native UDT scalar-type corrections.

Only 1..8 same-width LF_MEMBER primitive TypeIndex slots inside ONE already
complete, gap-free LF_STRUCTURE / LF_CLASS are replaced at their existing byte
positions. Original type indices, UDT geometry and all unrelated streams stay
unchanged; caller evidence, not this serializer, establishes C++ semantics.
"""
import struct

from . import codeview
from .candidate_transaction import _HASH
from .editing import BUILTINS
from .errors import PdbError
from .complete_udt_correction_differential import compare_complete_udt_correction
from .udt_member_edit import load_member_source, rebuild_member_streams, publish_member_edit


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
    plan = load_member_source(source, output, expected_source_sha256, type_index, name)
    field_index = plan.field_index
    target = plan.rows[field_index - 0x1000]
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
    if len(modified) != len(target):
        _fail('RECORD_SIZE_CHANGED')
    replacements = rebuild_member_streams(plan, modified)
    proof = publish_member_edit(plan, replacements,
        compare=lambda src, dst: compare_complete_udt_correction(
            src, dst, type_index=type_index, name=name, corrections=corrections),
        proof_check=lambda p: p['exact_record_byte_differential'],
        expected_count=plan.member_count, prefix='.wb-complete-correction-',
        changed_error='COMPLETE_UDT_CORRECTION_SOURCE_OR_CANDIDATE_CHANGED_BEFORE_COMMIT')
    return {'status':'validated_candidate_published',
            'operation':'EXPERIMENTAL_COMPLETE_UDT_SAME_INDEX_SCALAR_CORRECTION',
            'source_sha256':expected_source_sha256,'candidate_sha256':proof['candidate_sha256'],
            'original_type_index':type_index,'original_fieldlist_index':field_index,
            'corrected_member_count':len(corrections),'changed_logical_streams':proof['changed_logical_streams'],
            'exact_record_byte_differential':True,'source_and_candidate_graphs_verified':True,
            'atomic_no_overwrite':True,'native_abi_certified':False,'seed_promotion_authorized':False,
            'full_graph_relocation_authorized':False}
