"""WB-07: bounded source-pinned *scoped* physical TypeIndex observations.

Unlike the exhaustive cross_stream_inventory this deliberately reads only selected
logical stream families and DBI modules. The resulting census is NOT whole-PDB
closure: omitted streams, unknown leaves, producer indexes and C11/C13 remain
explicit holds. No serialization or writer eligibility is exposed.
"""
from collections import Counter
import hashlib
import re
import struct

from .errors import PdbError
from . import cross_stream_inventory as inventory
from . import module_symbols, reference_graph

_SHA = re.compile(r'[0-9a-f]{64}\Z')


def _check(condition, code):
    if not condition:
        raise PdbError('CROSS_STREAM_SCOPED_' + code)

def _sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def _tpi_slots(kind, raw, by_index):
    """Only exact geometry already supported by reference_graph is inspected."""
    if kind in (reference_graph._ARG_LIST, reference_graph._PROCEDURE,
                reference_graph._MFUNCTION):
        return reference_graph._signature_slots(kind, raw, by_index)[0], None
    if kind == 0x1203:  # LF_FIELDLIST
        slots, reason = reference_graph._fieldlist_slots(raw[4:], allow_nested=False)
        return slots, reason
    if kind in reference_graph._DIRECT:
        _check(len(raw) >= (10 if kind == 0x1001 else 12), 'SHORT_DIRECT_TYPE')
        return [(reference_graph._DIRECT[kind], 4, struct.unpack_from('<I', raw, 4)[0])], None
    if kind == 0x1503:
        _check(len(raw) >= 12, 'SHORT_ARRAY_TYPE')
        return [('array_element',4,struct.unpack_from('<I',raw,4)[0]),
                ('array_index',8,struct.unpack_from('<I',raw,8)[0])], None
    return None, 'UNSUPPORTED_TYPE_LEAF'

def inspect(pdb, *, target_type_indices, expected_source_sha256,
            include_tpi=True, include_ipi=True, include_global_symbols=False,
            module_indices=(), max_source_bytes=256*1024*1024,
            max_type_bytes=64*1024*1024, max_symbol_bytes=64*1024*1024,
            max_records=200000, max_hits=256, max_selected_modules=16):
    """Inspect selected *TPI* targets and only caller-requested source families.

    This is intentionally not a short-circuit on a full cross-stream inventory:
    omitted module streams are never read. TPI/IPI use original record framing
    and bounded previously supported slot decoders, without generating full
    reference-graph node/evidence IDs. An observed byte slot is not a proof of
    source C++ identity, module-wide dependency closure or write eligibility.
    """
    _check(type(expected_source_sha256) is str and
           _SHA.fullmatch(expected_source_sha256) is not None, 'BAD_SOURCE_PIN')
    for value in (max_source_bytes,max_type_bytes,max_symbol_bytes,
                  max_records,max_hits,max_selected_modules):
        _check(type(value) is int and value > 0, 'BAD_BUDGET')
    for value in (include_tpi,include_ipi,include_global_symbols):
        _check(type(value) is bool, 'BAD_STREAM_SELECTION')
    _check(isinstance(target_type_indices,(list,tuple)) and
           1<=len(target_type_indices)<=32 and
           all(type(t) is int and 0x1000<=t<=0xffffffff for t in target_type_indices) and
           len(set(target_type_indices))==len(target_type_indices), 'BAD_TARGETS')
    _check(isinstance(module_indices,(list,tuple)) and
           len(module_indices)<=max_selected_modules and
           all(type(m) is int and m>=0 for m in module_indices) and
           len(set(module_indices))==len(module_indices), 'BAD_MODULE_SELECTION')
    _check(include_tpi or include_ipi or include_global_symbols or module_indices,
           'EMPTY_SELECTION')
    _check(pdb.path.stat().st_size<=max_source_bytes, 'SOURCE_TOO_LARGE')
    _check(_sha(pdb.path)==expected_source_sha256, 'SOURCE_PIN_MISMATCH')

    targets=set(target_type_indices)
    # TypeIndex existence is established from original TPI, even when TPI
    # *reference scanning* is disabled. No TPI graph or symbol census is built.
    tpi_size=pdb.msf.stream_size(2)
    _check(tpi_size is not None and 56<=tpi_size<=max_type_bytes,'TPI_BUDGET')
    tpi_raw=pdb.msf.read_stream(2)
    tpi_parsed=pdb.tpi()
    first,last=tpi_parsed['first_index'],tpi_parsed['end_index']
    _check(targets.issubset(range(first,last)), 'TARGET_NOT_IN_ORIGINAL_TPI')
    modules=module_symbols.modules(pdb)
    _check(all(m<len(modules) for m in module_indices), 'MODULE_NOT_IN_DBI')
    selected=set(module_indices)
    dbi=pdb.dbi()
    hits=[]
    indirect=[]
    counts=Counter()
    holds={'PRODUCER_WIDE_DEPENDENCY_CLOSURE_UNPROVEN',
           'GSI_PSI_C11_C13_INDEXES_UNINSPECTED',
           'UNKNOWN_LEAVES_MAY_CONTAIN_UNMODELED_REFERENCES'}
    if not include_tpi: holds.add('TPI_REFERENCE_STREAM_NOT_SELECTED')
    if not include_ipi: holds.add('IPI_REFERENCE_STREAM_NOT_SELECTED')
    if not include_global_symbols: holds.add('GLOBAL_SYMBOL_STREAM_NOT_SELECTED')
    if len(selected)<len(modules): holds.add('UNSELECTED_MODULE_STREAMS_NOT_SCANNED')
    unsupported=Counter()
    streams_scanned=[]
    observed=set()

    def add_hit(space,sid,offset,kind,field,target,raw,module=None,relation='type',
                scope_held=False):
        _check(field>=4 and field+4<=len(raw), 'INVALID_SLOT_GEOMETRY')
        _check(struct.unpack_from('<I',raw,field)[0]==target, 'SOURCE_FIELD_DISAGREEMENT')
        counts['decoded_type_fields']+=1
        if scope_held:
            holds.add('PRODUCER_SPECIFIC_FUNCTION_SCOPE_NOT_CERTIFIED')
            return
        if target not in targets:
            return
        key=(space,sid,offset,field)
        _check(key not in observed,'DUPLICATE_PHYSICAL_TYPE_SLOT')
        observed.add(key)
        counts['target_type_fields']+=1
        if len(hits)<max_hits:
            hits.append({'source_space':space,'stream':sid,'module_index':module,
                         'record_offset':offset,'record_kind':kind,
                         'field_offset':field,'field_width':4,
                         'target_tpi_index':target,'relation':relation,
                         'record_sha256':hashlib.sha256(raw).hexdigest(),
                         'physical_slot_verified':True})

    if include_tpi:
        rows=reference_graph._raw_rows(tpi_raw,tpi_parsed)
        _check(len(rows)<=max_records, 'TPI_RECORD_BUDGET')
        by_index={r[0]:r for r in rows}
        for idx,off,kind,raw,decoded in rows:
            if kind in reference_graph._UDT:
                slots=[]
                if not decoded.forward:
                    field_at=12 if kind==0x1507 else 8
                    _check(field_at+4<=len(raw),'SHORT_UDT')
                    field=struct.unpack_from('<I',raw,field_at)[0]
                    if field:slots.append(('udt_fieldlist_index',field_at,field))
                    if kind==0x1507:
                        slots.append(('enum_underlying_index',8,
                                      struct.unpack_from('<I',raw,8)[0]))
                reason=None
            else:
                slots,reason=_tpi_slots(kind,raw,by_index)
            if slots is None:
                unsupported['tpi:0x%04x'%kind]+=1
                continue
            if reason:unsupported['tpi:0x%04x'%kind]+=1
            for relation,field,target in slots:
                add_hit('tpi',2,off,'0x%04x'%kind,field,target,raw,relation=relation)
        streams_scanned.append(2)
        counts['tpi_records_inspected']=len(rows)

    if include_ipi:
        size=pdb.msf.stream_size(4) if len(pdb.msf.streams)>4 else None
        if size is None or size<56:
            holds.add('IPI_STREAM_UNAVAILABLE')
        else:
            _check(size<=max_type_bytes,'IPI_BUDGET')
            raw_ipi=pdb.msf.read_stream(4)
            rows=reference_graph._raw_rows(raw_ipi,pdb.ipi())
            _check(len(rows)<=max_records,'IPI_RECORD_BUDGET')
            for idx,off,kind,raw,decoded in rows:
                slots=reference_graph._ipi_slots(kind,raw)
                if slots is None:
                    unsupported['ipi:0x%04x'%kind]+=1
                    continue
                for relation,field,space,target,uncertified in slots:
                    if space!='tpi':
                        counts['ipi_to_ipi_fields_not_targeted']+=1
                        continue
                    add_hit('ipi',4,off,'0x%04x'%kind,field,target,raw,
                            relation=relation,scope_held=uncertified)
            streams_scanned.append(4)
            counts['ipi_records_inspected']=len(rows)

    def scan_symbols(data, space, sid, module=None, base=0):
        _check(len(data)<=max_symbol_bytes,'SYMBOL_BYTES_BUDGET')
        try:
            spans=inventory._spans(data)
        except PdbError:
            # Only the narrowly verified historical linker separator is allowed
            # to recover local symbol framing, and remains a coverage hold.
            if space!='module_symbol':
                holds.add('UNSUPPORTED_GLOBAL_SYMBOL_FRAMING')
                return []
            try:
                spans,sep=inventory._spans_with_single_linker_separator(data)
            except PdbError:
                holds.add('UNSUPPORTED_MODULE_SYMBOL_FRAMING:STREAM_'+str(sid))
                return []
            holds.add('UNCLASSIFIED_LINKER_SEPARATOR:STREAM_'+str(sid))
        _check(len(spans)<=max_records,'SYMBOL_RECORD_BUDGET')
        counts['symbol_records_inspected']+=len(spans)
        _check(counts['symbol_records_inspected']<=max_records,'TOTAL_SYMBOL_RECORD_BUDGET')
        for begin,end,kind in spans:
            raw=data[begin:end]
            slot=inventory._typed_slot(raw,kind)
            if slot is None:
                if kind not in (inventory._S_PUB32,inventory._S_PROCREF,
                                module_symbols.S_END):
                    unsupported['symbol:0x%04x'%kind]+=1
                continue
            family,field,width=slot
            add_hit(space,sid,base+begin,family,field,
                    struct.unpack_from('<I',raw,field)[0],raw,module=module,
                    relation='symbol_type')
        streams_scanned.append(sid)
        return spans

    module_payloads={}
    for m in modules:
        if m.index not in selected:continue
        if m.stream==0xffff or m.stream>=len(pdb.msf.streams) or \
                pdb.msf.stream_size(m.stream) is None:
            holds.add('SELECTED_MODULE_STREAM_UNAVAILABLE:MODULE_'+str(m.index))
            continue
        _check(m.symbol_bytes>=4 and m.symbol_bytes<=max_symbol_bytes,
               'MODULE_SYMBOL_BUDGET')
        payload=pdb.msf.read_stream(m.stream)
        _check(payload is not None and len(payload)>=m.symbol_bytes and
               payload[:4]==b'\x04\x00\x00\x00','MODULE_SIGNATURE_OR_SIZE')
        module_payloads[m.index]=payload
        scan_symbols(payload[4:m.symbol_bytes],'module_symbol',m.stream,
                     module=m.index,base=4)
    counts['selected_module_count']=len(selected)
    counts['available_selected_module_count']=len(module_payloads)

    scope_cache={}
    if include_global_symbols:
        sid=dbi['symbol_stream']
        if sid==0xffff or sid>=len(pdb.msf.streams) or pdb.msf.stream_size(sid) is None:
            holds.add('GLOBAL_SYMBOL_STREAM_UNAVAILABLE')
        else:
            raw=pdb.msf.read_stream(sid)
            spans=scan_symbols(raw,'global_symbol',sid)
            for begin,end,kind in spans:
                if kind != inventory._S_PROCREF:continue
                counts['global_procref_records']+=1
                rec=raw[begin:end]
                _check(len(rec)>=15 and b'\0' in rec[14:], 'MALFORMED_PROCREF')
                modoff,imod=struct.unpack_from('<IH',rec,8)
                try:
                    module_index=module_symbols.decode_imod(imod,len(modules))
                except PdbError:
                    holds.add('INVALID_GLOBAL_PROCREF_IMOD')
                    continue
                if module_index not in selected:
                    counts['global_procref_unselected_module']+=1
                    continue
                m=modules[module_index]
                payload=module_payloads.get(module_index)
                if payload is None:
                    holds.add('PROCREF_SELECTED_MODULE_UNAVAILABLE')
                    continue
                try:
                    name,section,offs,length,typ,typeoff,kind2,scope=module_symbols._record_at(
                        payload,modoff,m.symbol_bytes,scope_cache=scope_cache)
                except PdbError:
                    holds.add('SELECTED_PROCREF_BACKING_INVALID')
                    continue
                ref_name=rec[14:rec.index(b'\0',14)].decode('utf-8','replace')
                if ref_name != name:
                    holds.add('SELECTED_PROCREF_NAME_MISMATCH')
                    continue
                if typ not in targets:continue
                counts['matched_indirect_procref']+=1
                if len(indirect)<max_hits:
                    proc_len=struct.unpack_from('<H',payload,modoff)[0]
                    procrec=payload[modoff:modoff+proc_len+2]
                    indirect.append({'target_tpi_index':typ,
                                     'global_stream':sid,'global_reference_offset':begin,
                                     'global_record_sha256':hashlib.sha256(rec).hexdigest(),
                                     'module_index':module_index,'module_stream':m.stream,
                                     'module_record_offset':modoff,
                                     'module_record_sha256':hashlib.sha256(procrec).hexdigest(),
                                     'type_field_offset':typeoff,
                                     'one_based_imod_verified':True,
                                     'type_index_not_encoded_in_proc_ref':True})

    if unsupported:holds.add('UNMODELED_SOURCE_RECORD_FAMILIES_PRESENT')
    if len(hits)<counts['target_type_fields']:
        holds.add('DIRECT_HIT_MATERIALIZATION_TRUNCATED')
    if len(indirect)<counts['matched_indirect_procref']:
        holds.add('INDIRECT_HIT_MATERIALIZATION_TRUNCATED')
    _check(_sha(pdb.path)==expected_source_sha256,'SOURCE_CHANGED_DURING_INSPECTION')
    return {'status':'read_only_scoped_partial_cross_stream_dependencies',
            'source_sha256':expected_source_sha256,
            'target_namespace':'tpi','targets':sorted(targets),
            'scope':{'include_tpi':include_tpi,'include_ipi':include_ipi,
                     'include_global_symbols':include_global_symbols,
                     'module_indices':sorted(selected)},
            'module_descriptors_total':len(modules),
            'type_graph_validation':'not_performed_scoped_physical_slots_only',
            'streams_scanned':sorted(set(streams_scanned)),
            'counts':dict(sorted(counts.items())),
            'match_count':counts['target_type_fields'],
            'hits':hits,'returned_hits':len(hits),
            'truncated_hits':len(hits)<counts['target_type_fields'],
            'indirect_match_count':counts['matched_indirect_procref'],
            'indirect_procedure_dependents':indirect,
            'unsupported_record_kinds':dict(sorted(unsupported.items())),
            'explicit_holds':sorted(holds),
            'all_pdb_streams_inspected':False,
            'whole_pdb_dependency_closure_certified':False,
            'native_abi_certified':False,'write_authorized':False,
            'seed_promotion_authorized':False}
