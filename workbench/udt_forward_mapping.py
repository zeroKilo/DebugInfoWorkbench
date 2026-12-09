"""Read-only exact physical forward / complete TypeIndex pairing evidence.

Matching names, kind and properties identify a narrow source record pair; they
never establish C++ ABI identity or authorize an existing-type edit themselves.
"""
import hashlib
import struct

from .util import file_sha256
from .codeview import LF_CLASS, LF_STRUCTURE
from .errors import PdbError
from .types import TypeIndex
from .udt_member_rename_differential import _records


def _fail(reason):
    raise PdbError('UDT_FORWARD_MAPPING_' + reason)


def inspect_udt_forward_mapping(pdb, *, forward_index, complete_index):
    if (type(forward_index) is not int or type(complete_index) is not int or
            forward_index == complete_index or min(forward_index, complete_index)<0x1000):
        _fail('INVALID_TYPE_INDICES')
    records = pdb.tpi()['records']
    types = TypeIndex(records)
    forward = types.get(forward_index)
    complete = types.get(complete_index)
    if (forward is None or complete is None or not forward.forward or complete.forward or
            forward.kind not in (LF_CLASS, LF_STRUCTURE) or
            forward.kind!=complete.kind or forward.name!=complete.name or
            not complete.name or forward.field_list not in (None,0) or
            forward.size not in (None,0)):
        _fail('NOT_EXACT_NAME_KIND_FORWARD_COMPLETE_PAIR')
    siblings = types.find(complete.name)
    if len(siblings)!=2 or {r.index for r in siblings}!={forward_index,complete_index}:
        _fail('NAME_IDENTITY_AMBIGUOUS')
    source_tpi = pdb.msf.read_stream(2)
    rows, meta = _records(source_tpi)
    if len(rows)!=len(records):
        _fail('RAW_RECORD_INDEX_UNIVERSE_MISMATCH')
    raw_forward = rows[forward_index-0x1000]
    raw_complete = rows[complete_index-0x1000]
    if (len(raw_forward)<24 or len(raw_complete)<24 or
            (struct.unpack_from('<H',raw_forward,6)[0] & 0x80)==0 or
            (struct.unpack_from('<H',raw_forward,6)[0] & ~0x80) !=
             struct.unpack_from('<H',raw_complete,6)[0]):
        _fail('SOURCE_RAW_PROPERTIES_NOT_MATCHED')
    graph,_ = pdb.reference_graph_tpi()
    source_sha = file_sha256(pdb.path)
    if pdb.validate_reference_graph(graph)['source_sha256']!=source_sha:
        _fail('SOURCE_GRAPH_IDENTITY_MISMATCH')
    lookup = {n.id:n.location.type_index for n in graph.nodes if n.location.space=='tpi'}
    held_links=[e for e in graph.edges if lookup.get(e.source_node)==forward_index and
                lookup.get(e.target_node)==complete_index and
                e.relation=='forward_name_candidate' and e.state=='held' and e.semantic_only]
    if len(held_links)!=1:
        _fail('GRAPH_FORWARD_NAME_HOLD_NOT_UNIQUE')
    observed={}
    for name,index in (('forward',forward_index),('complete',complete_index)):
        observed[name]=sum(1 for e in graph.edges if lookup.get(e.target_node)==index and
                           e.state=='supported' and not e.semantic_only)
    return {
        'source_sha256':source_sha,'forward_index':forward_index,
        'complete_index':complete_index,'name':complete.name,
        'kind':hex(complete.kind),'forward_record_sha256':hashlib.sha256(raw_forward).hexdigest(),
        'complete_record_sha256':hashlib.sha256(raw_complete).hexdigest(),
        'observed_physical_inbound':observed,
        'graph_name_candidate_held':True,
        'source_unique_same_kind_name_properties':True,
        'mapping_equivalence_abi_certified':False,
        'external_declaration_provenance_required':True,
        'write_authorized':False,'cross_stream_closure_certified':False,
    }
