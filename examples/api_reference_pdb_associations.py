"""Bounded procedure and public symbol transaction examples using disposable fixtures."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import json, re, struct, sys
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO))
from workbench import Context, pdb, msf, gsi, codeview, public_procedures, module_symbols, procedures
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.util import file_sha256

# Small canonical line-free fixtures adapted from the Workbench's historical
# synthetic transaction tests, not intended as general compiler PDB producers.

def create_pdb(path):
    def type_record(kind,payload):return struct.pack('<HH',len(payload)+2,kind)+payload
    fld=struct.pack('<H',codeview.LF_MEMBER)+struct.pack('<HIH',3,0x75,0)+b'Value\0'
    t0=type_record(0x1203,fld)
    s=struct.pack('<HHIII',1,0,0x1000,0,0)+struct.pack('<H',4)+b'Sample\0'
    t1=type_record(codeview.LF_STRUCTURE,s)
    tpi_header=bytearray(struct.pack('<5I',20040203,56,0x1000,0x1002,len(t0+t1))+bytes(36))
    struct.pack_into('<HH',tpi_header,20,0xffff,0xffff)
    tpi=bytes(tpi_header)+t0+t1
    pub=struct.pack('<IIH',0,0x123,1)+b'SampleSymbol\0'
    syms=type_record(codeview.S_PUB32,pub)
    dbi=bytearray(64)
    struct.pack_into('<iIIHHHHHH',dbi,0,-1,19990903,1,0xffff,0,0xffff,0,5,0)
    info=struct.pack('<III',20000404,123,1)+bytes(16)
    stream=[b'',info,tpi,bytes(dbi),bytes(tpi_header[:12])+struct.pack('<II',0x1000,0)+bytes(tpi_header[20:]),syms]
    msf.rebuild(stream,path)
    return path

def fixture(root):
    root=Path(root)
    src=create_pdb(root/'seed.pdb')
    with pdb.open(src) as p:
        streams=[p.msf.read_stream(i) for i in range(len(p.msf.streams))]
    # One fully described, line-free linker-style module with symbol-region signature.
    desc=bytearray(64)
    struct.pack_into('<H',desc,34,8)
    struct.pack_into('<I',desc,36,0)
    desc.extend(b'unit.obj\0unit.obj\0')
    desc.extend(b'\0'*((-len(desc))%4))
    dbi=bytearray(streams[3]);struct.pack_into('<I',dbi,24,len(desc))
    struct.pack_into('<H',dbi,12,6)
    struct.pack_into('<H',dbi,16,7)
    dbi.extend(desc);streams[3]=bytes(dbi)
    streams.extend([gsi.rebuild(streams[5]),b'',b'\x04\0\0\0'])
    # PSI header (28 bytes), consistent hash header, 1 public address-map entry.
    # Standalone test PSI has a minimal, properly framed hash table.
    empty_gsi=gsi.rebuild(streams[5])
    streams[7]=struct.pack('<7I',len(empty_gsi),4,0,0,0,0,0)+empty_gsi+struct.pack('<I',0)
    out=root/'fixture.pdb';msf.rebuild(streams,out)
    return out

def multi_fixture(folder,count=2,module_count=1):
    """Extend the known single-public fixture with additional publics and modules."""
    root=Path(folder)
    source=fixture(root)
    with pdb.open(source) as f:
        streams=[f.msf.read_stream(i) for i in range(len(f.msf.streams))]
    globals_buf=bytearray(streams[5]);
    for i in range(1,count):
        raw=struct.pack('<IIH',0,0x1000+i*0x40,1)+('Example%03d'%i).encode()+b'\0'
        globals_buf.extend(public_procedures._record(codeview.S_PUB32,raw))
    streams[5]=bytes(globals_buf)
    # PSI maps all publics, preserves original public bytes and stable 0-based locations.
    globhash=gsi.rebuild(streams[5])
    streams[7]=struct.pack('<7I',len(globhash),count*4,0,0,0,0,0)+globhash+struct.pack('<%dI'%count,*range(count))
    if module_count>1:
        dbi=bytearray(streams[3]);size=struct.unpack_from('<I',dbi,24)[0]
        desc=bytearray(dbi[64:64+size])
        for m in range(1,module_count):
            row=bytearray(desc)
            struct.pack_into('<H',row,34,len(streams))
            streams.append(b'\x04\0\0\0')
            dbi.extend(row)
        struct.pack_into('<I',dbi,24,size*module_count)
        streams[3]=bytes(dbi)
    out=root/'multi_seed.pdb';msf.rebuild(streams,out)
    return out

def direct_fixture(source, output):
    with pdb.open(source) as obj:
        sym=obj.dbi()['symbol_stream']
        prior=obj.msf.read_stream(sym)
    body=(
        struct.pack('<6I',0,0,0,16,0,16)+
        struct.pack('<IIHB',0,0x123,1,0)+b'Example::Method\0')
    rec=struct.pack('<HH',2+len(body),procedures.S_GPROC32)+body
    msf.clone_with_replacements(source,output,{sym:prior+rec})
    return output

METHODS = dict(direct='direct_procedure_type_patch', slot='producer_module_type_slot', slots='producer_module_slot_batch', public='public_symbol_append', batch='procedure_batch_association', member='heterogeneous_member_batch')

def fragments():
    text=(REPO/'doc/api/behavior/PDB.md').read_text()
    names=json.loads((REPO/'doc/api/behavior/pdb_association_examples.json').read_text())
    parts=re.split(r'^## `([^`]+)`\s*$',text,flags=re.M)
    for name,body in zip(parts[1::2],parts[2::2]):
        if name in names:
            snippets=re.findall(r'```python\n(.*?)\n```',body,re.S)
            assert len(snippets)==1,name
            yield name,snippets[0]

def reject(fn):
    try: fn()
    except PdbError: return
    raise AssertionError('Expected PdbError')

def main(check_snippets=None,witness_dir=None,run_fragments=True):
    original=REPO/'tests/fixtures/minimal_pe_pdb/minimal.pdb'; original_pin=file_sha256(original)
    with TemporaryDirectory() as temp, ExitStack() as stack:
        root=Path(temp)
        paths={tag:root/f'{tag}-source.pdb' for tag in METHODS}
        candidates={tag:root/f'{tag}-candidate.pdb' for tag in METHODS}
        args={}; checks={}; pins={}; dbs={}; reports={}
        ev=['Synthetic documentation signature, not original native ABI evidence']
        signature=dict(return_type='uint32',parameters=['uint8'])
        direct_fixture(original,paths['direct'])
        args['direct']=dict(name='Example::Method',section=1,offset=0x123,evidence=ev,**signature)
        with pdb.open(original) as db:
            refs=module_symbols.references(db,require_public=False)
            public_ids={(p.name,p.segment,p.offset) for p in db.publics()}
            target=next(r for r in refs if (r.name,r.section,r.offset) in public_ids)
            for tag,selected in [('slot',[target]),('slots',refs)]:
                replacement={}
                for ref in selected:
                    raw=replacement.setdefault(ref.module_stream,bytearray(db.msf.read_stream(ref.module_stream)))
                    struct.pack_into('<I',raw,ref.type_field_offset,0)
                msf.clone_with_replacements(original,paths[tag],{k:bytes(v) for k,v in replacement.items()})
            args['slot']=dict(name=target.name,section=target.section,offset=target.offset,evidence=ev,**signature)
            args['slots']=dict(associations=[dict(name=r.name,section=r.section,offset=r.offset,module_index=r.module_index,reference_offset=r.reference_offset,evidence=ev[0]) for r in refs],signature_evidence=ev,**signature)
        paths['public'].write_bytes(original.read_bytes())
        args['public']=dict(symbols=[dict(name='DocAddedPublic',segment=1,offset=64,flags=2)],producer_profile='SYNTHETIC_CANONICAL_PSI_V1',evidence='Synthetic fixture section slots and canonical PSI profile explicitly selected')
        canonical=root/'canonical';canonical.mkdir()
        base=multi_fixture(canonical,count=2,module_count=1)
        paths['batch'].write_bytes(base.read_bytes())
        evmap={k:'Synthetic fixture '+k for k in ('prototype','range','abi')}
        rows=[dict(name=name,section=1,offset=off,module_index=0,length=16,evidence=evmap) for name,off in [('SampleSymbol',0x123),('Example001',0x1040)]]
        args['batch']=dict(associations=rows,signature_evidence=ev,**signature)
        e=pdb.edit(base); owner=e.by_name['Sample'][0].index; forward=e.add_forward('DocForwardOwner',kind='class'); assert e.save(paths['member'])['passed']
        args['member']=dict(associations=[dict(row,owner_index=i,owner_name=n,this_const=const,return_type='uint32',parameters=['uint8'] if const else [],signature_evidence=ev) for row,i,n,const in zip(rows,[owner,forward],['Sample','DocForwardOwner'],[False,True])])
        for tag,method in METHODS.items():
            pins[tag]=file_sha256(paths[tag]);dbs[tag]=stack.enter_context(pdb.open(paths[tag]));reports[tag]=getattr(dbs[tag],'integrate_'+method)(candidates[tag],expected_source_sha256=pins[tag],**args[tag])
            r=reports[tag]
            if tag in ('direct','slot'):
                checks[tag]={k:args[tag][k] for k in ('name','section','offset')}; checks[tag]['type_index']=r['new_procedure_type_index']
            elif tag=='slots': checks[tag]=dict(associations=[{k:v for k,v in row.items() if k!='evidence'} for row in args[tag]['associations']],type_index=r['new_procedure_type_index'])
            elif tag=='public': checks[tag]=dict(symbols=args[tag]['symbols'],expected_source_sha256=pins[tag])
            elif tag=='batch': checks[tag]=dict(associations=[dict({k:v for k,v in row.items() if k!='evidence'},type_index=r['new_procedure_type_index']) for row in rows])
            else: checks[tag]=dict(associations=[dict(row,type_index=rec['type_index']) for row,rec in zip(args[tag]['associations'],r['types'])])
            diff=getattr(dbs[tag],'compare_candidate_'+method)(candidates[tag],**checks[tag]); assert diff['candidate_sha256']==file_sha256(candidates[tag]),tag
        # Single canonical association: use the existing Editor for one row.
        paths['single']=paths['batch']; dbs['single']=dbs['batch']; candidates['single']=root/'single-candidate.pdb'
        editor=pdb.edit(paths['batch']); single_type=editor.add_procedure_type('uint32',['uint8'],evidence=ev)
        row=rows[0]; editor.associate_public_procedure(row['name'],row['section'],row['offset'],single_type,length=row['length'],module_index=row['module_index'],evidence=row['evidence'])
        assert editor.save(candidates['single'])['passed']
        checks['single']=dict({k:v for k,v in row.items() if k!='evidence'},type_index=single_type)
        assert dbs['single'].compare_candidate_procedure_association(candidates['single'],**checks['single'])['candidate_sha256']==file_sha256(candidates['single'])
        rejected=root/'reject.pdb'
        reject(lambda:dbs['direct'].integrate_direct_procedure_type_patch(rejected,expected_source_sha256='0'*64,**args['direct']))
        reject(lambda:dbs['slots'].integrate_producer_module_slot_batch(rejected,expected_source_sha256=pins['slots'],**dict(args['slots'],associations=args['slots']['associations'][:1])))
        reject(lambda:dbs['public'].integrate_public_symbol_append(rejected,expected_source_sha256=pins['public'],**dict(args['public'],producer_profile='UNKNOWN')))
        reject(lambda:dbs['member'].integrate_heterogeneous_member_batch(rejected,expected_source_sha256=pins['member'],associations=[dict(args['member']['associations'][0],owner_name='WrongOwner')]))
        reject(lambda:dbs['slot'].compare_candidate_producer_module_type_slot(candidates['slot'],**dict(checks['slot'],type_index=0x1000)))
        assert not rejected.exists()
        all_paths=list(dict.fromkeys(paths.values()))+list(candidates.values())
        with Archive(bundle(root/'input.zip',all_paths)) as archive:
            ctx=Context(archive,root/'stage',root/'output',root/'cache'); values=dict(globals(),**locals())
            if run_fragments:
                if check_snippets is None:
                    fs=list(fragments());assert len(fs)==26
                    for name,snippet in fs: exec(compile(snippet,name,'exec'),dict(values))
                else: check_snippets(values)
                for tag in METHODS: assert file_sha256(root/f'{tag}-direct.pdb')==file_sha256(root/'output'/f'{tag}-task.pdb')==file_sha256(candidates[tag]),tag
        assert all(file_sha256(paths[k])==pins[k] for k in METHODS)
        if witness_dir is not None:
            target=Path(witness_dir);target.mkdir(parents=True,exist_ok=True)
            for p in all_paths:(target/p.name).write_bytes(p.read_bytes())
    assert file_sha256(original)==original_pin
    print('Bounded procedure and public association examples passed')

if __name__=='__main__':main()
