"""Independent saved binary checker for Pass08 mixed fixture demonstration.

No writer, leaf composer, indexed hash writer or transaction imports.
Reads physical MSF and raw CodeView records afresh. Producer-specific PSI
geometry is checked by an independent preexisting GSI/PSI raw reader.
"""
import struct
from pathlib import Path
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.util import file_sha256
from workbench.generic_leaf_oracle import (read_fieldlist,read_udt,read_public,
    compare_indexed_append)
from workbench.gsi_producer_audit import _inspect_gsi
from workbench import procedures


def _need(value,code):
    if not value:raise PdbError('GENERIC_MIXED_ORACLE_'+code)

def _frames(raw):
    _need(type(raw) is bytes and len(raw)>=56,'TPI_MISSING')
    first,last,span=struct.unpack_from('<III',raw,8)
    start=struct.unpack_from('<I',raw,4)[0]
    _need(first==0x1000 and start+span==len(raw),'TPI_HEADER')
    frames=[];pos=start
    while pos<len(raw):
        _need(pos+4<=len(raw),'TPI_TRUNCATED')
        size=struct.unpack_from('<H',raw,pos)[0]+2
        _need(size>=4 and size%4==0 and pos+size<=len(raw),'TPI_FRAMING')
        frames.append(raw[pos:pos+size]);pos+=size
    _need(len(frames)==last-first,'TPI_COUNT')
    return frames,last

def verify_saved_candidate(source,candidate,*,expected_source_sha256,symbol,type_names):
    _need(file_sha256(source)==expected_source_sha256,'STALE_SOURCE')
    _need(Path(source).resolve()!=Path(candidate).resolve(),'SAME_FILE')
    _need(type(symbol) is dict and set(symbol)=={'name','segment','offset','flags'},'SYMBOL_SCHEMA')
    _need(type(type_names) is list and type_names==['GW08Root','GW08Middle','GW08Final'],'TYPE_SCHEMA')
    candidate_digest=file_sha256(candidate)
    with PDB(source) as left,PDB(candidate) as right:
        _need(len(left.msf.streams)==len(right.msf.streams),'STREAM_COUNT')
        _need(left.dbi()==right.dbi(),'DBI_CHANGED')
        dbi=left.dbi();sid=dbi['symbol_stream'];psi=dbi['public_stream'];gsi=dbi['global_stream']
        oldtpi=left.msf.read_stream(2);newtpi=right.msf.read_stream(2)
        old_hashsid=struct.unpack_from('<H',oldtpi,20)[0]
        _need(old_hashsid==struct.unpack_from('<H',newtpi,20)[0],'HASH_INDEX_CHANGED')
        changed=[i for i in range(len(left.msf.streams))
                 if left.msf.read_stream(i)!=right.msf.read_stream(i)]
        _need(changed==[2,psi,sid,old_hashsid] or changed==sorted([2,psi,sid,old_hashsid]),
              'UNEXPECTED_STREAM_CHANGES')
        _need(gsi not in changed and left.msf.read_stream(gsi)==right.msf.read_stream(gsi),
              'GSI_CHANGED')
        origframes,old_end=_frames(oldtpi);newframes,new_end=_frames(newtpi)
        _need(new_end==old_end+6 and newframes[:len(origframes)]==origframes,
              'HISTORICAL_TYPE_RECORD_CHANGED')
        indexproof=compare_indexed_append(oldtpi,left.msf.read_stream(old_hashsid),
                newtpi,right.msf.read_stream(old_hashsid),expected_records=6)
        newly=newframes[len(origframes):]
        root_fields=read_fieldlist(newly[0]);root=read_udt(newly[1])
        mid_fields=read_fieldlist(newly[2]);middle=read_udt(newly[3])
        end_fields=read_fieldlist(newly[4]);final=read_udt(newly[5])
        _need([root['name'],middle['name'],final['name']]==type_names,'TYPE_NAMES')
        _need([root['size'],middle['size'],final['size']]==[4,8,12], 'NATIVE_SIZE')
        _need([root['count'],middle['count'],final['count']]==[1,2,2], 'FIELD_COUNTS')
        _need(all(row['kind']=='class' for row in (root,middle,final)),'CLASS_KIND')
        _need([root['fieldlist_index'],middle['fieldlist_index'],final['fieldlist_index']]
              ==[old_end,old_end+2,old_end+4], 'FIELDLIST_INDICES')
        _need(root_fields==[{'kind':'member','type_index':0x75,'offset':0,
                             'access':1,'name':'root_value'}], 'ROOT_FIELDS')
        _need(mid_fields==[{'kind':'base','type_index':old_end+1,'offset':0,'access':2},
                           {'kind':'member','type_index':0x75,'offset':4,'access':1,
                            'name':'middle_value'}], 'MIDDLE_FIELDS')
        _need(end_fields==[{'kind':'base','type_index':old_end+3,'offset':0,'access':3},
                           {'kind':'member','type_index':old_end+1,'offset':8,'access':3,
                            'name':'by_value_root'}], 'FINAL_FIELDS')
        # Entire occupied size is explained: root 4, middle 4+4, final 8+4.
        oldglobals=left.msf.read_stream(sid);newglobals=right.msf.read_stream(sid)
        _need(newglobals.startswith(oldglobals),'HISTORICAL_GLOBAL_PREFIX')
        old_spans=procedures._raw_spans(oldglobals,1)
        new_spans=procedures._raw_spans(newglobals,1)
        _need(new_spans[:len(old_spans)]==old_spans and len(new_spans)==len(old_spans)+1,
              'GLOBAL_RECORD_FRAMING')
        a,b,k=new_spans[-1]
        _need(a==len(oldglobals) and k==0x110e,'PUBLIC_NOT_APPENDED')
        _need(read_public(newglobals[a:b])==symbol,'PUBLIC_SYMBOL_MISMATCH')
        # Independently inspect the entire PSI name hash, buckets, and address map.
        rawpsi=right.msf.read_stream(psi)
        _need(len(rawpsi)>=28,'PSI_TRUNCATED')
        hlen,alen,*flags=struct.unpack_from('<7I',rawpsi)
        _need(not any(flags) and 28+hlen+alen==len(rawpsi) and alen%4==0,
              'PSI_HEADER')
        public_rows={}
        for start,finish,kind in new_spans:
            if kind!=0x110e:continue
            row=read_public(newglobals[start:finish])
            public_rows[start]=(row['name'].encode('utf-8'),kind,row['segment'],row['offset'])
        _inspect_gsi(rawpsi[28:28+hlen],{a:(r[0],r[1]) for a,r in public_rows.items()},
                     len(public_rows))
        positions=list(struct.unpack_from('<%dI'%(alen//4),rawpsi,28+hlen))
        _need(set(positions)==set(public_rows) and len(positions)==len(public_rows),
              'PSI_ADDRESS_COVERAGE')
        addresses=[public_rows[x][2:] for x in positions]
        _need(addresses==sorted(addresses),'PSI_ADDRESS_ORDER')
        _need(len(right.publics())==len(left.publics())+1,'PUBLIC_COUNT')
        original=[(r.name,r.segment,r.offset) for r in left.publics()]
        resulting=[(r.name,r.segment,r.offset) for r in right.publics()]
        _need(resulting[:len(original)]==original,'PUBLIC_PREFIX_CHANGED')
        _need(resulting[-1]==(symbol['name'],symbol['segment'],symbol['offset']),
              'PUBLIC_IDENTITY')
    _need(file_sha256(source)==expected_source_sha256 and
          file_sha256(candidate)==candidate_digest,'CANDIDATE_OR_SOURCE_CHANGED')
    return {'status':'PASS_FIXTURE_MIXED_SAVED_BINARY','source_sha256':expected_source_sha256,
            'candidate_sha256':candidate_digest,'changed_logical_streams':changed,
            'new_type_records':6,'new_public_symbols':1,
            'independent_tpi_hash_index_verified':indexproof['status']=='INDEPENDENT_INDEXED_APPEND_VERIFIED',
            'all_original_types_preserved':True,'all_original_globals_preserved':True,
            'psi_name_address_index_checked':True,'dbi_and_gsi_preserved':True,
            'original_producer_admitted':False}

def verify_compiler_witness(compiler_pdb, *, expected_sha256):
    """Independently inspect three real compiler-generated native class layouts.

    The original compiler class fieldlists also have LF_ONEMETHOD records.
    They are ignored for *storage* comparison, not claimed reconstructed.
    """
    _need(file_sha256(compiler_pdb)==expected_sha256,'COMPILER_WITNESS_SHA')
    from workbench.generic_leaf_oracle import _number as _num, _name as _str, _aligned as _align
    from workbench.codeview import LF_CLASS, LF_STRUCTURE
    want={
       'GW08Root':(4,[('field','root_value',0,1,'uint32')]),
       'GW08Middle':(8,[('base','GW08Root',0,2,'by_value'),
                       ('field','middle_value',4,1,'uint32')]),
       'GW08Final':(12,[('base','GW08Middle',0,3,'by_value'),
                       ('field','by_value_root',8,3,'GW08Root')]),
    }
    with PDB(compiler_pdb) as witness:
        rows=witness.tpi()['records'];byid={r.index:r for r in rows}
        result={}
        for name,(length,expected) in want.items():
            named=[r for r in rows if r.name==name and not r.forward and
                   r.kind in (LF_CLASS,LF_STRUCTURE)]
            _need(len(named)==1,'COMPILER_MISSING_COMPLETE_'+name)
            typ=named[0]
            _need(typ.size==length,'COMPILER_SIZE_'+name)
            field=byid.get(typ.field_list)
            _need(field is not None and field.kind==0x1203,'COMPILER_FIELDS_'+name)
            payload=field.payload;at=0;got=[];methods=0
            while at<len(payload):
                _need(at+8<=len(payload),'COMPILER_TRUNCATED')
                leaf,attr,idx=struct.unpack_from('<HHI',payload,at)
                if leaf in (0x1400,0x150d):
                    _need(attr in (1,2,3),'COMPILER_ACCESS')
                    off,pos=_num(payload,at+8)
                    if leaf==0x1400:
                        target=byid.get(idx)
                        _need(target is not None and target.name,'COMPILER_BASE_REF')
                        got.append(('base',target.name,off,attr,'by_value'))
                    else:
                        field_name,pos=_str(payload,pos)
                        target='uint32' if idx==0x75 else byid.get(idx)
                        _need(target is not None,'COMPILER_FIELD_TYPE')
                        target=target if type(target) is str else target.name
                        got.append(('field',field_name,off,attr,target))
                elif leaf==0x1511:  # Compiler's separate method metadata, not layout.
                    prop=(attr>>2)&7
                    _need(prop!=7,'COMPILER_METHOD_INVALID')
                    _,pos=_str(payload,at+(12 if prop in (4,6) else 8))
                    methods+=1
                else:
                    _need(False,'COMPILER_FIELD_KIND')
                at=_align(payload,pos)
            _need(got==expected,'COMPILER_LAYOUT_'+name)
            result[name]={'size':length,'fields_or_bases':len(got),
                          'compiler_method_entries_not_reconstructed':methods}
    _need(file_sha256(compiler_pdb)==expected_sha256,'COMPILER_WITNESS_CHANGED')
    return {'status':'COMPILER_NATIVE_LAYOUT_WITNESS_VERIFIED',
            'compiler_source_sha256':expected_sha256,'structures':result,
            'method_signatures_reconstructed':False,'native_alignment_certified':False}
