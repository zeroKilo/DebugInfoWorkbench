"""V5-07: source-pinned synthetic-profile S_PUB32 append, NEVER a general PSI writer.

Only the original small packed, canonical GSI/PSI/DBI producer is admitted.
Existing global records are a byte-identical PREFIX, so preexisting GSI
symbol offsets and all producer streams other than PSI remain invariant.
The independent differential is in a separate module.
"""
from pathlib import Path
import re
import struct

from . import msf, pdb as pdb_module, gsi, procedures
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .util import file_sha256

_PROFILE = 'SYNTHETIC_CANONICAL_PSI_V1'
_SHA = re.compile(r'[0-9a-f]{64}\Z')


def _fail(reason):
    raise PdbError('PUBLIC_APPEND_WRITE_' + reason)

def _new_record(item):
    name=item['name'].encode('ascii', 'strict')
    body=struct.pack('<IIH',item['flags'],item['offset'],item['segment'])+name+b'\0'
    raw=struct.pack('<H',0x110e)+body
    # CodeView global-symbol stream in this admitted profile has each record
    # internally 4-byte aligned. New public records follow the same framing.
    raw+=b'\0'*((-len(raw)-2)%4)
    return struct.pack('<H',len(raw))+raw

def _psi_hash(publics):
    """Encode PSI name hash and sorted address index using pinned V1 geometry.

    Independent parser in psi_producer_audit checks every name bucket and the
    exact physical-address permutation; no writer result is self-certified.
    """
    hashblob=gsi._encode_v1_index(((pos,name) for pos,name,_,_ in publics),
        sort_key=lambda x:(len(x[1]),x[1].lower(),x[0]))
    addresses=sorted(publics,key=lambda x:(x[2],x[3],x[0]))
    addressblob=b''.join(struct.pack('<I',pos) for pos,_,_,_ in addresses)
    return struct.pack('<7I',len(hashblob),len(addressblob),0,0,0,0,0)+hashblob+addressblob

def _prepare_public_append(source,*,expected_source_sha256,symbols,producer_profile,evidence,build=False):
    """Shared source admission; return stream pins, optionally lower new bytes."""
    source=Path(source).resolve(strict=True)
    if type(expected_source_sha256) is not str or _SHA.fullmatch(expected_source_sha256) is None:
        _fail('INVALID_SOURCE_PIN')
    if producer_profile!=_PROFILE:
        _fail('UNSUPPORTED_PRODUCER_PROFILE')
    if type(evidence) is not str or not 12<=len(evidence.strip())<=2048:
        _fail('EXTERNAL_SYNTHETIC_PROFILE_EVIDENCE_REQUIRED')
    if type(symbols) not in (list,tuple) or not 1<=len(symbols)<=16:
        _fail('SYMBOL_COUNT_BUDGET')
    if source.stat().st_size>1024*1024:
        _fail('SYNTHETIC_SOURCE_SIZE_BUDGET')
    if file_sha256(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    # No optional PE mapping in this first implementation. The caller attests
    # that source-producer section slots are synthetic; native PE mapping HELD.
    rows=[]
    for item in symbols:
        if type(item) is not dict or set(item)!={'name','segment','offset','flags'}:
            _fail('INVALID_SYMBOL_ROW')
        name=item['name']
        if (type(name) is not str or not 1<=len(name)<=128 or
                not name.isascii() or not name.isprintable() or '\0' in name):
            _fail('ASCII_PRINTABLE_NAMES_ONLY')
        if item['flags'] not in (0,1,2,3) or type(item['flags']) is not int:
            _fail('UNSUPPORTED_PUBLIC_FLAGS')
        if (type(item['segment']) is not int or not 1<=item['segment']<=65535 or
                type(item['offset']) is not int or not 0<=item['offset']<=0xffffffff):
            _fail('INVALID_SECTION_OFFSET')
        rows.append(dict(item))
    rows.sort(key=lambda x:(x['segment'],x['offset'],x['name']))
    from .gsi_producer_audit import inspect as inspect_gsi
    with pdb_module.PDB(source) as old:
        profile=old.inspect_public_symbol_append_plan(
            expected_source_sha256=expected_source_sha256,symbols=rows,
            max_source_bytes=1024*1024,max_existing_symbols=128,
            max_existing_publics=64)
        if any(item['rejections'] for item in profile['rows']):
            _fail('IDENTITY_PREFLIGHT_REJECTED')
        if (profile['original_publics']>32 or profile['original_symbol_count']>64 or
                len(profile['rows'])!=len(rows)):
            _fail('SYNTHETIC_SYMBOL_BUDGET')
        if any(v['status']!='OBSERVED_READ_ONLY'
               for v in profile['physical_producer_families'].values()):
            _fail('PRODUCER_COMPONENT_HOLD')
        gsi_meta=inspect_gsi(old,max_global_bytes=1<<20,max_gsi_bytes=1<<20,
                              max_entries=128,max_symbols=128)
        psi_meta=old.inspect_producer_public_index(
            max_psi_bytes=1<<20,max_symbol_bytes=1<<20,max_publics=64,
            max_symbols=128,max_source_bytes=1<<20)
        if (psi_meta['symbol_framing']!='packed' or
                psi_meta['zero_section_publics']!=0 or
                psi_meta['same_section_address_adjacent_entries']!=0 or
                gsi_meta['symbol_records']!=psi_meta['total_symbol_records']):
            _fail('UNSUPPORTED_SYNTHETIC_INDEX_GEOMETRY')
        role=old.dbi();sid=role['symbol_stream'];pid=role['public_stream']
        if (len({sid,pid,role['global_stream']})!=3 or
                any(i<=4 or i>=len(old.msf.streams) for i in (sid,pid,role['global_stream']))):
            _fail('UNSUPPORTED_STREAM_ROLES')
        old_data=old.msf.read_stream(sid)
        spans=procedures._raw_spans(old_data,1)
        if any(start%4 or end%4 for start,end,_ in spans):
            _fail('NONCANONICAL_PACKED_RECORD_ALIGNMENT')
        original_segments={p.segment for p in old.publics()}
        if not original_segments or any(row['segment'] not in original_segments for row in rows):
            _fail('SYNTHETIC_SEGMENT_NOT_PRESENT_IN_SOURCE')
        existing=[(p.record_offset,p.name,p.segment,p.offset) for p in old.publics()]
        import hashlib
        # Reject stream aliases with the TPI/IPI hash roles. The two
        # symbol streams are the only streams this preparation can change.
        for stream in (2,4):
            header=old.msf.read_stream(stream)
            if header is not None and len(header)>=24:
                if {sid,pid} & set(struct.unpack_from('<HH',header,20)):
                    _fail('TYPE_HASH_STREAM_ALIAS')
        plan=dict(symbols=rows,original_publics=len(existing),symbol_stream=sid,public_stream=pid,
                  symbol_sha256=hashlib.sha256(old_data).hexdigest(),
                  public_sha256=hashlib.sha256(old.msf.read_stream(pid)).hexdigest())
        replacements={}
        if build:
            added=[];newdata=bytearray(old_data)
            for row in rows:
                offset=len(newdata)
                newdata.extend(_new_record(row))
                added.append((offset,row['name'],row['segment'],row['offset']))
            replacements={sid:bytes(newdata),pid:_psi_hash(existing+added)}
    if file_sha256(source)!=expected_source_sha256:
        _fail('SOURCE_CHANGED_DURING_PREFLIGHT')
    return plan,replacements

def publish(source,output,*,expected_source_sha256,symbols,producer_profile,evidence):
    """Create 1-16 fully verified synthetic-profile append candidates or HOLD."""
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    plan,replacements=_prepare_public_append(source,expected_source_sha256=expected_source_sha256,
        symbols=symbols,producer_profile=producer_profile,evidence=evidence,build=True)
    rows=plan['symbols'];sid=plan['symbol_stream'];pid=plan['public_stream']
    from .public_append_differential import compare
    with CandidateTransaction(source,output,expected_source_sha256,prefix='.wb-v5-07-') as tx:
        msf.clone_with_replacements(source,tx.candidate,replacements)
        report=compare(source,tx.candidate,symbols=rows,
                       expected_source_sha256=expected_source_sha256)
        if (report['changed_logical_streams']!=[min(sid,pid),max(sid,pid)] or
                report['new_publics']!=len(rows)):
            _fail('UNEXPECTED_INDEPENDENT_DIFFERENTIAL')
        tx.publish(report['candidate_sha256'],changed_error='PUBLIC_APPEND_CONCURRENT_CHANGE')
    return {'status':'validated_synthetic_candidate_published',
            'scope':_PROFILE,'source_sha256':expected_source_sha256,
            'candidate_sha256':report['candidate_sha256'],
            'new_publics':len(rows),'original_publics':plan['original_publics'],
            'changed_logical_streams':report['changed_logical_streams'],
            'independent_psi_and_global_differential':True,
            'gsi_dbi_and_all_other_streams_preserved':True,
            'atomic_no_overwrite_publication':True,'native_pe_mapping_certified':False,
            'source039_and_mixed_producer_admission':False,
            'seed_promotion_authorized':False,
            'explicit_holds':['SYNTHETIC_CANONICAL_SOURCE_ONLY',
                'NO_ORIGINAL_PE_SECTION_DBI_CORRESPONDENCE_CERTIFICATION',
                'NO_NATIVE_ABI_OR_WINDOWS_IDA_IMPORT_CERTIFICATION',
                'NO_MIXED_ORIGINAL_PRODUCER_PSI_GSI_REBUILD_AUTHORIZATION']}
