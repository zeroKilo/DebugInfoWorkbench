"""EXPERIMENTAL bounded, read-only original-TPI nested by-value UDT proof.

This module never changes old type indices, forward aliases, records or streams.
It is deliberately separate from the historical flat-source admission function.
Native declarations and ABI alignment witnesses are caller-provided evidence,
not inferred from CodeView or certified by this inspector.
"""
import hashlib
import struct
from .codeview import LF_CLASS, LF_STRUCTURE, LF_MEMBER, numeric_leaf
from .editing import BUILTINS
from .errors import PdbError
from .types import TypeIndex

PRIMITIVES={idx:width for idx,width in BUILTINS.values()}
MAX_DEPTH=8
MAX_NODES=64


def _fail(reason):
    raise PdbError('TRANSITIVE_SOURCE_LAYOUT_'+reason)


def _positive(v, low, high):
    return type(v) is int and low <= v <= high


def _name_and_properties(row):
    p=row.payload
    if len(p)<19:_fail('UDT_HEADER_TRUNCATED')
    count,properties,field_list,derivation,vshape=struct.unpack_from('<HHIII',p,0)
    if properties not in (0,0x200,0x80,0x280) or derivation or vshape:
        _fail('UNSUPPORTED_UDT_PROPERTIES_OR_BASE')
    extent,pos=numeric_leaf(p,16)
    if type(extent) is not int or extent<0 or pos<=16 or pos>=len(p):
        _fail('UDT_NUMERIC_EXTENT_INVALID')
    end=p.find(b'\0',pos)
    if end<pos:_fail('UDT_NAME_NOT_TERMINATED')
    try:name=p[pos:end].decode('utf-8','strict')
    except UnicodeDecodeError:_fail('UDT_NAME_ENCODING')
    if not name or name!=row.name:_fail('UDT_NAME_DISAGREEMENT')
    rest=p[end+1:]
    unique=None
    if properties&0x200:
        stop=rest.find(b'\0')
        if stop<1:_fail('UDT_UNIQUE_NAME_INVALID')
        try:unique=rest[:stop].decode('utf-8','strict')
        except UnicodeDecodeError:_fail('UDT_UNIQUE_NAME_ENCODING')
        rest=rest[stop+1:]
    if rest and rest!=bytes(range(0xf0+len(rest),0xf0,-1)):
        _fail('UDT_TRAILING_BYTES_INVALID')
    if field_list!=row.field_list or bool(properties&0x80)!=row.forward or row.size!=extent:
        _fail('UDT_HEADER_DECODER_MISMATCH')
    return count,properties,unique


def _raw_members(fl,decoded):
    raw=fl.payload;at=0;seen=[]
    while at<len(raw):
        if at+10>len(raw):_fail('FIELDLIST_TRUNCATED')
        kind,attrs,idx=struct.unpack_from('<HHI',raw,at)
        if kind!=LF_MEMBER or attrs!=3:_fail('UNSUPPORTED_FIELDLIST_LEAF')
        off,start=numeric_leaf(raw,at+8)
        if type(off) is not int or off<0 or start<=at+8:_fail('FIELD_OFFSET_INVALID')
        finish=raw.find(b'\0',start)
        if finish<start:_fail('FIELD_NAME_UNTERMINATED')
        try:name=raw[start:finish].decode('utf-8','strict')
        except UnicodeDecodeError:_fail('FIELD_NAME_UTF8_INVALID')
        if not name:_fail('EMPTY_FIELD_NAME')
        at=finish+1
        padding=(-at)%4
        if raw[at:at+padding]!=bytes(range(0xf0+padding,0xf0,-1)):
            _fail('NONCANONICAL_FIELDLIST_PADDING')
        at+=padding
        seen.append((name,idx,off))
    if seen!=[(m.name,m.type_index,m.offset) for m in decoded]:
        _fail('RAW_FIELDLIST_DECODER_DISAGREEMENT')
    return seen


def inspect_source_udt_closure(records,index,*,forward_mappings=None,layout_witnesses=None,
                              allow_tail_padding=False,max_depth=MAX_DEPTH,max_nodes=MAX_NODES):
    """Return exact source layouts, forward/complete provenance and held padding.

    `forward_mappings`: {original_forward_index: exact_complete_index}.
    `layout_witnesses`: {complete_index: {'size': int, 'alignment': int,
       'members': [[name, original_encoded_type_index, offset, width, alignment], ...],
       'evidence': ['independent compiler/static layout source']}}.
    The machine-readable witness checks ABI geometry but does not prove its origin.
    """
    if not _positive(index,0x1000,0xffffffff):_fail('SOURCE_INDEX_INVALID')
    if not _positive(max_depth,1,16) or not _positive(max_nodes,1,256):
        _fail('RESOURCE_LIMIT_INVALID')
    if type(allow_tail_padding) is not bool:_fail('PADDING_MODE_INVALID')
    if forward_mappings is None:forward_mappings={}
    if layout_witnesses is None:layout_witnesses={}
    if type(forward_mappings) is not dict or len(forward_mappings)>max_nodes or any(
            not _positive(a,0x1000,0xffffffff) or not _positive(b,0x1000,0xffffffff)
            for a,b in forward_mappings.items()):
        _fail('FORWARD_MAP_INVALID')
    if type(layout_witnesses) is not dict or len(layout_witnesses)>max_nodes or any(
            not _positive(k,0x1000,0xffffffff) for k in layout_witnesses):
        _fail('WITNESS_INDEX_INVALID')
    tpi=TypeIndex(records)
    root=tpi.get(index)
    if root is None or root.forward or root.kind not in (LF_STRUCTURE,LF_CLASS):
        _fail('TOP_LEVEL_EXACT_COMPLETE_INDEX_REQUIRED')
    mapping_used={};visited={};stack=set()

    def resolve(typ):
        row=tpi.get(typ)
        if row is None:_fail('DANGLING_MEMBER_INDEX')
        if row.kind not in (LF_STRUCTURE,LF_CLASS):_fail('UNSUPPORTED_NESTED_MEMBER_KIND')
        if not row.forward:return typ
        if typ not in forward_mappings:_fail('FORWARD_MAPPING_EVIDENCE_REQUIRED')
        complete_index=forward_mappings[typ]
        target=tpi.get(complete_index)
        if target is None or target.forward or target.kind!=row.kind or target.name!=row.name:
            _fail('FORWARD_MAPPING_NAME_KIND_OR_COMPLETENESS_MISMATCH')
        candidates=[r for r in tpi.find(row.name) if not r.forward and r.kind==row.kind]
        if len(candidates)!=1 or candidates[0].index!=complete_index:
            _fail('FORWARD_COMPLETE_AMBIGUOUS')
        a_count,a_props,a_unique=_name_and_properties(row)
        b_count,b_props,b_unique=_name_and_properties(target)
        if a_count!=0 or row.field_list!=0 or row.size!=0 or not (a_props&0x80) or b_props&0x80:
            _fail('FORWARD_RECORD_GEOMETRY_INVALID')
        if a_unique!=b_unique:_fail('FORWARD_COMPLETE_QUALIFIED_NAME_MISMATCH')
        mapping_used[typ]={'encoded_forward_index':typ,'complete_index':complete_index,
            'name':row.name,'kind':row.kind,
            'forward_payload_sha256':hashlib.sha256(row.payload).hexdigest(),
            'complete_payload_sha256':hashlib.sha256(target.payload).hexdigest()}
        return complete_index

    def visit(typ,depth):
        if depth>max_depth:_fail('DEPTH_BUDGET_EXCEEDED')
        complete_index=resolve(typ)
        if complete_index in stack:_fail('BYVALUE_CYCLE')
        if complete_index in visited:return visited[complete_index]
        if len(visited)+len(stack)>=max_nodes:_fail('NODE_BUDGET_EXCEEDED')
        row=tpi.get(complete_index)
        if row is None or row.forward or row.kind not in (LF_STRUCTURE,LF_CLASS):
            _fail('SOURCE_COMPLETE_UDT_REQUIRED')
        if not _positive(row.size,1,65536):_fail('SOURCE_SIZE_INVALID')
        matches=[r for r in tpi.find(row.name) if not r.forward and r.kind==row.kind]
        if len(matches)!=1 or matches[0].index!=complete_index:
            _fail('SOURCE_COMPLETE_NAME_AMBIGUOUS')
        count,props,unique=_name_and_properties(row)
        members,good=tpi.members(row, allow_nested=False)
        if not good or count!=len(members) or not members:_fail('SOURCE_FIELDLIST_INCOMPLETE')
        fl=tpi.get(row.field_list)
        if fl is None or fl.kind!=0x1203:_fail('SOURCE_FIELDLIST_MISSING')
        raw=_raw_members(fl,members)
        stack.add(complete_index)
        out=[];position=0;natural_align=1;names=set()
        try:
            for name,original_index,off in sorted(raw,key=lambda m:(m[2],m[0])):
                if name in names:_fail('DUPLICATE_FIELD_NAME')
                names.add(name)
                if original_index in PRIMITIVES:
                    width=PRIMITIVES[original_index]
                    member_align=min(width,8)
                    nested=None
                else:
                    if original_index<0x1000:_fail('UNKNOWN_BUILTIN_MEMBER')
                    nested=visit(original_index,depth+1)
                    width=nested['size'];member_align=nested['alignment']
                if off%member_align:_fail('MEMBER_ALIGNMENT_MISMATCH')
                if off!=position or off+width>row.size:_fail('INTERIOR_GAP_OVERLAP_OR_BOUNDS')
                out.append({'name':name,'type_index':original_index,'offset':off,
                            'width':width,'alignment':member_align,
                            'resolved_complete_index':nested['index'] if nested else None})
                position=off+width
                natural_align=max(natural_align,member_align)
        finally:
            stack.remove(complete_index)
        padding=[]
        if position!=row.size:
            if not allow_tail_padding:_fail('TAIL_PADDING_REQUIRES_OPT_IN')
            tail_size=((position+natural_align-1)//natural_align)*natural_align
            if tail_size!=row.size:_fail('TAIL_PADDING_NOT_NATURALLY_EXPLAINED')
            padding=[[position,row.size]]
        witness=layout_witnesses.get(complete_index)
        if padding and witness is None:_fail('TAIL_PADDING_WITNESS_REQUIRED')
        if witness is not None:
            if type(witness) is not dict or set(witness)!={'size','alignment','members','evidence'}:
                _fail('INVALID_LAYOUT_WITNESS')
            attested=witness['alignment']
            if not _positive(attested,1,64) or attested&(attested-1) or attested!=natural_align or witness['size']!=row.size:
                _fail('ABI_SIZE_OR_ALIGNMENT_WITNESS_MISMATCH')
            check=[[m['name'],m['type_index'],m['offset'],m['width'],m['alignment']] for m in out]
            if type(witness['members']) not in (tuple,list) or list(witness['members'])!=check:
                _fail('ABI_MEMBER_WITNESS_MISMATCH')
            evidence=witness['evidence']
            if (type(evidence) not in (tuple,list) or not 1<=len(evidence)<=8 or any(
                type(t) is not str or not t.strip() or len(t)>1024 for t in evidence)):
                _fail('INDEPENDENT_ABI_EVIDENCE_REQUIRED')
        result={'index':complete_index,'name':row.name,'kind':row.kind,'size':row.size,
                'alignment':natural_align,'field_list_index':row.field_list,
                'record_payload_sha256':hashlib.sha256(row.payload).hexdigest(),
                'field_list_payload_sha256':hashlib.sha256(fl.payload).hexdigest(),
                'members':out,'tail_padding_intervals':padding,
                'external_witness_checked':witness is not None,
                'source_member_count':len(out)}
        visited[complete_index]=result
        return result

    top=visit(index,0)
    if set(forward_mappings)!=set(mapping_used):_fail('UNUSED_FORWARD_MAPPING')
    if set(layout_witnesses)-set(visited):_fail('UNUSED_LAYOUT_WITNESS')
    return {'index':index,'name':top['name'],'kind':top['kind'],'size':top['size'],
            'field_list_index':top['field_list_index'],
            'record_payload_sha256':top['record_payload_sha256'],
            'field_list_payload_sha256':top['field_list_payload_sha256'],
            'source_member_count':top['source_member_count'],
            'layout_model':'bounded_transitive_existing_byvalue_x64_natural_alignment',
            'source_type_records':[visited[i] for i in sorted(visited)],
            'forward_complete_mappings':[mapping_used[i] for i in sorted(mapping_used)],
            'allowed_padding_intervals':[
                {'type_index':i,'intervals':visited[i]['tail_padding_intervals']}
                for i in sorted(visited) if visited[i]['tail_padding_intervals']],
            'machine_layout_witnesses_checked':sorted(k for k in visited if visited[k]['external_witness_checked']),
            'native_abi_certified':False,'seed_promotion_authorized':False}
