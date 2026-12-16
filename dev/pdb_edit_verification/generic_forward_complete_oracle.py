"""Independent raw PDB oracle for GW Pass09. Does not import writer/codec/build.

Checks all original physical records, exact pointer preservation, entire stream
allowlist, saved TPI hash/sparse table and new by-value struct at original TI.
"""
import hashlib
import struct
import zlib
from pathlib import Path
from workbench.errors import PdbError
from workbench.util import file_sha256
from workbench.pdb import PDB
from workbench.generic_leaf_oracle import read_fieldlist,read_udt


def _need(cond,why):
    if not cond:raise PdbError('GENERIC_FWD09_ORACLE_'+why)

def _indexed(raw,hashstream):
    _need(raw is not None and hashstream is not None and len(raw)>=56,'MISSING_INDEXED_STREAM')
    v,header,first,end,nbytes=struct.unpack_from('<5I',raw)
    hs,aux=struct.unpack_from('<HH',raw,20)
    key,buckets=struct.unpack_from('<II',raw,24)
    ho,hl,io,il,ao,al=struct.unpack_from('<6i',raw,32)
    _need((v,header,first,hs,aux,key)==(20040203,56,0x1000,9,0xffff,4)
          and end>=first and 0x1000<=buckets<=0x40000
          and header+nbytes==len(raw) and ho==0 and hl==4*(end-first)
          and io==hl and il>=8 and il%8==0 and ao==hl and al==0
          and len(hashstream)==hl+il,'INDEX_HEADER')
    rows=[];pos=56;sparse=[];offset=0
    for i in range(end-first):
        _need(pos+4<=len(raw),'RECORD_TRUNCATED')
        n=struct.unpack_from('<H',raw,pos)[0]+2
        _need(n>=4 and not n%4 and pos+n<=len(raw),'RECORD_FRAMING')
        row=raw[pos:pos+n];rows.append(row)
        if not sparse or (offset+n)//8192>offset//8192:
            sparse.append((first+i,offset))
        offset+=n;pos+=n
    _need(pos==len(raw),'RECORD_TRAILING')
    hashes=[x[0] for x in struct.iter_unpack('<I',hashstream[:hl])]
    _need(all(x<buckets for x in hashes),'INDEX_HASH_BUCKETS')
    offsets=list(struct.iter_unpack('<II',hashstream[hl:]))
    _need(offsets==sparse,'INDEX_SPARSE_LOCATIONS')
    return rows,hashes,buckets

def _v1hash(name):
    raw=name.encode('utf-8');value=0
    for i in range(0,len(raw)//4*4,4):value^=struct.unpack_from('<I',raw,i)[0]
    tail=raw[len(raw)//4*4:]
    if len(tail)>=2:value^=struct.unpack_from('<H',tail)[0]
    if len(tail)&1:value^=tail[-1]
    value|=0x20202020;value^=value>>11
    return (value^(value>>16))&0xffffffff

def _hash(row,buckets):
    kind=struct.unpack_from('<H',row,2)[0]
    if kind in (0x1504,0x1505):
        # Independently parse the emitted complete UDT; no write codec imported.
        value=read_udt(row)
        return _v1hash(value['name'])%buckets
    return (zlib.crc32(row,0xffffffff)^0xffffffff)%buckets

def verify_saved_candidate(source,candidate,*,expected_source_sha256,
                           expected_target_record_sha256):
    _need(type(expected_source_sha256) is str and
          file_sha256(source)==expected_source_sha256,'SOURCE_PIN')
    _need(type(expected_target_record_sha256) is str and
          len(expected_target_record_sha256)==64,'RECORD_PIN_SCHEMA')
    _need(Path(source).resolve()!=Path(candidate).resolve(),'SAME_FILE')
    digest=file_sha256(candidate)
    with PDB(source) as left,PDB(candidate) as right:
        _need(len(left.msf.streams)==len(right.msf.streams),'STREAM_COUNT')
        changed=[i for i in range(len(left.msf.streams))
                 if left.msf.read_stream(i)!=right.msf.read_stream(i)]
        _need(changed==[2,9],'CHANGED_STREAM_ALLOWLIST')
        a,ah,buckets=_indexed(left.msf.read_stream(2),left.msf.read_stream(9))
        b,bh,cbuckets=_indexed(right.msf.read_stream(2),right.msf.read_stream(9))
        _need(cbuckets==buckets,'HASH_BUCKET_POLICY_CHANGED')
        _need(len(a)==14 and len(b)==17,'TYPE_RECORD_COUNTS')
        target=0x100c-0x1000;ptr=0x100d-0x1000
        _need(hashlib.sha256(a[target]).hexdigest()==expected_target_record_sha256,
              'TARGET_OLD_RECORD_PIN')
        _need(struct.unpack_from('<HH',a[target])==(
              len(a[target])-2,0x1505),'OLD_FORWARD_KIND')
        # Exact forward status, size and target identity.
        old=left.tpi()['records'][target]
        _need(old.forward and old.name=='GW09Payload' and old.size==0 and
              old.field_list==0,'OLD_FORWARD_IDENTITY')
        _need(a[ptr]==b[ptr] and struct.unpack_from('<H',a[ptr],2)[0]==0x1002
              and struct.unpack_from('<I',a[ptr],4)[0]==0x100c,'POINTER_CONSUMER_CHANGED')
        _need(all(a[i]==b[i] and ah[i]==bh[i] for i in range(len(a)) if i!=target),
              'OTHER_ORIGINAL_TYPE_CHANGED')
        _need(all(bh[i]==_hash(b[i],buckets) for i in [target,14,15,16]),
              'NEW_OR_REPLACED_HASH_INCORRECT')
        _need(buckets==0x1000 or buckets>=0x1000,'HASH_SCHEME')
        payload=read_udt(b[target]);fields1=read_fieldlist(b[14]);
        fields2=read_fieldlist(b[15]);holder=read_udt(b[16])
        _need(payload=={'kind':'structure','name':'GW09Payload','size':4,
              'fieldlist_index':0x100e,'count':1},'COMPLETED_TARGET_IDENTITY')
        _need(fields1==[{'kind':'member','type_index':0x75,'offset':0,
               'access':3,'name':'value'}],'COMPLETED_TARGET_FIELD')
        _need(holder=={'kind':'structure','name':'GW09Holder','size':8,
               'fieldlist_index':0x100f,'count':2},'DEPENDENT_UDT_IDENTITY')
        _need(fields2==[{'kind':'member','type_index':0x100c,'offset':0,
                  'access':3,'name':'payload'},
                {'kind':'member','type_index':0x75,'offset':4,
                  'access':3,'name':'tag'}],'DEPENDENT_BY_VALUE_FIELDS')
        _need(len([r for r in right.tpi()['records'] if r.name=='GW09Payload'])==1,
              'COMPLETE_ALIAS_AMBIGUOUS')
    _need(file_sha256(source)==expected_source_sha256 and
          file_sha256(candidate)==digest,'FILE_CHANGED_DURING_ORACLE')
    return {'status':'PASS09_FIXTURE_SAVED_BINARY_VERIFIED',
            'source_sha256':expected_source_sha256,'candidate_sha256':digest,
            'changed_logical_streams':changed,'original_type_index_preserved':0x100c,
            'original_pointer_index_preserved':0x100d,'appended_records':3,
            'new_by_value_dependent_structure':'GW09Holder',
            'historical_records_except_target_preserved':True,
            'raw_indexed_tpi_hash_oracle_passed':True,
            'all_other_pdb_streams_preserved':True,'original_producer_admitted':False}

def verify_compiler_witness(compiler_pdb, *, expected_sha256):
    """Independent real Windows compiler evidence for size and field positions.

    The compiler creates a *separate* forward and complete definition; it
    does not authorize the synthetic same-index conversion by itself.
    """
    _need(file_sha256(compiler_pdb)==expected_sha256,'COMPILER_SOURCE_PIN')
    from workbench.generic_leaf_oracle import _number, _name, _aligned
    with PDB(compiler_pdb) as pdb:
        rows=pdb.tpi()['records'];byid={r.index:r for r in rows}
        result={}
        want={'GW09Payload':(4,[('value','uint32',0)]),
              'GW09Holder':(8,[('payload','GW09Payload',0),('tag','uint32',4)])}
        for name,(size,expected) in want.items():
            matches=[r for r in rows if r.name==name and r.kind==0x1505 and not r.forward]
            _need(len(matches)==1,'COMPILER_COMPLETE_'+name)
            t=matches[0]
            _need(t.size==size and t.field_list in byid,'COMPILER_SIZE_'+name)
            payload=byid[t.field_list].payload
            found=[];pos=0
            while pos<len(payload):
                _need(pos+8<=len(payload),'COMPILER_FIELD_TRUNCATED')
                leaf,attr,idx=struct.unpack_from('<HHI',payload,pos)
                _need(leaf==0x150d and attr==3,'COMPILER_FIELD_ACCESS_OR_KIND')
                offset,end=_number(payload,pos+8)
                field_name,end=_name(payload,end)
                target='uint32' if idx==0x75 else byid.get(idx)
                _need(target is not None,'COMPILER_FIELD_TARGET')
                if type(target) is not str:target=target.name
                found.append((field_name,target,offset))
                pos=_aligned(payload,end)
            _need(found==expected,'COMPILER_LAYOUT_'+name)
            result[name]={'size':size,'fields':found}
        pointer_rows=[r for r in rows if r.kind==0x1002 and
                      struct.unpack_from('<I',r.payload)[0] in
                      {t.index for t in rows if t.name=='GW09Payload' and t.forward}]
        _need(len(pointer_rows)>=1,'COMPILER_POINTER_FORWARD_REFERENCE')
    _need(file_sha256(compiler_pdb)==expected_sha256,'COMPILER_WITNESS_CHANGED')
    return {'status':'GW09_COMPILER_LAYOUT_VERIFIED',
            'compiler_sha256':expected_sha256,'structures':result,
            'forward_pointer_observed':True,'same_index_original_producer_certified':False,
            'native_abi_alignment_certified':False}
