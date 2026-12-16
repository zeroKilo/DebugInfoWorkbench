"""GW r0.3 Pass08: one-shot *fixture-locked* mixed PDB transaction.

The two supported sources are immutable compiler-derived regression fixtures,
NOT user-selected producer profiles. No original application PDB is admitted.
The composed mutation is applied to ONE original in ONE MSF clone; no staged
TPI-only or public-only PDB ever serves as an intermediate source.
"""
from pathlib import Path
import hashlib
import struct
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench import msf
from workbench.candidate_lifecycle import CandidateTransaction
from workbench.util import file_sha256
from workbench.generic_leaf_codec import member, base, fieldlist, udt, public, indexed_tpi_append

_FIXTURES = {
    '345f9dfc5eabef1d7aab22fc0d0458ec18ba31b9af59073b09e49e5dd7ff6671':
        ('SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80', 64, 2),
    'd18a28115edf402923ce5ad7e83bf9ddd3c2da3a199a2e6d6929001a51f43484':
        ('COMPILER_NATIVE_7_PUBLICS_INDEXED_V80', 512, 7),
}


def _fail(reason):
    raise PdbError('GENERIC_MIXED_PASS08_'+reason)

def build_new_types(next_type_index):
    """Six records: root/middle/final fieldlist and UDT, no guessed padding."""
    if type(next_type_index) is not int or not 0x1000<=next_type_index<0xfffffff9:
        _fail('TYPE_INDEX_BUDGET')
    field0=fieldlist([member('root_value',0x75,0,'private')])
    root=udt('GW08Root',4,next_type_index,1,'class')
    field1=fieldlist([base(next_type_index+1,0,'protected'),
                      member('middle_value',0x75,4,'private')])
    middle=udt('GW08Middle',8,next_type_index+2,2,'class')
    field2=fieldlist([base(next_type_index+3,0,'public'),
                      member('by_value_root',next_type_index+1,8,'public')])
    final=udt('GW08Final',12,next_type_index+4,2,'class')
    return [field0,root,field1,middle,field2,final]

def publish_fixture(source,output,*,expected_source_sha256,profile):
    """Fixture-specific *real saved* single-clone mixed candidate with oracle.

    Caller cannot select arbitrary structure or symbol geometry; all record
    semantics are pinned to an independently compiled C++ witness.
    """
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    if type(expected_source_sha256) is not str or expected_source_sha256 not in _FIXTURES:
        _fail('UNADMITTED_ORIGINAL_SOURCE')
    if file_sha256(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    configured,offset,count=_FIXTURES[expected_source_sha256]
    if type(profile) is not str or profile!=configured:
        _fail('PROFILE_MISMATCH')
    if source.stat().st_size>1<<20:_fail('SOURCE_SIZE_BUDGET')
    symbol={'name':'GW08MixedSymbol','segment':1,'offset':offset,'flags':2}
    from workbench import procedures
    from workbench.public_append_transaction import _psi_hash
    with PDB(source) as old:
        if any(r.name in {'GW08Root','GW08Middle','GW08Final'} for r in old.tpi()['records']):
            _fail('TYPE_COLLISION')
        original_tpi=old.msf.read_stream(2)
        sid=int.from_bytes(original_tpi[20:22],'little')
        roles=old.dbi()
        gid,pid,glob=roles['global_stream'],roles['public_stream'],roles['symbol_stream']
        if sid!=9 or (gid,pid,glob)!=(6,7,8) or len(old.publics())!=count:
            _fail('UNADMITTED_SOURCE_GEOMETRY')
        if len({2,sid,gid,pid,glob})!=5:_fail('STREAM_ROLE_COLLISION')
        oldhash=old.msf.read_stream(sid)
        if oldhash is None:_fail('HASH_STREAM_UNAVAILABLE')
        from workbench.indexed_tpi import inspect
        idx=inspect(original_tpi,oldhash)
        records=build_new_types(old.tpi()['end_index'])
        newtpi,newhash=indexed_tpi_append(original_tpi,oldhash,records)
        original_globals=old.msf.read_stream(glob)
        original_spans=procedures._raw_spans(original_globals,1)
        if any(a%4 or b%4 for a,b,_ in original_spans):
            _fail('NONCANONICAL_GLOBAL_FRAMING')
        # Physical producer preflight checks every original indexed relationship
        # but remains read-only; admission here is ONLY via the frozen fixture SHA.
        public_plan=old.inspect_public_symbol_append_plan(
            expected_source_sha256=expected_source_sha256,symbols=[symbol],
            max_source_bytes=1<<20,max_existing_symbols=128,max_existing_publics=64)
        if public_plan['rows'][0]['rejections'] or any(
              v['status']!='OBSERVED_READ_ONLY'
              for v in public_plan['physical_producer_families'].values()):
            _fail('PRODUCER_PREFLIGHT_HELD')
        oldpubs=[(r.record_offset,r.name,r.segment,r.offset) for r in old.publics()]
        from workbench.generic_leaf_codec import public as encode_public
        pubbytes=encode_public(**symbol)
        newglobals=original_globals+pubbytes
        newpsi=_psi_hash(oldpubs+[(len(original_globals),symbol['name'],symbol['segment'],symbol['offset'])])
        changes={2:newtpi,sid:newhash,pid:newpsi,glob:newglobals}
    if file_sha256(source)!=expected_source_sha256:_fail('SOURCE_CHANGED_DURING_PREFLIGHT')
    from .generic_mixed_oracle import verify_saved_candidate
    with CandidateTransaction(source,output,expected_source_sha256,prefix='.gw08-mixed-') as tx:
        msf.clone_with_replacements(source,tx.candidate,changes)
        proof=verify_saved_candidate(source,tx.candidate,expected_source_sha256=expected_source_sha256,
             symbol=symbol,type_names=['GW08Root','GW08Middle','GW08Final'])
        if proof['changed_logical_streams']!=[2,7,8,9] or proof['new_type_records']!=6:
            _fail('INDEPENDENT_ORACLE_DISAGREEMENT')
        tx.publish(proof['candidate_sha256'],changed_error='GENERIC_MIXED_SOURCE_CHANGED_AFTER_ORACLE')
    return dict(proof,profile=profile,atomic_single_clone=True,
                source_fixture_only=True,original_producer_admitted=False,
                external_native_abi_certified=False,writer_family='bounded_fixture_demonstration',
                generic_unrestricted_writer=False)
