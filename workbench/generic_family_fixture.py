"""GW11 exact-synthetic-fixture enum+near64-member candidate adapter.

Intent plans remain HELD; only the exact immutable compiler-style fixture is
admitted by source SHA and a fixed writer request. Nothing here admits an
original application PDB or an arbitrary producer.
"""
from pathlib import Path
from .errors import PdbError
from .util import file_sha256
from .pdb import PDB
from .generic_edit_plan import EditPlan
from .generic_candidate_host import GenericCandidateHost
from .generic_family_codec import enum_definition, argument_list, near64_member_function
from .generic_family_oracle import verify_fixture
from .candidate_lifecycle import CandidateTransaction
from . import editing

SOURCE_SHA256='da00fd21518fed53423336ae289e2486607f0fff1a596791b2f1dab9d7a4958c'
PROFILE='GW11_EXACT_ENUM_METHOD_FIXTURE_V1'
SOURCE_EVIDENCE='Synthetic compiler-style source with one original public and an existing complete owner; no original-producer admission.'


def _fail(msg):raise PdbError('GW11_FAMILY_FIXTURE_'+msg)


def fixture_intents():
    return [dict(intent_id='enum_mode',kind='enum_add',data={
                'name':'GW11Mode','underlying':'int16',
                'enumerators':[{'name':'Idle','value':-3},{'name':'Ready','value':4}]}),
            dict(intent_id='member_function',kind='method_associate',data={
                'public':{'name':'SampleSymbol','segment':1,'offset':0x123,'flags':0},
                'module_index':0,'receiver':{'namespace':'TPI','index':0x1001},
                'return_type':'uint32','arguments':['int32']})]


def create_plan(p):
    return p.plan_edit(expected_source_sha256=SOURCE_SHA256,
          intents=fixture_intents(),source_evidence=SOURCE_EVIDENCE,
          producer_profile={'family':PROFILE,'source_sha256':SOURCE_SHA256,
                            'operations':['enum_add','method_associate']})


def _validate(source,plan,expected_source_sha256):
    source=Path(source).resolve(strict=True)
    if expected_source_sha256!=SOURCE_SHA256:_fail('UNADMITTED_SOURCE')
    if file_sha256(source)!=SOURCE_SHA256:_fail('SOURCE_PIN_CHANGED')
    snapshot=EditPlan.from_dict(plan).to_dict()
    if (snapshot['source']['sha256']!=SOURCE_SHA256 or snapshot.get('pe') is not None or
            snapshot['status']!='HELD_READ_ONLY_PLAN' or snapshot.get('writer_admission') is not False or
            snapshot.get('candidate_publication_authorized') is not False or
            any(r.get('write_admitted') is not False for r in snapshot['operation_gates'])):
        _fail('PLAN_NOT_READ_ONLY_OR_UNPINNED')
    profile={'family':PROFILE,'source_sha256':SOURCE_SHA256,
             'operations':['enum_add','method_associate']}
    if snapshot['producer_profile']!=profile:_fail('UNADMITTED_PROFILE')
    expected=fixture_intents()
    if snapshot['intents']!=expected:_fail('INTENTS_NOT_EXACT_FIXTURE')
    # The plan's digest, source and physical target record pins are rechecked.
    host=GenericCandidateHost(source,plan,max_source_bytes=1<<20,
                              max_candidate_bytes=1<<20,max_streams=64)
    host.recheck()
    with PDB(source) as p:
        if p.tpi()['end_index']!=0x1002 or len(p.publics())!=4 or len(p.procedure_references(require_public=False)):
            _fail('SOURCE_GEOMETRY_CHANGED')
        owners=[r for r in p.tpi()['records'] if r.index==0x1001]
        if len(owners)!=1 or owners[0].name!='Sample' or owners[0].forward:
            _fail('METHOD_OWNER_UNPROVEN')
        original=[(v.name,v.segment,v.offset,v.flags) for v in p.publics()]
        if original[0]!=('SampleSymbol',1,0x123,0):_fail('PUBLIC_IDENTITY_UNPROVEN')
    # Check low-level codecs agree with independently chosen example geometry.
    enum_fl,enum_record=enum_definition('GW11Mode','int16',
                         [('Idle',-3),('Ready',4)],0x1002)
    if not enum_fl or not enum_record or not argument_list([0x74]) or not near64_member_function(
            0x75,0x1001,0x1005,0x1004,1):
        _fail('CODEC_PREFLIGHT')
    return source,snapshot['plan_sha256']


def assess(source,*,plan,expected_source_sha256):
    _,digest=_validate(source,plan,expected_source_sha256)
    return {'status':'HELD_GENERIC_WRITING_EXACT_FIXTURE_ELIGIBLE',
            'source_sha256':SOURCE_SHA256,'plan_sha256':digest,
            'intent_families':['enum_add','method_associate'],
            'general_writer_admitted':False,'original_producer_admitted':False,
            'explicit_holds':['ONLY_EXACT_SYNTHETIC_FIXTURE_ADMITTED',
                 'NO_ORIGINAL_PDB_OR_NATIVE_ABI_OR_IDA_CERTIFICATION',
                 'METHOD_ALIASES_NONCANONICAL_PRODUCER_GEOMETRY_UNSUPPORTED']}


def publish_fixture(source,output,*,plan,expected_source_sha256):
    source,digest=_validate(source,plan,expected_source_sha256)
    output=Path(output).absolute()
    if source==output or output.exists() or output.is_symlink() or not output.parent.is_dir():
        _fail('OUTPUT_MUST_BE_ABSENT')
    with CandidateTransaction(source,output,SOURCE_SHA256,prefix='.gw11-') as tx:
        editor=editing.Editor(source)
        e=editor.add_enum('GW11Mode',[('Idle',-3),('Ready',4)],underlying='int16')
        m=editor.add_procedure_type('uint32',['int32'],owner=0x1001,
              evidence=['fixed synthetic fixture method declaration; no native certification'])
        if (e,m)!=(0x1003,0x1006):_fail('TYPE_INDICES_CHANGED')
        editor.associate_public_procedure('SampleSymbol',1,0x123,m,
              module_index=0,length=16,evidence={'prototype':'synthetic fixture near64 declaration',
                  'range':'synthetic fixture section extent','abi':'synthetic fixture x64'})
        result=editor.save(tx.candidate)
        if not result.get('passed'):_fail('WRITER_CANDIDATE_FAILED')
        evidence=verify_fixture(source,tx.candidate,source_sha256=SOURCE_SHA256,
            enum_name='GW11Mode',enum_underlying=0x72,
            enumerators=[('Idle',-3),('Ready',4)],owner_index=0x1001,
            method_name='SampleSymbol',method_section=1,method_offset=0x123,
            method_return=0x75,method_arguments=[0x74])
        if file_sha256(source)!=SOURCE_SHA256:_fail('SOURCE_CHANGED_AFTER_ORACLE')
        # Require the original plan still intact and pinned prior to publication.
        _validate(source,plan,expected_source_sha256)
        tx.publish(evidence['candidate_sha256'],changed_error='GW11_CANDIDATE_PIN_CHANGED')
    return {'status':'VERIFIED_EXACT_SYNTHETIC_FAMILY_CANDIDATE',
            'plan_sha256':digest,**evidence,'one_atomic_candidate':True,
            'original_source_unchanged':True,'general_writer_admitted':False,
            'external_ida_certified':False}
