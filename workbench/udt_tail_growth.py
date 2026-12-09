"""EXPERIMENTAL append-only field to an EXISTING complete TPI leaf UDT.

Changes one complete LF_CLASS/LF_STRUCTURE's trailing scalar field, owner count
and byte-size at the original type index. The observed-TPI-inbound gate must
be empty. Any cross-stream or native-ABI dependency remains UNPROVEN; the
result is a disposable candidate, not a research seed or ABI certificate.
"""
import hashlib
import os
import struct
from pathlib import Path
from .util import file_sha256
from . import codeview,indexed_tpi,msf
from .candidate_transaction import _HASH
from .editing import BUILTINS
from .candidate_lifecycle import CandidateTransaction
from .errors import PdbError
from .typed_source_differential import inspect_source_udt
from .udt_member_rename_differential import _members
from .udt_resize_impact import inspect_udt_resize_impact
from .udt_tail_growth_differential import compare_candidate_udt_tail_growth


def _fail(reason):raise PdbError('UDT_TAIL_GROWTH_'+reason)
def _sha(p):return file_sha256(Path(p))


def publish_udt_tail_growth(source,output,*,expected_source_sha256,type_index,
                            name,new_field,evidence,allow_observed_pointer_only=False):
    if type(expected_source_sha256) is not str or not _HASH.fullmatch(expected_source_sha256):
        _fail('INVALID_SOURCE_HASH_PIN')
    if type(allow_observed_pointer_only) is not bool:
        _fail('POINTER_ONLY_OPT_IN_MUST_BE_BOOLEAN')
    if type(type_index) is not int or type_index<0x1000 or type(name) is not str or not name:
        _fail('INVALID_OWNER')
    if (type(new_field) is not dict or set(new_field)!={'name','type'} or
            type(new_field['name']) is not str or not new_field['name'] or
            '\x00' in new_field['name'] or len(new_field['name'].encode('utf-8'))>128 or
            type(new_field['type']) is not str or
            new_field['type'] not in ('int8','uint8','int16','uint16','int32','uint32','float32','int64','uint64')):
        _fail('UNSUPPORTED_TAIL_FIELD')
    if (type(evidence) is not dict or set(evidence)!={'declaration','layout','dependency_review'} or
            any(type(v) is not str or not v.strip() or len(v.encode('utf-8'))>2048 for v in evidence.values())):
        _fail('EXTERNAL_LAYOUT_AND_DEPENDENCY_EVIDENCE_REQUIRED')
    source=Path(source).resolve(strict=True);output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT_DISTINCT')
    if _sha(source)!=expected_source_sha256:_fail('SOURCE_SHA_STALE')
    from .pdb import PDB
    with PDB(source) as pdb:
        impact=inspect_udt_resize_impact(pdb,type_index=type_index,name=name)
        if impact['source_sha256']!=expected_source_sha256:
            _fail('SOURCE_IMPACT_PIN_MISMATCH')
        pointer_impact=None
        if not impact['observed_tpi_leaf']:
            if not allow_observed_pointer_only:
                _fail('TPI_INBOUND_DEPENDENCY_OR_FORWARD_ALIAS_HOLD')
            from .udt_dependency_paths import inspect_udt_resize_dependency_paths
            pointer_impact=inspect_udt_resize_dependency_paths(
                pdb,type_index=type_index,name=name)
            if (pointer_impact['source_sha256']!=expected_source_sha256 or
                    pointer_impact['observed_impact_classification']!='observed_pointer_only' or
                    pointer_impact['observed_direct_categories'] !=
                        {'pointer_indirection':impact['observed_inbound_count']} or
                    pointer_impact['same_name_forward_indices']):
                _fail('POINTER_ONLY_REVIEW_REJECTED_BY_VALUE_OR_UNKNOWN')
        owner=inspect_source_udt(pdb.tpi()['records'],type_index)
        field=owner['field_list_index'];size=owner['size'];ti,width=BUILTINS[new_field['type']]
        if size%width or size+width>=0x8000:_fail('ALIGNMENT_OR_INLINE_SIZE_ENCODING')
        rows=[];data=pdb.msf.read_stream(2);hash_index,aux=struct.unpack_from('<HH',data,20)
        if aux!=0xffff:_fail('AUX_HASH_UNSUPPORTED')
        if hash_index!=0xffff:
            if not 5<=hash_index<len(pdb.msf.streams):_fail('HASH_STREAM_UNSUPPORTED')
            old_hash=pdb.msf.read_stream(hash_index)
            rows=list(indexed_tpi.inspect(data,old_hash)['records'])
        else:
            if struct.unpack_from('<I',data,4)[0]!=56:_fail('HASHLESS_HEADER')
            pos=56
            while pos<len(data):
                n=struct.unpack_from('<H',data,pos)[0]+2
                if n<4 or n%4 or pos+n>len(data):_fail('HASHLESS_RECORD_FRAMING')
                rows.append(data[pos:pos+n]);pos+=n
        if len(rows)!=len(pdb.tpi()['records']):_fail('SOURCE_RECORD_COUNT_DISAGREEMENT')
        raw_owner=bytearray(rows[type_index-0x1000]);raw_field=rows[field-0x1000]
        if len(raw_owner)<23 or struct.unpack_from('<H',raw_owner,20)[0]!=size:
            _fail('OWNER_INLINE_SIZE_NOT_SUPPORTED')
        count,prop,fl,derived,vshape=struct.unpack_from('<HHIII',raw_owner,4)
        if prop not in (0,0x200) or fl!=field or derived or vshape:
            _fail('OWNER_PROPERTIES_UNSUPPORTED')
        names=_members(raw_field)
        if count!=len(names) or count>=65535 or new_field['name'] in {m['name'] for m in names}:
            _fail('COUNT_OR_NAME_COLLISION')
        owners=[r.index for r in pdb.tpi()['records'] if r.kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION)
                and not r.forward and r.field_list==field]
        if owners!=[type_index]:_fail('FIELDLIST_SHARED')
        label=new_field['name']
        leaf=struct.pack('<HHIH',codeview.LF_MEMBER,3,ti,size)+label.encode('utf-8')+b'\0'
        pad=(-len(leaf))%4;leaf+=bytes(range(0xf0+pad,0xf0,-1))
        body=raw_field[2:]+leaf
        if len(body)+2>0xffff or (len(body)+2)%4:_fail('FIELDLIST_LENGTH_UNSUPPORTED')
        struct.pack_into('<H',raw_owner,4,count+1)
        struct.pack_into('<H',raw_owner,20,size+width)
        rows[type_index-0x1000]=bytes(raw_owner)
        rows[field-0x1000]=struct.pack('<H',len(body))+body
        if hash_index!=0xffff:
            newdata,newhash=indexed_tpi.build(data,old_hash,rows,(type_index,field))
            changes={2:newdata,hash_index:newhash}
        else:
            hdr=bytearray(data[:56]);struct.pack_into('<I',hdr,16,sum(map(len,rows)))
            changes={2:bytes(hdr)+b''.join(rows)}
    with CandidateTransaction(source, output, expected_source_sha256, prefix='.wb-udt-tail-growth-') as tx:
        candidate=tx.candidate
        msf.clone_with_replacements(source,candidate,changes)
        proof=compare_candidate_udt_tail_growth(source,candidate,type_index=type_index,
                                                name=name,new_field=new_field)
        if proof['source_sha256']!=expected_source_sha256 or proof['original_size']!=size or proof['candidate_size']!=size+width:
            _fail('INDEPENDENT_BINARY_ORACLE')
        with PDB(candidate) as written:
            graph,_=written.reference_graph_tpi()
            if written.validate_reference_graph(graph)['source_sha256']!=proof['candidate_sha256']:
                _fail('CANDIDATE_GRAPH_VALIDATION')
            from .types import TypeIndex
            rebuilt=TypeIndex(written.tpi()['records']).get(type_index)
            if rebuilt is None or rebuilt.size!=size+width or rebuilt.field_list!=field:
                _fail('CANDIDATE_OWNER_GEOMETRY')
        tx.publish(proof['candidate_sha256'], changed_error='UDT_TAIL_GROWTH_PRECOMMIT_SOURCE_OR_CANDIDATE_CHANGED', hash_function=_sha)
        return {'status':'disposable_candidate_published',
                'operation':('EXPERIMENTAL_EXISTING_UDT_OBSERVED_POINTER_ONLY_TAIL_GROWTH' if pointer_impact else 'EXPERIMENTAL_EXISTING_UDT_NO_OBSERVED_INBOUND_TAIL_GROWTH'),
                'source_sha256':expected_source_sha256,'candidate_sha256':proof['candidate_sha256'],
                'type_index':type_index,'original_size':size,'candidate_size':size+width,
                'changed_logical_streams':proof['changed_logical_streams'],
                'observed_inbound_tpi_references':impact['observed_inbound_count'],
                'observed_pointer_only_opt_in_used':pointer_impact is not None,
                'pointer_only_dependency_paths_reviewed':bool(pointer_impact),
                'unmodeled_cross_stream_references_possible':True,
                'independent_full_tpi_hash_sparse_oracle':True,
                'atomic_no_overwrite':True,'original_type_indices_preserved':True,
                'native_abi_certified':False,'whole_pdb_dependency_closure_certified':False,
                'seed_promotion_authorized':False,'general_resizing_authorized':False}
