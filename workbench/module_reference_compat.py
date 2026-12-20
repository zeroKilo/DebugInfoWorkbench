"""Read-only, fail-closed evidence of S_PROCREF DBI module-numbering conventions.

This never changes the existing strict S_PROCREF-backed writer resolver, and
never grants original-producer editing or complete dependency closure.
"""
from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path
import struct

from .errors import PdbError
from . import module_symbols, procedures


def inspect(pdb, *, expected_source_sha256=None, target_type_indices=(),
            max_global_bytes=32*1024*1024, max_references=100000):
    """Contrast observed direct imod and imod-minus-one physical module links.

    A unique convention is evidence for decoding this source, not a commitment
    that every PDB producer uses the same convention. Unknowns/ambiguous
    producers stay held and writer behavior is never changed.
    """
    if (type(max_global_bytes) is not int or not 1<=max_global_bytes<=256*1024*1024
            or type(max_references) is not int or not 1<=max_references<=1000000):
        raise PdbError('INVALID_MODULE_REFERENCE_COMPAT_BUDGET')
    targets=tuple(target_type_indices)
    if (len(targets)>512 or any(type(t) is not int or not 0x1000<=t<=0xffffffff for t in targets)
            or len(targets)!=len(set(targets))):
        raise PdbError('INVALID_MODULE_REFERENCE_COMPAT_TARGETS')
    if expected_source_sha256 is not None:
        if not (isinstance(expected_source_sha256,str) and len(expected_source_sha256)==64
                and all(c in '0123456789abcdefABCDEF' for c in expected_source_sha256)):
            raise PdbError('INVALID_MODULE_REFERENCE_COMPAT_SOURCE_DIGEST')
        path=getattr(pdb,'path',None)
        if path is None or hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected_source_sha256.lower():
            raise PdbError('MODULE_REFERENCE_COMPAT_SOURCE_MISMATCH')
    meta=pdb.dbi();sid=meta['symbol_stream']
    if sid in (0,1,2,3,4,0xffff) or sid>=len(pdb.msf.streams):
        raise PdbError('MODULE_REFERENCE_COMPAT_GLOBAL_STREAM_MISSING')
    sz=pdb.msf.stream_size(sid)
    if sz is None or sz>max_global_bytes:
        raise PdbError('MODULE_REFERENCE_COMPAT_GLOBAL_BYTES_BUDGET')
    raw=pdb.msf.read_stream(sid)
    # Framing is confirmed physically; an unsupported framing is a HOLD.
    try:
        spans=procedures._raw_spans(raw,4)
        framing='aligned4'
    except PdbError:
        try:
            spans=procedures._raw_spans(raw,1)
            framing='packed'
        except PdbError as exc:
            raise PdbError('MODULE_REFERENCE_COMPAT_GLOBAL_FRAMING_HELD') from exc
    mods=module_symbols.modules(pdb)
    refs=[];kinds=Counter()
    public_sites=Counter()
    for pos,end,kind in spans:
        kinds['0x%04X'%kind]+=1
        if kind==0x110e:  # S_PUB32: flags, offset, segment, decorated name
            body=raw[pos+4:end]
            if len(body)<11 or body.find(b'\0',10)<=10:
                raise PdbError('MODULE_REFERENCE_COMPAT_PUBLIC_RECORD_MALFORMED')
            _,pub_off,pub_seg=struct.unpack_from('<IIH',body)
            public_sites[(pub_seg,pub_off)]+=1
        if kind not in (module_symbols.S_PROCREF,module_symbols.S_LPROCREF):continue
        if len(refs)>=max_references:
            raise PdbError('MODULE_REFERENCE_COMPAT_REFERENCE_BUDGET')
        body=raw[pos+4:end]
        if len(body)<11:
            raise PdbError('MODULE_REFERENCE_COMPAT_TRUNCATED_REFERENCE')
        _,offset,imod=struct.unpack_from('<IIH',body)
        stop=body.find(b'\0',10)
        if stop<=10:
            raise PdbError('MODULE_REFERENCE_COMPAT_REFERENCE_NAME')
        name=body[10:stop].decode('utf-8','replace')
        refs.append((pos,offset,imod,name,kind))

    cache={}
    scope_cache={}
    profiles={}
    resolved={}
    for convention in ('imod_direct','imod_minus_one'):
        outcomes=Counter();links=[];examples=[];public_counts=Counter()
        for pos,offset,imod,name,kind in refs:
            index=imod if convention=='imod_direct' else imod-1
            if not 0<=index<len(mods):
                outcomes['MODULE_INDEX_OUT_OF_RANGE']+=1;continue
            mod=mods[index]
            if mod.stream==0xffff:
                outcomes['MODULE_STREAM_ABSENT']+=1;continue
            if mod.stream not in cache:
                cache[mod.stream]=pdb.msf.read_stream(mod.stream)
            try:
                result=module_symbols._record_at(cache[mod.stream],offset,mod.symbol_bytes,
                                                 scope_cache=scope_cache)
            except PdbError:
                outcomes['PROCEDURE_RECORD_NOT_VERIFIED']+=1;continue
            procname,section,address,length,typ,type_offset,recordkind,scope_end=result
            if name!=procname:
                outcomes['PROCEDURE_NAME_MISMATCH']+=1;continue
            outcomes['EXACT_PHYSICAL_PROCEDURE_MATCH']+=1
            links.append(typ)
            multiplicity=public_sites.get((section,address),0)
            public_counts['matched' if multiplicity else 'unmatched']+=1
            if multiplicity>1:public_counts['multiply_mapped']+=1
            if multiplicity:
                public_counts['total_public_records_at_matched_locations']+=multiplicity
            if len(examples)<3:
                examples.append({'global_record_offset':pos,'module_index':index,
                                 'module_stream':mod.stream,'module_record_offset':offset,
                                 'name':name,'type_index':typ,'section':section,
                                 'section_offset':address})
        profiles[convention]={'counts':dict(sorted(outcomes.items())),
            'exact_matches':outcomes['EXACT_PHYSICAL_PROCEDURE_MATCH'],
            'failed_references':len(refs)-outcomes['EXACT_PHYSICAL_PROCEDURE_MATCH'],
            'typed_links':sum(t!=0 for t in links),
            'physical_public_address_links':dict(sorted(public_counts.items())),
            'sample':examples}
        resolved[convention]=links
    winners=[mode for mode in profiles if refs and profiles[mode]['exact_matches']==len(refs)]
    unique=winners[0] if len(winners)==1 else None
    target_counts={f'0x{t:04X}':(resolved[unique].count(t) if unique else None) for t in sorted(targets)}
    return {
        'schema':'pe_pdb_workbench.readonly_producer_module_reference_compat.v1',
        'status':'UNIQUE_READ_ONLY_CONVENTION' if unique else 'HELD_NO_UNIQUE_CONVENTION',
        'global_symbol_stream':sid,'global_stream_sha256':hashlib.sha256(raw).hexdigest(),
        'global_symbol_framing':framing,'module_descriptors':len(mods),
        'physical_public_address_count':len(public_sites),
        'physical_public_records':sum(public_sites.values()),
        'public_link_is_address_only_not_decorated_name_identity':True,
        'symbol_kinds':dict(sorted(kinds.items())),
        'reference_count':len(refs),'profiles':profiles,
        'unique_observed_convention':unique,'target_type_counts':target_counts,
        'exact_resolved_nonzero_links':(profiles[unique]['typed_links'] if unique else None),
        'scope':'READ_ONLY_EVIDENCE_ONLY',
        'original_pdb_write_authorized':False,
        'complete_producer_reference_closure_certified':False,
        'strict_writer_module_resolution_unchanged':True,
        'address_join_complete_for_observed_references':bool(unique and
            profiles[unique]['physical_public_address_links'].get('matched',0)==len(refs)),
        'explicit_holds':['ORIGINAL_PRODUCER_WRITER_NOT_ADMITTED',
                          'IPI_AND_INDEX_DEPENDENCY_CLOSURE_NOT_CERTIFIED',
                          'NO_ABI_OR_ORIGINAL_NATIVE_SEMANTICS_PROOF'],
    }
