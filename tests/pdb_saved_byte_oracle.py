"""Unified base independent *saved-byte* structural check, no Workbench imports.

This does not certify DIA/IDA compatibility or replace an external Microsoft
PDB conformance test. It operates solely on the emitted PDB and input PE.
"""
import hashlib
from pathlib import Path
import struct


class OracleError(ValueError): pass


def need(ok, message):
    if not ok: raise OracleError(message)

def u32(data, pos):return struct.unpack_from('<I',data,pos)[0]

def hash_name(name):
    val=0
    for i in range(0,len(name)//4*4,4):val^=int.from_bytes(name[i:i+4],'little')
    tail=name[len(name)//4*4:]
    if len(tail)>=2:val^=int.from_bytes(tail[:2],'little')
    if len(tail)%2:val^=tail[-1]
    val|=0x20202020;val^=val>>11
    return (val^(val>>16))&0xffffffff

def raw_sections_from_pe(path):
    data=Path(path).read_bytes()
    need(len(data)>=64 and data[:2]==b'MZ','PE signature')
    pe=u32(data,0x3c)
    need(pe+24<=len(data) and data[pe:pe+4]==b'PE\0\0','PE header')
    machine,n,_,_,_,opt,flags=struct.unpack_from('<HHIIIHH',data,pe+4)
    need(machine==0x8664 and 0<n<=128,'x64 section count')
    pos=pe+24+opt
    need(pe+24+64<=len(data),'PE optional-header bounds')
    headers_size=u32(data,pe+24+60)
    need(pos<=headers_size and 40*n<=headers_size-pos and
         40*n<=len(data)-pos,'PE section-table bounds')
    return [data[pos+40*i:pos+40*(i+1)] for i in range(n)]

def sections_from_pe(path):
    """Retain the historical six-field interface for semantic readback."""
    rows=[]
    for raw in raw_sections_from_pe(path):
        name, vsize, rva, rawsize, offset, _, _, _, _, bits = \
            struct.unpack('<8sIIIIIIHHI', raw)
        rows.append((name, vsize, rva, rawsize, offset, bits))
    return rows

def debug_identity_from_pe(path, sections):
    data=Path(path).read_bytes()
    header=u32(data,0x3c)
    optional=header+24
    need(struct.unpack_from('<H',data,optional)[0]==0x20b,'PE32+ option')
    directory=optional+112+6*8
    rva,size=struct.unpack_from('<II',data,directory)
    need(0<size<=28*64 and size%28==0,'PE CodeView directory')
    def physical(loc,n):
        for _,_,base,rawlen,offset,_ in sections:
            if base<=loc and loc+n<=base+rawlen:
                return offset+loc-base
        raise OracleError('PE RVA not mapped')
    at=physical(rva,size)
    identities=[]
    for pos in range(at,at+size,28):
        _,_,_,_,kind,n,cv_rva,ptr=struct.unpack_from('<IIHHIIII',data,pos)
        if kind!=2:continue
        need(25<=n<=8192 and physical(cv_rva,n)==ptr,'PE RSDS debug location')
        raw=data[ptr:ptr+n]
        need(raw[:4]==b'RSDS' and raw[24:].endswith(b'\0'),'PE RSDS signature')
        identities.append((raw[4:20],u32(raw,20),raw[24:-1]))
    need(identities and all(r==identities[0] for r in identities),'PE RSDS identity')
    return identities[0]

def msf_raw(path):
    data=Path(path).read_bytes()
    need(data[:32]==b'Microsoft C/C++ MSF 7.00\r\n\x1aDS\0\0\0','MSF signature')
    block,free_map,count,dirlen,_,mapblk=struct.unpack_from('<6I',data,32)
    need(block==4096 and 0<count<65536 and len(data)==count*block,'MSF geometry')
    dpages=(dirlen+block-1)//block
    need(dpages>0 and mapblk<count and dpages*4<=block,'MSF directory map')
    pages=struct.unpack_from('<%dI'%dpages,data,mapblk*block)
    need(all(3<=x<count for x in pages),'MSF directory page IDs')
    directory=b''.join(data[p*block:(p+1)*block] for p in pages)[:dirlen]
    stream_count=u32(directory,0)
    need(11<=stream_count<512 and len(directory)>=4+stream_count*4,'stream directory')
    lengths=struct.unpack_from('<%dI'%stream_count,directory,4)
    start=4+4*stream_count;streams=[];owned={0,mapblk,*pages}
    for i,length in enumerate(lengths):
        if length==0xffffffff:streams.append(None);continue
        needed=(length+block-1)//block
        need(start+needed*4<=len(directory),'directory truncated')
        parts=struct.unpack_from('<%dI'%needed,directory,start) if needed else ()
        start+=needed*4
        need(all(3<=x<count and x not in owned for x in parts),'overlap/out of range')
        owned.update(parts)
        streams.append(b''.join(data[p*block:(p+1)*block] for p in parts)[:length])
    need(start==len(directory),'directory tail')
    return streams

def symbol_spans(blob):
    pos=0;rows=[]
    while pos<len(blob):
        need(pos+4<=len(blob),'symbol frame truncation')
        n,kind=struct.unpack_from('<HH',blob,pos)
        need(n>=2 and (n+2)%4==0 and pos+n+2<=len(blob),'symbol record size/alignment')
        rows.append((pos,kind,blob[pos+4:pos+n+2]));pos+=n+2
    return rows

def parse_hash_index(blob, symbols, *, public=False):
    need(len(blob)>=532,'symbol index too small')
    sig,ver,size,hashsize=struct.unpack_from('<4I',blob,0)
    need((sig,ver)==(0xffffffff,0xf12f091a),'symbol hash signature')
    need(size%8==0 and hashsize>=516 and hashsize%4==0
         and len(blob)==16+size+hashsize,'symbol hash shape')
    bitmap=struct.unpack_from('<129I',blob,16+size)
    filled=[i for i in range(4096) if bitmap[i//32] & (1<<(i%32))]
    starts=struct.unpack_from('<%dI'%((hashsize-516)//4),blob,16+size+516)
    need(len(starts)==len(filled),'symbol hash bucket count')
    boundaries=[x//12 for x in starts]+[size//8]
    if filled:need(boundaries[0]==0,'hash bucket starts')
    need(all(a<b for a,b in zip(boundaries,boundaries[1:])),'hash bucket order')
    seen=set()
    for bucket,lo,hi in zip(filled,boundaries,boundaries[1:]):
        for ri in range(lo,hi):
            offset,ref=struct.unpack_from('<II',blob,16+8*ri)
            need(ref==1 and offset>0 and offset-1 in symbols and offset not in seen,'hash target')
            need(hash_name(symbols[offset-1])%4096==bucket,'hash name bucket')
            seen.add(offset)
    need(seen=={p+1 for p in symbols},'index must cover records')
    return len(seen)

def detached_identity_from_pe(path, identity):
    """Read-only detached identity witness; not an automatic PE/PDB match.

    This independent validator never opens the Workbench metadata parser. It
    requires *no* debug directory in this narrow initial test profile and
    compares the PDB Info identity to caller-provided pinned facts.
    """
    data=Path(path).read_bytes()
    pe=u32(data,0x3c)
    optional=pe+24
    need(len(data)>=optional+112+56 and
         struct.unpack_from('<H',data,optional)[0]==0x20b,
         'detached PE optional header')
    rva,size=struct.unpack_from('<II',data,optional+112+6*8)
    need(rva==0 and size==0,'detached PE must lack debug directory')
    need(isinstance(identity,dict) and
         set(identity)=={'guid_bytes','age','path'},
         'detached identity schema')
    try:
        guid=bytes.fromhex(identity['guid_bytes'])
    except (KeyError,ValueError,TypeError):
        raise OracleError('detached identity GUID format')
    need(len(guid)==16 and guid!=bytes(16) and
         type(identity['age']) is int and 0<identity['age']<=0xffffffff and
         type(identity['path']) is str and bool(identity['path']),
         'detached identity fields')
    return guid,identity['age']

def check(path, pe_path, *, detached_identity=None):
    streams=msf_raw(path)
    need(all(streams[i] is not None for i in (1,2,3,4,6,7,8,9,10)),'missing required streams')
    pe=sections_from_pe(pe_path)
    info=streams[1]
    need(len(info)>=48 and u32(info,0)==20000404,'Info version')
    guid=info[12:28];age=u32(info,8)
    need(u32(info,4)==u32(guid,0) and age>0,'Info identity')
    if detached_identity is None:
        expected_guid,expected_age,_=debug_identity_from_pe(pe_path,pe)
        need((guid,age)==(expected_guid,expected_age),'PDB/PE RSDS mismatch')
    else:
        expected_guid,expected_age=detached_identity_from_pe(pe_path,detached_identity)
        need((guid,age)==(expected_guid,expected_age),'detached Info identity mismatch')
    # Independently parse the Info stream's named-stream hash map.
    strings_len=u32(info,28)
    need(0<strings_len<=1024 and len(info)>=32+strings_len+20,'Info names bounds')
    names_raw=info[32:32+strings_len]
    ptr=32+strings_len
    count,capacity,present_words=struct.unpack_from('<3I',info,ptr);ptr+=12
    need((count,capacity,present_words)==(1,4,1),'Info name-map shape')
    mask=u32(info,ptr);ptr+=4
    deleted_words=u32(info,ptr);ptr+=4
    need(mask==2 and deleted_words==0,'Info name-map bitmap')
    offset,nsid=struct.unpack_from('<II',info,ptr);ptr+=8
    # Legacy experimental G3 samples omitted a feature code. Preserve
    # readback of their historical bytes while accepting the canonical VC140
    # suffix in newly generated IPI-bearing PDBs. External release acceptance
    # separately REQUIRES VC140 and an independent type-reader import.
    tail=info[ptr:]
    need(tail in (b'', struct.pack('<I', 20140508)), 'Info feature signature')
    need(offset==0 and names_raw==b'/names\0' and
         11<=nsid<len(streams),'Info /names link')
    names=streams[nsid]
    need(names is not None and len(names)>=25 and u32(names,0)==0xeffeeffe and
         u32(names,4)==1 and u32(names,8)==1 and names[12]==0 and
         struct.unpack_from('<3I',names,13)==(1,0,0),'empty /names stream')
    tpi=streams[2]
    need(len(tpi)>=56 and u32(tpi,0)==20040203 and u32(tpi,4)==56,'TPI version')
    first,end,nbytes=struct.unpack_from('<3I',tpi,8)
    need(first==0x1000 and end>first and nbytes==len(tpi)-56,'TPI extents')
    hash_sid=struct.unpack_from('<H',tpi,20)[0]
    need(hash_sid==9 and hash_sid<len(streams),'TPI hash SID')
    key,buckets=struct.unpack_from('<2I',tpi,24)
    h0,hl,io,il,adj,al=struct.unpack_from('<6i',tpi,32)
    need(key==4 and 4096<=buckets<=0x40000 and h0==0 and hl==4*(end-first)
          and io==hl and il%8==0 and adj==hl and al==0,'TPI hash layout')
    hashes=streams[hash_sid]
    need(len(hashes)==hl+il and all(x<buckets for (x,) in struct.iter_unpack('<I',hashes[:hl])),
         'TPI hash stream')
    record_offsets={};pos=56
    for tid in range(first,end):
        need(pos+4<=len(tpi),'TPI type bounds')
        n,kind=struct.unpack_from('<HH',tpi,pos)
        need(n>=2 and not (n+2)%4 and pos+n+2<=len(tpi),'TPI type frame')
        record_offsets[tid]=pos-56;pos+=n+2
    need(pos==len(tpi),'TPI record tail')
    idxrows=list(struct.iter_unpack('<II',hashes[io:io+il]))
    need(idxrows and idxrows[0]==(first,0),'TPI sparse index start')
    need(all(tid in record_offsets and record_offsets[tid]==off for tid,off in idxrows),
         'TPI sparse index points to exact record start')
    need(u32(streams[4],0)==20040203 and u32(streams[4],8)==0x1000
         and u32(streams[4],12)==0x1000 and struct.unpack_from('<H',streams[4],20)[0]==0xffff,
         'empty IPI profile')
    dbi=streams[3]
    need(len(dbi)>=64 and struct.unpack_from('<i',dbi)[0]==-1 and u32(dbi,4)==19990903
         and u32(dbi,8)==age,'DBI header and age')
    gsi,pub,glob=struct.unpack_from('<HHH',dbi,12)[0],struct.unpack_from('<H',dbi,16)[0],struct.unpack_from('<H',dbi,20)[0]
    need((gsi,pub,glob)==(6,7,8),'DBI stream roles')
    lengths=[u32(dbi,k) for k in (24,28,32,36,40,48,52)]
    need(64+sum(lengths)==len(dbi),'DBI substreams')
    modlen,contriblen,sectionlen,source,typemap,optlen,ec=lengths
    need(source>=4 and typemap==0 and ec==len(names) and optlen==22,'DBI restricted profile')
    ec_at=64+modlen+contriblen+sectionlen+source
    need(dbi[ec_at:ec_at+ec]==names,'DBI EC names')
    secmap=dbi[64+modlen+contriblen:64+modlen+contriblen+sectionlen]
    need(len(secmap)==4+len(pe)*20 and struct.unpack_from('<H',secmap)[0]==len(pe),'DBI section map')
    modinfo=dbi[64:64+modlen]
    modules=[];mp=0
    while mp<len(modinfo):
        need(mp+64<=len(modinfo),'module-info bounds')
        sid=struct.unpack_from('<H',modinfo,mp+34)[0]
        symbols_size=u32(modinfo,mp+36)
        end1=modinfo.find(b'\0',mp+64)
        end2=modinfo.find(b'\0',end1+1)
        need(end1>mp+64 and end2>end1 and sid<len(streams),'module names/stream')
        name=modinfo[mp+64:end1]
        need(name==modinfo[end1+1:end2],'module object name')
        need(streams[sid][:4]==struct.pack('<I',4) and symbols_size>=4 and symbols_size+4==len(streams[sid]) and streams[sid][symbols_size:]==bytes(4),
             'modern module stream symbols and trailer')
        rows=symbol_spans(streams[sid][4:symbols_size])
        modules.append({'id':sid,'name':name,'symbols':rows})
        mp=(end2+4)&~3
    need(mp==len(modinfo),'module stream range')
    # FileInfo must enumerate every module, even if the metadata includes no
    # source paths. Its absence is rejected by the independent LLVM consumer.
    file_at=64+modlen+contriblen+sectionlen
    fi=dbi[file_at:file_at+source]
    need(len(fi)>=4,'DBI FileInfo too short')
    nmod,nfiles=struct.unpack_from('<HH',fi)
    need(nmod==len(modules),'DBI FileInfo module count mismatch')
    need(nfiles==0 and len(fi)==4+4*nmod,'DBI FileInfo unsupported source profile')
    ids=struct.unpack_from('<%dH'%nmod,fi,4) if nmod else ()
    counts=struct.unpack_from('<%dH'%nmod,fi,4+2*nmod) if nmod else ()
    need(ids==tuple(range(nmod)) and all(x==0 for x in counts),
         'DBI FileInfo module index/count mismatch')
    # DBI SectionContrib indexes are zero-based. S_PROCREF indexes above use
    # a different, one-based convention. Verify both independently.
    contrib=dbi[64+modlen:64+modlen+contriblen]
    if contrib:
        need(len(contrib)>=4 and (len(contrib)-4)%28==0 and
             u32(contrib,0)==0xf12eba2d,'DBI SectionContrib header')
        for off in range(4,len(contrib),28):
            sec,pad,start,length,flags,imod,unused,crc1,crc2=struct.unpack_from(
                '<HHIIIHHII',contrib,off)
            need(pad==0 and unused==0 and crc1==0 and crc2==0 and
                 1<=sec<=len(pe) and 0<=imod<len(modules),
                 'DBI SectionContrib module index')
            need(start+length<=max(pe[sec-1][1],pe[sec-1][3]),
                 'DBI SectionContrib section bounds')
    # Independently walk global symbol types and hash lookup offsets.
    raw=streams[8];rows=symbol_spans(raw)
    publics={};proc_refs={};pubaddrs=[]
    for pos,kind,body in rows:
        if kind==0x110e:
            need(len(body)>=11,'short public')
            addr,seg=struct.unpack_from('<IH',body,4)
            name=body[10:].split(b'\0',1)[0]
            need(name and 1<=seg<=len(pe),'public section')
            publics[pos]=name;pubaddrs.append((seg,addr,pos))
        elif kind==0x1125:
            need(len(body)>=11,'short proc ref')
            target,imod=struct.unpack_from('<IH',body,4)
            name=body[10:].split(b'\0',1)[0]
            need(1<=imod<=len(modules),'proc ref module')
            mod=modules[imod-1]
            matches=[(off,rec) for off,k,rec in mod['symbols'] if k==0x1110 and off+4==target]
            need(len(matches)==1,'proc ref target record')
            _,rec=matches[0]
            typename=rec[35:].split(b'\0',1)[0]
            need(typename==name,'proc ref name')
            ti=u32(rec,24)
            need(first<=ti<end,'proc type ID')
            proc_refs[pos]=name
        else:raise OracleError('unsupported global symbol kind')
    need(parse_hash_index(streams[6],proc_refs)==len(proc_refs),'GSI index')
    psi=streams[7]
    need(len(psi)>=28,'PSI size')
    hlen,alen,*other=struct.unpack_from('<7I',psi)
    need(not any(other) and alen==4*len(publics) and 28+hlen+alen==len(psi),
         'PSI geometry')
    need(parse_hash_index(psi[28:28+hlen],publics)==len(publics),'PSI names')
    offsets=[x[0] for x in struct.iter_unpack('<I',psi[28+hlen:])]
    need(offsets==[p for _,_,p in sorted(pubaddrs)],'PSI address order')
    headers=streams[10]
    need(len(headers)==40*len(pe),'section header table size')
    raw_sections=raw_sections_from_pe(pe_path)
    need(len(raw_sections)==len(pe),'PE section count mismatch')
    for i, sec in enumerate(raw_sections):
        need(headers[40*i:40*(i+1)]==sec,'PE section headers differ')
    return {'status':'UNIFIED_BASE_INDEPENDENT_SAVED_BYTE_STRUCTURAL_PASS',
        'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        'stream_count':len(streams),'type_records':end-first,
        'module_count':len(modules),'publics':len(publics),
        'procedure_refs':len(proc_refs),'pe_section_count':len(pe),
        'external_import_verified':False}
