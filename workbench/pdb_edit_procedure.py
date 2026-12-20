"""Source-pinned direct procedure assignments and bounded reassignments.

Packed x86/x64 direct records only; no module association or ABI inference.
"""
import hashlib
import re
import struct

from . import editing, procedures
from .pdb_edit_stream_roles import _check_public_stream_roles
from .errors import PdbError
from .pdb_edit_source import read_edit_tpi
from .pdb_edit_budget import _budget


def _require(condition, reason):
    if not condition:
        raise PdbError('PDB_EDIT_PROCEDURE_' + reason)

def _normalize_procedure(row, budget=None):
    budget = _budget(budget)
    if row is None:
        return None
    keys={'name','section','offset','record_sha256','return_type','parameters','evidence'}
    _require(type(row) is dict and set(row) in (keys, keys | {'expected_type_index'}), 'SHAPE')
    if 'expected_type_index' in row:
        _require(type(row['expected_type_index']) is int and 0x1000<=row['expected_type_index']<=0xffffffff, 'EXPECTED_TYPE_INDEX')
    name=row['name']
    _require(type(name) is str and bool(name) and '\0' not in name and len(name.encode('utf-8'))<=1024, 'NAME')
    _require(type(row['section']) is int and 0<row['section']<=65535, 'SECTION')
    _require(type(row['offset']) is int and 0<=row['offset']<=0xffffffff, 'OFFSET')
    _require(type(row['record_sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['record_sha256']) is not None, 'RECORD_PIN')
    ret,params,refs=row['return_type'],row['parameters'],row['evidence']
    _require(type(ret) is str and ret in set(editing.BUILTINS)|{'void'}, 'RETURN_TYPE')
    _require(type(params) is list and len(params)<=budget.procedure_parameters and all(type(x) is str and x in editing.BUILTINS for x in params), 'PARAMETERS')
    _require(type(refs) is list and 1<=len(refs)<=budget.procedure_evidence and all(type(x) is str and x.strip() and len(x.encode('utf-8'))<=2048 for x in refs), 'EVIDENCE')
    return dict(row,parameters=list(params),evidence=sorted(set(refs)))

def _procedure_rows(value):
    return [] if value is None else value if type(value) is list else [value]

def _procedure_key(row):
    return row['section'],row['offset'],row['name']

def _normalize_procedures(value, budget=None):
    budget=_budget(budget)
    if value is None:
        return None
    rows=_procedure_rows(value)
    _require(1<=len(rows)<=budget.procedure_rows, 'ROW_BUDGET')
    rows=[_normalize_procedure(row,budget) for row in rows]
    _require(all(row is not None for row in rows), 'SHAPE')
    _require(len({_procedure_key(row) for row in rows})==len(rows), 'DUPLICATE_IDENTITY')
    return sorted(rows,key=_procedure_key) if len(rows)>1 else rows[0]

def _merge_procedures(previous, incoming, budget=None):
    incoming=_normalize_procedures(incoming,budget)
    rows={_procedure_key(row):row for row in _procedure_rows(previous)}
    for row in _procedure_rows(incoming):
        key=_procedure_key(row)
        if key in rows and rows[key]!=row:
            raise PdbError('PDB_EDIT_COMBINED_PROCEDURE_CONFLICT')
        rows[key]=row
    if not rows:
        return None
    value=list(rows.values())
    if len(value)==1:
        value=value[0]
    return _normalize_procedures(value,budget)

def _check_prior(index, type_map, primitives):
    prior=procedures.decode_type(index,type_map)
    _require(not prior.member and not prior.call and not prior.function_options and
             not prior.variadic and prior.return_type in primitives|{3} and
             set(prior.parameters)<=primitives,'OLD_SIGNATURE_PROFILE')

def _shared_direct_starts(pdb, plans):
    """Validate all direct records, including unselected siblings, before index admission."""
    sid=pdb.dbi()['symbol_stream']
    raw=pdb.msf.read_stream(sid)
    digest=hashlib.sha256(raw).hexdigest()
    types={t.index:t for t in pdb.tpi()['records']}
    machine=struct.unpack_from('<H',pdb.msf.read_stream(3),58)[0]
    _require(machine in (0x14c,0x8664),'SOURCE_MACHINE')
    primitives={v[0] for v in editing.BUILTINS.values() if machine==0x8664 or v[0]<0x100}
    starts=set()
    checked=set()
    for pos,end,kind in procedures._raw_spans(raw,1):
        if kind not in (procedures.S_LPROC32,procedures.S_GPROC32):
            continue
        term=raw.find(b'\0',pos+39,end)
        _require(term>pos+39 and end-term<=4 and not any(raw[term:end]),'SHARED_DIRECT_NAME')
        try:
            raw[pos+39:term].decode('utf-8','strict')
        except UnicodeDecodeError as exc:
            raise PdbError('PDB_EDIT_PROCEDURE_SHARED_DIRECT_NAME') from exc
        index,_,section=struct.unpack_from('<IIH',raw,pos+28)
        _require(section!=0,'SHARED_DIRECT_SECTION')
        if index and index not in checked:
            _check_prior(index,types,primitives)
            checked.add(index)
        starts.add(pos)
    _require(all(p['symbol_stream']==sid and p['symbol_sha256']==digest and
                 p['record_start'] in starts for p in plans),'SHARED_DIRECT_PIN')
    return starts

def _plan_procedure(pdb,digest,value,appended,budget=None):
    budget = _budget(budget)
    if value is None:
        return None
    value=_normalize_procedures(value,budget)
    rows=_procedure_rows(value)
    tpi=pdb.tpi(); native=read_edit_tpi(pdb,tpi['records'])
    _require(len(native.rows) + appended + 2*len(rows) <= budget.candidate_tpi_records, 'TYPE_RECORD_BUDGET')
    graph,_=pdb.reference_graph_tpi()
    _require(len(graph.edges) <= budget.dependency_edges, 'EDGE_BUDGET')
    _require(pdb.validate_reference_graph(graph)['source_sha256']==digest,'SOURCE_GRAPH')
    dbi=pdb.dbi(); sid=dbi['symbol_stream']
    machine=struct.unpack_from('<H',pdb.msf.read_stream(3),58)[0]
    _require(machine in (0x14c,0x8664),'SOURCE_MACHINE')
    _require(5<=sid<len(pdb.msf.streams) and sid not in (dbi['public_stream'],dbi['global_stream']), 'STREAM_ROLE')
    _check_public_stream_roles(pdb,{sid},lambda reason:_require(False,reason))
    raw=pdb.msf.read_stream(sid)
    _require(raw is not None,'MISSING_SYMBOL_STREAM')
    spans={start:(end,kind) for start,end,kind in procedures._raw_spans(raw,1)}
    records={}
    for r in procedures.direct_records(raw):
        records.setdefault((r.segment,r.offset,r.name),[]).append(r)
    type_map={r.index:r for r in tpi['records']}
    primitives={v[0] for v in editing.BUILTINS.values()}
    if machine==0x14c:
        # Near64 simple pointers are not native x86 signatures.
        primitives={i for i in primitives if i<0x100}
    stream_pin=hashlib.sha256(raw).hexdigest()
    plans=[]
    for ordinal,row in enumerate(rows):
        matches=records.get(_procedure_key(row),[])
        old=row.get('expected_type_index',0)
        _require(len(matches)==1 and matches[0].type_index==old,'AMBIGUOUS_OR_TYPED' if not old else 'OLD_TYPE_PIN')
        r=matches[0]; end,kind=spans.get(r.record_start,(None,None))
        _require(end is not None and kind==r.kind and r.type_field_offset==r.record_start+28,'RECORD_SLOT')
        record=raw[r.record_start:end]
        _require(record[39:].split(b'\0',1)[0]==row['name'].encode('utf-8'),'EXACT_NAME_BYTES')
        _require(hashlib.sha256(record).hexdigest()==row['record_sha256'],'STALE_RECORD_PIN')
        if old:
            _check_prior(old,type_map,primitives)
        ret=3 if row['return_type']=='void' else editing.BUILTINS[row['return_type']][0]
        args=[editing.BUILTINS[x][0] for x in row['parameters']]
        _require(ret in primitives|{3} and set(args)<=primitives,'SIGNATURE_MACHINE')
        arg_index=0x1000+len(native.rows)+appended+2*ordinal
        plans.append(dict(declaration=row,symbol_stream=sid,symbol_sha256=stream_pin,
            record_start=r.record_start,record_end=end,symbol_kind=r.kind,type_slot=r.type_field_offset,
            argument_index=arg_index,index=arg_index+1,return_type_index=ret,parameter_type_indices=args))
    return plans if type(value) is list else plans[0]

def _encode_procedure(plan):
    args=plan['parameter_type_indices']
    return (editing.encode_record(procedures.LF_ARGLIST,struct.pack('<I',len(args))+b''.join(struct.pack('<I',i) for i in args)),
            editing.encode_record(procedures.LF_PROCEDURE,struct.pack('<IBBHI',plan['return_type_index'],0,0,len(args),plan['argument_index'])))

def _patch_procedure(pdb,value):
    plans=_procedure_rows(value)
    first=plans[0]
    raw=pdb.msf.read_stream(first['symbol_stream'])
    pin=hashlib.sha256(raw).hexdigest()
    updated=bytearray(raw)
    seen=set()
    for plan in plans:
        _require(plan['symbol_stream']==first['symbol_stream'] and pin==plan['symbol_sha256'],'STREAM_PIN_DRIFT')
        start,end,slot=plan['record_start'],plan['record_end'],plan['type_slot']
        d=plan['declaration']
        _require(0<=start<slot<end<=len(raw) and slot==start+28 and slot not in seen,'SLOT_DRIFT')
        _require(hashlib.sha256(raw[start:end]).hexdigest()==d['record_sha256'] and struct.unpack_from('<I',raw,slot)[0]==d.get('expected_type_index',0),'RECORD_PIN_DRIFT')
        struct.pack_into('<I',updated,slot,plan['index']);seen.add(slot)
    return bytes(updated)
