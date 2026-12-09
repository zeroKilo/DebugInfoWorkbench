"""V12 R010: opt-in compiler-evidenced i386 TPI/IPI identity authoring.

Identity is independent of TPI: an LF_FUNC_ID's parent is an IPI scope,
whereas an LF_MFUNC_ID's parent is a verified TPI UDT. No name inference from
public decorations, code bytes, or source paths. Missing identities require
explicit holds; no unsupported static member is silently admitted.
"""
from dataclasses import dataclass
import hashlib
import struct

from . import codeview, editing, fresh_ipi_plan, indexed_tpi
from .errors import PdbError
from .fresh_x86_symbols import X86Symbols
from .fresh_x86_types import X86FreshTypeGraph


def _fail(reason):
    raise PdbError('FRESH_X86_IPI_' + reason)


def _evidence(value):
    if type(value) not in (tuple, list) or not value or any(type(x) is not str or
                                                          not x.strip() for x in value):
        _fail('SOURCE_EVIDENCE_REQUIRED')
    if len(set(value)) != len(value):
        _fail('DUPLICATE_EVIDENCE')
    return tuple(value)


@dataclass(frozen=True)
class X86IpiPlan:
    ipi_stream: bytes
    hash_stream: bytes
    report: dict


def _checked_item(raw, source, graph, tpi):
    if type(raw) is not dict or set(raw) != {'function_id', 'name', 'kind', 'owner', 'evidence'}:
        _fail('ITEM_FIELDS')
    fid=raw['function_id']
    if type(fid) is not str or fid not in source:
        _fail('FUNCTION_NOT_PINNED')
    name=raw['name']; kind=raw['kind']; owner=raw['owner']
    if (type(name) is not str or not name or '\0' in name or
            len(name.encode('utf-8')) > 512):
        _fail('IDENTITY_NAME_INVALID')
    proof=_evidence(raw['evidence'])
    row=source[fid]
    if not set(proof).intersection(row['evidence']):
        _fail('EVIDENCE_NOT_BOUND_TO_FUNCTION')
    sig_idx=row['signature_index']
    sig=graph.read_signature(sig_idx)
    rec=tpi.get(sig_idx)
    if rec is None:
        _fail('SIGNATURE_MISSING')
    if kind=='free':
        if owner is not None or sig['is_member'] or rec.kind!=0x1008 or name!=row['name'] or '::' in name:
            _fail('FREE_IDENTITY_OR_SIGNATURE_MISMATCH')
        parent=0; leaf=fresh_ipi_plan.LF_FUNC_ID
    elif kind=='instance':
        if (type(owner) is not str or not owner or
                not sig['is_member'] or rec.kind!=0x1009 or
                row['name']!=owner+'::'+name):
            _fail('METHOD_IDENTITY_OR_SIGNATURE_MISMATCH')
        own, _=graph._editor._resolve(owner,allow_forward=False)
        typ=tpi.get(own)
        if typ is None or typ.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE) or typ.forward:
            _fail('OWNER_UNVERIFIED')
        if sig['owner_type']!=own or sig['this_type']==0 or sig['calling_convention']!=0x0b:
            _fail('METHOD_RECEIVER_MISMATCH')
        parent=own;leaf=fresh_ipi_plan.LF_MFUNC_ID
    elif kind=='static':
        if (type(owner) is not str or not owner or
                not sig['is_member'] or rec.kind!=0x1009 or
                row['name']!=owner+'::'+name):
            _fail('STATIC_IDENTITY_OR_SIGNATURE_MISMATCH')
        own, _=graph._editor._resolve(owner,allow_forward=False)
        typ=tpi.get(own)
        if typ is None or typ.kind not in (codeview.LF_CLASS, codeview.LF_STRUCTURE) or typ.forward:
            _fail('OWNER_UNVERIFIED')
        if sig['owner_type']!=own or sig['this_type']!=0 or sig['calling_convention']!=0:
            _fail('STATIC_SIGNATURE_RECEIVER_MISMATCH')
        parent=own;leaf=fresh_ipi_plan.LF_MFUNC_ID
    else:
        _fail('IDENTITY_KIND_INVALID')
    return (fid,name,parent,sig_idx,leaf,kind,proof,owner)


def build(symbol_plan, graph, *, items, holds=(), hash_stream_index=13):
    """Create indexed IPI for exact source-function coverage (items or holds).

    All six witness functions can be admitted, but no by-name matching is
    permitted without matching source symbol, signature and explicit evidence.
    """
    if type(symbol_plan) is not X86Symbols or type(graph) is not X86FreshTypeGraph:
        _fail('X86_INPUTS_REQUIRED')
    if type(hash_stream_index) is not int or hash_stream_index!=13:
        _fail('HASH_STREAM_LAYOUT_INVALID')
    if type(items) not in (tuple,list) or type(holds) not in (tuple,list):
        _fail('COVERAGE_DOCUMENT_INVALID')
    if not items or len(items)>256 or len(holds)>256:
        _fail('ITEM_COUNT_INVALID')
    tpi_data=graph.build().tpi_bytes
    tpi_sha=hashlib.sha256(tpi_data).hexdigest()
    if tpi_sha!=symbol_plan.report['tpi_sha256']:
        _fail('TPI_PIN_MISMATCH')
    tpi={r.index:r for r in codeview.parse_tpi(tpi_data)['records']}
    sources={r['id']:r for r in symbol_plan.report['source_functions']}
    selected={}; seen=set()
    for item in items:
        checked=_checked_item(item,sources,graph,tpi)
        if checked[0] in seen:
            _fail('DUPLICATE_ITEM')
        seen.add(checked[0]);selected[checked[0]]=checked
    held={}
    for row in holds:
        if type(row) is not dict or set(row)!={'function_id','reason','evidence'}:
            _fail('HOLD_FIELDS')
        fid=row['function_id'];reason=row['reason'];proof=_evidence(row['evidence'])
        if (type(fid) is not str or fid not in sources or fid in seen or
                type(reason) is not str or not reason.strip()):
            _fail('HOLD_UNQUALIFIED')
        if not set(proof).intersection(sources[fid]['evidence']):
            _fail('HOLD_EVIDENCE_NOT_BOUND')
        seen.add(fid);held[fid]={'reason':reason,'evidence':list(proof)}
    if seen!=sources.keys():
        _fail('INCOMPLETE_COVERAGE')
    raw=[];crosswalk={}
    for fid in sorted(selected):
        _, name,parent,sig_idx,leaf,kind,proof,owner=selected[fid]
        # Reuse the generic CodeView record frame from the existing V11 writer.
        record=fresh_ipi_plan._record(leaf,parent,name,signature=sig_idx)
        item_index=0x1000+len(raw)
        raw.append(record)
        crosswalk[fid]={'item_index':item_index,'record_kind':leaf,'name':name,
                        'kind':kind,'owner':owner,'parent_index':parent,'tpi_signature_index':sig_idx,
                        'evidence':list(proof)}
    body=b''.join(raw);buckets=0x3ffff
    hashes=b''.join(struct.pack('<I',indexed_tpi.record_hash(r,buckets)) for r in raw)
    offsets=b''.join(struct.pack('<II',*r) for r in indexed_tpi.record_offsets(raw))
    header=struct.pack('<5IHHII6i',indexed_tpi.SUPPORTED_VERSION,56,0x1000,
                       0x1000+len(raw),len(body),hash_stream_index,0xffff,4,
                       buckets,0,len(hashes),len(hashes),len(offsets),len(hashes),0)
    ipi=header+body;hash_stream=hashes+offsets
    indexed_tpi.inspect(ipi,hash_stream)
    return X86IpiPlan(ipi,hash_stream,{'status':'X86_IPI_SOURCE_QUALIFIED_EXPERIMENTAL',
        'source_pe_sha256':symbol_plan.report['pe_sha256'],
        'source_rsds':symbol_plan.report['pe_rsds'],
        'source_function_ids':sorted(sources),
        'symbol_plan_sha256':hashlib.sha256(symbol_plan.module_stream+symbol_plan.global_stream).hexdigest(),
        'tpi_sha256':tpi_sha,'hash_stream_index':hash_stream_index,
        'item_count':len(raw),'held_count':len(held),'holds':held,'items':crosswalk,
        'ipi_sha256':hashlib.sha256(ipi).hexdigest(),
        'hash_sha256':hashlib.sha256(hash_stream).hexdigest(),
        'coverage_policy':'explicit_partial'})
