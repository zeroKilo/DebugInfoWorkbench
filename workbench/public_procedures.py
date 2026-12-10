"""Public-only procedure association, limited to existing unindexed line-free modules.

Requires exact S_PUB32 identity, caller-supplied module, code length, and three
external evidence references. Synthesizes only CodeView symbol scopes/indices;
never invents executable boundaries or semantic signature certification.
"""
import struct
from . import procedures,module_symbols,gsi
from .errors import PdbError

S_END=6


def _record(kind,body):
    full=struct.pack('<HH',len(body)+2,kind)+body
    if len(full)>65535:raise PdbError('CodeView symbol record too large')
    # The aligned symbol-stream flavor stores pad bytes inside the record.
    full+=b'\0'*((-len(full))%4)
    return struct.pack('<H',len(full)-2)+full[2:]

def _procedure_ranges(module_data,limit,*,allow_sentinel):
    if module_data[:4]!=b'\x04\0\0\0' or not 4<=limit<=len(module_data) or limit%4:
        raise PdbError('Unsupported module signature/symbol region')
    pos=4;ranges=[];scope_ends=[];record_kinds={}
    while pos<limit:
        if pos+4>limit:raise PdbError('Truncated module record')
        length,kind=struct.unpack_from('<HH',module_data,pos)
        if not length and not kind and allow_sentinel:
            # Some linker streams have one documented zero sentinel separating
            # compiler records from function procedures. It must be zero-filled.
            pos+=4;continue
        end=pos+length+2
        if length<2 or end>limit or end%4:
            raise PdbError('Invalid/unaligned module record framing')
        record_kinds[pos]=kind
        if kind in (procedures.S_GPROC32,procedures.S_LPROC32):
            if end-pos<40:raise PdbError('Truncated module procedure')
            plen=struct.unpack_from('<I',module_data,pos+16)[0]
            off=struct.unpack_from('<I',module_data,pos+32)[0]
            sec=struct.unpack_from('<H',module_data,pos+36)[0]
            scope_end=struct.unpack_from('<I',module_data,pos+8)[0]
            if not plen or not sec or off+plen>0x100000000 or scope_end<=pos or scope_end+4>limit or struct.unpack_from('<HH',module_data,scope_end)!=(2,S_END):
                raise PdbError('Invalid existing module procedure range/scope')
            ranges.append((sec,off,off+plen))
            scope_ends.append(scope_end)
        pos=end
    if any(record_kinds.get(end)!=S_END for end in scope_ends):
        raise PdbError('Procedure scope end is not a framed S_END')
    return ranges

def _split_line_free_module(module_data, symbol_bytes, c11=0, c13=0):
    """Return (signature-inclusive symbol region, preserved trailer, ranges).

    Modern DBI counts include the signature and exclude GlobalRefsSize.
    Only an empty global-reference substream is supported. Historical counts
    exclude the signature and have no trailer. Validate record boundaries and
    scopes before choosing either interpretation; never treat a modern trailer
    as a record. Nonzero global references and line data are held.
    """
    if c11 or c13 or len(module_data)!=4+symbol_bytes or symbol_bytes%4:
        raise PdbError('module_contains_line_or_extra_substreams')
    if symbol_bytes>=4:
        try:
            modern_ranges=_procedure_ranges(module_data,symbol_bytes,allow_sentinel=False)
        except PdbError:
            modern_ranges=None
        if modern_ranges is not None:
            if module_data[symbol_bytes:]!=b'\0'*4:
                raise PdbError('unsupported_nonzero_module_global_refs_trailer')
            return module_data[:symbol_bytes],module_data[symbol_bytes:],modern_ranges
        if module_data[symbol_bytes:]==b'\0'*4:
            raise PdbError('invalid_modern_module_symbol_region')
    ranges=_procedure_ranges(module_data,len(module_data),allow_sentinel=True)
    return module_data,b'',ranges

def existing_procedure_ranges(module_data,symbol_bytes):
    return _split_line_free_module(module_data,symbol_bytes)[2]

def _module_header_offset(dbi, index):
    if len(dbi)<64:raise PdbError('Missing DBI header')
    modbytes=struct.unpack_from('<I',dbi,24)[0]
    pos=64;end=64+modbytes
    for current in range(index+1):
        if pos+64>end:raise PdbError('Missing selected DBI module descriptor')
        head=pos
        for part in range(2):
            nul=dbi.find(b'\0',pos+64 if part==0 else cursor,end)
            if nul<0:raise PdbError('Invalid DBI module descriptor strings')
            cursor=nul+1
        pos=(cursor+3)&~3
        if pos>end or any(dbi[cursor:pos]):raise PdbError('Invalid module info alignment')
    return head

def prepare(pdb,identity,typ,length,module_index,evidence,cache=None):
    name,section,offset=identity
    if not isinstance(name,str) or not name or '\0' in name or type(section)!=int or not 0<section<=65535 or type(offset)!=int or not 0<=offset<=0xffffffff:
        return {'status':'unsupported','reason':'invalid_public_identity'}
    if type(length)!=int or not 0<length<=0xffffffff or offset+length>0x100000000:
        return {'status':'held_missing_evidence','reason':'missing_or_invalid_exact_procedure_range'}
    if type(module_index)!=int or module_index<0:
        return {'status':'held_missing_evidence','reason':'explicit_module_ownership_required'}
    if not isinstance(evidence,dict) or any(not isinstance(evidence.get(k),str) or not evidence[k].strip() for k in ('prototype','range','abi')):
        return {'status':'held_missing_evidence','reason':'prototype_range_abi_evidence_required'}
    try:
        if cache is None:cache={}
        if 'public_counts' not in cache:
            from collections import Counter
            cache['public_counts']=Counter((p.name,p.segment,p.offset) for p in pdb.publics())
        matches=cache['public_counts'][identity]
        if matches==0:return {'status':'held_missing_evidence','reason':'no_exact_public'}
        if matches>1:return {'status':'ambiguous','reason':'duplicate_exact_public_identity'}
        if 'all_refs' not in cache:cache['all_refs']=module_symbols.references(pdb,require_public=False)
        all_refs=cache['all_refs']
        if any((r.name,r.section,r.offset)==identity for r in all_refs):
            return {'status':'unsupported','reason':'existing_backing_procedure'}
        if any(r.section==section and offset<r.offset+r.length and r.offset<offset+length for r in all_refs):
            return {'status':'ambiguous','reason':'overlapping_existing_procedure_or_module_ownership'}
        if 'mods' not in cache:cache['mods']=module_symbols.modules(pdb)
        mods=cache['mods']
        if module_index>=len(mods):return {'status':'unsupported','reason':'module_index_out_of_range'}
        mod=mods[module_index]
        if mod.stream==0xffff:return {'status':'unsupported','reason':'module_has_no_symbol_stream'}
        raw=cache[('module',mod.stream)] if ('module',mod.stream) in cache else cache.setdefault(('module',mod.stream),pdb.msf.read_stream(mod.stream))
        dbi=cache['dbi'] if 'dbi' in cache else cache.setdefault('dbi',pdb.msf.read_stream(3))
        mpos=_module_header_offset(dbi,module_index)
        sym_count,c11,c13=struct.unpack_from('<III',dbi,mpos+36)
        if sym_count!=mod.symbol_bytes:return {'status':'unsupported','reason':'module_metadata_inconsistent'}
        key=('module_frame',mod.stream,sym_count,c11,c13)
        if key not in cache:cache[key]=_split_line_free_module(raw,sym_count,c11,c13)
        region,trailer,ranges=cache[key]
        if any(sec==section and offset<end and start<offset+length for sec,start,end in ranges):
            return {'status':'ambiguous','reason':'overlapping_module_procedure_range'}
        global_index=pdb.dbi()['global_stream'];symbol_index=pdb.dbi()['symbol_stream'];public_index=pdb.dbi()['public_stream']
        if min(global_index,symbol_index,public_index)<0 or 0xffff in (global_index,symbol_index,public_index):
            return {'status':'unsupported','reason':'missing_global_public_index'}
        psi=cache[('psi',public_index)] if ('psi',public_index) in cache else cache.setdefault(('psi',public_index),pdb.msf.read_stream(public_index))
        if psi is None or len(psi)<28+16:
            return {'status':'unsupported','reason':'unsupported_PSI_layout'}
        hashsize,addrmap,thunk_count,thunk_size,thunk_table,section_count,_=struct.unpack_from('<7I',psi)
        if (thunk_count or thunk_size or thunk_table or section_count or
                len(psi)!=28+hashsize+addrmap or addrmap!=sum(cache['public_counts'].values())*4 or
                struct.unpack_from('<II',psi,28)!=gsi.HEADER):
            return {'status':'unsupported','reason':'unsupported_PSI_layout'}
        original_globals=cache[('globals',symbol_index)] if ('globals',symbol_index) in cache else cache.setdefault(('globals',symbol_index),pdb.msf.read_stream(symbol_index))
        original_gsi=cache[('gsi',global_index)] if ('gsi',global_index) in cache else cache.setdefault(('gsi',global_index),pdb.msf.read_stream(global_index))
        if not cache.get('gsi_checked'):
            gsi.decode(original_gsi,original_globals)
            cache['gsi_checked']=True
        return {'status':'ready_to_link','module':mod,'module_metadata_offset':mpos,
                'module_data':raw,'module_region':region,'module_trailer':trailer,'dbi':dbi,'global_data':original_globals,
                'gsi_data':original_gsi,'global_stream':global_index,
                'symbol_stream':symbol_index,'public_stream':public_index}
    except PdbError as exc:
        return {'status':'unsupported','reason':str(exc)}

def build(existing,identity,typ,length,module_index):
    name,section,offset=identity
    rawname=name.encode('utf-8')+b'\0'
    oldmod=existing['module_data'];region=existing['module_region'];trailer=existing['module_trailer'];modoffset=len(region)
    if modoffset%4 or modoffset>0xffffffff:raise PdbError('Unaligned module symbol append')
    # parent=0, end=exact CodeView S_END symbol offset, next=0
    temp=_record(procedures.S_GPROC32,struct.pack('<6I',0,0,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname)
    scope_end=modoffset+len(temp)
    proc=_record(procedures.S_GPROC32,struct.pack('<6I',0,scope_end,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname)
    module_data=region+proc+_record(S_END,b'')+trailer
    dbi=bytearray(existing['dbi'])
    pos=existing['module_metadata_offset']+36
    old_len=struct.unpack_from('<I',dbi,pos)[0]
    struct.pack_into('<I',dbi,pos,old_len+len(proc)+4)
    # checksum 0, ref_offset points to exact procedure, raw imod is one-based
    reference=_record(module_symbols.S_PROCREF,struct.pack('<IIH',0,modoffset,module_symbols.encode_imod(module_index))+rawname)
    original=existing['global_data']
    new_global=original+reference
    index=gsi.rebuild(new_global)
    return {'module_stream':existing['module'].stream,'module_data':module_data,
            'dbi_data':bytes(dbi),'symbol_stream':existing['symbol_stream'],
            'global_data':new_global,'gsi_stream':existing['global_stream'],'gsi_data':index,
            'public_stream':existing['public_stream'], 'module_offset':modoffset,
            'reference_offset':len(original),'scope_end':scope_end,'type_index':typ,
            'identity':identity,'module_index':module_index,'module_metadata_offset':existing['module_metadata_offset'],'length':length,
            'appended_module_bytes':len(module_data)-len(oldmod),'appended_symbol_bytes':len(reference)}

def build_batch(existing, rows):
    """Build all module/global appends once, in canonical identity order.

    rows: sequence of (identity, type_index, length, module_index, prepared).
    The returned per-link offsets refer to the *final* candidate streams.
    """
    rows=sorted(rows,key=lambda r:(r[0][1],r[0][2],r[0][0],r[3]))
    dbi=bytearray(existing['dbi'])
    globals_data=bytearray(existing['global_data'])
    modules={}
    trailers={}
    updates=[]
    used_streams={}
    for identity,typ,length,imod,prepared in rows:
        name,section,offset=identity
        stream=prepared['module'].stream
        if stream in used_streams and used_streams[stream]!=imod:
            raise PdbError('Different module descriptors share one symbol stream')
        used_streams[stream]=imod
        if stream in (2,3,existing['global_stream'],existing['symbol_stream'],existing['public_stream']):
            raise PdbError('Conflicting module and global PDB streams')
        if stream not in modules:
            modules[stream]=bytearray(prepared['module_region'])
            trailers[stream]=prepared['module_trailer']
        mod=modules[stream]
        modoff=len(mod)
        if modoff>0xffffffff or modoff%4:
            raise PdbError('Module symbol offset overflow or alignment error')
        rawname=name.encode('utf-8')+b'\0'
        args=struct.pack('<6I',0,0,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname
        temp=_record(procedures.S_GPROC32,args)
        scope_end=modoff+len(temp)
        if scope_end>0xffffffff:raise PdbError('Module scope offset overflow')
        args=struct.pack('<6I',0,scope_end,0,length,0,length)+struct.pack('<IIHB',typ,offset,section,0)+rawname
        proc=_record(procedures.S_GPROC32,args)
        ending=_record(S_END,b'')
        mod.extend(proc);mod.extend(ending)
        mpos=prepared['module_metadata_offset']+36
        oldsize=struct.unpack_from('<I',dbi,mpos)[0]
        increment=len(proc)+len(ending)
        if oldsize+increment>0xffffffff:raise PdbError('DBI module symbol byte count overflow')
        struct.pack_into('<I',dbi,mpos,oldsize+increment)
        ref=_record(module_symbols.S_PROCREF,struct.pack('<IIH',0,modoff,module_symbols.encode_imod(imod))+rawname)
        refoff=len(globals_data)
        if refoff>0xffffffff or refoff+len(ref)>0xffffffff:
            raise PdbError('Global symbol stream offset overflow')
        globals_data.extend(ref)
        updates.append({'module_stream':stream,'module_offset':modoff,'reference_offset':refoff,
                        'scope_end':scope_end,'type_index':typ,'identity':identity,'module_index':imod,
                        'module_metadata_offset':prepared['module_metadata_offset'],'length':length,
                        'appended_module_bytes':increment,'appended_symbol_bytes':len(ref),
                        'symbol_stream':existing['symbol_stream'],'gsi_stream':existing['global_stream'],
                        'public_stream':existing['public_stream']})
    global_result=bytes(globals_data)
    index=gsi.rebuild(global_result)
    updated_streams={3:bytes(dbi),existing['symbol_stream']:global_result,existing['global_stream']:index}
    updated_streams.update({k:bytes(v)+trailers[k] for k,v in modules.items()})
    return updated_streams,updates
