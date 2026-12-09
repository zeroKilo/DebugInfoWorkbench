"""Read-only native CodeView layout inventory, without semantic promotion."""
import struct
from . import codeview,enum_diagnostics,repair

KINDS=(codeview.LF_CLASS,codeview.LF_STRUCTURE,codeview.LF_UNION,codeview.LF_INTERFACE)

def audit(records):
    by={r.index:r for r in records};rows=[];holds=[]
    for rec in records:
        if rec.kind not in KINDS:continue
        row={'index':rec.index,'name':rec.name,'kind':hex(rec.kind),'size':rec.size,
             'forward':rec.forward,'alignment':None,'alignment_provenance':'not_encoded',
             'members':[],'bases':[],'enum_dependencies':[],'holds':[],
             'source_semantics_certified':False}
        if not rec.forward:
            fl=by.get(rec.field_list)
            if fl is None or fl.kind!=0x1203:
                row['holds'].append('missing_or_unsupported_fieldlist')
            else:
                fields,ok=codeview.parse_fieldlist(fl.payload)
                if not ok:row['holds'].append('unsupported_fieldlist_subrecord')
                for m in fields:
                    mrow={'kind':hex(m.kind),'name':m.name,'type_index':m.type_index,
                          'offset':m.offset,'offset_status':'encoded' if m.offset is not None else 'not_encoded'}
                    if m.kind==codeview.LF_NESTTYPE:
                        mrow['offset_status']='non_instance_declaration'
                        mrow['details']=m.details
                        row.setdefault('nested_declarations',[]).append(mrow)
                        if not m.type_index or (m.type_index>=0x1000 and m.type_index not in by):
                            row['holds'].append('dangling_nested_type_index')
                        continue
                    if m.details:mrow['details']=m.details
                    d=by.get(m.type_index)
                    if d and d.kind==0x1205:
                        if len(d.payload)>=6:
                            typ,bits,pos=struct.unpack_from('<IBB',d.payload)
                            mrow['bitfield']={'storage_type_index':typ,'length':bits,'position':pos}
                        else:row['holds'].append('malformed_bitfield')
                    if d and d.kind==codeview.LF_ENUM:
                        try:
                            e=enum_diagnostics.decode_enum_header(d)
                            row['enum_dependencies'].append({'field':m.name,'type_index':d.index,
                                'name':d.name,'unique_name':e['unique_name'],'underlying':e['underlying'],
                                'forward':d.forward})
                            if d.forward:row['holds'].append('forward_enum_by_value_dependency')
                        except Exception:row['holds'].append('malformed_enum_identity')
                    if m.type_index is not None and m.type_index>=0x1000 and d is None:
                        row['holds'].append('dangling_type_index')
                    if m.kind==codeview.LF_VFUNCTAB:
                        mrow['offset_status']='not_encoded_in_LF_VFUNCTAB'
                        row['holds'].append('polymorphic_geometry_not_encoded')
                    if m.kind in (codeview.LF_BCLASS,codeview.LF_VBCLASS,codeview.LF_IVBCLASS):
                        row['bases'].append(mrow)
                        if m.kind in (codeview.LF_VBCLASS,codeview.LF_IVBCLASS):
                            row['holds'].append('runtime_virtual_base_geometry')
                    row['members'].append(mrow)
        row['holds']=sorted(set(row['holds']))
        if row['holds']:holds.append({'index':rec.index,'name':rec.name,'reasons':row['holds']})
        rows.append(row)
    return {'schema':'workbench.layout_audit.v1','candidate_only':True,
            'type_count':len(rows),'types':sorted(rows,key=lambda x:x['index']),
            'holds':holds,'cannot_certify_from_codeview_alone':True}
