"""EXPERIMENTAL paired same-index child/terminal by-value parent TPI resize.

Strictly limited to a complete scalar child and one complete parent with scalar
prefix plus exactly one terminal by-value child. Does not prove cross-stream
symbol, source ABI or producer closure. Output is a disposable candidate only.
"""
import hashlib
import os
import struct
import tempfile
from pathlib import Path

from .util import file_sha256
from . import codeview, indexed_tpi, msf
from .candidate_transaction import _HASH
from .editing import BUILTINS
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_byvalue_growth_differential import compare_candidate_udt_byvalue_growth, inspect_pair


def _fail(reason):
    raise PdbError('UDT_BYVALUE_GROWTH_' + reason)


def _sha(path):
    return file_sha256(Path(path))


def publish_udt_byvalue_growth(source, output, *, expected_source_sha256,
                                child_index, child_name, parent_index, parent_name,
                                new_field, evidence, child_forward_index=None):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_HASH_PIN')
    if (type(child_index) is not int or type(parent_index) is not int or
            child_index < 0x1000 or parent_index < 0x1000 or child_index == parent_index or
            any(type(n) is not str or not n for n in (child_name, parent_name)) or
            child_name == parent_name):
        _fail('INVALID_TYPE_IDENTITIES')
    if (type(new_field) is not dict or set(new_field) != {'name', 'type'} or
            type(new_field['name']) is not str or not new_field['name'] or
            '\x00' in new_field['name'] or len(new_field['name'].encode('utf-8')) > 128 or
            type(new_field['type']) is not str or new_field['type'] not in
            ('int8', 'uint8', 'int16', 'uint16', 'int32', 'uint32', 'float32', 'int64', 'uint64')):
        _fail('INVALID_NEW_SCALAR_FIELD')
    required_evidence = {'declaration', 'layout', 'dependent_layout', 'dependency_review'}
    if child_forward_index is not None:
        if type(child_forward_index) is not int or child_forward_index < 0x1000 or child_forward_index in (child_index,parent_index):
            _fail('INVALID_CHILD_FORWARD_INDEX')
        required_evidence.add('forward_mapping')
    if (type(evidence) is not dict or
            set(evidence) != required_evidence or
            any(type(v) is not str or not v.strip() or len(v.encode('utf-8')) > 2048
                for v in evidence.values())):
        _fail('EXTERNAL_CHILD_PARENT_DEPENDENCY_EVIDENCE_REQUIRED')
    source = Path(source).resolve(strict=True)
    output = Path(output).absolute()
    if source == output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT')
    if _sha(source) != expected_source_sha256:
        _fail('SOURCE_SHA_STALE')
    from .pdb import PDB
    with PDB(source) as pdb:
        parsed = pdb.tpi()['records']
        child = inspect_source_udt(parsed, child_index)
        if child['name'] != child_name:
            _fail('CHILD_NAME_MISMATCH')
        graph, _ = pdb.reference_graph_tpi()
        if pdb.validate_reference_graph(graph)['source_sha256'] != expected_source_sha256:
            _fail('SOURCE_GRAPH_PIN_MISMATCH')
        nodes = {n.id: n for n in graph.nodes}
        target_child = [n for n in graph.nodes if n.location.space == 'tpi' and
                        n.location.type_index == child_index]
        target_parent = [n for n in graph.nodes if n.location.space == 'tpi' and
                         n.location.type_index == parent_index]
        if len(target_child) != 1 or len(target_parent) != 1:
            _fail('GRAPH_TARGET_AMBIGUOUS')
        # Semantic held forward-name candidates are never automatically writable.
        # An opt-in exact forward index plus separate external mapping evidence is
        # necessary, even if an identical name happens to exist in the TPI stream.
        physical_in = lambda index: [e for e in graph.edges
            if e.target_node == index and e.state == 'supported' and not e.semantic_only]
        parent_in = physical_in(target_parent[0].id)
        alias_forward = [r for r in parsed if r.name == parent_name and r.forward]
        if parent_in or len(alias_forward)>1:
            _fail('PARENT_HAS_OBSERVED_INBOUND_TPI_DEPENDENCIES')
        if child_forward_index is None:
            child_in = physical_in(target_child[0].id)
        else:
            target_forward = [n for n in graph.nodes if n.location.space=='tpi' and
                              n.location.type_index==child_forward_index]
            if len(target_forward)!=1:
                _fail('EXACT_FORWARD_NODE_MISSING')
            if physical_in(target_child[0].id):
                _fail('COMPLETE_CHILD_EXTRA_INBOUND_TPI_DEPENDENCIES')
            child_in = physical_in(target_forward[0].id)
        if len(child_in)!=1 or child_in[0].relation!='field_member':
            _fail('CHILD_NOT_SINGLE_DIRECT_BYVALUE_DEPENDENCY')
        if child_forward_index is not None:
            for r in alias_forward:
                alias_node = [n for n in graph.nodes if n.location.space=='tpi' and
                              n.location.type_index==r.index]
                if len(alias_node)!=1 or physical_in(alias_node[0].id):
                    _fail('PARENT_FORWARD_HAS_PHYSICAL_DEPENDENTS')
        raw_tpi = pdb.msf.read_stream(2)
        hash_index, aux = struct.unpack_from('<HH', raw_tpi, 20)
        if aux != 0xffff:
            _fail('AUX_HASH_UNSUPPORTED')
        if hash_index != 0xffff:
            if not 5 <= hash_index < len(pdb.msf.streams):
                _fail('HASH_STREAM_UNSUPPORTED')
            raw_hash = pdb.msf.read_stream(hash_index)
            rows = list(indexed_tpi.inspect(raw_tpi, raw_hash)['records'])
        else:
            if struct.unpack_from('<I', raw_tpi, 4)[0] != 56:
                _fail('HASHLESS_HEADER')
            pos = 56
            rows = []
            while pos < len(raw_tpi):
                n = struct.unpack_from('<H', raw_tpi, pos)[0]+2
                if n < 4 or n % 4 or pos+n > len(raw_tpi):
                    _fail('HASHLESS_RECORD_FRAMING')
                rows.append(raw_tpi[pos:pos+n]);pos += n
        if len(rows) != len(parsed):
            _fail('SOURCE_RECORD_COUNT_DISAGREEMENT')
        pair = inspect_pair(parsed, rows, child_index=child_index, child_name=child_name,
                            parent_index=parent_index, parent_name=parent_name,
                            child_forward_index=child_forward_index)
        if nodes[child_in[0].source_node].location.type_index != pair['parent_field_index']:
            _fail('DEPENDENT_FIELDLIST_GRAPH_MISMATCH')
        if child_forward_index is None:
            for name, index in ((child_name,child_index),(parent_name,parent_index)):
                if any(r.name == name and r.forward for r in parsed if r.index != index):
                    _fail('SAME_NAME_FORWARD_ALIAS_HOLD')
        elif len(alias_forward)==1:
            # In opt-in mode allow a parent forward only when it has no actual
            # incoming physical edge; its record is never changed.
            if alias_forward[0].kind != next(r.kind for r in parsed if r.index==parent_index):
                _fail('PARENT_FORWARD_KIND_MISMATCH')

        width_index,width = BUILTINS[new_field['type']]
        child_size = pair['child_size'];parent_size = pair['parent_size']
        if (child_size % width or pair['child_field_offset_in_parent'] % width or
                child_size + width >= 0x8000 or parent_size + width >= 0x8000):
            _fail('ALIGNMENT_OR_INLINE_SIZE_UNSUPPORTED')
        child_row = bytearray(rows[child_index-0x1000])
        parent_row = bytearray(rows[parent_index-0x1000])
        child_field = rows[pair['child_field_index']-0x1000]
        if new_field['name'] in {m['name'] for m in _members(child_field)}:
            _fail('NEW_FIELD_NAME_COLLISION')
        suffix = struct.pack('<HHIH',codeview.LF_MEMBER,3,width_index,child_size)
        suffix += new_field['name'].encode('utf-8')+b'\0'
        pad=(-len(suffix))%4
        suffix += bytes(range(0xf0+pad,0xf0,-1))
        body=child_field[2:]+suffix
        if len(body)+2>65535 or (len(body)+2)%4:
            _fail('FIELDLIST_RECORD_LENGTH_UNSUPPORTED')
        struct.pack_into('<H',child_row,4,pair['child_count']+1)
        struct.pack_into('<H',child_row,20,child_size+width)
        struct.pack_into('<H',parent_row,20,parent_size+width)
        rows[child_index-0x1000] = bytes(child_row)
        rows[parent_index-0x1000] = bytes(parent_row)
        rows[pair['child_field_index']-0x1000] = struct.pack('<H',len(body))+body
        if hash_index != 0xffff:
            tpi_new,hash_new=indexed_tpi.build(raw_tpi,raw_hash,rows,
                (child_index,parent_index,pair['child_field_index']))
            changes={2:tpi_new,hash_index:hash_new}
        else:
            header=bytearray(raw_tpi[:56])
            struct.pack_into('<I',header,16,sum(map(len,rows)))
            changes={2:bytes(header)+b''.join(rows)}
    fd,tmp=tempfile.mkstemp(prefix='.wb-byvalue-growth-',suffix='.pdb',dir=output.parent)
    os.close(fd);candidate=Path(tmp);candidate.unlink()
    try:
        msf.clone_with_replacements(source,candidate,changes)
        proof=compare_candidate_udt_byvalue_growth(source,candidate,
            child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,new_field=new_field,
            child_forward_index=child_forward_index)
        if proof['source_sha256'] != expected_source_sha256:
            _fail('INDEPENDENT_DIFFERENTIAL_SOURCE_PIN')
        with PDB(candidate) as revised:
            graph,_=revised.reference_graph_tpi()
            if revised.validate_reference_graph(graph)['source_sha256'] != proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_VALIDATION')
        if _sha(source) != expected_source_sha256 or _sha(candidate) != proof['candidate_sha256']:
            _fail('PRECOMMIT_SOURCE_OR_CANDIDATE_CHANGED')
        os.link(candidate,output)
        return dict(status='disposable_candidate_published',
            operation='EXPERIMENTAL_TWO_OWNER_TERMINAL_BYVALUE_SIZE_GROWTH',
            source_sha256=expected_source_sha256,candidate_sha256=proof['candidate_sha256'],
            child_index=child_index,parent_index=parent_index,
            original_child_size=child_size,new_child_size=child_size+width,
            original_parent_size=parent_size,new_parent_size=parent_size+width,
            changed_logical_streams=proof['changed_logical_streams'],
            exact_original_type_indices_preserved=True,
            independent_raw_tpi_hash_sparse_oracle=True,source_candidate_graph_verified=True,
            observed_tpi_parent_leaf=True,
            original_parent_child_reference_index=pair['child_reference_index'],
            forward_resolution_by_external_evidence=child_forward_index is not None,
            forward_record_changed=False,
            unmodeled_cross_stream_dependencies_possible=True,
            whole_pdb_dependency_closure_certified=False,native_abi_certified=False,
            stable_release_approved=False,seed_promotion_authorized=False,
            atomic_no_overwrite=True)
    finally:
        candidate.unlink(missing_ok=True)
