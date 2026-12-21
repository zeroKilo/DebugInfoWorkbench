"""Source-pinned bounded S_PUB32 append; not a general PSI writer.

The same packed canonical GSI/PSI/DBI geometry is required whether selected
by historical attestation or source observation.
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
from .pdb_edit_budget import _budget, _check_stream_budget
from .pdb_edit_stream_roles import _check_composed_type_roles, _check_public_stream_roles
from .util import file_sha256

_PROFILE = 'SYNTHETIC_CANONICAL_PSI_V1'
_DETECTED_GEOMETRY = 'CONTENT_DETECTED_PACKED_PSI_V1'
_ALIAS_GEOMETRY = 'CONTENT_DETECTED_PACKED_PSI_EXISTING_ALIASES_V1'
_ZERO_GEOMETRY = 'CONTENT_DETECTED_PACKED_PSI_EXISTING_ZERO_SECTION_V1'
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

def _psi_hash(publics, *, preserve_address_ties=False, extension=None, tail=b''):
    """Encode PSI name hash and sorted address index using pinned V1 geometry.

    Independent parser in psi_producer_audit checks every name bucket and the
    exact physical-address permutation; no writer result is self-certified.
    """
    hashblob=gsi._encode_v1_index(((pos,name) for pos,name,_,_ in publics),
        sort_key=lambda x:(len(x[1]),x[1].lower(),x[0]))
    addresses=sorted(publics,key=lambda x:(x[2],x[3]) if preserve_address_ties else (x[2],x[3],x[0]))
    addressblob=b''.join(struct.pack('<I',pos) for pos,_,_,_ in addresses)
    return struct.pack('<7I',len(hashblob),len(addressblob),*(extension or (0,0,0,0,0)))+hashblob+addressblob+tail

def _prepare_public_append(source,*,expected_source_sha256,symbols,producer_profile,evidence,
                           build=False,budget=None,procedure_plans=()):
    """Shared source admission; return stream pins, optionally lower new bytes."""
    budget=_budget(budget)
    source=Path(source).resolve(strict=True)
    if type(expected_source_sha256) is not str or _SHA.fullmatch(expected_source_sha256) is None:
        _fail('INVALID_SOURCE_PIN')
    if producer_profile is not None and producer_profile!=_PROFILE:
        _fail('UNSUPPORTED_PRODUCER_PROFILE')
    if type(evidence) is not str or not 12<=len(evidence.strip())<=2048:
        _fail('PUBLIC_COORDINATE_EVIDENCE_REQUIRED' if producer_profile is None else 'EXTERNAL_SYNTHETIC_PROFILE_EVIDENCE_REQUIRED')
    if type(symbols) not in (list,tuple) or not 1<=len(symbols)<=budget.public_rows:
        _fail('SYMBOL_COUNT_BUDGET')
    if source.stat().st_size>budget.public_source_bytes:
        _fail('SYNTHETIC_SOURCE_SIZE_BUDGET')
    if file_sha256(source)!=expected_source_sha256:
        _fail('STALE_SOURCE_PIN')
    # Coordinates are caller evidence, not PE mapping certification.
    # Both selection modes retain every physical and identity check.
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
        _check_stream_budget(old.msf,budget,_fail)
        roles=old.dbi()
        for stream in (roles['symbol_stream'],roles['public_stream'],roles['global_stream']):
            if 0<=stream<len(old.msf.streams):
                size=old.msf.stream_size(stream)
                if size is not None and size>budget.source_index_bytes:
                    _fail('SOURCE_INDEX_BYTE_BUDGET')
        profile=old.inspect_public_symbol_append_plan(
            expected_source_sha256=expected_source_sha256,symbols=rows,
            max_source_bytes=budget.public_source_bytes,max_existing_symbols=budget.census_symbols,
            max_existing_publics=budget.census_publics,max_symbols=budget.public_rows)
        if any(item['rejections'] for item in profile['rows']):
            _fail('IDENTITY_PREFLIGHT_REJECTED')
        if (profile['original_publics']>budget.existing_publics or profile['original_symbol_count']>budget.existing_symbols or
                len(profile['rows'])!=len(rows)):
            _fail('SYNTHETIC_SYMBOL_BUDGET')
        families=profile['physical_producer_families']
        held={k for k,v in families.items() if v['status']!='OBSERVED_READ_ONLY'}
        if procedure_plans:
            # The ordinary GSI reader has no unindexed direct-record profile.
            # A complete, independently bounded index check is required here.
            from .gsi_producer_audit import _inspect_shared_indexes
            from .pdb_edit_procedure import _shared_direct_starts
            if (producer_profile is not None or held!={'GSI'} or
                    families['GSI'].get('observations')!={'diagnostic':'PRODUCER_GSI_UNSUPPORTED_GLOBAL_SYMBOL_KIND'}):
                _fail('PRODUCER_COMPONENT_HOLD')
            starts=_shared_direct_starts(old,procedure_plans)
            gsi_meta=_inspect_shared_indexes(old,starts,budget.census_symbols,budget.source_index_bytes)
            _check_public_stream_roles(old,{roles['global_stream']},_fail)
            _check_composed_type_roles(old,_fail)
        else:
            if held:
                _fail('PRODUCER_COMPONENT_HOLD')
            gsi_meta=inspect_gsi(old,max_global_bytes=budget.source_index_bytes,max_gsi_bytes=budget.source_index_bytes,
                                 max_entries=budget.census_symbols,max_symbols=budget.census_symbols)
        psi_meta=old.inspect_producer_public_index(
            max_psi_bytes=budget.source_index_bytes,max_symbol_bytes=budget.source_index_bytes,max_publics=budget.census_publics,
            max_symbols=budget.census_symbols,max_source_bytes=budget.public_source_bytes)
        if (psi_meta['symbol_framing']!='packed' or
                (producer_profile is not None and (psi_meta['zero_section_publics']!=0 or
                    psi_meta['same_section_address_adjacent_entries']!=0)) or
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
        # Section zero is retained as opaque historical metadata, never as
        # evidence of a valid coordinate for a new public.
        original_segments={p.segment for p in old.publics() if p.segment!=0}
        if not original_segments or any(row['segment'] not in original_segments for row in rows):
            _fail('SYNTHETIC_SEGMENT_NOT_PRESENT_IN_SOURCE')
        existing=[(p.record_offset,p.name,p.segment,p.offset) for p in old.publics()]
        aliases=psi_meta['same_section_address_adjacent_entries']
        if aliases:
            # The original PSI map has already been checked as a complete sorted
            # permutation. Preserve its tie order, not physical symbol order.
            by_offset={item[0]:item for item in existing}
            _amap_off=psi_meta['address_map_byte_offset']; _alen=4*psi_meta['address_map_entries']
            old_map=old.msf.read_stream(pid)[_amap_off:_amap_off+_alen]
            existing=[by_offset[off] for (off,) in struct.iter_unpack('<I',old_map)]
        import hashlib
        # Prefix preservation alone is insufficient if a changed stream is
        # also referenced by a type hash, DBI module or optional debug role.
        _check_public_stream_roles(old,{sid,pid},_fail)
        plan=dict(symbols=rows,original_publics=len(existing),symbol_stream=sid,public_stream=pid,
                  symbol_sha256=hashlib.sha256(old_data).hexdigest(),
                  public_sha256=hashlib.sha256(old.msf.read_stream(pid)).hexdigest())
        if (len(existing)+len(rows)>budget.candidate_publics or
                profile['original_symbol_count']+len(rows)>budget.candidate_symbols):
            _fail('CANDIDATE_COUNT_BUDGET')
        if producer_profile is None:
            # Report only observations already established by the checks above.
            # Do not translate component reader success into full producer/ABI proof.
            zero_publics=psi_meta['zero_section_publics']
            geometry=_ZERO_GEOMETRY if zero_publics else _ALIAS_GEOMETRY if aliases else _DETECTED_GEOMETRY
            plan['admission']=dict(geometry=geometry,
                source_sha256=expected_source_sha256,
                observed_components=sorted(profile['physical_producer_families']),
                symbol_framing=psi_meta['symbol_framing'],
                original_symbol_records=psi_meta['total_symbol_records'],
                original_publics=psi_meta['public_symbols'],
                psi_hash_entries=psi_meta['hash_entries'],
                psi_address_entries=psi_meta['address_map_entries'],
                gsi_indexed_entries=gsi_meta['indexed_entries'],
                existing_segments=sorted(original_segments),
                pe_section_binding_certified=False,
                whole_pdb_dependency_closure_certified=False)
            if procedure_plans:
                plan['admission']['unindexed_direct_records']=gsi_meta['unindexed_direct_records']
                plan['admission']['pinned_procedure_slots']=len(procedure_plans)
            if zero_publics:
                plan['admission']['existing_zero_section_publics']=zero_publics
                plan['admission']['zero_section_mapping_certified']=False
            if aliases:
                plan['admission']['existing_address_alias_adjacencies']=aliases
                plan['admission']['preserve_existing_address_map_order']=True
        replacements={}
        if build:
            added=[];newdata=bytearray(old_data)
            for row in rows:
                offset=len(newdata)
                newdata.extend(_new_record(row))
                added.append((offset,row['name'],row['segment'],row['offset']))
            old_psi=old.msf.read_stream(pid)
            old_hash,old_addr=struct.unpack_from('<II',old_psi,0)
            old_extension=struct.unpack_from('<7I',old_psi,0)[2:]
            old_tail=old_psi[28+old_hash+old_addr:] if any(old_extension) else b''
            replacements={sid:bytes(newdata),pid:_psi_hash(existing+added,preserve_address_ties=bool(aliases),
                                                            extension=old_extension,tail=old_tail)}
            if any(len(raw)>budget.candidate_index_bytes for raw in replacements.values()):
                _fail('CANDIDATE_INDEX_BYTE_BUDGET')
            _check_stream_budget(old.msf,budget,_fail,replacements)
    if file_sha256(source)!=expected_source_sha256:
        _fail('SOURCE_CHANGED_DURING_PREFLIGHT')
    return plan,replacements

def publish(source,output,*,expected_source_sha256,symbols,producer_profile,evidence):
    """Create 1-16 fully verified synthetic-profile append candidates or HOLD."""
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    if producer_profile!=_PROFILE:
        _fail('UNSUPPORTED_PRODUCER_PROFILE')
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
