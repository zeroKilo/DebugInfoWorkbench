"""GW12 independent saved-MSF catalog differential: no encoder/writer imports."""
import struct
from pathlib import Path
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.util import file_sha256
from workbench.generic_leaf_oracle import compare_indexed_append,read_fieldlist,read_udt,read_public
from workbench.generic_family_oracle import decode_enumerators
from .generic_mixed_oracle import _frames
from workbench import procedures

PRIMITIVES={'int8':0x68,'uint8':0x69,'int16':0x72,'uint16':0x73,
            'int32':0x74,'uint32':0x75,'int64':0x76,'uint64':0x77}


def _need(condition,reason):
    if not condition:raise PdbError('GW12_CATALOG_ORACLE_'+reason)

def verify_saved_catalog(source,candidate,*,expected_source_sha256,catalog):
    _need(Path(source).resolve()!=Path(candidate).resolve(),'SAME_FILE')
    _need(file_sha256(source)==expected_source_sha256,'SOURCE_PIN_CHANGED')
    candidate_sha=file_sha256(candidate)
    with PDB(source) as left,PDB(candidate) as right:
        _need(len(left.msf.streams)==len(right.msf.streams),'STREAM_COUNT')
        diffs=[s for s in range(len(left.msf.streams))
               if left.msf.read_stream(s)!=right.msf.read_stream(s)]
        _need(diffs==[2,7,8,9],'CHANGED_STREAM_ALLOWLIST')
        _need(all(left.info()[k]==right.info()[k] for k in ('version','signature','age','guid_bytes')),'PDB_IDENTITY_CHANGED')
        _need(left.dbi()==right.dbi(),'DBI_OR_MODULES_CHANGED')
        _need(left.msf.read_stream(6)==right.msf.read_stream(6),'GSI_CHANGED')
        oldtpi=left.msf.read_stream(2);newtpi=right.msf.read_stream(2)
        oldframe,oldend=_frames(oldtpi);newframe,newend=_frames(newtpi)
        _need(len(newframe)==len(oldframe)+32 and newframe[:len(oldframe)]==oldframe,
              'EXISTING_TYPE_BYTES_CHANGED')
        compare_indexed_append(oldtpi,left.msf.read_stream(9),newtpi,
                               right.msf.read_stream(9),expected_records=32)
        # Validate each emitted raw type against *expected metadata*, never
        # using the writer's own output or encoding functions as the oracle.
        types=sorted(catalog['types'],key=lambda x:x['id'])
        indices={}
        for j,item in enumerate(types):
            fields=read_fieldlist(newframe[len(oldframe)+2*j]);type_=read_udt(newframe[len(oldframe)+2*j+1])
            _need(type_=={'name':item['name'],'kind':item['udt_kind'],
                   'size':item['size'],'count':len(item['fields'])+len(item.get('bases',[])),
                   'fieldlist_index':oldend+2*j},'TYPE_METADATA_MISMATCH')
            expected=[]
            for base in item.get('bases',[]):
                target=indices.get(base['type']['catalog_id'])
                _need(target is not None,'BASE_TARGET_MISSING')
                expected.append({'kind':'base','type_index':target,'offset':base['offset'],
                                 'access':{'private':1,'protected':2,'public':3}[base.get('access','public')]})
            for field in item['fields']:
                ref=field['type']
                typ=PRIMITIVES.get(ref) if type(ref) is str else indices.get(ref['catalog_id'])
                _need(typ is not None,'MEMBER_TARGET_MISSING')
                expected.append({'kind':'member','type_index':typ,'offset':field['offset'],
                                 'access':{'private':1,'protected':2,'public':3}[field.get('access','public')],
                                 'name':field['name']})
            _need(fields==expected,'MEMBER_OR_BASE_METADATA_MISMATCH')
            indices[item['id']]=oldend+2*j+1
        for j,item in enumerate(sorted(catalog['enums'],key=lambda x:x['id'])):
            fields=newframe[len(oldframe)+2*len(types)+2*j]
            enum=newframe[len(oldframe)+2*len(types)+2*j+1]
            _need(len(enum)>=20 and struct.unpack_from('<H',enum,2)[0]==0x1507,
                  'ENUM_KIND')
            count,props,underlying,fieldidx=struct.unpack_from('<HHII',enum,4)
            _need(count==len(item['enumerators']) and not props and
                  underlying==PRIMITIVES[item['underlying']] and
                  fieldidx==oldend+2*len(types)+2*j,'ENUM_HEADER')
            name_start=16;name_end=enum.find(b'\0',name_start)
            _need(name_end>name_start and
                  enum[name_start:name_end].decode('utf8','strict')==item['name'],
                  'ENUM_NAME')
            _need(decode_enumerators(fields,count)==[(e['name'],e['value']) for e in item['enumerators']],
                  'ENUMERATORS')
        oldglobals=left.msf.read_stream(8);newglobals=right.msf.read_stream(8)
        _need(newglobals.startswith(oldglobals),'ORIGINAL_GLOBAL_RECORDS_CHANGED')
        additions=newglobals[len(oldglobals):]
        spans=procedures._raw_spans(additions,1)
        _need(len(spans)==len(catalog['publics']),'PUBLIC_RECORD_COUNT')
        for (start,end,kind),entry in zip(spans,sorted(catalog['publics'],key=lambda x:x['id'])):
            _need(kind==0x110e,'PUBLIC_KIND')
            expected={k:entry[k] for k in ('name','segment','offset','flags')}
            _need(read_public(additions[start:end])==expected,'PUBLIC_VALUES_CHANGED')
        oldpublics=[(p.name,p.segment,p.offset,p.flags) for p in left.publics()]
        newpublics=[(p.name,p.segment,p.offset,p.flags) for p in right.publics()]
        _need(newpublics[:len(oldpublics)]==oldpublics,'ORIGINAL_PUBLICS_CHANGED')
        expected=[(p['name'],p['segment'],p['offset'],p['flags'])
                  for p in sorted(catalog['publics'],key=lambda x:x['id'])]
        _need(newpublics[len(oldpublics):]==expected,'NEW_PUBLIC_SYMBOLS_MISSING')
        psi=right.inspect_producer_public_index(max_psi_bytes=1<<20,max_symbol_bytes=1<<20,
            max_publics=64,max_symbols=128,max_source_bytes=1<<20)
        _need(psi['public_symbols']==len(newpublics) and
              psi['hash_entries']==len(newpublics) and
              psi['address_map_entries']==len(newpublics),'PSI_INDEX_INVALID')
    _need(file_sha256(source)==expected_source_sha256,'SOURCE_CHANGED_AFTER_ORACLE')
    return {'status':'VERIFIED_SAVED_CATALOG_20_INTENTS','intent_count':20,
            'added_structures':len(catalog['types']),'added_enums':len(catalog['enums']),
            'added_publics':len(catalog['publics']),
            'added_type_records':32,'changed_logical_streams':diffs,
            'source_sha256':expected_source_sha256,'candidate_sha256':candidate_sha,
            'original_records_preserved':True,'original_producer_admitted':False,
            'native_abi_certified':False,'writer_admission_via_catalog':False}
