"""Independent readback for one append-only structure embedding existing complete UDTs.

Never imports an encoder or editing.Editor. Source types are addressed by exact
original TPI indices, not aliases; native ABI evidence remains caller-owned.
"""
import hashlib
from .codeview import LF_CLASS, LF_STRUCTURE, LF_MEMBER
from .candidate_differential import compare_tpi_append
from .errors import PdbError
from .types import TypeIndex


def _fail(message):
    raise PdbError('TYPED_SOURCE_DIFFERENTIAL_' + message)

def inspect_source_udt(records, index):
    """Only an unambiguous, complete, plain scalar-member UDT is admitted.

    The stricter source layout envelope is intentional: a compiler's complete
    type record does not, alone, prove the referenced native storage width.
    """
    from .editing import BUILTINS
    idx=TypeIndex(records)
    if type(index) is not int or index<0x1000:
        _fail('SOURCE_TYPE_INDEX_INVALID')
    row=idx.get(index)
    if row is None:
        _fail('SOURCE_TYPE_INDEX_DANGLING')
    if row.forward:
        _fail('SOURCE_TYPE_INCOMPLETE_FORWARD')
    if row.kind not in (LF_STRUCTURE,LF_CLASS):
        _fail('SOURCE_TYPE_UNSUPPORTED_LEAF')
    if not row.name or type(row.size) is not int or not 1<=row.size<=65536:
        _fail('SOURCE_TYPE_SIZE_OR_NAME_INVALID')
    # Forward/complete pairs are legal; two COMPLETE definitions with the
    # same undecorated name are not automatically interchangeable.
    complete=[r for r in idx.find(row.name) if not r.forward]
    if len(complete)!=1 or complete[0].index!=index:
        _fail('SOURCE_COMPLETE_NAME_AMBIGUOUS')
    if len(row.payload)<18:
        _fail('SOURCE_TYPE_HEADER_TRUNCATED')
    import struct
    count,properties,field_list,derivation,vshape=struct.unpack_from('<HHIII',row.payload)
    if properties not in (0,0x200) or field_list!=row.field_list or derivation or vshape:
        _fail('SOURCE_TYPE_UNSUPPORTED_PROPERTIES_OR_BASES')
    chain=idx._fieldlist_chain(row.field_list)
    members, complete_list=idx.members(row, allow_nested=False, follow_continuations=True)
    if not complete_list or chain is None or count!=len(members) or not members:
        _fail('SOURCE_FIELDLIST_INCOMPLETE')
    builtin_width={v[0]:v[1] for v in BUILTINS.values()}
    spans=[];seen=set()
    for m in members:
        if m.kind!=LF_MEMBER or type(m.name) is not str or not m.name or m.name in seen or m.attributes!=3:
            _fail('SOURCE_UNSUPPORTED_MEMBER_RECORD')
        seen.add(m.name)
        width=builtin_width.get(m.type_index)
        if width is None or type(m.offset) is not int or m.offset<0:
            _fail('SOURCE_MEMBER_NONSCALAR_OR_INVALID_OFFSET')
        spans.append((m.offset,m.offset+width))
    at=0
    for lo,hi in sorted(spans):
        if lo!=at or hi<=lo or hi>row.size:
            _fail('SOURCE_MEMBER_GAP_OVERLAP_OR_BOUNDS')
        at=hi
    if at!=row.size:
        _fail('SOURCE_LAYOUT_NOT_COMPLETE')
    fields=idx.get(row.field_list)
    if fields is None:
        _fail('SOURCE_FIELDLIST_NOT_FOUND')
    # The generic reader deliberately tolerates producer padding. Admission
    # into a by-value *writer* needs a stricter bounded byte oracle: no hidden
    # member leaves, truncated LF_NUMERIC, or noncanonical LF_PAD bytes.
    from .codeview import fieldlist_continuation, numeric_leaf
    payloads = []
    for k, ix in enumerate(chain):
        rec = idx.get(ix)
        if rec is None:
            _fail('SOURCE_FIELDLIST_NOT_FOUND')
        payload = rec.payload
        if k < len(chain) - 1:
            if fieldlist_continuation(payload) != chain[k + 1]:
                _fail('SOURCE_FIELDLIST_CHAIN_TARGET')
            payload = payload[:-8]
        payloads.append(payload)
    raw_members = []
    for payload in payloads:
        pos = 0
        while pos < len(payload):
            if pos+10>len(payload):
                _fail('SOURCE_RAW_FIELDLIST_TRUNCATED')
            kind,attrs,typ=struct.unpack_from('<HHI',payload,pos)
            if kind!=LF_MEMBER or attrs!=3:
                _fail('SOURCE_RAW_FIELDLIST_KIND_OR_ATTRIBUTES')
            offset,name_start=numeric_leaf(payload,pos+8)
            if type(offset) is not int or offset<0 or name_start<=pos+8:
                _fail('SOURCE_RAW_FIELDLIST_OFFSET_INVALID')
            name_end=payload.find(b'\0',name_start)
            if name_end<name_start:
                _fail('SOURCE_RAW_FIELDLIST_NAME_UNTERMINATED')
            try:name=payload[name_start:name_end].decode('utf-8','strict')
            except UnicodeDecodeError:_fail('SOURCE_RAW_FIELDLIST_NAME_INVALID_UTF8')
            nextpos=name_end+1
            pad=(-nextpos)%4
            if payload[nextpos:nextpos+pad]!=bytes(range(0xf0+pad,0xf0,-1)):
                _fail('SOURCE_RAW_FIELDLIST_PADDING_NONCANONICAL')
            pos=nextpos+pad
            raw_members.append((name,typ,offset))
    if raw_members!=[(m.name,m.type_index,m.offset) for m in members]:
        _fail('SOURCE_RAW_FIELDLIST_DISAGREES_WITH_DECODER')

    return {'index':index,'name':row.name,'kind':row.kind,'size':row.size,
            'field_list_index':row.field_list,
            'record_payload_sha256':hashlib.sha256(row.payload).hexdigest(),
            'field_list_payload_sha256':hashlib.sha256(fields.payload).hexdigest(),
            'source_member_count':len(members)}

def compare_typed_source_append(source,candidate,*,name,size,fields,expected_new_index,
                                expected_source_udts):
    """Read back appended LF_MEMBER exact indices, widths and source identities.

    This is intentionally independent from the writer's canonical field planner.
    """
    from .pdb import PDB
    from .editing import BUILTINS, Field
    proof=compare_tpi_append(source,candidate)
    if proof['appended_tpi_records']!=2:
        _fail('APPENDED_RECORD_COUNT')
    with PDB(source) as prior,PDB(candidate) as after:
        old=prior.tpi();new=after.tpi();newidx=TypeIndex(new['records'])
        if expected_new_index!=old['end_index']+1 or new['end_index']!=old['end_index']+2:
            _fail('APPENDED_INDICES_NOT_EXACT')
        record=newidx.get(expected_new_index)
        if record is None or record.forward or record.kind!=LF_STRUCTURE or record.name!=name or record.size!=size:
            _fail('STRUCTURE_IDENTITY_OR_SIZE_MISMATCH')
        if record.field_list!=old['end_index']:
            _fail('FIELDLIST_INDEX_MISMATCH')
        new_fields,complete=newidx.members(record, allow_nested=False)
        if not complete or len(new_fields)!=len(fields):
            _fail('FIELDLIST_NOT_COMPLETE')
        actual_indices=set()
        expected=[]
        for field in fields:
            if not isinstance(field,Field):
                _fail('INVALID_FIELD_SPEC')
            target=(BUILTINS[field.type][0] if type(field.type) is str and field.type in BUILTINS
                    else field.type)
            expected.append((field.name,field.offset,target))
            if type(field.type) is int and field.type>=0x1000:
                actual_indices.add(field.type)
        actual=[(m.name,m.offset,m.type_index) for m in new_fields]
        if actual!=expected or any(m.kind!=LF_MEMBER or m.attributes!=3 for m in new_fields):
            _fail('MEMBER_TYPE_NAME_OFFSET_OR_ATTRIBUTES_MISMATCH')
        if actual_indices!=set(expected_source_udts):
            _fail('SOURCE_TYPE_REFERENCE_SET_MISMATCH')
        for index in sorted(actual_indices):
            current=inspect_source_udt(old['records'],index)
            if current!=expected_source_udts[index]:
                _fail('SOURCE_TYPE_PROVENANCE_MISMATCH')
            # Candidate must carry exactly the same ORIGINAL source record.
            candidate_ref=inspect_source_udt(new['records'],index)
            if current!=candidate_ref:
                _fail('SOURCE_REFERENCE_CHANGED')
    return {'status':'verified_typed_existing_udt_append',
            'source_sha256':proof['source_sha256'],
            'candidate_sha256':proof['candidate_sha256'],
            'appended_type_records':2,
            'changed_logical_streams':[item['stream'] for item in proof['changed_logical_streams']],
            'source_type_indices':sorted(expected_source_udts),
            'exact_member_type_indices_and_offsets':True,
            'source_udt_layout_and_raw_record_provenance_verified':True,
            'historical_records_and_other_streams_preserved':True,
            'native_abi_certified':False,
            'external_importer_tested':False,
            'seed_promotion_authorized':False}
