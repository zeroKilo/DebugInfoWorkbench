"""Bounded exact direct-procedure assignment within the combined transaction.

One originally untyped inline symbol; no module association or ABI inference.
"""
import hashlib
import re
import struct

from . import editing, procedures, module_symbols
from .errors import PdbError
from .pdb_edit_source import read_edit_tpi


def _require(condition, reason):
    if not condition:
        raise PdbError('PDB_EDIT_PROCEDURE_' + reason)

def _normalize_procedure(row):
    if row is None:
        return None
    _require(type(row) is dict and set(row)=={'name','section','offset','record_sha256','return_type','parameters','evidence'}, 'SHAPE')
    name=row['name']
    _require(type(name) is str and bool(name) and '\0' not in name and len(name.encode('utf-8'))<=1024, 'NAME')
    _require(type(row['section']) is int and 0<row['section']<=65535, 'SECTION')
    _require(type(row['offset']) is int and 0<=row['offset']<=0xffffffff, 'OFFSET')
    _require(type(row['record_sha256']) is str and re.fullmatch('[0-9a-f]{64}',row['record_sha256']) is not None, 'RECORD_PIN')
    ret,params,refs=row['return_type'],row['parameters'],row['evidence']
    _require(type(ret) is str and ret in set(editing.BUILTINS)|{'void'}, 'RETURN_TYPE')
    _require(type(params) is list and len(params)<=16 and all(type(x) is str and x in editing.BUILTINS for x in params), 'PARAMETERS')
    _require(type(refs) is list and 1<=len(refs)<=8 and all(type(x) is str and x.strip() and len(x.encode('utf-8'))<=2048 for x in refs), 'EVIDENCE')
    return dict(row,parameters=list(params),evidence=sorted(set(refs)))

def _plan_procedure(pdb,digest,row,appended):
    if row is None:
        return None
    row=_normalize_procedure(row)
    tpi=pdb.tpi(); native=read_edit_tpi(pdb,tpi['records'])
    graph,_=pdb.reference_graph_tpi()
    _require(pdb.validate_reference_graph(graph)['source_sha256']==digest,'SOURCE_GRAPH')
    dbi=pdb.dbi(); sid=dbi['symbol_stream']
    _require(struct.unpack_from('<H',pdb.msf.read_stream(3),58)[0]==0x8664,'X64_SOURCE_ONLY')
    _require(5<=sid<len(pdb.msf.streams) and sid not in (dbi['public_stream'],dbi['global_stream']), 'STREAM_ROLE')
    _require(sid not in {m.stream for m in module_symbols.modules(pdb)}, 'MODULE_STREAM_ALIAS')
    for i in (2,4):
        header=pdb.msf.read_stream(i)
        if header is not None and len(header)>=24:
            _require(sid not in struct.unpack_from('<HH',header,20),'TYPE_HASH_ALIAS')
    raw=pdb.msf.read_stream(sid)
    _require(raw is not None,'MISSING_SYMBOL_STREAM')
    spans=procedures._raw_spans(raw,1)
    matches=[r for r in procedures.direct_records(raw) if (r.name,r.segment,r.offset)==(row['name'],row['section'],row['offset'])]
    _require(len(matches)==1 and matches[0].type_index==0,'AMBIGUOUS_OR_TYPED')
    r=matches[0]; end=next((end for start,end,kind in spans if start==r.record_start and kind==r.kind),None)
    _require(end is not None and r.type_field_offset==r.record_start+28,'RECORD_SLOT')
    record=raw[r.record_start:end]
    _require(record[39:].split(b'\0',1)[0]==row['name'].encode('utf-8'),'EXACT_NAME_BYTES')
    _require(hashlib.sha256(record).hexdigest()==row['record_sha256'],'STALE_RECORD_PIN')
    ret=3 if row['return_type']=='void' else editing.BUILTINS[row['return_type']][0]
    args=[editing.BUILTINS[x][0] for x in row['parameters']]
    arg_index=0x1000+len(native.rows)+appended
    return dict(declaration=row,symbol_stream=sid,symbol_sha256=hashlib.sha256(raw).hexdigest(),
        record_start=r.record_start,record_end=end,symbol_kind=r.kind,type_slot=r.type_field_offset,
        argument_index=arg_index,index=arg_index+1,return_type_index=ret,parameter_type_indices=args)

def _encode_procedure(plan):
    args=plan['parameter_type_indices']
    return (editing.encode_record(procedures.LF_ARGLIST,struct.pack('<I',len(args))+b''.join(struct.pack('<I',i) for i in args)),
            editing.encode_record(procedures.LF_PROCEDURE,struct.pack('<IBBHI',plan['return_type_index'],0,0,len(args),plan['argument_index'])))

def _patch_procedure(pdb,plan):
    raw=pdb.msf.read_stream(plan['symbol_stream'])
    _require(hashlib.sha256(raw).hexdigest()==plan['symbol_sha256'],'STREAM_PIN_DRIFT')
    d=plan['declaration']
    updated,record=procedures.patch_direct_type(raw,(d['name'],d['section'],d['offset']),plan['index'])
    _require(record.type_field_offset==plan['type_slot'] and record.record_start==plan['record_start'],'SLOT_DRIFT')
    return updated
