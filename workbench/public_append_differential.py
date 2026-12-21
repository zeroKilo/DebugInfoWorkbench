"""Independent saved-MSF V5-07 S_PUB32/PSI differential (no writer imports).

This compares actual raw records, every old symbol byte, DBI/GSI and all other
logical streams. It validates the PSI name buckets using the independent
producer-audit parser, and the physical address permutation from raw bytes.
"""
import struct
from pathlib import Path
from . import pdb as pdb_module, procedures
from .errors import PdbError
from .pdb_edit_budget import _budget, _check_stream_budget
from .pdb_edit_stream_roles import _check_composed_type_roles, _check_public_stream_roles
from .util import file_sha256
from .gsi_producer_audit import _inspect_gsi, _inspect_shared_indexes


def _check(value,reason):
    if not value:
        raise PdbError('PUBLIC_APPEND_DIFFERENTIAL_'+reason)

def compare(source,candidate,*,symbols,expected_source_sha256=None):
    return _compare_public_append(source,candidate,symbols=symbols,expected_source_sha256=expected_source_sha256)

def _check_shared_prefix(old, new, spans, direct_starts, slots):
    """Re-establish slot boundaries from physical records, never from writer bytes."""
    starts={p for p,end,kind in spans if kind in (0x110f,0x1110) and end-p>=40}
    _check(starts==direct_starts and {p-28 for p in slots}<=starts,'DIRECT_RECORD_SET')
    cursor=0
    for pos,value in sorted(slots.items()):
        _check(old[cursor:pos]==new[cursor:pos] and old[pos:pos+4]!=new[pos:pos+4] and
               new[pos:pos+4]==value.to_bytes(4,'little'),'DIRECT_PREFIX_SLOT')
        cursor=pos+4
    _check(len(new)>len(old) and new[cursor:len(old)]==old[cursor:],'DIRECT_PREFIX_TAIL')

def _compare_public_append(source,candidate,*,symbols,expected_source_sha256=None,verified_type_streams=(),
                           budget=None,direct_starts=(),procedure_slots=None):
    budget=_budget(budget)
    _check(bool(direct_starts)==bool(procedure_slots),'DIRECT_PROOF_REQUIRED')
    _check(Path(source).stat().st_size<=budget.public_source_bytes and Path(candidate).stat().st_size<=budget.public_candidate_bytes,
           "FILE_BUDGET")
    original=file_sha256(source)
    if expected_source_sha256 is not None:
        _check(original==expected_source_sha256,'STALE_SOURCE_PIN')
    candidate_hash=file_sha256(candidate)
    _check(Path(source).resolve()!=Path(candidate).resolve(),'SOURCE_EQUALS_CANDIDATE')
    _check(type(symbols) in (list,tuple) and 1<=len(symbols)<=budget.public_rows,'SYMBOL_COUNT')
    with pdb_module.PDB(source) as old,pdb_module.PDB(candidate) as new:
        _check(len(old.msf.streams)==len(new.msf.streams),'STREAM_COUNT')
        for pdb in (old,new):
            _check_stream_budget(pdb.msf,budget,lambda reason: _check(False,reason))
        dbi=old.dbi();_check(dbi==new.dbi(),'DBI_ROLE_CHANGE')
        sid=dbi['symbol_stream'];pid=dbi['public_stream']
        _check(sid!=pid and 5<=sid<len(old.msf.streams) and 5<=pid<len(old.msf.streams),'INVALID_STREAM_IDS')
        for pdb,limit in ((old,budget.source_index_bytes),(new,budget.candidate_index_bytes)):
            _check_public_stream_roles(pdb,{sid,pid},lambda reason: _check(False,reason))
            _check(all(pdb.msf.stream_size(i) is not None and pdb.msf.stream_size(i)<=limit for i in (sid,pid)), 'INDEX_BYTE_BUDGET')
        source_index=old.inspect_producer_public_index(max_psi_bytes=budget.source_index_bytes,
             max_symbol_bytes=budget.source_index_bytes,max_publics=budget.census_publics,max_symbols=budget.census_symbols,
             max_source_bytes=budget.public_source_bytes)
        resulting_index=new.inspect_producer_public_index(max_psi_bytes=budget.candidate_index_bytes,
             max_symbol_bytes=budget.candidate_index_bytes,max_publics=budget.candidate_publics,max_symbols=budget.candidate_symbols,
             max_source_bytes=budget.public_candidate_bytes)
        type_streams=set(verified_type_streams)
        _check(not type_streams & {sid,pid,dbi['global_stream'],1,3,4},'STREAM_ROLE_ALIAS')
        changed=[]
        for i in range(len(old.msf.streams)):
            old_bytes=old.msf.read_stream(i);new_bytes=new.msf.read_stream(i)
            if old_bytes!=new_bytes:
                changed.append(i)
                _check(i in (sid,pid) or i in type_streams,'UNEXPECTED_LOGICAL_STREAM_CHANGE')
        _check(set(changed)=={sid,pid}|type_streams,'MISSING_REQUIRED_STREAM_CHANGE')
        oldglobals=old.msf.read_stream(sid);newglobals=new.msf.read_stream(sid)
        old_spans=procedures._raw_spans(oldglobals,1)
        new_spans=procedures._raw_spans(newglobals,1)
        _check(new_spans[:len(old_spans)]==old_spans,'ORIGINAL_SYMBOL_FRAMING_CHANGED')
        if procedure_slots:
            _check_shared_prefix(oldglobals,newglobals,old_spans,direct_starts,procedure_slots)
            for pdb in (old,new):
                _check_public_stream_roles(pdb,{dbi['global_stream']},lambda reason: _check(False,reason))
                _check_composed_type_roles(pdb,lambda reason: _check(False,reason))
            before=_inspect_shared_indexes(old,direct_starts,budget.census_symbols,budget.source_index_bytes)
            after=_inspect_shared_indexes(new,direct_starts,budget.candidate_symbols,budget.candidate_index_bytes)
            _check(before['indexed_entries']==after['indexed_entries'],'GLOBAL_INDEX_COVERAGE')
            _check(before['symbol_records']<=budget.existing_symbols and
                   len(old.publics())<=budget.existing_publics,'SOURCE_COUNTS')
        else:
            _check(newglobals.startswith(oldglobals),'HISTORICAL_SYMBOL_PREFIX_MUTATED')
        appended=new_spans[len(old_spans):]
        _check(len(appended)==len(symbols),'APPENDED_RECORD_COUNT')
        observed=[]
        for start,end,kind in appended:
            _check(kind==0x110e and start>=len(oldglobals), 'NOT_APPENDED_S_PUB32')
            body=newglobals[start+4:end]
            _check(len(body)>=11,'SHORT_PUBLIC')
            flags,offset,segment=struct.unpack_from('<IIH',body)
            _check(segment!=0,'APPENDED_ZERO_SECTION_PUBLIC')
            term=body.find(b'\0',10)
            _check(term>10 and all(x==0 for x in body[term+1:]),'PUBLIC_NAME_OR_PADDING')
            _check(start%4==0 and end%4==0 and len(body)-term-1==(-(4+term+1))%4,'PUBLIC_RECORD_ALIGNMENT')
            try:
                name=body[10:term].decode('ascii','strict')
            except UnicodeError as exc:
                raise PdbError('PUBLIC_APPEND_DIFFERENTIAL_NON_ASCII_NAME') from exc
            observed.append({'name':name,'segment':segment,'offset':offset,'flags':flags})
        sorted_expected=sorted(symbols,key=lambda x:(x['segment'],x['offset'],x['name']))
        _check(observed==sorted_expected,'APPENDED_PUBLIC_IDENTITY_MISMATCH')
        if procedure_slots:
            names={p.name.casefold() for p in old.publics()}
            coords={(p.segment,p.offset) for p in old.publics()}
            segments={s for s,_ in coords if s}
            for item in observed:
                name=item['name']
                key=item['segment'],item['offset']
                _check(name.isprintable() and len(name)<=128 and item['flags']<=3 and
                       key[0] in segments and name.casefold() not in names and key not in coords,
                       'NEW_PUBLIC_IDENTITY')
                names.add(name.casefold())
                coords.add(key)
        _check(new.publics()==old.publics()+new.publics()[len(old.publics()):],
               'ORIGINAL_PUBLIC_PREFIX_CHANGED')
        _check(len(new.publics())==len(old.publics())+len(symbols),'PUBLIC_TOTAL')
        oldpsi=old.msf.read_stream(pid);newpsi=new.msf.read_stream(pid)
        _check(len(newpsi)>=28,'PSI_TOO_SHORT')
        hsize,asize,*reserved=struct.unpack_from('<7I',newpsi)
        ohsize,oasize,*oreserved=struct.unpack_from('<7I',oldpsi)
        _check(hsize>=532 and asize%4==0 and 28+hsize+asize<=len(newpsi), 'PSI_SECTION_GEOMETRY')
        _check(reserved==oreserved,'PSI_EXTENSION_CHANGED')
        _check(newpsi[28+hsize+asize:]==oldpsi[28+ohsize+oasize:],'PSI_THUNK_SECTION_TAIL_CHANGED')
        pub_offsets={}
        for a,b,kind in new_spans:
            if kind!=0x110e:continue
            body=newglobals[a+4:b]
            k=body.find(b'\0',10)
            _check(k>10,'PUB_MISSING_NAME')
            pub_offsets[a]=(body[10:k],kind,struct.unpack_from('<H',body,8)[0],
                            struct.unpack_from('<I',body,4)[0])
        _check(len(pub_offsets)==len(new.publics()),'PUBLIC_COUNT_MISMATCH')
        _inspect_gsi(newpsi[28:28+hsize],
                     {a:(val[0],val[1]) for a,val in pub_offsets.items()},len(pub_offsets))
        offsets=list(struct.unpack_from('<%dI'%(asize//4),newpsi,28+hsize))
        _check(len(offsets)==len(pub_offsets) and set(offsets)==set(pub_offsets) and
               len(offsets)==len(set(offsets)), 'PSI_ADDRESS_COVERAGE')
        # Original map order matters for address aliases. A sorted permutation
        # alone would accept a candidate that silently changes alias precedence.
        _omap=source_index['address_map_byte_offset']; _olen=4*source_index['address_map_entries']
        old_offsets=[off for (off,) in struct.iter_unpack('<I',oldpsi[_omap:_omap+_olen])]
        _check([off for off in offsets if off<len(oldglobals)]==old_offsets,
               'ORIGINAL_PSI_ADDRESS_ORDER_CHANGED')
        addresses=[pub_offsets[off][2:] for off in offsets]
        _check(addresses==sorted(addresses),'PSI_ADDRESS_SORT_ORDER')
        # Extra check: exact original PSI physical offsets all reappear and
        # the only new addresses correspond to the requested appended rows.
        before_addresses={(p.segment,p.offset,p.name) for p in old.publics()}
        after_addresses={(p.segment,p.offset,p.name) for p in new.publics()}
        _check(after_addresses-before_addresses==
               {(r['segment'],r['offset'],r['name']) for r in symbols},
               'PUBLIC_SET_DIFFERENTIAL')
        _check(resulting_index['zero_section_publics']==source_index['zero_section_publics'],
               'ORIGINAL_ZERO_SECTION_PUBLIC_COUNT_CHANGED')
        _check(resulting_index['public_symbols']==source_index['public_symbols']+len(symbols) and
               resulting_index['hash_entries']==resulting_index['public_symbols'] and
               resulting_index['address_map_entries']==resulting_index['public_symbols'],
               'INDEPENDENT_PSI_READER_DISAGREEMENT')
    _check(file_sha256(source)==original and file_sha256(candidate)==candidate_hash,
           'FILE_CHANGED_DURING_DIFFERENTIAL')
    result={'status':'independent_candidate_verified','source_sha256':original,
            'candidate_sha256':candidate_hash,'new_publics':len(symbols),
            'original_publics':source_index['public_symbols'],
            'candidate_publics':resulting_index['public_symbols'],
            'changed_logical_streams':sorted(changed),
            'historical_global_symbol_prefix_preserved':not procedure_slots,
            'independent_psi_name_hash_and_address_map_verified':True,
            'all_unrelated_logical_streams_unchanged':True,
            'native_ABI_or_PDB_PE_section_link_certified':False}
    if procedure_slots:
        result['gsi_indexed_entries']=after['indexed_entries']
    return result
