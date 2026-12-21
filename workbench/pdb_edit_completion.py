"""Bounded same-index completion of existing empty scalar UDT/enum forwards."""
import hashlib
import struct

from . import codeview, editing
from .errors import PdbError
from .pdb_edit_additions import _addition_fields, _encode_addition, _fragment_count, _normalize_additions
from .pdb_edit_metadata import _hash, _integer, _text
from .pdb_edit_source import read_edit_tpi
from .pdb_edit_budget import _budget

_KINDS = {codeview.LF_STRUCTURE: 'structure', codeview.LF_CLASS: 'structure', codeview.LF_ENUM: 'enum'}


def _require(condition, reason):
    if not condition:
        raise PdbError('PDB_EDIT_COMPLETION_' + reason)

def _normalize_completions(rows, budget=None):
    budget = _budget(budget)
    _require(type(rows) is list and len(rows) <= budget.completion_rows, 'DECLARATION_BUDGET')
    result = {}
    for r in rows:
        _require(type(r) is dict and set(r) == {'index','record_sha256','declaration'}, 'SHAPE')
        i = r['index']
        _require(_integer(i,0x1000,0xffffffff) and _hash(r['record_sha256']), 'PIN')
        _require(i not in result, 'DUPLICATE_INDEX')
        d = _normalize_additions([r['declaration']], budget)[0]
        _require(_fragment_count(_addition_fields(d)) == 1, 'FIELDLIST_LENGTH_UNSUPPORTED')
        result[i] = dict(r,declaration=d)
    _require(len({r['declaration']['name'] for r in result.values()}) == len(result), 'DUPLICATE_NAME')
    return [result[i] for i in sorted(result)]

def _original_identity(record, raw, declaration):
    _require(record.kind in _KINDS and _KINDS[record.kind] == declaration['kind'] and
             record.forward and record.name == declaration['name'] and not record.field_list, 'FORWARD_IDENTITY')
    count, props = struct.unpack_from('<HH',raw,4)
    _require(count == 0 and props in (0x80,0x280), 'FORWARD_PROPERTIES')
    name = record.name
    if record.kind == codeview.LF_ENUM:
        underlying = struct.unpack_from('<I',raw,8)[0]
        _require(underlying == declaration['underlying'], 'UNDERLYING_CHANGED')
        start = 16
    else:
        _require(record.size == 0 and struct.unpack_from('<III',raw,8) == (0,0,0), 'NONEMPTY_FORWARD')
        _, pos = codeview.numeric_leaf(record.payload,16)
        start = 4+pos
    end = raw.find(b'\0',start)
    _require(end > start and raw[start:end] == name.encode('utf-8'), 'NAME_BYTES')
    unique = None
    if props & 0x200:
        stop = raw.find(b'\0',end+1)
        _require(stop > end+1, 'UNIQUE_NAME')
        try:
            unique = raw[end+1:stop].decode('utf-8','strict')
        except UnicodeError as exc:
            raise PdbError('PDB_EDIT_COMPLETION_UNIQUE_NAME') from exc
        _require(_text(unique,2048), 'UNIQUE_NAME')
    if record.kind == codeview.LF_ENUM:
        expected = editing._enum(name,underlying,0,0,True,unique_name=unique,options=props&0x200)
    else:
        expected = editing._structure(name,0,0,0,record.kind,True,unique_name=unique,options=props&0x200)
    _require(raw == expected, 'NONCANONICAL_FORWARD')
    return props&0x200,unique

def _plan_completions(pdb, declarations, appended_count, budget=None):
    budget = _budget(budget)
    rows = _normalize_completions(declarations, budget)
    if not rows:
        return []
    tpi = pdb.tpi()
    native = read_edit_tpi(pdb,tpi['records'])
    records = {r.index:r for r in tpi['records']}
    _require(len(records)+appended_count+len(rows)<=budget.candidate_tpi_records,'TYPE_RECORD_BUDGET')
    graph,summary = pdb.reference_graph_tpi()
    _require(len(graph.edges) <= budget.dependency_edges, 'EDGE_BUDGET')
    pdb.validate_reference_graph(graph)
    _require(not summary['counts'].get('deferred_leaf_records') and not summary['counts'].get('fieldlist_unparsed_records'), 'UNKNOWN_TPI_LAYOUT')
    nodes = {n.id:n.location.type_index for n in graph.nodes}
    result = []
    for n,r in enumerate(rows):
        i,d = r['index'],r['declaration']
        rec = records.get(i)
        _require(rec is not None, 'INDEX_MISSING')
        raw = native.rows[i-0x1000]
        _require(hashlib.sha256(raw).hexdigest()==r['record_sha256'], 'RECORD_PIN')
        props,unique = _original_identity(rec,raw,d)
        _require(sum(x.name==rec.name for x in records.values())==1,'AMBIGUOUS_NAME')
        inbound = []
        for edge in graph.edges:
            if edge.target_node is None or nodes.get(edge.target_node)!=i:
                continue
            src = records[nodes[edge.source_node]]
            _require(not edge.semantic_only and edge.state=='supported' and edge.relation=='pointer_referent' and
                     src.kind==0x1002 and len(src.payload)==8 and (struct.unpack_from('<I',src.payload,4)[0]>>5)&7 in (0,1,4), 'INBOUND_REFERENCE_HELD')
            inbound.append(src.index)
        result.append(dict(d,index=i,record_sha256=r['record_sha256'],native_kind=rec.kind,
                           options=props,unique_name=unique,field_list_index=tpi['end_index']+appended_count+n,
                           pointer_references=sorted(set(inbound))))
    return result

def _encode_completion(r):
    fields,_ = _encode_addition(r)
    _require(len(fields)==1,'FIELDLIST_LENGTH_UNSUPPORTED')
    field=fields[0]
    if r['kind']=='structure':
        owner = editing._structure(r['name'],r['size'],r['field_list_index'],len(r['members']),r['native_kind'],
                                   unique_name=r['unique_name'],options=r['options'])
    else:
        owner = editing._enum(r['name'],r['underlying'],r['field_list_index'],len(r['enumerators']),
                             unique_name=r['unique_name'],options=r['options'])
    return field,owner
