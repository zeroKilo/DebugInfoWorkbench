"""Experimental fresh MSF7 object-data profile, built in memory from source pins.

No existing PDB is modified. Old procedure/public offsets remain a stable prefix;
new public and data records are indexed together in freshly generated GSI/PSI.
"""
import hashlib
import struct
from . import fresh_data_metadata as dm, fresh_type_plan, fresh_ipi_plan, fresh_pdb_g3 as g3, gsi, codeview, editing
from .errors import PdbError


def build(document, pe_path, *, compiler=None):
    return _build(document, pe_path, compiler=compiler, scope_v2=False)


def build_scope_v2(document, pe_path, *, compiler=None):
    """Opt-in WBCR4 fresh x64 data writer; original module ownership may be unknown."""
    return _build(document, pe_path, compiler=compiler, scope_v2=True)


def _build(document, pe_path, *, compiler, scope_v2):
    plan,admitted_ipi=dm._preflight(document,pe_path,_scope_v2=scope_v2)
    return _build_admitted(document,pe_path,plan,admitted_ipi,compiler=compiler,scope_v2=scope_v2)


def _build_admitted(document,pe_path,plan,admitted_ipi,*,compiler,scope_v2,_abi_plan=None):
    # Private same-call continuation. Only the opt-in composite validates and supplies ABI assertions.
    base=plan['base']; pins=plan['pins']
    if _abi_plan is not None and (not scope_v2 or plan['ipi'] is None):
        dm.fail('ABI_COMPOSITION_REQUIRES_INDEXED_SCOPE_V2')
    if plan['ipi'] is not None:
        ipi=fresh_ipi_plan._build_admitted(plan['ipi'],pe_path,admitted_ipi,pins,hash_stream_index=12+len(base['modules']),static_members=True,_data_plan=plan,_abi_plan=_abi_plan)
        graph=ipi.graph
    else:
        ipi=None; graph=fresh_type_plan._build_admitted(base,pe_path,pins,_data_plan=plan)
    candidate=g3._assemble(base,pe_path,pins,graph,ipi_plan=ipi,compiler=compiler,parameter_plan=plan['param'],_data_plan=plan,_abi_plan=_abi_plan)
    streams=list(candidate.streams); report=dict(candidate.report)
    globals_blob=bytearray(streams[8]); public_rows=[]
    # Existing public offsets never move. Only collect them when an appended
    # public requires a new PSI; typed objects only affect GSI.
    if any(r['type'] is None for r in plan['rows'].values()):
        for off,end,kind in gsi._records(streams[8]):
            if kind==0x110e:
                _,offset,seg=struct.unpack_from('<IIH',streams[8],off+4)
                name=streams[8][off+14:end].split(b'\0',1)[0].decode('utf8')
                public_rows.append((off,name,seg,offset))
    crosswalk={}
    for ident,row in plan['rows'].items():
        addr=row['address']; segment=addr['segment']; offset=addr['offset']; name=row['name']; pos=len(globals_blob)
        tid=graph.report['data_type_indices'].get(ident)
        kind=(0x110e if tid is None else 0x110d if row['linkage']=='external' else 0x110c)
        globals_blob.extend(g3._symbol(kind,struct.pack('<IIH',tid or 0,offset,segment)+g3._cname(name)))
        if tid is None: public_rows.append((pos,name,segment,offset))
        crosswalk[ident]={**row,'record_kind':kind,'type_index':tid,'global_record_offset':pos}
    new_publics={k:{'global_record_offset':r['global_record_offset'],'name':r['name'],'flags':0,'segment':r['address']['segment'],'offset':r['address']['offset'],'function_id':None,'function_type_index':None} for k,r in crosswalk.items() if r['type_index'] is None}
    report['public_record_crosswalk']={**report['public_record_crosswalk'],**new_publics}
    report['public_only_count']+=len(new_publics)
    streams[8]=bytes(globals_blob)
    if any(r['type_index'] is not None for r in crosswalk.values()):
        streams[6]=gsi.rebuild(streams[8],allow_data=True)
    if new_publics:
        streams[7]=g3._public_psi(public_rows)
    if scope_v2 and not report['public_record_crosswalk']:
        # LLVM rejects the legacy empty PSI hash geometry. An absent PSI is
        # legal when there are no public records; keep the stream slot reserved
        # so all other stream indexes are unchanged. V1 remains byte-identical.
        dbi=bytearray(streams[3]); struct.pack_into('<H',dbi,16,0xffff)
        streams[3]=bytes(dbi); streams[7]=b''
        report['stream_roles']={**report['stream_roles'],'psi':None}
    roots=[r for r in crosswalk.values() if r['alias_of'] is None]
    report.update(data_schema=document['schema'],data_metadata_sha256=plan['digest'],data_crosswalk=crosswalk,
                  static_data_declarations=graph.report['static_data_declarations'],
                  data_counts={'unique_storage':len(roots),'typed_storage':sum(r['type_index'] is not None for r in roots),
                  'named_only_storage':sum(r['type_index'] is None for r in roots),
                  'unknown_extent_storage':sum(r['extent'] is None for r in roots),
                  'public_aliases':sum(r['alias_of'] is not None for r in crosswalk.values()),
                  'static_declarations':len(graph.report['static_data_declarations'])},
                  symbol_count=report['symbol_count']+len(new_publics),stream_sha256=[hashlib.sha256(s).hexdigest() for s in streams])
    report['unsupported_or_unverified'] = report['unsupported_or_unverified']+['TLS_HELD','ADDRESSLESS_CONSTANTS_HELD','FUNCTION_LOCAL_STATICS_HELD']
    verify(tuple(streams),report)
    return g3.Candidate(report,tuple(streams))


def _width(index, records, seen=None):
    # Read serialized type records, not the graph editor's cached widths.
    seen=set() if seen is None else seen
    if index in seen: dm.fail('READBACK_TYPE_CYCLE')
    seen.add(index)
    if index<0x1000:
        widths={v[0]:v[1] for v in editing.BUILTINS.values()}
        if index not in widths or widths[index]<=0: dm.fail('READBACK_SIMPLE_TYPE')
        return widths[index]
    r=records.get(index)
    if r is None: dm.fail('READBACK_TYPE_MISSING')
    if r.kind==0x1002:
        target,attr=struct.unpack_from('<II',r.payload)
        if target>=0x1000 and target not in records: dm.fail('READBACK_POINTEE_MISSING')
        if (attr>>13)&0x3f!=8: dm.fail('READBACK_POINTER_WIDTH')
        return 8
    if r.kind==0x1001: return _width(struct.unpack_from('<I',r.payload)[0],records,seen)
    if r.kind==0x1503:
        target=struct.unpack_from('<I',r.payload)[0]
        size,_=codeview.numeric_leaf(r.payload,8)
        if not size or size%_width(target,records,seen):dm.fail('READBACK_ARRAY_SIZE')
        return size
    if r.forward: dm.fail('READBACK_INCOMPLETE_TYPE')
    if r.kind==codeview.LF_ENUM: return _width(struct.unpack_from('<I',r.payload,4)[0],records,seen)
    if r.kind not in (codeview.LF_STRUCTURE,codeview.LF_CLASS,codeview.LF_UNION) or not r.size: dm.fail('READBACK_OBJECT_TYPE')
    return r.size


def verify(streams,report):
    """Read actual raw record framing, type widths, names, addresses and indexes.

    This is an internal verifier; external LLVM and compiler comparisons are
    separate qualification requirements.
    """
    from . import indexed_tpi, gsi_producer_audit, procedures
    from .types import TypeIndex
    records={r.index:r for r in codeview.parse_tpi(streams[2])['records']}
    if records: indexed_tpi.inspect(streams[2],streams[9])
    elif streams[2]!=g3._empty_ipi() or streams[9]: dm.fail('READBACK_EMPTY_TPI')
    raw=streams[8]; spans={s:(e,k) for s,e,k in gsi._records(raw)}
    gsi.decode(streams[6],raw,allow_data=True)
    # Independent hash implementation and name/padding decoder.
    indexed={off:(gsi_producer_audit._name(raw[off+4:end],10),kind) for off,(end,kind) in spans.items() if kind!=0x110e}
    gsi_producer_audit._inspect_gsi(streams[6],indexed,300000)
    # PSI address and name hash cover all S_PUB32 records, including old ones.
    public=[]
    for off,(end,kind) in spans.items():
        if kind==0x110e:
            _,a,s=struct.unpack_from('<IIH',raw,off+4); n=raw[off+14:end].split(b'\0',1)[0].decode('utf8');public.append((off,n,s,a))
    scope_v2=report['data_schema']==dm.SCHEMA_SCOPE_V2
    if scope_v2 and not public:
        if streams[7] or struct.unpack_from('<H',streams[3],16)[0]!=0xffff or report['stream_roles']['psi'] is not None:dm.fail('READBACK_ABSENT_PSI')
    elif streams[7]!=g3._public_psi(public) or (scope_v2 and (struct.unpack_from('<H',streams[3],16)[0]!=7 or report['stream_roles']['psi']!=7)):dm.fail('READBACK_PSI')
    typed=set(); used=set(); expected_locals={}
    sections=streams[10]
    if len(sections)%40:dm.fail('READBACK_SECTION_HEADERS')
    for ident,row in report['data_crosswalk'].items():
        off=row['global_record_offset']; expected=row['record_kind']; tid=row['type_index']; addr=row['address']
        if off in used:dm.fail('READBACK_DUPLICATE_RECORD')
        used.add(off)
        if off not in spans or spans[off][1]!=expected:dm.fail('READBACK_DATA_KIND')
        end,_=spans[off]
        if struct.unpack_from('<IIH',raw,off+4)!=(tid or 0,addr['offset'],addr['segment']) or raw[off+14:end].split(b'\0',1)[0]!=row['name'].encode():dm.fail('READBACK_DATA_IDENTITY')
        segment=addr['segment']; offset=addr['offset']
        if not 1<=segment<=len(sections)//40:dm.fail('READBACK_SECTION')
        vs,rva,rs=struct.unpack_from('<III',sections,(segment-1)*40+8)
        if rva+offset!=row['rva'] or offset+(row['extent'] or 1)>vs:dm.fail('READBACK_SECTION_RANGE')
        if report['data_schema']==dm.SCHEMA_SCOPE_V2:
            if row['linkage']=='unknown' and (tid is not None or row['module_id'] is not None or expected!=0x110e):dm.fail('READBACK_UNKNOWN_LINKAGE')
            if tid is not None and (row['linkage'] not in ('external','internal') or expected!=(0x110d if row['linkage']=='external' else 0x110c)):dm.fail('READBACK_LINKAGE_KIND')
            if row['module_id'] is not None and row['module_id'] not in report['stream_roles']['modules']:dm.fail('READBACK_DATA_MODULE')
        if tid is not None:
            typed.add(off)
            if expected==0x110c:expected_locals.setdefault(row['module_id'],[]).append((tid,offset,segment,row['name'].encode()))
            if _width(tid,records)!=row['extent']:dm.fail('READBACK_DATA_EXTENT')
        if row['alias_of'] is not None:
            root=report['data_crosswalk'][row['alias_of']]
            if root['storage_id']!=row['storage_id'] or root['address']!=row['address']:dm.fail('READBACK_ALIAS')
    if typed!={off for off,(_,k) in spans.items() if k in (0x110c,0x110d)}:dm.fail('READBACK_DATA_COVERAGE')
    for mid,streamid in report['stream_roles']['modules'].items():
        module=streams[streamid]; local=[]
        for start,end,kind in procedures._raw_spans(module[4:-4],1):
            if kind==0x110c:
                body=module[4+start+4:4+end]
                local.append((*struct.unpack_from('<IIH',body),gsi_producer_audit._name(body,10)))
        if sorted(local)!=sorted(expected_locals.get(mid,[])):dm.fail('READBACK_MODULE_DATA')
    if scope_v2: _verify_scope_contributions(streams,report)
    index=TypeIndex(records.values())
    for row in report['static_data_declarations'].values():
        owner=records[report['crosswalk'][row['owner_id']]['type_index']]; members,ok=index.members(owner, allow_nested=False)
        got=[m for m in members if m.kind==0x150e and m.name==row['name']]
        if not ok or len(got)!=1 or (got[0].type_index,got[0].attributes,got[0].offset)!=(row['type_index'],editing.native_access_bits(row['access']),None):dm.fail('READBACK_STATIC_DECLARATION')
        if _width(row['type_index'],records)!=row['extent']:dm.fail('READBACK_STATIC_EXTENT')
    return {'data_records':len(report['data_crosswalk']),'static_declarations':len(report['static_data_declarations'])}


def _verify_scope_contributions(streams,report):
    """Audit serialized DBI contributions against actual scoped data rows."""
    from collections import Counter
    dbi=streams[3]; modbytes,scbytes=struct.unpack_from('<II',dbi,24)
    end=64+modbytes; offset=end
    roles=report['stream_roles']['modules']; by_stream={v:k for k,v in roles.items()}
    module_ids=[]; pos=64
    while pos<end:
        if pos+64>end:dm.fail('READBACK_DBI_MODULE_GEOMETRY')
        stream=struct.unpack_from('<H',dbi,pos+34)[0]
        if stream not in by_stream or by_stream[stream] in module_ids:dm.fail('READBACK_DBI_MODULE_ROLE')
        module_ids.append(by_stream[stream])
        try:
            name_end=dbi.index(0,pos+64,end); object_end=dbi.index(0,name_end+1,end)
        except ValueError:dm.fail('READBACK_DBI_MODULE_GEOMETRY')
        pos=(object_end+4)&~3
    if pos!=end or set(module_ids)!=set(roles):dm.fail('READBACK_DBI_MODULE_COVERAGE')
    entries=[]
    if scbytes:
        if scbytes<4 or (scbytes-4)%28 or offset+scbytes>len(dbi) or struct.unpack_from('<I',dbi,offset)[0]!=0xf12eba2d:dm.fail('READBACK_DBI_CONTRIBUTION_GEOMETRY')
        for pos in range(offset+4,offset+scbytes,28):
            seg,pad,off,size,flags,mod,pad2,dc,rc=struct.unpack_from('<HHIIIHHII',dbi,pos)
            if mod>=len(module_ids):dm.fail('READBACK_DBI_CONTRIBUTION_MODULE')
            entries.append((module_ids[mod],seg,off,size))
    # Only contributions in admitted data regions are inspected here;
    # executable-section function contributions remain under G3 validation.
    roots=[r for r in report['data_crosswalk'].values() if r['alias_of'] is None]
    expected=Counter((r['module_id'],r['address']['segment'],r['address']['offset'],r['extent']) for r in roots if r['module_id'] is not None and r['extent'] is not None)
    actual=Counter()
    data_segments={r['address']['segment'] for r in roots}
    for entry in entries:
        if entry[1] in data_segments:actual[entry]+=1
    if actual!=expected:dm.fail('READBACK_DBI_DATA_CONTRIBUTIONS')


def verify_saved(path, report, pe_path):
    """Open the saved MSF, re-pin PE identity and audit independent PSI."""
    from .pdb import PDB
    from . import psi_producer_audit, fresh_metadata
    if fresh_metadata.pe_identity(pe_path)['sha256']!=report['pe_sha256']:dm.fail('READBACK_PE_PIN')
    with PDB(path) as pdb:
        streams=tuple(pdb.msf.read_stream(i) for i in range(len(report['stream_sha256'])))
        if [hashlib.sha256(s).hexdigest() for s in streams]!=report['stream_sha256']:dm.fail('READBACK_STREAM_HASH')
        result=verify(streams,report)
        if report['data_schema']==dm.SCHEMA_SCOPE_V2 and report['stream_roles']['psi'] is None:
            if pdb.dbi()['public_stream']!=0xffff:dm.fail('READBACK_ABSENT_PSI')
            result['psi']={'status':'absent_no_public_records','public_symbols':0}
        else:
            result['psi']=psi_producer_audit.inspect(pdb,max_symbols=300000,max_publics=300000)
        return result
