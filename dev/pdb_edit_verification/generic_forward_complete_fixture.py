"""GW r0.3 Pass09: exact-fixture-only forward->complete at its original TypeIndex.

This is an experimental end-to-end fixture demonstration, not generic
producer admission. The original pointer remains untouched; a new by-value
owner is appended in the SAME indexed TPI stream mutation and MSF clone.
"""
from pathlib import Path
import hashlib
import struct
from workbench.errors import PdbError
from workbench.util import file_sha256
from workbench.pdb import PDB
from workbench import msf
from workbench.candidate_lifecycle import CandidateTransaction
from workbench.generic_leaf_codec import member, fieldlist, udt
from workbench.indexed_tpi import build, inspect

SOURCE_SHA256='8e73e40c0de9b3a17641df2ff04c0e4f3f3a778db21ee4268cd3ff275d153a1e'
PROFILE='GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1'
TARGET_NAME='GW09Payload'
TARGET_TI=0x100c
POINTER_TI=0x100d


def _fail(code):raise PdbError('GENERIC_FWD09_'+code)

def publish_fixture(source,output,*,expected_source_sha256,profile,
                    expected_target_record_sha256):
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    if expected_source_sha256!=SOURCE_SHA256 or profile!=PROFILE:
        _fail('UNADMITTED_FIXTURE_PROFILE')
    if type(expected_target_record_sha256) is not str or len(expected_target_record_sha256)!=64:
        _fail('TARGET_RECORD_PIN_REQUIRED')
    if source.stat().st_size>1<<20 or file_sha256(source)!=SOURCE_SHA256:
        _fail('STALE_SOURCE_PIN')
    with PDB(source) as pdb:
        before=pdb.msf.read_stream(2)
        if before is None or len(before)<56:_fail('TPI_MISSING')
        sid=struct.unpack_from('<H',before,20)[0]
        if sid!=9:_fail('UNSUPPORTED_HASH_STREAM')
        hbytes=pdb.msf.read_stream(sid)
        info=inspect(before,hbytes)
        if pdb.tpi()['end_index']!=0x100e or len(info['records'])!=14:
            _fail('UNEXPECTED_SOURCE_TYPES')
        target=info['records'][TARGET_TI-0x1000]
        if hashlib.sha256(target).hexdigest()!=expected_target_record_sha256:
            _fail('TARGET_RECORD_CHANGED')
        decoded=pdb.tpi()['records']
        r=decoded[TARGET_TI-0x1000]
        if not (r.name==TARGET_NAME and r.forward and r.kind==0x1505
                and r.field_list==0 and r.size==0):
            _fail('TARGET_NOT_EXACT_FORWARD')
        if len([v for v in decoded if v.name==TARGET_NAME])!=1:
            _fail('AMBIGUOUS_TYPE_NAME')
        raw_ptr=info['records'][POINTER_TI-0x1000]
        if not (struct.unpack_from('<HH',raw_ptr)==(10,0x1002) and
                struct.unpack_from('<I',raw_ptr,4)[0]==TARGET_TI):
            _fail('EXISTING_POINTER_MISSING')
        new_end=pdb.tpi()['end_index']
        assert new_end==POINTER_TI+1
        payload_fields=fieldlist([member('value',0x75,0,'public')])
        holder_fields=fieldlist([member('payload',TARGET_TI,0,'public'),
                                 member('tag',0x75,4,'public')])
        holder_type=udt('GW09Holder',8,new_end+1,2,'structure')
        replacement=udt(TARGET_NAME,4,new_end,1,'structure')
        rows=list(info['records'])
        rows[TARGET_TI-0x1000]=replacement
        rows.extend((payload_fields,holder_fields,holder_type))
        new_tpi,new_hash=build(before,hbytes,rows,replaced_indices=(TARGET_TI,))
        roles=pdb.dbi()
        if (roles['global_stream'],roles['public_stream'],roles['symbol_stream'])!=(6,7,8):
            _fail('SOURCE_STREAM_ROLE_CHANGED')
        if sid in (2,4,*roles.values()):
            _fail('STREAM_ROLE_COLLISION')
    if file_sha256(source)!=SOURCE_SHA256:_fail('SOURCE_CHANGED_PREWRITE')
    from .generic_forward_complete_oracle import verify_saved_candidate
    with CandidateTransaction(source,output,SOURCE_SHA256,prefix='.gw09-') as tx:
        msf.clone_with_replacements(source,tx.candidate,{2:new_tpi,sid:new_hash})
        proof=verify_saved_candidate(source,tx.candidate,
                expected_source_sha256=SOURCE_SHA256,
                expected_target_record_sha256=expected_target_record_sha256)
        if proof['changed_logical_streams']!=[2,9] or proof['appended_records']!=3:
            _fail('INDEPENDENT_ORACLE_DISAGREEMENT')
        tx.publish(proof['candidate_sha256'],changed_error='GENERIC_FWD09_SOURCE_CHANGED_AFTER_ORACLE')
    return dict(proof,profile=PROFILE,source_fixture_only=True,
                original_producer_admitted=False,unrestricted_generic_writer=False,
                native_abi_certified=False,atomic_single_clone=True)
