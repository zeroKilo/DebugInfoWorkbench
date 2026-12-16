"""GW r0.3 Pass12: exact SHA-pinned 20-intent mixed catalog demonstration.

Not an arbitrary catalog writer. The physical source format and every requested
edit are frozen to this one synthetic/compiled PDB fixture. All other sources
and catalogs are held; mutable read-only plans never authorize writing.
"""
import copy
from pathlib import Path
import struct

from workbench.errors import PdbError
from workbench.util import file_sha256
from workbench.generic_catalog_import import SCHEMA, normalize, plan_catalog_edits
from workbench.generic_edit_plan import _canonical, EditPlan
from workbench.generic_leaf_codec import member,base,fieldlist,udt,public,indexed_tpi_append
from workbench.generic_family_codec import enum_definition, INTEGRALS
from workbench.candidate_lifecycle import CandidateTransaction
from workbench.pdb import PDB
from workbench import msf

SOURCE_SHA256 = '345f9dfc5eabef1d7aab22fc0d0458ec18ba31b9af59073b09e49e5dd7ff6671'
PROFILE = 'GW12_EXACT_20_INTENT_MINIMAL_INDEXED_V80'
EVIDENCE = ('Fixed synthetic/compiled minimal PDB; every new structure, enum and public '
            'symbol is synthetic metadata for writer verification, not original ABI evidence.')
TYPE_CODES = {'int8':0x68,'uint8':0x69,'int16':0x72,'uint16':0x73,
              'int32':0x74,'uint32':0x75,'int64':0x76,'uint64':0x77}


def _fail(reason): raise PdbError('GW12_EXACT_FIXTURE_' + reason)

def fixture_catalog():
    types=[]
    for i in range(12):
        members=([{'name':'value','offset':0,'type':'int32','access':['public','private','protected'][i%3]}]
                 if i<8 else [{'name':'tail','offset':4,'type':'uint32','access':'public'}])
        bases=[]
        if 8<=i<10:
            bases=[{'type':{'catalog_id':'u%02d'%(i-8)},'offset':0,'access':'protected'}]
        if i>=10:
            members=[{'name':'embedded','offset':0,
                      'type':{'catalog_id':'u%02d'%(i-8)},'access':'private'},
                     {'name':'tail','offset':4,'type':'uint32','access':'public'}]
        row={'id':'u%02d'%i,'name':'GW12Type%02d'%i,'udt_kind':'class',
             'size':4 if i<8 else 8,'fields':members}
        if bases:row['bases']=bases
        types.append(row)
    enums=[]
    for i,(underlying,values) in enumerate((
           ('int16',[-3,4]),('uint8',[0,12]),('int32',[-20000,20000]),('uint64',[1,2**32]))):
        enums.append({'id':'e%02d'%i,'name':'GW12Mode%02d'%i,
                      'underlying':underlying,
                      'enumerators':[{'name':'First','value':values[0]},
                                     {'name':'Second','value':values[1]}]})
    publics=[{'id':'p%02d'%i,'name':'GW12Public%02d'%i,'segment':1,
              'offset':0x220+0x20*i,'flags':2} for i in range(4)]
    return {'schema':SCHEMA,'source_sha256':SOURCE_SHA256,
            'source_evidence':EVIDENCE,'types':types,'enums':enums,
            'publics':publics,'methods':[]}

def create_plan(pdb):
    return plan_catalog_edits(pdb,catalog=fixture_catalog(),
                expected_source_sha256=SOURCE_SHA256,max_intents=50)

def assess(source, *, plan, catalog, expected_source_sha256):
    """Only the exact catalog *and* a freshly rebuilt held plan are eligible."""
    source=Path(source).resolve(strict=True)
    if expected_source_sha256!=SOURCE_SHA256 or file_sha256(source)!=SOURCE_SHA256:
        _fail('UNADMITTED_SOURCE')
    if _canonical(catalog)!=_canonical(fixture_catalog()):
        _fail('UNADMITTED_CATALOG')
    if type(plan) is not dict or type(plan.get('base_plan')) is not dict:
        _fail('MISSING_PLAN')
    EditPlan.from_dict(plan['base_plan'])
    with PDB(source) as p:
        fresh=create_plan(p)
    if _canonical(fresh)!=_canonical(plan):
        _fail('PLAN_SOURCE_OR_DIGEST_MISMATCH')
    return {'status':'EXACT_SYNTHETIC_20_INTENT_ELIGIBLE',
            'intent_count':fresh['intent_count'],'catalog_sha256':fresh['catalog_sha256'],
            'writer_admission_via_plan':False,'original_producer_admitted':False,
            'profile':PROFILE}

def publish_fixture(source,output,*,plan,catalog,expected_source_sha256):
    source=Path(source).resolve(strict=True)
    output=Path(output).absolute()
    if output==source or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    preflight=assess(source,plan=plan,catalog=catalog,expected_source_sha256=expected_source_sha256)
    c=fixture_catalog()
    with PDB(source) as original:
        oldtpi=original.msf.read_stream(2)
        old_end=original.tpi()['end_index']
        sid=struct.unpack_from('<H',oldtpi,20)[0]
        roles=original.dbi()
        if (sid,roles['global_stream'],roles['public_stream'],roles['symbol_stream'])!=(9,6,7,8):
            _fail('UNSUPPORTED_SOURCE_STREAM_ROLES')
        if len(original.publics())!=2:_fail('ORIGINAL_PUBLIC_COUNT_CHANGED')
        # Dependency order and two records per type are controlled by the
        # immutable fixture. No new-Index guess from the read-only planner.
        rows=[];indices={}
        for item in sorted(c['types'],key=lambda x:x['id']):
            field_index=old_end+len(rows)
            owner_index=field_index+1
            entries=[]
            for base_row in item.get('bases',[]):
                t=base_row['type']
                ref=indices.get(t['catalog_id']) if type(t) is dict else None
                if ref is None:_fail('BASE_DEPENDENCY_NOT_YET_COMPLETE')
                entries.append(base(ref,base_row['offset'],base_row.get('access','public')))
            for f in item['fields']:
                t=f['type']
                if type(t) is str:ref=TYPE_CODES.get(t)
                elif type(t) is dict:ref=indices.get(t.get('catalog_id'))
                else:ref=None
                if ref is None:_fail('FIELD_DEPENDENCY_NOT_YET_COMPLETE')
                entries.append(member(f['name'],ref,f['offset'],f.get('access','public')))
            rows.extend((fieldlist(entries),udt(item['name'],item['size'],field_index,
                len(entries),item['udt_kind'])))
            indices[item['id']]=owner_index
        for item in sorted(c['enums'],key=lambda x:x['id']):
            field_index=old_end+len(rows)
            fields,definition=enum_definition(item['name'],item['underlying'],
                [(e['name'],e['value']) for e in item['enumerators']],field_index)
            rows.extend((fields,definition))
            indices[item['id']]=field_index+1
        if len(rows)!=32 or len(indices)!=16:_fail('INTERNAL_EXPECTATION_MISMATCH')
        newtpi,newhash=indexed_tpi_append(oldtpi,original.msf.read_stream(sid),rows)
        publics=[{k:p[k] for k in ('name','segment','offset','flags')}
                 for p in sorted(c['publics'],key=lambda x:x['id'])]
        pubplan=original.inspect_public_symbol_append_plan(
                 expected_source_sha256=SOURCE_SHA256,symbols=publics,
                 max_source_bytes=1<<20,max_existing_symbols=128,max_existing_publics=64)
        if any(row['rejections'] for row in pubplan['rows']) or any(
           item['status']!='OBSERVED_READ_ONLY' for item in pubplan['physical_producer_families'].values()):
            _fail('PRODUCER_READ_ONLY_PREFLIGHT_HELD')
        from workbench.public_append_transaction import _psi_hash
        globals_=original.msf.read_stream(8)
        oldpubs=[(p.record_offset,p.name,p.segment,p.offset) for p in original.publics()]
        newpubs=[]
        for pub in publics:
            newpubs.append((len(globals_),pub['name'],pub['segment'],pub['offset']))
            globals_+=public(**pub)
        newpsi=_psi_hash(oldpubs+newpubs)
        changes={2:newtpi,sid:newhash,7:newpsi,8:globals_}
    if file_sha256(source)!=SOURCE_SHA256:_fail('SOURCE_CHANGED_DURING_PREFLIGHT')
    from .generic_catalog_oracle import verify_saved_catalog
    with CandidateTransaction(source,output,SOURCE_SHA256,prefix='.gw12-catalog-') as tx:
        msf.clone_with_replacements(source,tx.candidate,changes)
        result=verify_saved_catalog(source,tx.candidate,expected_source_sha256=SOURCE_SHA256,
                                    catalog=c)
        if result['changed_logical_streams']!=[2,7,8,9] or result['added_type_records']!=32:
            _fail('INDEPENDENT_ORACLE_DISAGREEMENT')
        tx.publish(result['candidate_sha256'],changed_error='GW12_SOURCE_CHANGED_AFTER_ORACLE')
    return dict(result,profile=PROFILE,exact_fixture_only=True,
                original_producer_admitted=False,writer_family='bounded_fixture_catalog',
                general_catalog_writer=False,catalog_sha256=preflight['catalog_sha256'])
