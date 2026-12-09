"""Independent byte-level append-only dependency batch verifier.

Does not invoke the candidate encoder or Editor. Checks original historical TPI
records, unchanged unrelated MSF streams, and exact requested new UDT, pointer,
array, bitfield and integral enum references. External declarations are not native ABI proof.
"""
import struct
from .errors import PdbError
from .candidate_differential import compare_tpi_append
from .codeview import LF_STRUCTURE, LF_CLASS, LF_UNION, LF_BCLASS, LF_MEMBER, LF_ENUM, numeric_leaf, parse_fieldlist
from .types import TypeIndex
from .editing import BUILTINS

LF_POINTER=0x1002
LF_ARRAY=0x1503
LF_BITFIELD=0x1205


def _fail(label):
    raise PdbError('DEPENDENCY_BATCH_DIFFERENTIAL_'+label)


def _size_of(mode,target,specmap,enum_sizes,source_sizes):
    if mode=='primitive':return BUILTINS[target][1]
    if mode=='pointer_to':return 8
    if mode=='enum':return enum_sizes[target]
    if mode=='by_value':return specmap[target][2]
    if mode=='source_by_value':
        if target not in source_sizes:_fail('SOURCE_UDT_SIZE_NOT_IN_ORIGINAL')
        return source_sizes[target]
    _fail('UNSUPPORTED_SIZE_MODE')


def _verify_spans(size, fields, specmap, enum_sizes, source_sizes, *,kind, bases):
    spans=[];storage={}
    if kind=='union' and bases:_fail('UNION_WITH_BASES')
    for off,(mode,target) in bases:
        spans.append((off,off+_size_of(mode,target,specmap,enum_sizes,source_sizes)))
    for _,off,(mode,target) in fields:
        if mode=='bitfield':
            primitive,length,position=target
            width=BUILTINS[primitive][1]
            key=(off,width)
            for (prev_off,prev_width) in storage:
                if key!=(prev_off,prev_width) and off<prev_off+prev_width and prev_off<off+width:
                    _fail('PARTIALLY_OVERLAPPING_BITFIELD_STORAGE')
            mask=((1<<length)-1)<<position
            if storage.get(key,0)&mask:_fail('OVERLAPPING_BITFIELD_MASK')
            if key not in storage:spans.append((off,off+width))
            storage[key]=storage.get(key,0)|mask
        elif mode=='array':
            (em,et),count=target
            spans.append((off,off+_size_of(em,et,specmap,enum_sizes,source_sizes)*count))
        else:
            spans.append((off,off+_size_of(mode,target,specmap,enum_sizes,source_sizes)))
    if kind=='union':
        if not spans or any(start!=0 or end>size for start,end in spans) or max(end for _,end in spans)!=size:
            _fail('UNION_ARM_OFFSETS_OR_EXTENT_MISMATCH')
        return
    spans.sort()
    at=0
    for start,end in spans:
        if start!=at or end<=start or end>size:
            _fail('LAYOUT_GAPS_OVERLAPS_OR_BOUNDS')
        at=end
    if at!=size:_fail('LAYOUT_NOT_COMPLETE')


def _checked_canonical_padding(raw, pos):
    count=(-pos)%4
    if raw[pos:pos+count]!=bytes(range(0xf0+count,0xf0,-1)):
        _fail('NONCANONICAL_FIELDLIST_PADDING')
    return pos+count


def _check_raw_udt_and_fieldlist(record, fieldlist, name, kind, size, bases, fields,
                                 expected_indices, expected_pointers, expected_enums, specmap, *,
                                 expected_field_access=None, expected_base_access=None):
    """Independent raw CodeView leaf audit; uses no Editor encoder."""
    count,props,fl=struct.unpack_from('<HHI',record.payload)
    if props!=0 or count!=len(bases)+len(fields) or fl!=record.field_list:
        _fail('UDT_PROPERTIES_COUNT_OR_FIELDLIST_MISMATCH')
    if kind=='union':
        start=8
    else:
        if len(record.payload)<16 or struct.unpack_from('<II',record.payload,8)!=(0,0):
            _fail('UNEXPECTED_DERIVED_OR_VSHAPE_INDEX')
        start=16
    extent,name_start=numeric_leaf(record.payload,start)
    if extent!=size:
        _fail('UDT_RAW_EXTENT_MISMATCH')
    end=record.payload.find(b'\0',name_start)
    if end<0 or record.payload[name_start:end].decode('utf-8','strict')!=name:
        _fail('UDT_RAW_NAME_MISMATCH')
    if _checked_canonical_padding(record.payload,end+1)!=len(record.payload):
        _fail('UDT_RAW_TRAILING_BYTES')
    raw=fieldlist.payload
    pos=0
    for off,(mode,target) in bases:
        expected_attr = (expected_base_access or {}).get((mode,target), 3)
        if pos+8>len(raw) or struct.unpack_from('<HH',raw,pos)!=(LF_BCLASS,expected_attr):
            _fail('RAW_BASE_LEAF_OR_ATTRIBUTES_MISMATCH')
        type_index=struct.unpack_from('<I',raw,pos+4)[0]
        expected=target if mode=='source_by_value' else expected_indices[target]
        offset,nxt=numeric_leaf(raw,pos+8)
        if type_index!=expected or offset!=off or nxt<=pos+8:
            _fail('RAW_BASE_INDEX_OR_OFFSET_MISMATCH')
        pos=_checked_canonical_padding(raw,nxt)
    for label,off,(mode,target) in fields:
        expected_attr = (expected_field_access or {}).get(label, 3)
        if pos+8>len(raw) or struct.unpack_from('<HH',raw,pos)!=(LF_MEMBER,expected_attr):
            _fail('RAW_MEMBER_LEAF_OR_ATTRIBUTES_MISMATCH')
        index=struct.unpack_from('<I',raw,pos+4)[0]
        if mode=='primitive':
            expected=BUILTINS[target][0]
        elif mode=='pointer_to':
            expected=expected_pointers[target]
        elif mode=='enum':
            expected=expected_enums[target]
        elif mode=='source_by_value':
            expected=target
        elif mode=='by_value':
            expected=expected_indices[target]
        elif mode in ('array','bitfield'):
            expected=None  # separately checked exact leaf and index uniqueness
        else:
            _fail('RAW_MEMBER_UNKNOWN_MODE')
        offset,after=numeric_leaf(raw,pos+8)
        end=raw.find(b'\0',after)
        if (offset!=off or after<=pos+8 or end<after or
                raw[after:end].decode('utf-8','strict')!=label or
                (expected is not None and index!=expected)):
            _fail('RAW_MEMBER_INDEX_OFFSET_OR_NAME_MISMATCH')
        pos=_checked_canonical_padding(raw,end+1)
    if pos!=len(raw):
        _fail('RAW_FIELDLIST_UNDECLARED_TRAILING_ENTRIES')


def _independent_access_expectations(structures):
    """Expected raw access attributes directly from external declarations.

    Independent of editing.py's member encoder and transaction's access sidecar.
    No access may be assumed from the UDT's class/struct spelling.
    """
    attrs={'private':1, 'protected':2, 'public':3}
    result={}
    for row in structures:
        fields={};bases={}
        for f in row['fields']:
            a=f.get('access','public')
            if type(a) is not str or a not in attrs:_fail('INVALID_DECLARED_FIELD_ACCESS')
            fields[f['name']]=attrs[a]
        for b in row.get('bases',()):
            a=b.get('access','public')
            if type(a) is not str or a not in attrs:_fail('INVALID_DECLARED_BASE_ACCESS')
            key=next(iter(b['type'].items()))
            bases[key]=attrs[a]
        result[row['name']]=(fields,bases)
    return result

def compare_dependency_batch(source,candidate,*,structures,expected_indices,expected_pointers,
                             enums=(),expected_enums=None,expected_source_udts=None,
                             allow_transitive_source_udts=False,source_forward_mappings=None,
                             source_layout_witnesses=None,allow_source_tail_padding=False):
    from .batch_type_transaction import canonical_specs, canonical_enums, _order_for_by_value, _references, _spec_references
    from .pdb import PDB
    from .typed_source_differential import inspect_source_udt
    specs=canonical_specs(structures,enums)
    access_matrix=_independent_access_expectations(structures)
    enum_specs=canonical_enums(enums)
    enum_sizes={name:BUILTINS[underlying][1] for name,underlying,_,_ in enum_specs}
    if expected_enums is None:expected_enums={}
    if type(expected_enums) is not dict or set(expected_enums)!={x[0] for x in enum_specs}:
        _fail('ENUM_TYPE_INDEX_INVENTORY_MISMATCH')
    _order_for_by_value(specs)
    specmap={s[0]:s for s in specs}
    source_targets=sorted({target for s in specs
                           for mode,target in _spec_references(s) if mode=='source_by_value'})
    if expected_source_udts is not None and (type(expected_source_udts) is not dict or
            set(expected_source_udts)!=set(source_targets)):
        _fail('SOURCE_UDT_PROVENANCE_INVENTORY_MISMATCH')
    if type(expected_indices) is not dict or type(expected_pointers) is not dict or set(expected_indices)!={s[0] for s in specs}:
        _fail('MISSING_EXPECTED_TYPE_INDICES')
    pointer_targets={target for s in specs for mode,target in _spec_references(s) if mode=='pointer_to'}
    if set(expected_pointers)!=pointer_targets:_fail('POINTER_TARGET_INVENTORY_MISMATCH')
    array_count=sum(declaration[0]=='array' for s in specs for _,_,declaration in s[3])
    bit_count=sum(declaration[0]=='bitfield' for s in specs for _,_,declaration in s[3])
    expected_count=2*len(specs)+2*len(enum_specs)+len(pointer_targets)+array_count+bit_count
    proof=compare_tpi_append(source,candidate)
    if proof['appended_tpi_records']!=expected_count:
        _fail('ADDITIONAL_OR_MISSING_TPI_RECORDS')
    with PDB(source) as src,PDB(candidate) as dst:
        old=src.tpi();new=dst.tpi();idx=TypeIndex(new['records'])
        source_sizes={}
        for original_index in source_targets:
            if original_index>=old['end_index']:
                _fail('ORIGINAL_SOURCE_TYPE_INDEX_NOT_IN_TPI')
            try:
                if allow_transitive_source_udts:
                    from .transitive_source_layout import inspect_source_udt_closure
                    options=dict(forward_mappings=source_forward_mappings,
                        layout_witnesses=source_layout_witnesses,
                        allow_tail_padding=allow_source_tail_padding)
                    current=inspect_source_udt_closure(old['records'],original_index,**options)
                    preserved=inspect_source_udt_closure(new['records'],original_index,**options)
                else:
                    current=inspect_source_udt(old['records'],original_index)
                    preserved=inspect_source_udt(new['records'],original_index)
            except PdbError as exc:
                _fail('EXISTING_SOURCE_TYPE_NOT_SUPPORTED:'+str(exc))
            if current!=preserved or (expected_source_udts is not None and
                current!=expected_source_udts[original_index]):
                _fail('SOURCE_UDT_IDENTITY_OR_PROVENANCE_CHANGED')
            source_sizes[original_index]=current['size']
        beginning=old['end_index']; ending=new['end_index']
        named=set(expected_indices.values())|set(expected_pointers.values())|set(expected_enums.values())
        if type(beginning) is not int or len(named)!=len(expected_indices)+len(expected_pointers)+len(expected_enums) or any(type(i) is not int or not beginning<=i<ending for i in named):
            _fail('DUPLICATE_OR_INVALID_TYPE_INDICES')
        used=set(named);seen_arrays=0;seen_bitfields=0
        for enum_name,underlying,values,_ in enum_specs:
            candidates=idx.find(enum_name)
            if len(candidates)!=1 or candidates[0].index!=expected_enums[enum_name]:
                _fail('ENUM_IDENTITY_MISMATCH')
            record=candidates[0]
            if record.kind!=LF_ENUM or record.forward or len(record.payload)<13:
                _fail('ENUM_RECORD_MALFORMED')
            count,properties,actual_underlying,fieldlist=struct.unpack_from('<HHII',record.payload)
            if (count!=len(values) or properties!=0 or actual_underlying!=BUILTINS[underlying][0] or
                    not beginning<=fieldlist<ending or fieldlist in used):
                _fail('ENUM_HEADER_OR_FIELD_INDEX_MISMATCH')
            name_end=record.payload.find(b'\0',12)
            if name_end<12 or record.payload[12:name_end].decode('utf-8','strict')!=enum_name:
                _fail('ENUM_NAME_ENCODING_MISMATCH')
            padding=record.payload[name_end+1:]
            if padding and padding!=bytes(range(0xf0+len(padding),0xf0,-1)):
                _fail('ENUM_RECORD_PADDING_MALFORMED')
            field_record=idx.get(fieldlist)
            if field_record is None or field_record.kind!=0x1203:
                _fail('ENUM_FIELDLIST_MISSING')
            entries,complete=parse_fieldlist(field_record.payload)
            if (not complete or len(entries)!=len(values) or
                    any(e.kind!=0x1502 or e.attributes!=3 for e in entries) or
                    tuple((e.name,e.offset) for e in entries)!=values):
                _fail('ENUMERATOR_NAME_OR_VALUE_MISMATCH')
            # Independently walk the entire raw field list, including each
            # LF_PAD byte. The ordinary decoded list alone deliberately skips
            # padding and is insufficient for an exact generated-byte proof.
            pos=0
            raw=field_record.payload
            for label,value in values:
                if pos+6>len(raw) or struct.unpack_from('<HH',raw,pos)!=(0x1502,3):
                    _fail('ENUMERATOR_RAW_KIND_OR_ATTRIBUTES_MISMATCH')
                number,nextpos=numeric_leaf(raw,pos+4)
                if number!=value or nextpos<=pos+4:
                    _fail('ENUMERATOR_RAW_NUMERIC_MISMATCH')
                end=raw.find(b'\0',nextpos)
                if end<nextpos or raw[nextpos:end].decode('utf-8','strict')!=label:
                    _fail('ENUMERATOR_RAW_NAME_MISMATCH')
                pos=end+1
                need=(-pos)%4
                if raw[pos:pos+need]!=bytes(range(0xf0+need,0xf0,-1)):
                    _fail('ENUMERATOR_NONCANONICAL_PADDING')
                pos+=need
            if pos!=len(raw):_fail('ENUMERATOR_TRAILING_FIELDLIST_BYTES')
            used.add(fieldlist)
        for name,kind,size,fields,_,bases in specs:
            hits=idx.find(name)
            if len(hits)!=1:_fail('TYPE_NAME_AMBIGUITY')
            rec=hits[0]
            if rec.index!=expected_indices[name] or rec.forward or rec.size!=size or rec.kind!=({'class':LF_CLASS,'struct':LF_STRUCTURE,'union':LF_UNION}[kind]):
                _fail('COMPLETED_UDT_MISMATCH')
            members,complete=idx.members(rec, allow_nested=False)
            if not complete or len(members)!=len(fields)+len(bases):
                _fail('INCOMPLETE_OR_MISMATCHED_FIELDLIST')
            _verify_spans(size,fields,specmap,enum_sizes,source_sizes,kind=kind,bases=bases)
            for member,(off,(mode,target)) in zip(members[:len(bases)],bases):
                expected=target if mode=='source_by_value' else expected_indices[target]
                if member.kind!=LF_BCLASS or member.name is not None or member.offset!=off or member.attributes!=access_matrix[name][1][(mode,target)] or member.type_index!=expected:
                    _fail('NONVIRTUAL_BASE_OFFSET_TYPE_OR_ATTRIBUTES_MISMATCH')
            for member,(label,off,(mode,target)) in zip(members[len(bases):],fields):
                if member.kind!=LF_MEMBER or member.name!=label or member.offset!=off or member.attributes!=access_matrix[name][0][label]:
                    _fail('MEMBER_NAMES_OFFSETS_OR_ATTRIBUTES_MISMATCH')
                if mode=='array':
                    (em,et),count=target
                    expected=(BUILTINS[et][0] if em=='primitive' else expected_pointers[et] if em=='pointer_to' else
                              expected_enums[et] if em=='enum' else et if em=='source_by_value' else expected_indices[et])
                    a=idx.get(member.type_index)
                    if a is None or a.kind!=LF_ARRAY or member.type_index in used or not beginning<=member.type_index<ending:
                        _fail('MISSING_OR_REUSED_ARRAY_LEAF')
                    if len(a.payload)<11:
                        _fail('TRUNCATED_ARRAY_LEAF')
                    actual_element,index_type=struct.unpack_from('<II',a.payload)
                    extent,pos=numeric_leaf(a.payload,8)
                    if actual_element!=expected or index_type!=BUILTINS['uint32'][0] or extent!=_size_of(em,et,specmap,enum_sizes,source_sizes)*count:
                        _fail('ARRAY_ELEMENT_INDEX_OR_EXTENT_MISMATCH')
                    if pos>=len(a.payload) or a.payload[pos]!=0:
                        _fail('ARRAY_NAME_TERMINATOR_MISSING')
                    trailing=a.payload[pos+1:]
                    if trailing and trailing!=bytes(range(0xf0+len(trailing),0xf0,-1)):
                        _fail('ARRAY_PADDING_MALFORMED')
                    used.add(member.type_index);seen_arrays+=1
                elif mode=='bitfield':
                    primitive,length,position=target
                    b=idx.get(member.type_index)
                    if b is None or b.kind!=LF_BITFIELD or member.type_index in used or not beginning<=member.type_index<ending:
                        _fail('MISSING_OR_REUSED_BITFIELD_LEAF')
                    if len(b.payload)!=8 or b.payload[6:]!=b'\xf2\xf1' or struct.unpack_from('<IBB',b.payload)!=(BUILTINS[primitive][0],length,position):
                        _fail('BITFIELD_STORAGE_LENGTH_OR_POSITION_MISMATCH')
                    used.add(member.type_index);seen_bitfields+=1
                else:
                    expected=(BUILTINS[target][0] if mode=='primitive' else expected_pointers[target] if mode=='pointer_to' else
                              expected_enums[target] if mode=='enum' else target if mode=='source_by_value' else expected_indices[target])
                    if member.type_index!=expected:
                        _fail('MEMBER_DECLARATIONS_NOT_PRESERVED')
            if rec.field_list is None or not beginning<=rec.field_list<ending or rec.field_list in used:
                _fail('FIELDLIST_NOT_NEW_SOURCE_BACKED')
            fl=idx.get(rec.field_list)
            if fl is None or fl.kind!=0x1203:
                _fail('SOURCE_BACKED_FIELDLIST_RECORD_MISSING')
            _check_raw_udt_and_fieldlist(rec,fl,name,kind,size,bases,fields,
                                         expected_indices,expected_pointers,expected_enums,specmap,
                                         expected_field_access=access_matrix[name][0],
                                         expected_base_access=access_matrix[name][1])
            used.add(rec.field_list)
        for name,type_index in expected_pointers.items():
            ptr=idx.get(type_index)
            if ptr is None or ptr.kind!=LF_POINTER or len(ptr.payload)!=8:
                _fail('POINTER_RECORD_MISSING')
            target,attr=struct.unpack_from('<II',ptr.payload)
            if target!=expected_indices[name] or attr!=0x1000c:
                _fail('POINTER_TARGET_OR_X64_ATTRIBUTES_INVALID')
        if seen_arrays!=array_count or seen_bitfields!=bit_count:
            _fail('ARRAY_OR_BITFIELD_INVENTORY_MISMATCH')
        if used!=set(range(beginning,ending)) or len(used)!=expected_count:
            _fail('UNDECLARED_APPENDED_TYPE_RECORD')
    return dict(status='verified_append_only_dependent_type_batch',
        source_sha256=proof['source_sha256'],candidate_sha256=proof['candidate_sha256'],
        appended_records=expected_count,
        array_records=array_count,bitfield_records=bit_count,enum_records=len(enum_specs),
        source_type_indices=source_targets,source_complete_scalar_udts_verified=not allow_transitive_source_udts,
        source_transitive_udt_closure_verified=allow_transitive_source_udts,
        changed_logical_streams=[r['stream'] for r in proof['changed_logical_streams']],
        exact_member_and_pointer_references=True,exact_nonvirtual_base_records=True,
        exact_zero_offset_union_arm_layouts=True,
        exact_array_and_bitfield_records=True,exact_enum_enumerator_and_underlying_records=True,
        historical_tpi_and_unrelated_streams_preserved=True,
        native_abi_certified=False,full_graph_write_authorized=False,
        seed_promotion_authorized=False)
