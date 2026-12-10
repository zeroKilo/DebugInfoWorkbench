"""Runnable examples for the fresh x64 base metadata reference.

Synthetic additions test record admission, not inferred machine-code ABI.
No executable is run. Native output is disposable and source files unchanged.
"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest
from workbench import fresh_metadata as fm, fresh_pdb_g3 as g3
from workbench.errors import PdbError
from workbench.pe import PE

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/minimal_pe_pdb'
SOURCE = FIX / 'minimal.exe'
BASE = FIX / 'fresh_metadata_v1.json'
DOC = ROOT / 'doc/schemas/PDB_BASE.md'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def pairs():
    inv = json.loads((ROOT/'doc/schemas/inventory.json').read_text())
    return sorted(((int(row['schema'].split('.v')[-1]), p)
                   for row in inv['schemas'] if row['group']=='PDB base'
                   for p in row['profiles']))

def linked_profile(version):
    return next(p for n,p in pairs() if n==version and '_detached' not in p)

def payload(version, profile=None, source=SOURCE):
    doc = json.loads(BASE.read_text())
    del doc['manifest']
    doc['schema'] = f'pe_pdb_workbench.fresh_metadata.v{version}'
    doc['profile'] = profile if profile is not None else linked_profile(version)
    if version >= 3:
        for row in doc['publics']:
            row['flags'] = 2 if row.pop('kind') == 'function' else 0
    if '_detached' in doc['profile']:
        pin = fm.pe_identity(source, allow_no_rsds=True)
        pe = PE(source)
        assert pin['rsds'] is None
        doc['pe'] = dict(sha256=pin['sha256'], machine=pin['machine'],
                         identity_mode='detached_no_rsds',
                         section_headers_sha256=hashlib.sha256(b''.join(pe.raw_section_headers)).hexdigest(),
                         section_count=len(pe.raw_section_headers),
                         pdb_identity=dict(guid_bytes='1234567890abcdef1234567890abcdef',age=1,path='doc-detached.pdb'))
        # Same object file and a newly linked image; only the entry location
        # is independently recovered here. Length is retained from the object
        # fixture's existing compiler-backed declaration (not a general rule).
        doc['functions'][0]['rva'] = pe.entry_point_rva
        doc['publics'][0]['rva'] = pe.entry_point_rva
    return doc

@pytest.fixture(scope='module')
def detached_source(tmp_path_factory):
    linker = shutil.which('lld-link')
    if not linker:
        pytest.skip('optional lld-link required to link detached compiler fixture')
    dest=tmp_path_factory.mktemp('pdb_base_detached')/'detached.exe'
    original=digest(FIX/'minimal.obj')
    subprocess.run([linker,'/nologo','/machine:x64','/subsystem:console','/entry:main',
                    '/nodefaultlib','/Brepro',f'/out:{dest}',str(FIX/'minimal.obj')],
                   check=True,capture_output=True,timeout=30)
    assert digest(FIX/'minimal.obj')==original
    assert fm.pe_identity(dest,allow_no_rsds=True)['rsds'] is None
    # Check that the retained fixture extent has exactly the same bytes in
    # both images, not merely a plausible RVA.
    f=json.loads(BASE.read_text())['functions'][0]
    old=PE(SOURCE).rva_to_offset(f['rva'])
    new=PE(dest).rva_to_offset(PE(dest).entry_point_rva)
    assert SOURCE.read_bytes()[old:old+f['length']]==dest.read_bytes()[new:new+f['length']]
    return dest

def test_reference_exact_version_profiles():
    assert len(pairs())==32
    assert {n for n,_ in pairs()}==set(range(1,18))
    assert all(f'`{p}`' in DOC.read_text() for _,p in pairs())
    assert [int(s.split('.v')[-1]) for s in fm.schemas_since(fm.SCHEMA)]==list(range(1,18))

@pytest.mark.parametrize('version,profile',[(n,p) for n,p in pairs() if '_detached' not in p])
def test_linked_profiles(version,profile,tmp_path):
    verify_pair(version,profile,SOURCE,tmp_path)

@pytest.mark.parametrize('version,profile',[(n,p) for n,p in pairs() if '_detached' in p])
def test_detached_profiles(version,profile,detached_source,tmp_path):
    verify_pair(version,profile,detached_source,tmp_path)

def verify_pair(version,profile,source,output):
    pins=[digest(source),digest(BASE)]
    data=fm.stamp(payload(version,profile,source))
    report=fm.preflight(data,source)
    assert report['status']=='G1_PREFLIGHT_ONLY'
    assert report['authorizes_pdb_writing'] is False
    assert report['crosswalk_state']=='NOT_ALLOCATED_G2_REQUIRED'
    assert report['counts']==dict(modules=1,types=1,enums=1,functions=1,publics=1)
    assert report['type_dependency_order']==['State','Record']
    if '_detached' in profile:
        assert report['rsds'] is None and report['detached_manual_load_required'] is True
    cand=g3.build(data,source)
    target=output/'candidate.pdb'; cand.write(target)
    assert target.stat().st_size>0
    with pytest.raises(PdbError,match='OUTPUT_ALREADY_EXISTS'):
        cand.write(target)
    with pytest.raises(PdbError,match='UNSUPPORTED_PROFILE'):
        invalid=copy.deepcopy(data);invalid['profile']='unregistered';fm.preflight(invalid,source)
    assert pins==[digest(source),digest(BASE)]

def new_type(doc,id,fields,size,kind='struct',**extra):
    doc['types'].append(dict(id=id,name='Doc'+id,kind=kind,decision='RETAIN_COMPLETE',size=size,fields=fields,evidence=['synthetic:contract geometry'],**extra))

def field(name,offset,ref,**extra):
    return dict(name=name,offset=offset,type=ref,**extra)

def add_feature(doc,version):
    fn=doc['functions'][0]
    if version==3:
        doc['publics'].append(dict(id='Alias',name='DocAlias',rva=fn['rva'],flags=2,evidence=['synthetic:public alias']))
    elif version==4:
        doc['publics'].append(dict(id='Alias',name=fn['name'],rva=fn['rva'],flags=1,evidence=['synthetic:physical flags']))
    elif version in (5,6,10):
        fn['method']=dict(owner_identity='Record',is_static=False,this_const=True,this_adjust=0,calling_convention='near_c')
        if version==5:
            fn['method']['declaration']=dict(name='Method',access='public',evidence=['synthetic:method'])
        elif version==6:
            doc['types'].append(dict(id='Forward',name='DocForward',kind='class',decision='EMIT_TRUE_EMPTY_FORWARD',size=None,fields=[],evidence=['synthetic:forward']))
            fn['method'].update(owner_identity='Forward',receiver_only_evidence=['synthetic:receiver'])
            doc['types'][0]['fields'][0]['access']='private'
        else:
            new_type(doc,'Virtual',[field('vfptr',0,{'pointer':{'builtin':'void'}})],8,kind='class')
            fn['method'].update(owner_identity='Virtual',declaration=dict(name='Method',access='public',evidence=['synthetic:method'],method_kind='introducing_virtual',vftable_offset_bytes=0,vfptr_offset=0,virtual_slot_evidence=['synthetic:slot']))
    elif version==7:
        new_type(doc,'Qualifiers',[field('value',0,{'pointer':{'modifier':{'builtin':'int32'},'const':True}}),field('other',8,{'modifier':{'pointer':{'builtin':'int32'}},'const':True})],16)
    elif version==8:
        doc['enums'].append(dict(id='FwdEnum',name='DocFwdEnum',decision='EMIT_TRUE_EMPTY_FORWARD',underlying='uint32',values=[],evidence=['synthetic:enum']))
        new_type(doc,'Array',[field('values',0,{'array':{'builtin':'uint32'},'count':2,'stride':4}),field('forward',8,{'pointer':{'identity':'FwdEnum'}})],16)
    elif version==9:
        new_type(doc,'B1',[field('x',0,{'builtin':'uint32'})],4)
        new_type(doc,'B2',[field('y',0,{'builtin':'uint32'})],4)
        new_type(doc,'Derived',[],8,kind='class',bases=[dict(identity='B1',offset=0,access='public'),dict(identity='B2',offset=4,access='protected')])
        new_type(doc,'Union',[field('whole',0,{'builtin':'uint32'}),field('part',0,{'builtin':'uint16'})],4,kind='union')
    elif version==12:
        doc['types'][0]['fields'][0]['type']={'builtin':'cv_ulong'}
    elif version==13:
        doc['enums'][0].update(underlying='cv_uchar',unique_name='.?AW4ExampleState@@')
        new_type(doc,'Roles',[field('wide',0,{'builtin':'cv_wchar'}),field('array',2,{'array':{'builtin':'uint16'},'count':2,'index_type':'cv_ulong'})],6)
    elif version==14:
        new_type(doc,'Overlay',[field('whole',0,{'builtin':'uint64'}),field('lo',0,{'builtin':'uint32'}),field('hi',4,{'builtin':'uint32'})],8,overlap_groups=[dict(members=['whole','lo','hi'],offset=0,size=8,evidence=['synthetic:overlay'])])
        doc['callable_types']=[dict(id='Call',return_type={'builtin':'cv_64pvoid'},parameters=[{'builtin':'uint32'}],calling_convention='near_c',pointer_width=8,evidence=['synthetic:signature'])]
        new_type(doc,'Table',[field('callback',0,{'pointer':{'callable':'Call'}},slot_evidence=['synthetic:slot'])],8)
    elif version==15:
        new_type(doc,'Exact',[field('p',0,{'builtin':'cv_64pfloat32'})],8)
    elif version==17:
        fn.update(parameters=[{'pointer':{'modifier':{'builtin':'void'},'const':True}}],variadic=True,variadic_evidence=['synthetic:variadic'])
    return doc


FEATURES=(3,4,5,6,7,8,9,10,12,13,14,15,17)


@pytest.mark.parametrize('version',FEATURES)
def test_version_features(version,tmp_path):
    doc=fm.stamp(add_feature(payload(version),version))
    report=fm.preflight(doc,SOURCE)
    assert report['status']=='G1_PREFLIGHT_ONLY'
    cand=g3.build(doc,SOURCE); cand.write(tmp_path/'feature.pdb')

@pytest.mark.parametrize('version,previous,diagnostic',[
    (3,1,'SCHEMA_KEYS'),(4,3,'DUPLICATE_PUBLIC'),(5,4,'SCHEMA_KEYS'),
    (6,5,'SCHEMA_KEYS|METHOD_OWNER_INCOMPLETE'),(7,6,'SCHEMA_KEYS|TYPE_REFERENCE_SHAPE'),
    (8,7,'ENUM_FORWARD_UNSUPPORTED'),(9,8,'UDT_KIND_UNSUPPORTED|MULTIPLE_BASES_UNSUPPORTED'),
    (10,9,'SCHEMA_KEYS'),(12,11,'UNKNOWN_BUILTIN'),(13,12,'SCHEMA_KEYS|ENUM_UNDERLYING_UNSUPPORTED'),
    (14,13,'SCHEMA_KEYS'),(15,14,'UNKNOWN_BUILTIN'),(17,16,'SCHEMA_KEYS')])
def test_features_not_backported(version,previous,diagnostic):
    doc=add_feature(payload(version),version)
    doc.update(schema=f'pe_pdb_workbench.fresh_metadata.v{previous}',profile=linked_profile(previous))
    # stamp itself rejects later-only root keys, which is also a valid hold.
    with pytest.raises(PdbError,match=diagnostic):
        fm.preflight(fm.stamp(doc),SOURCE)

def test_pin_and_identity_controls():
    doc=payload(17)
    stamped=fm.stamp(doc)
    stamped['functions'][0]['length']+=1
    with pytest.raises(PdbError,match='MANIFEST_HASH_DRIFT'):
        fm.preflight(stamped,SOURCE)
    doc=payload(17);doc['pe']['sha256']='0'*64
    with pytest.raises(PdbError,match='PE_PIN_MISMATCH'):
        fm.preflight(fm.stamp(doc),SOURCE)
    doc=payload(17);doc['types'][0]['fields'][0]['offset']=True
    with pytest.raises(PdbError,match='INVALID_INTEGER'):
        fm.preflight(fm.stamp(doc),SOURCE)
    doc=payload(17);doc['types'][0]['evidence']=[]
    with pytest.raises(PdbError,match='MISSING_EVIDENCE'):
        fm.preflight(fm.stamp(doc),SOURCE)

def test_capacity_budget_distinction():
    old=fm.preflight(fm.stamp(payload(15)),SOURCE)
    new=fm.preflight(fm.stamp(payload(16)),SOURCE)
    assert old['metadata_budget_bytes']==64*1024*1024
    assert new['metadata_budget_bytes']==512*1024*1024
    assert fm.MAX_CAPACITY_FUNCTIONS==fm.MAX_CAPACITY_PUBLICS==262144

def test_v11_module_framing():
    before=g3.build(fm.stamp(payload(10)),SOURCE).report
    after=g3.build(fm.stamp(payload(11)),SOURCE).report
    assert before['module_stream_format']=='legacy_v1_v10'
    assert after['module_stream_format']=='cv_modistream_globalrefs_and_ec_names_v11'

def test_v17_opaque_enum_signature(tmp_path):
    doc=payload(17)
    doc['enums'].append(dict(id='Opaque',name='DocOpaque',decision='EMIT_TRUE_EMPTY_FORWARD',underlying='uint32',values=[],evidence=['synthetic:enum'],opaque_underlying_evidence=dict(underlying='uint32',width=4,references=['synthetic:width'])))
    doc['functions'][0].update(return_type={'identity':'Opaque'},parameters=[{'identity':'Opaque'}])
    report=fm.preflight(fm.stamp(doc),SOURCE)
    assert 'Opaque' in report['forward_identities']
    g3.build(fm.stamp(doc),SOURCE).write(tmp_path/'opaque.pdb')
    wrong=copy.deepcopy(doc);wrong['enums'][-1]['opaque_underlying_evidence']['width']=8
    with pytest.raises(PdbError,match='OPAQUE_ENUM_UNDERLYING_MISMATCH'):
        fm.preflight(fm.stamp(wrong),SOURCE)
    wrong=copy.deepcopy(doc);wrong['functions'][0]['method']=dict(owner_identity='Record',is_static=False,this_const=False,this_adjust=0,calling_convention='near_c')
    with pytest.raises(PdbError,match='OPAQUE_MEMBER_RETURN_UNSUPPORTED'):
        fm.preflight(fm.stamp(wrong),SOURCE)
    wrong=copy.deepcopy(doc);wrong['functions'][0].update(variadic=True,variadic_evidence=['synthetic:variadic'])
    with pytest.raises(PdbError,match='OPAQUE_VARIADIC_UNSUPPORTED'):
        fm.preflight(fm.stamp(wrong),SOURCE)

def test_v17_callable_parameter(tmp_path):
    doc=payload(17)
    doc['callable_types']=[dict(id='Call',return_type={'builtin':'uint32'},parameters=[{'builtin':'uint32'}],calling_convention='near_c',pointer_width=8,evidence=['synthetic:callable'])]
    doc['functions'][0]['parameters']=[{'pointer':{'callable':'Call'}}]
    assert fm.preflight(fm.stamp(doc),SOURCE)['callable_types'].keys()=={'Call'}
    g3.build(fm.stamp(doc),SOURCE).write(tmp_path/'callable.pdb')
    doc.update(schema=fm.SCHEMA_CAPACITY,profile=fm.PROFILE_CAPACITY)
    with pytest.raises(PdbError,match='CALLABLE_UNUSED_DECLARATION|CALLABLE_POINTER_ONLY'):
        fm.preflight(fm.stamp(doc),SOURCE)

def test_bad_geometry_and_references():
    doc=add_feature(payload(14),14)
    overlay=next(x for x in doc['types'] if x['id']=='Overlay')
    del overlay['overlap_groups']
    with pytest.raises(PdbError,match='OVERLAPPING_FIELDS_UNSUPPORTED'):
        fm.preflight(fm.stamp(doc),SOURCE)
    doc=payload(17)
    new_type(doc,'Cycle',[field('recursive',0,{'identity':'Cycle'})],8)
    with pytest.raises(PdbError,match='BY_VALUE_DEPENDENCY_CYCLE'):
        fm.preflight(fm.stamp(doc),SOURCE)
    doc=payload(17)
    doc['functions'][0]['length']=0xffffffff
    with pytest.raises(PdbError,match='FUNCTION_SPANS_UNMAPPED_SECTION'):
        fm.preflight(fm.stamp(doc),SOURCE)

@pytest.mark.parametrize('version',[v for v in FEATURES if v<11])
def test_legacy_feature_current_module_framing(version,tmp_path):
    # Keep historical profiles intact; use the v11 writer framing to exercise
    # the same admitted feature shape in a modern native PDB independently.
    doc=add_feature(payload(11),version)
    cand=g3.build(fm.stamp(doc),SOURCE)
    assert cand.report['module_stream_format']=='cv_modistream_globalrefs_and_ec_names_v11'
    cand.write(tmp_path/'modern_feature.pdb')
