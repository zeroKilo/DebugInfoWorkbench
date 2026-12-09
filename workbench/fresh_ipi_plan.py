"""R02A: fresh, indexed IPI streams over a freshly allocated v16 TPI graph.

This standalone intermediate does not publish a PDB. R02B enables compiler-style
static member signatures explicitly; R03 assembles the linked candidate separately.
"""
from dataclasses import dataclass
import hashlib
import struct
from . import codeview, editing, fresh_ipi_metadata, fresh_type_plan, indexed_tpi, procedures
from .errors import PdbError

LF_FUNC_ID = 0x1601
LF_MFUNC_ID = 0x1602
LF_STRING_ID = 0x1605

@dataclass(frozen=True)
class IpiPlan:
    ipi_bytes: bytes
    hash_bytes: bytes
    tpi_bytes: bytes
    report: dict
    graph: object = None


def _fail(code):
    raise PdbError('FRESH_IPI_PLAN_' + code)


def _record(leaf, a, name, *, signature=None):
    data=struct.pack('<I',a)
    if signature is not None: data+=struct.pack('<I',signature)
    return editing.encode_record(leaf,data+name.encode('utf-8')+b'\0')


def build(document, pe_path, *, hash_stream_index, static_members=False, _data_plan=None):
    """Allocate item indices independently of type indices, from fresh metadata.

    Caller explicitly reserves the IPI hash stream number. The eventual PDB
    assembler is responsible for proving stream-role noncollision.
    """
    if type(hash_stream_index) is not int or not 5 <= hash_stream_index < 0xffff:
        _fail('HASH_STREAM_INDEX')
    admission,pins=fresh_ipi_metadata._preflight(document,pe_path)
    return _build_admitted(document,pe_path,admission,pins,
        hash_stream_index=hash_stream_index,static_members=static_members,_data_plan=_data_plan)


def _build_admitted(document,pe_path,admission,pins,*,hash_stream_index,static_members=False,_data_plan=None,_abi_plan=None):
    """Private same-call continuation, with envelope and PE/base pin rechecks."""
    if type(hash_stream_index) is not int or not 5 <= hash_stream_index < 0xffff:
        _fail('HASH_STREAM_INDEX')
    fresh_ipi_metadata._keys(document['manifest'], ('payload_sha256',))
    payload={k:v for k,v in document.items() if k!='manifest'}
    if (document['manifest']['payload_sha256']!=admission['metadata_sha256'] or
        hashlib.sha256(fresh_ipi_metadata.fm.canonical_bytes(payload)).hexdigest()!=admission['metadata_sha256']):
        fresh_ipi_metadata._fail('MANIFEST_HASH_DRIFT')
    if (pins['metadata_sha256']!=admission['base_metadata_sha256'] or
        pins['pe_sha256']!=admission['pe_sha256']):
        _fail('SOURCE_PIN_DRIFT')
    forward_static=admission['forward_static_profile']
    if admission['static_signature_extension_count'] and not static_members:
        _fail('STATIC_MFUNCTION_REQUIRES_R02B')
    graph=fresh_type_plan._build_admitted(document['metadata'],pe_path,pins,_static_member=static_members,
                                _forward_static_member=forward_static, _data_plan=_data_plan, _abi_plan=_abi_plan)
    if (graph.report['metadata_sha256']!=admission['base_metadata_sha256'] or
        graph.report['pe_sha256']!=admission['pe_sha256']):
        _fail('SOURCE_PIN_DRIFT')
    signatures=graph.report['signatures']; types={r.index:r for r in codeview.parse_tpi(graph.tpi_bytes)['records']}
    if (not admission['items'].keys() <= signatures.keys() or
            admission['items'].keys() | admission['holds'].keys() != signatures.keys()):
        _fail('SIGNATURE_COVERAGE')
    # IPI parent scope strings precede all function IDs. No source/build info
    # is created, and no original IPI or numerical type indices are imported.
    records=[]; scope_indices={}; mapping={}
    for scope in sorted({p['scope'] for p in admission['items'].values() if p['scope'] is not None}):
        scope_indices[scope]=0x1000+len(records)
        records.append(_record(LF_STRING_ID,0,scope))
    for fid,item in admission['items'].items():
        sig=signatures[fid]; idx=sig['type_index']; decoded=procedures.decode_type(idx,types,verified_unique_forward=True,
            allow_static_member=static_members,allow_forward_static_member=forward_static,
            allow_function_options=bool(_abi_plan and fid in _abi_plan['functions']),allow_variadic=sig.get('variadic',False))
        if sig['address']!=item['address'] or sig['module_id']!=item['module_id']:
            _fail('FUNCTION_ADDRESS_OR_MODULE')
        if item['kind']=='free':
            if decoded.member or types[idx].kind!=procedures.LF_PROCEDURE: _fail('FREE_SIGNATURE_KIND')
            parent=scope_indices[item['scope']] if item['scope'] is not None else 0
            owner=None; leaf=LF_FUNC_ID
        else:
            owner=graph.report['identity_crosswalk'][item['owner_identity']]['type_index']
            if (not decoded.member or types[idx].kind!=procedures.LF_MFUNCTION or
                decoded.owner_type!=owner or (decoded.this_type is None)!=(item['kind']=='static') or
                decoded.owner_forward!=item['owner_forward']):
                _fail('MEMBER_SIGNATURE_OWNER')
            if types[owner].kind not in (codeview.LF_STRUCTURE,codeview.LF_CLASS): _fail('OWNER_KIND')
            parent=owner; leaf=LF_MFUNC_ID
        item_index=0x1000+len(records)
        records.append(_record(leaf,parent,item['name'],signature=idx))
        mapping[fid]={**item,'ipi_item_index':item_index,'tpi_signature_index':idx,
                      'tpi_owner_index':owner,'ipi_scope_index':parent if leaf==LF_FUNC_ID else None}
    body=b''.join(records)
    buckets=0x3ffff
    hashes=b''.join(struct.pack('<I',indexed_tpi.record_hash(row,buckets)) for row in records)
    offsets=b''.join(struct.pack('<II',*r) for r in indexed_tpi.record_offsets(records))
    header=struct.pack('<5IHHII6i',indexed_tpi.SUPPORTED_VERSION,56,0x1000,0x1000+len(records),len(body),
                       hash_stream_index,0xffff,4,buckets,0,len(hashes),len(hashes),len(offsets),len(hashes),0)
    ipi=header+body; index=hashes+offsets
    indexed_tpi.inspect(ipi,index)
    return IpiPlan(ipi,index,graph.tpi_bytes,{
        'status':'R02B_INDEXED_IPI_INTERMEDIATE_ONLY' if static_members else 'R02A_INDEXED_IPI_INTERMEDIATE_ONLY','authorizes_pdb_writing':False,
        'metadata_sha256':admission['metadata_sha256'],'base_metadata_sha256':admission['base_metadata_sha256'],
        'pe_sha256':admission['pe_sha256'],'item_count':len(mapping),'record_count':len(records),
        'coverage_policy':admission['coverage_policy'], 'forward_static_profile':forward_static,
        'total_function_count':admission['total_function_count'],
        'qualified_count':admission['qualified_count'], 'held_count':admission['held_count'],
        'holds':admission['holds'], 'held_reason_counts':admission['held_reason_counts'],
        'hash_stream_index':hash_stream_index,'scope_indices':scope_indices,'items':mapping,
        'ipi_sha256':hashlib.sha256(ipi).hexdigest(),'ipi_hash_sha256':hashlib.sha256(index).hexdigest(),
        'tpi_sha256':hashlib.sha256(graph.tpi_bytes).hexdigest()},graph)
