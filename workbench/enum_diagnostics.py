"""Read-only, evidence-neutral CodeView enum identity and field diagnostics."""
import struct
from . import codeview
from .errors import PdbError


def decode_enum_header(record):
    if record.kind!=codeview.LF_ENUM or len(record.payload)<13:
        raise PdbError('Not a valid LF_ENUM')
    count,props,underlying,fields=struct.unpack_from('<HHII',record.payload)
    # LF_ENUM uses null-delimited names; do not lose scope or unique identity.
    suffix=record.payload[12:]
    end=suffix.find(b'\0')
    if end<=0:raise PdbError('Enum has no valid name')
    name=suffix[:end].decode('utf-8','strict')
    remainder=suffix[end+1:]
    unique=None
    if props&0x200:
        uend=remainder.find(b'\0')
        if uend<=0:raise PdbError('LF_ENUM missing unique name')
        unique=remainder[:uend].decode('utf-8','strict')
        remainder=remainder[uend+1:]
    if any(b<0xf0 for b in remainder):
        raise PdbError('Unexpected enum trailing bytes')
    return {'index':record.index,'name':name,'unique_name':unique,'properties':props,
            'underlying':underlying,'field_list':fields,'count':count,
            'forward':bool(props&0x80)}


def audit_type_fields(records):
    """Report unresolved enum forwards in UDT fields and vfunctab references.

    No source layout is guessed: LF_VFUNCTAB does not carry a field offset.
    Unknown field-list variants are listed as unsupported, not accepted.
    """
    by_idx={r.index:r for r in records}
    enum_rows=[];field_rows=[];holds=[];vfunctabs=[]
    for r in records:
        if r.kind==codeview.LF_ENUM:
            try:
                d=decode_enum_header(r)
                if d['field_list']:
                    field=by_idx.get(d['field_list'])
                    if not field or field.kind!=0x1203:
                        holds.append({'owner':r.index,'reason':'invalid_enum_fieldlist'})
                    else:
                        mem,ok=codeview.parse_fieldlist(field.payload)
                        d['enumerators']=[{'name':m.name,'value':m.offset} for m in mem]
                        if not ok or len(mem)!=d['count'] or any(m.kind!=0x1502 for m in mem):
                            holds.append({'owner':r.index,'reason':'unsupported_enum_entries'})
                enum_rows.append(d)
            except (PdbError,UnicodeError,struct.error) as exc:
                holds.append({'owner':r.index,'reason':'malformed_enum','detail':str(exc)})
    for r in records:
        if r.kind not in (codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_INTERFACE,codeview.LF_UNION) or not r.field_list:
            continue
        field=by_idx.get(r.field_list)
        if not field or field.kind!=0x1203:
            holds.append({'owner':r.index,'reason':'missing_udt_fieldlist'});continue
        mem,ok=codeview.parse_fieldlist(field.payload)
        if not ok:holds.append({'owner':r.index,'reason':'unsupported_udt_fieldlist'})
        for m in mem:
            if m.kind==codeview.LF_VFUNCTAB:
                vfunctabs.append({'owner':r.index,'pointer_type':m.type_index,
                                  'offset':None,'offset_status':'not_encoded_in_LF_VFUNCTAB',
                                  'type_resolved':m.type_index is not None and (m.type_index<0x1000 or m.type_index in by_idx)})
                if m.type_index is None or (m.type_index>=0x1000 and m.type_index not in by_idx):
                    holds.append({'owner':r.index,'reason':'unresolved_vfunctab_pointer_type'})
                elif m.type_index<0x1000 or by_idx[m.type_index].kind!=0x1002:
                    holds.append({'owner':r.index,'reason':'unverified_vfunctab_pointer_type'})
            if m.type_index is not None and m.type_index>=0x1000 and m.type_index not in by_idx:
                holds.append({'owner':r.index,'reason':'dangling_field_type','type_index':m.type_index})
            if m.type_index in by_idx:
                dep=by_idx[m.type_index]
                if dep.kind==codeview.LF_ENUM and dep.forward:
                    row={'owner':r.index,'field':m.name,'enum_index':dep.index,'field_kind':m.kind}
                    field_rows.append(row)
                    holds.append({'owner':r.index,'reason':'forward_enum_dependency',**row})
    return {'enums':enum_rows,'forward_enum_dependencies':field_rows,
            'vfunctabs':vfunctabs,'holds':holds,'complete':not holds}
