"""Step 4A: source-pinned, *read-only* cross-stream TypeIndex inventory.

This inventories physically decoded type-reference fields in the bounded TPI/IPI
reference graph, selected well-understood global/module CodeView symbols, and
producer stream geometry. Unsupported records and producer indexes are disclosed
as coverage holds: an absence of an observed reference never proves closure.
No editing, type-index relocation, or binary admission is provided.
"""
from collections import Counter
import hashlib
import struct

from . import codeview, module_symbols, procedures
from .errors import PdbError

# Record offsets below are from the *entire* CodeView symbol record, including
# the 2-byte length and 2-byte kind. Each family has its own checked minimum
# bytes/name geometry, rather than searching for 4-byte words that look like TIs.
_S_UDT = 0x1108
_S_CONSTANT = 0x1107
_S_GDATA32 = 0x110d
_S_LDATA32 = 0x110c
_S_REGISTER = 0x1106
_S_BPREL32 = 0x110b
_S_REGREL32 = 0x1111
_S_LOCAL = 0x113e
_S_PROC = {procedures.S_LPROC32, procedures.S_GPROC32}
_S_PUB32 = 0x110e
_S_PROCREF = 0x1125

_KINDS = {
    _S_UDT: ('S_UDT',4,4),
    _S_CONSTANT: ('S_CONSTANT',4,4),
    _S_GDATA32: ('S_GDATA32',4,4),
    _S_LDATA32: ('S_LDATA32',4,4),
    _S_REGISTER: ('S_REGISTER',4,4),
    _S_BPREL32: ('S_BPREL32',8,4),
    _S_REGREL32: ('S_REGREL32',8,4),
    _S_LOCAL: ('S_LOCAL',4,4),
    procedures.S_GPROC32: ('S_GPROC32',28,4),
    procedures.S_LPROC32: ('S_LPROC32',28,4),
}


def _require(value, reason):
    if not value:
        raise PdbError('CROSS_STREAM_INVENTORY_' + reason)


def _sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for part in iter(lambda:source.read(1024*1024), b''):
            digest.update(part)
    return digest.hexdigest()


def _spans(data):
    try:
        return procedures._raw_spans(data,1)
    except PdbError:
        return procedures._raw_spans(data,4)


def _spans_with_single_linker_separator(data):
    """Narrow *read-only* Clang/LLD linker-module framing compatibility.

    An observed historical producer places exactly one unframed zero DWORD
    after six conventional linker records and immediately before a contiguous
    series of module procedures. We do not reinterpret it as a CodeView record,
    accept arbitrary padding, or change strict editing/procedure readers.
    The exceptional record layout is never evidence of module/linker ownership.
    """
    linker_kinds=(0x1101,0x113c,0x113d,0x1136,0x1137,0x1136)
    prefix=[]
    pos=0
    for required in linker_kinds:
        _require(pos+4<=len(data),'LINKER_PREFIX_TRUNCATED')
        length,kind=struct.unpack_from('<HH',data,pos)
        _require(length>=2 and kind==required and
                 pos+2+length<=len(data),'LINKER_PREFIX_MISMATCH')
        end=pos+length+2
        aligned=(end+3)&~3
        _require(aligned<=len(data) and not any(data[end:aligned]),
                 'LINKER_PREFIX_PADDING')
        prefix.append((pos,end,kind))
        pos=aligned
    gap_at=pos
    _require(pos+8<=len(data) and data[pos:pos+4]==b'\0'*4,
             'LINKER_SEPARATOR_MISSING')
    pos+=4
    remainder=procedures._raw_spans(data[pos:],4)
    _require(bool(remainder),'LINKER_PROCEDURES_MISSING')
    # Only an alternating complete procedure/scope terminator stream is admitted.
    # One final procedure with no S_END is retained as an explicit coverage HOLD.
    for n,(_,_,kind) in enumerate(remainder):
        expected=(procedures.S_GPROC32 if n%2==0 else module_symbols.S_END)
        _require(kind==expected,'LINKER_PROCEDURE_SEQUENCE_MISMATCH')
    _require(remainder[-1][2] in (procedures.S_GPROC32,module_symbols.S_END),
             'LINKER_PROCEDURE_TERMINATION')
    for a,b,kind in remainder:
        if kind==procedures.S_GPROC32:
            _typed_slot(data[pos+a:pos+b],kind)
    return (prefix+[(a+pos,b+pos,kind) for a,b,kind in remainder],
            {'unclassified_zero_word_offset':gap_at,
             'trailing_procedure_unterminated':remainder[-1][2]==procedures.S_GPROC32,
             'procedure_count':(len(remainder)+1)//2})


def _typed_slot(raw, kind):
    """Return (family, field offset, width) or None; reject malformed known kind.

    The field is an encoded TI, but no external C++ semantic meaning is inferred
    from the type value or a coincidental record match.
    """
    known = _KINDS.get(kind)
    if known is None:
        return None
    family, offset, width = known
    body = raw[4:]
    _require(len(raw)>=offset+width, 'TRUNCATED_'+family)
    if kind in _S_PROC:
        _require(len(body)>=36 and b'\x00' in body[35:], 'BAD_PROC_NAME')
    elif kind == _S_UDT:
        _require(len(body)>=5 and b'\x00' in body[4:], 'BAD_UDT_NAME')
    elif kind == _S_CONSTANT:
        _require(len(body)>=7,'TRUNCATED_CONSTANT')
        number, pos=codeview.numeric_leaf(body,4)
        _require(number is not None and pos<len(body) and b'\x00' in body[pos:],
                 'BAD_CONSTANT_NAME')
    elif kind in (_S_GDATA32,_S_LDATA32):
        _require(len(body)>=11 and b'\x00' in body[10:], 'BAD_DATA_NAME')
    elif kind == _S_REGISTER:
        _require(len(body)>=7 and b'\x00' in body[6:], 'BAD_REGISTER_NAME')
    elif kind == _S_BPREL32:
        _require(len(body)>=9 and b'\x00' in body[8:], 'BAD_BPREL_NAME')
    elif kind == _S_REGREL32:
        _require(len(body)>=11 and b'\x00' in body[10:], 'BAD_REGREL_NAME')
    elif kind == _S_LOCAL:
        _require(len(body)>=7 and b'\x00' in body[6:], 'BAD_LOCAL_NAME')
    return known


def inspect(pdb, *, target_type_indices=(), max_source_bytes=256*1024*1024,
            max_symbol_bytes=64*1024*1024, max_symbol_records=200000,
            max_type_bytes=64*1024*1024, max_modules=10000,
            max_hits=128, max_targets=32):
    """Read source-backed TPI, IPI and selected symbol reference fields.

    ``target_type_indices`` are *TPI* indices only; IPI indices are a distinct
    namespace. The returned hits are a bounded prefix, whereas ``match_count``
    counts all physically observed target references within supported geometry.
    All role/census metadata is read-only. Unsupported kinds and PSI/C13/other
    producer data stay explicit holds, even when no matching references exist.
    """
    for val in (max_source_bytes,max_symbol_bytes,max_symbol_records,
                max_type_bytes,max_modules,max_hits,max_targets):
        _require(type(val) is int and val>0,'INVALID_RESOURCE_LIMIT')
    _require(isinstance(target_type_indices,(list,tuple)) and
             len(target_type_indices)<=max_targets and
             all(type(x) is int and 0x1000<=x<=0xffffffff
                 for x in target_type_indices), 'INVALID_TPI_TARGETS')
    _require(len(set(target_type_indices))==len(target_type_indices),'DUPLICATE_TPI_TARGETS')
    targets=set(target_type_indices)
    _require(pdb.path.stat().st_size<=max_source_bytes,'SOURCE_BUDGET')
    original=_sha(pdb.path)
    msf=pdb.msf
    for sid in (2,4):
        size=msf.stream_size(sid)
        _require(size is not None and 56<=size<=max_type_bytes,
                 'TYPE_STREAM_RESOURCE_BUDGET')
    types, type_report=pdb.reference_graph_types()
    validated=pdb.validate_reference_graph(types)
    _require(validated['source_sha256']==original,'GRAPH_SOURCE_IDENTITY_MISMATCH')
    locations={n.id:n.location for n in types.nodes}
    all_tpi={n.location.type_index for n in types.nodes if n.location.space=='tpi'}
    _require(targets.issubset(all_tpi),'TARGET_NOT_IN_ORIGINAL_TPI')
    dbi=pdb.dbi()
    stream_count=len(msf.streams)
    symbol_stream=dbi['symbol_stream']
    _require(symbol_stream!=0xffff and symbol_stream<stream_count and
             msf.stream_size(symbol_stream) is not None,'MISSING_GLOBAL_STREAM')
    modules=module_symbols.modules(pdb)
    _require(len(modules)<=max_modules,'MODULE_COUNT_BUDGET')
    stream_ids={2,3,4,symbol_stream}
    for m in modules:
        if m.stream!=0xffff:stream_ids.add(m.stream)
    hashes={}
    held=[]
    for name,sid in (('tpi',2),('ipi',4)):
        raw=msf.read_stream(sid)
        _require(raw is not None and len(raw)>=56, 'MISSING_'+name.upper())
        hashed=struct.unpack_from('<H',raw,20)[0]
        hashes[name]=None if hashed==0xffff else hashed
        if hashed!=0xffff:
            if hashed>=stream_count or msf.stream_size(hashed) is None:
                held.append(name.upper()+'_DECLARED_HASH_STREAM_UNAVAILABLE')
            else:
                stream_ids.add(hashed)
    sizes={sid:msf.stream_size(sid) for sid in stream_ids}
    _require(all(v is not None and v<=max_symbol_bytes for k,v in sizes.items()
                 if k not in (2,4)), 'STREAM_BUDGET')
    hits=[]
    indirect_hits=[]
    matched=0
    indirect_matched=0
    counts=Counter()
    kind_counts=Counter()
    unsupported=Counter()
    producer_separators=[]

    def occurrence(space, stream, record_offset, record_kind, field_offset,
                   target, source_hash, *, module=None, relation='type'):
        nonlocal matched
        _require(0<=target<=0xffffffff,'TYPE_INDEX_RANGE')
        counts['observed_type_slots']+=1
        if target<0x1000:
            counts['primitive_or_sentinel_slots']+=1
            return
        if target not in all_tpi:
            counts['unresolved_tpi_slots']+=1
            return
        counts['resolved_tpi_slots']+=1
        if target not in targets:return
        matched+=1
        if len(hits)>=max_hits:return
        hits.append({'source_space':space,'stream':stream,
                     'module_index':module,'record_offset':record_offset,
                     'record_kind':record_kind,'field_offset':field_offset,
                     'field_width':4,'target_space':'tpi','target_type_index':target,
                     'record_sha256':source_hash,'relation':relation})

    # Validated graph has already checked exact bytes, type-index targets and
    # field locations. Record the original edge coordinates, not inferred TI
    # adjacency. Held edges are never reclassified as resolved references.
    for edge in types.edges:
        src=locations[edge.source_node]
        if src.space not in ('tpi','ipi'):continue
        if edge.state!='supported' or edge.target_node is None:
            counts['graph_held_edges']+=1
            continue
        dst=locations[edge.target_node]
        counts['graph_supported_edges']+=1
        if dst.space!='tpi':
            counts['graph_non_tpi_edges']+=1
            continue

    # Count graph references separately from physical symbol references.
    source_nodes={n.id:n for n in types.nodes}
    # The edge walk above collected graph coverage counters; produce the
    # independently validated source-backed physical slot records below.
    for edge in types.edges:
        src=locations[edge.source_node]
        if src.space not in ('tpi','ipi') or edge.state!='supported' or edge.target_node is None:
            continue
        dst=locations[edge.target_node]
        if dst.space=='tpi':
            occurrence(src.space,src.stream,src.record_offset,
                       source_nodes[edge.source_node].record_kind,edge.field_offset,
                       dst.type_index,source_nodes[edge.source_node].raw_sha256,
                       relation=edge.relation)

    def scan(data,*,space,stream,module=None,base=0):
        _require(len(data)<=max_symbol_bytes,'SYMBOL_BYTES_BUDGET')
        try:
            spans=_spans(data)
        except PdbError:
            if space=='module_symbol':
                try:
                    spans,separator=_spans_with_single_linker_separator(data)
                except PdbError:
                    spans=None
                else:
                    producer_separators.append({
                        'stream':stream,'module_index':module,
                        'record_offset':base+separator['unclassified_zero_word_offset'],
                        'separator_sha256':hashlib.sha256(b'\0'*4).hexdigest(),
                        'size':4,'procedure_count':separator['procedure_count'],
                        'trailing_procedure_unterminated':
                            separator['trailing_procedure_unterminated'],
                        'write_authorized':False})
                    counts['bounded_linker_separators']+=1
                    held.append('UNCLASSIFIED_LINKER_ZERO_DWORD_SEPARATOR:STREAM_'+str(stream))
                    if separator['trailing_procedure_unterminated']:
                        held.append('LINKER_LAST_PROCEDURE_SCOPE_UNVERIFIED:STREAM_'+str(stream))
            else:
                spans=None
            if spans is None:
                # An unrecognized producer must never become a raw-byte TI scan.
                held.append('UNSUPPORTED_'+space.upper()+'_FRAMING:STREAM_'+str(stream))
                counts['unparsed_symbol_streams']+=1
                return
        _require(len(spans)<=max_symbol_records,'SYMBOL_RECORD_COUNT_BUDGET')
        counts['symbol_records']+=len(spans)
        _require(counts['symbol_records']<=max_symbol_records,'TOTAL_SYMBOL_RECORD_BUDGET')
        for begin,end,kind in spans:
            raw=data[begin:end]
            kind_counts['0x%04x'%kind]+=1
            slot=_typed_slot(raw,kind)
            if slot is None:
                if kind!=_S_PUB32 and kind!=_S_PROCREF and kind!=module_symbols.S_END:
                    unsupported['0x%04x'%kind]+=1
                continue
            family,off,width=slot
            value=struct.unpack_from('<I',raw,off)[0]
            occurrence(space,stream,base+begin,family,off,value,
                       hashlib.sha256(raw).hexdigest(),module=module,
                       relation='symbol_type')
            counts['decoded_symbol_type_slots']+=1

    globals_raw=msf.read_stream(symbol_stream)
    scan(globals_raw,space='global_symbol',stream=symbol_stream)
    dbi_raw=msf.read_stream(3)
    # The module descriptors record independent C11/C13 byte extents.
    pos=64
    module_end=64+struct.unpack_from('<I',dbi_raw,24)[0]
    _require(module_end<=len(dbi_raw),'DBI_MODULE_EXTENT')
    line_bytes={'c11':0,'c13':0}
    module_summary=[]
    _require(len(modules)<=max_symbol_records,'MODULE_COUNT_BUDGET')
    for m in modules:
        _require(pos+64<=module_end,'DBI_MODULE_TRUNCATED')
        desc_stream=struct.unpack_from('<H',dbi_raw,pos+34)[0]
        syms,c11,c13=struct.unpack_from('<III',dbi_raw,pos+36)
        _require(desc_stream==m.stream and syms==m.symbol_bytes,
                 'DBI_MODULE_DISAGREEMENT')
        name_end=dbi_raw.find(b'\x00',pos+64,module_end)
        obj_end=dbi_raw.find(b'\x00',name_end+1,module_end) if name_end>=0 else -1
        _require(name_end>=0 and obj_end>=0,'DBI_MODULE_NAME')
        pos=(obj_end+4)&~3
        _require(pos<=module_end,'DBI_MODULE_ALIGN')
        line_bytes['c11']+=c11
        line_bytes['c13']+=c13
        module_summary.append({'index':m.index,'stream':m.stream,
                               'symbol_bytes':syms,'c11_line_bytes':c11,
                               'c13_line_bytes':c13})
        if m.stream==0xffff:continue
        payload=msf.read_stream(m.stream)
        _require(payload is not None and len(payload)>=syms and
                 syms>=4 and payload[:4]==b'\x04\x00\x00\x00',
                 'BAD_MODULE_SYMBOL_EXTENT')
        # DBI symbol_bytes includes the four-byte CodeView signature.
        scan(payload[4:syms],space='module_symbol',stream=m.stream,module=m.index,base=4)
    _require(pos==module_end,'DBI_MODULE_END')

    # Separate strict S_PROCREF -> S_[GL]PROC32 linkage: the global record
    # encodes a module offset/one-based imod, never a TPI index. Preserve that
    # distinction in an independent indirect-dependency list; never mislabel
    # a global record's module offset as a four-byte type slot.
    try:
        backed_refs=module_symbols.references(pdb,require_public=False)
        counts['backed_global_procedure_refs']=len(backed_refs)
        seen=set()
        for ref in backed_refs:
            key=(ref.reference_offset,ref.module_stream,ref.module_offset)
            _require(key not in seen,'DUPLICATED_PROCEDURE_REFERENCE')
            seen.add(key)
            if ref.type_index not in targets:continue
            indirect_matched+=1
            if len(indirect_hits)>=max_hits:continue
            global_len=struct.unpack_from('<H',globals_raw,ref.reference_offset)[0]
            global_rec=globals_raw[ref.reference_offset:ref.reference_offset+global_len+2]
            backing=msf.read_stream(ref.module_stream)
            module_len=struct.unpack_from('<H',backing,ref.module_offset)[0]
            module_rec=backing[ref.module_offset:ref.module_offset+module_len+2]
            _require(struct.unpack_from('<I',module_rec,28)[0]==ref.type_index,
                     'BACKED_PROCEDURE_TYPE_DISAGREEMENT')
            indirect_hits.append({
                'global_stream':symbol_stream,'global_reference_offset':ref.reference_offset,
                'global_record_sha256':hashlib.sha256(global_rec).hexdigest(),
                'module_index':ref.module_index,'module_stream':ref.module_stream,
                'module_record_offset':ref.module_offset,
                'module_record_sha256':hashlib.sha256(module_rec).hexdigest(),
                'backing_type_field_offset':28,
                'backing_tpi_index':ref.type_index,
                'relation':'S_PROCREF_MODULE_LINK_TO_S_[GL]PROC32_TYPE',
                'type_index_not_encoded_in_global_record':True})
    except PdbError as exc:
        counts['backed_global_procedure_refs']=0
        held.append('GLOBAL_PROCEDURE_LINKAGE_HELD:'+str(exc))

    # GSI and PSI are recorded as producer index streams, never guessed as type
    # references or accepted for writing. Original on-disk GSI validation can
    # be absent/unsupported; that is a named HOLD, not a fabricated PASS.
    try:
        gsi=pdb.inspect_producer_global_index(max_global_bytes=max_symbol_bytes,
                                               max_gsi_bytes=max_symbol_bytes,
                                               max_entries=max_symbol_records,
                                               max_symbols=max_symbol_records)
        gsi_summary={'status':gsi['status'],
                     'indexed_entries':gsi['indexed_entries'],
                     'gsi_stream':dbi['global_stream']}
    except PdbError as exc:
        gsi_summary={'status':'held','reason':str(exc),
                     'gsi_stream':dbi['global_stream']}
        held.append('GSI_INDEX_PRODUCER_PROFILE_HELD')
    psi=dbi['public_stream']
    psi_size=(msf.stream_size(psi) if psi!=0xffff and psi<stream_count else None)
    # Step 4C validates only the physical PSI hash and address-map coverage.
    # An index offset is NOT a TypeIndex and cannot create a new TPI edge.
    try:
        psi_report=pdb.inspect_producer_public_index(
            max_psi_bytes=max_symbol_bytes,max_symbol_bytes=max_symbol_bytes,
            max_publics=max_symbol_records,max_symbols=max_symbol_records,
            max_source_bytes=max_source_bytes)
        psi_profile={key:psi_report[key] for key in (
            'status','public_symbols','hash_entries','address_map_entries',
            'nonempty_hash_buckets','same_section_address_adjacent_entries',
            'zero_section_publics','symbol_framing','psi_sha256',
            'address_map_sha256','producer_index_writer_authorized')}
        if psi_report['zero_section_publics']:
            held.append('PSI_ZERO_SECTION_PUBLIC_NATIVE_MAPPING_UNCERTIFIED')
    except PdbError as exc:
        psi_profile={'status':'held','reason':str(exc),
                     'producer_index_writer_authorized':False}
        held.append('PSI_SOURCE_INDEX_PRODUCER_PROFILE_HELD')
    # Validate indexed IPI hash integrity only when the originally declared
    # source hash stream is physically available. Do not synthesize a stream.
    ipi_hash_profile={'status':'hashless' if hashes['ipi'] is None else 'held',
                      'hash_stream':hashes['ipi'],'write_authorized':False}
    if hashes['ipi'] is not None:
        if hashes['ipi']>=stream_count or msf.stream_size(hashes['ipi']) is None:
            ipi_hash_profile['reason']='DECLARED_HASH_STREAM_UNAVAILABLE'
        else:
            from . import indexed_tpi
            try:
                indexed=indexed_tpi.inspect(msf.read_stream(4),
                                            msf.read_stream(hashes['ipi']))
                ipi_hash_profile.update(status='source_indexed_v80_hash_verified',
                                        record_count=indexed['record_count'],
                                        sparse_offset_entries=len(indexed['offsets']))
            except PdbError as exc:
                ipi_hash_profile['reason']=str(exc)
                held.append('IPI_DECLARED_HASH_LAYOUT_UNSUPPORTED')
    held.extend(('PSI_ADDRESS_INDEX_SEMANTICS_NOT_DECODED',
                 'C11_C13_LINE_REFERENCE_SEMANTICS_NOT_DECODED',
                 'UNMODELED_SYMBOL_KINDS_MAY_CONTAIN_TYPE_REFERENCES',
                 'TYPE_INDEX_REFERENCES_OUTSIDE_KNOWN_STREAMS_UNMODELED',
                 'WHOLE_PDB_DEPENDENCY_CLOSURE_NOT_CERTIFIED'))
    if counts['unresolved_tpi_slots']:
        held.append('OBSERVED_SYMBOL_TPI_INDICES_UNRESOLVED')
    if _sha(pdb.path)!=original:
        raise PdbError('CROSS_STREAM_INVENTORY_SOURCE_CHANGED')
    return {'status':'read_only_partial_cross_stream_inventory',
            'source_sha256':original,'target_namespace':'tpi',
            'target_type_indices':sorted(targets),
            'type_graph_id':types.id,
            'type_graph_validation':validated['status'],
            'type_records':{'tpi':type_report['tpi_records'],
                            'ipi':type_report['ipi_records']},
            'stream_roles':{'tpi':2,'ipi':4,'dbi':3,
                            'tpi_hash':hashes['tpi'],'ipi_hash':hashes['ipi'],
                            'global_symbols':symbol_stream,
                            'gsi':dbi['global_stream'],'psi':psi,
                            'psi_bytes':psi_size},
            'module_census':module_summary,'module_count':len(modules),
            'bounded_producer_separators':producer_separators,
            'opaque_line_bytes':line_bytes,'gsi_profile':gsi_summary,
            'psi_profile':psi_profile,'ipi_hash_profile':ipi_hash_profile,
            'counts':dict(sorted(counts.items())),
            'symbol_kinds':dict(sorted(kind_counts.items())),
            'unsupported_symbol_kinds':dict(sorted(unsupported.items())),
            'match_count':matched,'returned_hits':len(hits),
            'truncated_hits':matched>len(hits),
            'hits':hits,
            'indirect_match_count':indirect_matched,
            'returned_indirect_hits':len(indirect_hits),
            'truncated_indirect_hits':indirect_matched>len(indirect_hits),
            'indirect_procedure_dependents':indirect_hits,
            'explicit_holds':sorted(set(held)),
            'write_authorized':False,'native_abi_certified':False,
            'whole_pdb_dependency_closure_certified':False,
            'seed_promotion_authorized':False}
