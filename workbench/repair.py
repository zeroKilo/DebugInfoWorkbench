"""Fail-closed, project-neutral CodeView same-index repair preflight.

Only a bounded TPI graph is understood. No IPI relocation, unknown leaves,
new index mapping, or semantic certification is performed here.
"""
import struct
from . import codeview
from .errors import PdbError

SUPPORTED={codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION,codeview.LF_ENUM,
           0x1203,0x1001,0x1002,0x1503,0x1205,0x1201,0x1008,0x1009,0x000a}



def _validate_vtshape(record):
    """Validate LF_VTSHAPE framing only. It encodes descriptors, not vtable geometry.

    This legacy leaf is not a by-value type. Accept only bounded shape bytes
    and CodeView trailing LF_PAD bytes; do not synthesize offsets or size.
    """
    data=record.payload
    if len(data)<2:
        raise PdbError('malformed_vtshape:0x%x'%record.index)
    count=struct.unpack_from('<H',data)[0]
    descriptors=(count+1)//2
    end=2+descriptors
    if end>len(data) or count>65535:
        raise PdbError('malformed_vtshape:0x%x'%record.index)
    for byte in data[2:end]:
        if (byte&15)>7 or (byte>>4)>7:
            raise PdbError('unsupported_vtshape_descriptor:0x%x'%record.index)
    padding=data[end:]
    if padding and padding!=bytes(range(0xf0+len(padding),0xf0,-1)):
        raise PdbError('malformed_vtshape_padding:0x%x'%record.index)
    return {'index':record.index,'descriptor_count':count,'geometry':'not_encoded'}

def _check_vtshape_uses(records,by):
    """Only LF_POINTER may point to a shape; VFUNCTAB points to that pointer.

    Other shape uses are unsupported and held. Scanning is read-only and does
    not treat the shape as evidence of a particular virtual table layout.
    """
    shapes={r.index for r in records if r.kind==0x000a}
    for r in records:
        if r.kind==0x000a:_validate_vtshape(r)
    if not shapes:return
    shape_pointers=set()
    for r in records:
        if r.kind==0x1002:
            if len(r.payload)<8:raise PdbError('malformed_pointer:0x%x'%r.index)
            target=struct.unpack_from('<I',r.payload)[0]
            if target in shapes:
                attributes=struct.unpack_from('<I',r.payload,4)[0]
                if (attributes>>5)&7:
                    raise PdbError('unsupported_vtshape_reference_mode:0x%x'%r.index)
                shape_pointers.add(r.index)
        elif r.kind in (0x1001,0x1503,0x1205,0x1008,0x1009):
            if len(r.payload)<4:raise PdbError('malformed_type_reference:0x%x'%r.index)
            if struct.unpack_from('<I',r.payload)[0] in shapes:
                raise PdbError('unsupported_vtshape_by_value_reference:0x%x'%r.index)
        elif r.kind==0x1201:
            if len(r.payload)<4:raise PdbError('malformed_arglist')
            count=struct.unpack_from('<I',r.payload)[0]
            if len(r.payload)!=4+count*4:raise PdbError('malformed_arglist')
            if any(struct.unpack_from('<I',r.payload,4+i*4)[0] in shapes for i in range(count)):
                raise PdbError('unsupported_vtshape_parameter:0x%x'%r.index)
        elif r.kind==0x1203:
            members,ok=codeview.parse_fieldlist(r.payload, allow_nested=False)
            if not ok:raise PdbError('unsupported_vtshape_fieldlist_scan:0x%x'%r.index)
            for member in members:
                if member.type_index in shapes:
                    raise PdbError('unsupported_vtshape_field_reference:0x%x'%r.index)
                if member.kind==codeview.LF_VFUNCTAB and member.type_index in shape_pointers:
                    # Valid pointer-to-shape, but object/vtable geometry not encoded.
                    continue

def dependency_users(records, target, *, allow_nested_by_value=False):
    """Enumerate direct/transitive by-value UDT users, fail on unknown leaves.

    A target behind LF_POINTER is pointer-only. LF_MODIFIER retains value
    semantics, so a naked modifier is conservatively considered by-value.
    """
    by={r.index:r for r in records}
    for r in records:
        if r.kind not in SUPPORTED:
            raise PdbError('unsupported_tpi_reference_shape:0x%x:0x%x'%(r.index,r.kind))
    _check_vtshape_uses(records,by)
    users=[]; indirect=[]
    def reaches_value(idx):
        seen=set()
        while idx>=0x1000 and idx in by and idx not in seen:
            seen.add(idx)
            if idx==target:return True
            r=by[idx]
            if r.kind==0x1002:return False
            if r.kind in (0x1001,0x1503):
                if len(r.payload)<4:raise PdbError('malformed_indirect_type:0x%x'%idx)
                idx=struct.unpack_from('<I',r.payload)[0]
                continue
            return False
        return False
    # Inspect each complete containing UDT and its validated fieldlist.
    for r in records:
        if r.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION) or r.forward:continue
        if not r.field_list:continue
        fl=by.get(r.field_list)
        if not fl or fl.kind!=0x1203:raise PdbError('invalid_owner_fieldlist:0x%x'%r.index)
        members,ok=codeview.parse_fieldlist(fl.payload, allow_nested=False)
        if not ok:raise PdbError('unsupported_owner_fieldlist:0x%x'%r.index)
        for m in members:
            if m.type_index is None:continue
            kind=m.kind
            # LF_MEMBER and LF_BCLASS use by-value semantics. LF_STMEMBER is not inline.
            if kind not in (codeview.LF_MEMBER,codeview.LF_BCLASS,
                            codeview.LF_VBCLASS,codeview.LF_IVBCLASS,0x150e):continue
            visited=set();idx=m.type_index;inline_array=False
            while idx>=0x1000 and idx in by and idx not in visited:
                visited.add(idx)
                rec=by[idx]
                if idx==target:
                    if inline_array:raise PdbError('inline_array_owner_geometry_unsupported')
                    users.append({'owner_index':r.index,'field':m.name,'offset':m.offset,'type_index':m.type_index,'owner_size':r.size})
                    break
                if rec.kind==0x1002:
                    indirect.append({'owner_index':r.index,'field':m.name,'pointer_index':idx})
                    break
                if rec.kind==0x1001:
                    if len(rec.payload)!=8:raise PdbError('malformed_modifier:0x%x'%idx)
                    idx=struct.unpack_from('<I',rec.payload)[0];continue
                if rec.kind==0x1503:
                    inline_array=True
                    if len(rec.payload)<10:raise PdbError('malformed_array:0x%x'%idx)
                    idx=struct.unpack_from('<I',rec.payload)[0];continue
                break
    # Reject undocumented transitive by-value ownership. The bounded API covers
    # direct owner records only, not whole nested C++ object/array geometry.
    direct_owner_indices={x['owner_index'] for x in users if x['owner_index'] in by and by[x['owner_index']].kind in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION)}
    for r in records:
        if r.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION) or r.forward or not r.field_list:
            continue
        fieldlist=by.get(r.field_list)
        if fieldlist is None or fieldlist.kind!=0x1203:raise PdbError('invalid_nested_owner_fieldlist')
        members,ok=codeview.parse_fieldlist(fieldlist.payload, allow_nested=False)
        if not ok:raise PdbError('unsupported_nested_owner_fieldlist')
        for m in members:
            if m.kind in (codeview.LF_MEMBER,codeview.LF_BCLASS,codeview.LF_VBCLASS,codeview.LF_IVBCLASS):
                if m.type_index in direct_owner_indices:
                    if not allow_nested_by_value:
                        raise PdbError('nested_by_value_owner_geometry_unsupported')
    # Guard other by-value type uses: procedure signatures/arglists, for which
    # replacing or downgrading a complete UDT requires separate ABI certification.
    for r in records:
        if r.kind==0x1201:
            if len(r.payload)<4:raise PdbError('malformed_arglist')
            n=struct.unpack_from('<I',r.payload)[0]
            if len(r.payload)!=4+4*n:raise PdbError('malformed_arglist')
            if n and any(reaches_value(x) for x in struct.unpack_from('<%dI'%n,r.payload,4)):
                users.append({'owner_index':r.index,'field':'<procedure-argument>','offset':None,'type_index':target,'owner_size':None})
        if r.kind in (0x1008,0x1009):
            if len(r.payload)<12:raise PdbError('malformed_procedure')
            if reaches_value(struct.unpack_from('<I',r.payload)[0]):
                users.append({'owner_index':r.index,'field':'<procedure-return>','offset':None,'type_index':target,'owner_size':None})
    return {'by_value_users':sorted(users,key=lambda x:(x['owner_index'],x['field'] or '',x['offset'] if x['offset'] is not None else -1)),
            'pointer_only_users':sorted(indirect,key=lambda x:(x['owner_index'],x['field'] or ''))}

def require_evidence(evidence, fields):
    if not isinstance(evidence,dict) or any(not isinstance(evidence.get(k),str) or not evidence[k].strip() for k in fields):
        raise PdbError('missing_external_evidence:'+','.join(fields))

def exact_owner_proof(users,owner_evidence,expected_width):
    """Compare ALL found direct by-value owners against explicit compiler/source geometry.

    Unknown owner sizes, procedures, arrays of unknown extent and unsupported
    nesting are held. This only checks supplied metadata, not its truth.
    """
    if not isinstance(owner_evidence,(list,tuple)):raise PdbError('owner_abi_evidence_required')
    supplied={}
    for e in owner_evidence:
        if not isinstance(e,dict) or set(('owner_index','field','offset','owner_size','field_size','source'))-set(e):
            raise PdbError('incomplete_owner_abi_evidence')
        key=(e['owner_index'],e['field'],e['offset'])
        if key in supplied or not isinstance(e['source'],str) or not e['source'].strip():
            raise PdbError('duplicate_or_empty_owner_abi_evidence')
        supplied[key]=e
    found={(x['owner_index'],x['field'],x['offset']):x for x in users}
    if supplied.keys()!=found.keys():raise PdbError('by_value_owner_coverage_mismatch')
    for key,actual in found.items():
        e=supplied[key]
        if (actual['owner_size'] is None or e['owner_size']!=actual['owner_size'] or
                e['field_size']!=expected_width or actual['offset'] is None or
                actual['offset']<0 or actual['offset']+expected_width>actual['owner_size']):
            raise PdbError('by_value_owner_geometry_mismatch:'+str(key))
    return sorted(({'owner_index':x['owner_index'],'field':x['field'],'offset':x['offset'],
                    'size':x['field_size'],'source':x['source']} for x in supplied.values()),key=lambda x:(x['owner_index'],x['offset'],x['field']))
