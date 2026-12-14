"""Saved native PDB projection, independent of historical fresh-generation builders."""
import struct
from workbench import codeview as cv, editing as enc, procedures as proc
from workbench import module_symbols, gsi
from workbench.pdb import PDB

def project(path):
    """Decode the saved logical records, using names instead of native indices.

    This is a bounded comparison for the authored fresh-generator leaves. Fail
    on unknown leaves, rather than silently treating them as equivalent.
    """
    with PDB(path) as pdb:
        tpi = {r.index:r for r in pdb.tpi()['records']}
        ipi = {r.index:r for r in pdb.ipi()['records']}
        def shape(i):
            if i < 0x1000:
                return ('primitive',i)
            r = tpi[i]
            b = r.payload
            if r.name is not None:
                return ('named',r.kind,r.name,r.forward)
            if r.kind in (enc.LF_POINTER,enc.LF_MODIFIER):
                target,attrs = struct.unpack_from('<II' if r.kind==enc.LF_POINTER else '<IH',b)
                return (r.kind,shape(target),attrs)
            if r.kind==enc.LF_ARRAY:
                target,key = struct.unpack_from('<II',b)
                return (r.kind,shape(target),shape(key),cv.numeric_leaf(b,8)[0])
            if r.kind==enc.LF_BITFIELD:
                target,width,pos = struct.unpack_from('<IBB',b)
                return (r.kind,shape(target),width,pos)
            if r.kind==proc.LF_ARGLIST:
                count, = struct.unpack_from('<I',b)
                return ('args',tuple(shape(a) for a in struct.unpack_from('<'+'I'*count,b,4)))
            if r.kind in (proc.LF_PROCEDURE,proc.LF_MFUNCTION):
                if r.kind==proc.LF_MFUNCTION:
                    ret,owner,receiver,cc,opts,count,args,adjust=struct.unpack('<IIIBBHIi',b)
                    parent=(shape(owner),shape(receiver),adjust)
                else:
                    ret,cc,opts,count,args=struct.unpack('<IBBHI',b)
                    parent=None
                arguments=shape(args)[1]
                assert len(arguments)==count
                return ('signature',shape(ret),arguments,cc,opts,parent)
            if r.kind==cv.LF_METHODLIST:
                return ('overloads',tuple(sorted((x['attributes'],shape(x['signature_index']),x['vftable_offset_bytes']) for x in cv.parse_methodlist(b))))
            raise AssertionError(f'Unsupported comparison leaf: {r.kind:#x}')

        def text(b):
            return b.split(b'\0',1)[0].decode('utf8')
        named=[]
        for r in tpi.values():
            if r.name is None:
                continue
            count,flags=struct.unpack_from('<HH',r.payload)
            if r.kind==cv.LF_ENUM:
                pos=12
                underlying=shape(struct.unpack_from('<I',r.payload,4)[0])
            else:
                _,pos=cv.numeric_leaf(r.payload,8 if r.kind==cv.LF_UNION else 16)
                underlying=None
            unique=text(r.payload[pos+len(r.name.encode('utf8'))+1:]) if flags&0x200 else None
            members=[]
            if r.field_list:
                rows,complete=cv.parse_fieldlist(tpi[r.field_list].payload)
                assert complete
                for m in rows:
                    members.append((m.kind,m.name,m.offset,m.attributes,shape(m.type_index) if m.type_index is not None else None,m.details))
            named.append((r.kind,r.name,r.forward,r.size,count,flags,underlying,unique,sorted(members,key=repr)))
        mods=module_symbols.modules(pdb)
        functions=[]
        for r in module_symbols.references(pdb):
            raw=pdb.msf.read_stream(r.module_stream)
            start=r.module_offset
            locals_start=start+struct.unpack_from('<H',raw,start)[0]+2
            locals_rows=[]
            for a,b,k in proc._raw_spans(raw[locals_start:r.record_end],1):
                local=raw[locals_start+a+4:locals_start+b]
                assert k==0x113e
                tid,flags=struct.unpack_from('<IH',local)
                locals_rows.append((text(local[6:]),shape(tid),flags))
            functions.append((r.name,mods[r.module_index].name,r.section,r.offset,r.length,r.record_kind,shape(r.type_index),locals_rows))
        def item_parent(i):
            if i==0:
                return None
            s=ipi[i]
            assert s.kind==0x1605
            return (item_parent(struct.unpack_from('<I',s.payload)[0]),text(s.payload[4:]))
        items=[]
        for r in ipi.values():
            if r.kind==0x1605:
                items.append(('scope',item_parent(r.index)))
            else:
                assert r.kind in (0x1601,0x1602)
                parent,sig=struct.unpack_from('<II',r.payload)
                items.append((r.kind,text(r.payload[8:]),item_parent(parent) if r.kind==0x1601 else shape(parent),shape(sig)))
        symbols=pdb.msf.read_stream(pdb.dbi()['symbol_stream'])
        data=[]
        for a,b,k in proc._raw_spans(symbols,1):
            if k in (0x110c,0x110d):
                tid,off,seg=struct.unpack_from('<IIH',symbols,a+4)
                data.append((k,text(symbols[a+14:b]),seg,off,shape(tid)))
            else:
                assert k in (0x110e,0x1125)
        module_data=[]; compiler=[]
        for m in mods:
            raw=pdb.msf.read_stream(m.stream)
            # Both legacy and current module byte counts equal len(raw)-4;
            # only a modern stream carries a zero global-reference trailer.
            end=len(raw)-4 if raw.endswith(bytes(4)) else len(raw)
            for a,b,k in proc._raw_spans(raw[4:end],1):
                body=raw[a+8:b+4]
                if k==0x110c:
                    tid,off,seg=struct.unpack_from('<IIH',body)
                    module_data.append((m.name,text(body[10:]),seg,off,shape(tid)))
                if k==0x113c:
                    compiler.append((m.name,body.hex()))
        dbi=pdb.msf.read_stream(3)
        mod_bytes,contrib_bytes=struct.unpack_from('<II',dbi,24)
        contribs=dbi[64+mod_bytes:64+mod_bytes+contrib_bytes]
        if contribs:
            assert struct.unpack_from('<I',contribs)[0]==0xf12eba2d
        contributions=[(seg,off,length,flags,mods[ordinal].name) for seg,_,off,length,flags,ordinal,_,_,_ in struct.iter_unpack('<HHIIIHHII',contribs[4:])]
        return {'identity':tuple(pdb.info()[k] for k in ('guid_bytes','age')),
                'machine':struct.unpack_from('<H',dbi,58)[0],
                'sections':pdb.msf.read_stream(10).hex(),
                'types':sorted(named,key=repr),'functions':sorted(functions,key=repr),
                'publics':sorted((r.name,r.segment,r.offset,r.flags) for r in pdb.publics()),
                'items':sorted(items,key=repr),'data':sorted(data,key=repr),
                'module_data':sorted(module_data,key=repr),'compiler':sorted(compiler),
                'modules':sorted((m.name,m.object_name) for m in mods),
                'contributions':sorted(contributions),
                'gsi_count':gsi.decode(pdb.msf.read_stream(pdb.dbi()['global_stream']),symbols,allow_data=True)['entries']}
