"""Permanent base-generation coverage through the single public creation API.

The fixture's normalized semantic expectations come from frozen U05F legacy
readback. Neither historical builders nor migration utilities are used here.
"""
import json
from pathlib import Path
import subprocess
import sys

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.util import file_sha256
from pdb_semantic_projection import project
from pdb_base_fixture import FIXTURE, base_rows
from pdb_saved_byte_oracle import check as independent_check, OracleError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'tests/fixtures/minimal_pe_pdb/minimal.exe'
CASES = FIXTURE['cases']

@pytest.fixture
def builder(tmp_path):
    assert file_sha256(SOURCE) == FIXTURE['source_sha256']
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':SOURCE})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        yield ctx,ctx.pdb.create('image.exe')

@pytest.mark.parametrize('name',sorted(CASES))
def test_base_capability_native_projection(builder,name):
    ctx,p = builder
    case = CASES[name]
    # Each flat collection can be independently sealed and ingested.
    for family,rows in reversed(list(case['collections'].items())):
        p.add_metadata(p.fragment(**{family:rows}))
    assert not ctx.emit.entries and not ctx.emit.root.exists()
    assert p.validate()['ready_for_allocation_research']
    report=p.save('candidate.pdb')
    path=ctx.emit.entries['candidate.pdb']
    assert json.loads(json.dumps(project(path)))==case['expected']
    assert file_sha256(path)==report['sha256']
    assert not report['independent_verification'] and not report['seed_promotion_authorized']
    if name=='base':
        external=independent_check(path,SOURCE)
        assert external['publics']==1 and external['procedure_refs']==1
        assert external['sha256']==report['sha256']
        # Independent reader must also reject a corrupted physical container.
        bad=path.with_name('broken.pdb');bad.write_bytes(b'bad'+path.read_bytes()[3:])
        with pytest.raises(OracleError):
            independent_check(bad,SOURCE)

@pytest.mark.parametrize('case,kind,reason',[
    ('base','bool-offset','INTEGER'),('base','missing-evidence','EVIDENCE'),
    ('base','oversized-function','RANGE'),('overlay-callable','unverified-overlap','FIELD_OVERLAP'),
    ('base','by-value-cycle','BY_VALUE_CYCLE'),('base','bad-manifest','MANIFEST_DRIFT'),
    ('base','wrong-source','SOURCE_PIN'),
])
def test_base_rejections_no_publication(builder,case,kind,reason):
    ctx,p=builder
    data=base_rows(case)
    if kind=='bool-offset':data['types'][0]['fields'][0]['offset']=True
    if kind=='missing-evidence':data['types'][0]['evidence']=[]
    if kind=='oversized-function':data['functions'][0]['length']=0xffffffff
    if kind=='unverified-overlap':next(r for r in data['types'] if r['id']=='Overlay').pop('overlap_groups')
    if kind=='by-value-cycle':data['types'][0]['fields']=[{'name':'self','offset':0,'type':{'identity':data['types'][0]['id']}}]
    doc=p.fragment(**data)
    if kind=='bad-manifest':doc['types'][0]['size']+=1
    if kind=='wrong-source':
        from workbench._pdb_model.model import stamp_fragment
        doc['source_sha256']='0'*64
        del doc['manifest']
        doc=stamp_fragment(doc)
    with pytest.raises(PdbError,match=reason):
        p.add_metadata(doc)
        p.save('invalid.pdb')
    assert not ctx.emit.entries and not ctx.emit.root.exists()

@pytest.mark.parametrize('save',[False,True])
@pytest.mark.parametrize('valid',[False,True])
def test_unified_runner_reproducibility(tmp_path,save,valid):
    # This task intentionally does not import any old metadata or builder code.
    with Archive(write_zip(tmp_path/'seed.zip',{'image.exe':SOURCE})) as archive:
        ctx=Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        doc=ctx.pdb.create('image.exe').fragment(**CASES['base']['collections'])
    if not valid:doc['functions'][0]['length']+=1
    source=write_zip(tmp_path/'input.zip',{'image.exe':SOURCE,'metadata.json':json.dumps(doc).encode()})
    pin=file_sha256(source)
    task=tmp_path/'task.py'
    task.write_text("def main(ctx):\n    pdb = ctx.pdb.create('image.exe')\n    pdb.add_metadata('metadata.json')\n    ctx.emit.json('findings/admission.json', pdb.validate())\n"+ ("    ctx.emit.json('findings/saved.json', pdb.save('candidate.pdb'))\n" if save else ''),encoding='utf8')
    results=[]
    for i in range(2):
        output=tmp_path/f'result{i}.zip'
        proc=subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(source),str(task),str(output)],cwd=ROOT,capture_output=True,text=True,timeout=90)
        assert proc.returncode==(0 if valid else 2),proc.stdout+proc.stderr
        results.append(output.read_bytes())
        with Archive(output) as archive:
            if valid:
                admission=json.loads(archive.read('findings/admission.json'))
                assert admission['ready_for_allocation_research'] and not admission['authorizes_native_output']
                if save:
                    native=tmp_path/f'runner{i}.pdb';native.write_bytes(archive.read('candidate.pdb'))
                    report=json.loads(archive.read('findings/saved.json'))
                    assert independent_check(native,SOURCE)['sha256']==report['sha256']
                else:
                    assert not any(n.endswith('.pdb') for n in archive.names())
            else:
                assert 'MANIFEST_DRIFT' in archive.read('diagnostics/traceback.txt').decode()
                assert not any(n.endswith('.pdb') for n in archive.names())
                assert 'findings/admission.json' not in archive.names()
    assert results[0]==results[1]
    assert file_sha256(source)==pin

def opaque_rows():
    data=base_rows()
    data['enums'].append(dict(id='Opaque',name='DocOpaque',decision='EMIT_TRUE_EMPTY_FORWARD',underlying='uint32',values=[],evidence=['synthetic:enum'],opaque_underlying_evidence=dict(underlying='uint32',width=4,references=['synthetic:width'])))
    data['functions'][0].update(return_type={'identity':'Opaque'},parameters=[{'identity':'Opaque'}])
    return data

@pytest.mark.parametrize('kind',['opaque','callable'])
def test_signature_boundary_native(builder,kind):
    ctx,p=builder
    if kind=='opaque':
        data=opaque_rows()
    else:
        data=base_rows()
        data['callable_types']=[dict(id='Call',return_type={'builtin':'uint32'},parameters=[{'builtin':'uint32'}],calling_convention='near_c',pointer_width=8,evidence=['synthetic:callable'])]
        data['functions'][0]['parameters']=[{'pointer':{'callable':'Call'}}]
    p.add_metadata(p.fragment(**data))
    assert p.validate()['ready_for_allocation_research']
    p.save('signature.pdb')
    decoded=project(ctx.emit.entries['signature.pdb'])
    signature=decoded['functions'][0][6]
    if kind=='opaque':
        assert signature[1]==('named',0x1507,'DocOpaque',True)
        assert signature[2]==(signature[1],)
    else:
        pointer=signature[2][0]
        assert pointer[0]==0x1002 and pointer[1][:3]==('signature',('primitive',0x75),(('primitive',0x75),))

@pytest.mark.parametrize('kind,reason',[('width','OPAQUE_ENUM_EVIDENCE'),('member','OPAQUE_SIGNATURE'),('variadic','OPAQUE_SIGNATURE')])
def test_opaque_signature_rejections(builder,kind,reason):
    ctx,p=builder
    data=opaque_rows()
    if kind=='width':data['enums'][-1]['opaque_underlying_evidence']['width']=8
    if kind=='member':data['functions'][0]['method']=dict(owner_identity='Record',is_static=False,this_const=False,this_adjust=0,calling_convention='near_c')
    if kind=='variadic':data['functions'][0].update(variadic=True,variadic_evidence=['synthetic:variadic'])
    p.add_metadata(p.fragment(**data))
    with pytest.raises(PdbError,match=reason):
        p.save('invalid.pdb')
    assert not ctx.emit.entries and not ctx.emit.root.exists()

def test_populated_detached_native(tmp_path):
    from pdb_base_fixture import frozen_reports
    case = frozen_reports()['detached']
    source = ROOT/'tests/fixtures'/case['source']
    assert file_sha256(source) == case['source_sha256']
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':source})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        builder = ctx.pdb.create('image.exe',detached_identity=case['identity'])
        for family,rows in case['collections'].items():
            builder.add_metadata(builder.fragment(**{family:rows}))
        assert builder.validate()['ready_for_allocation_research']
        report = builder.save('detached.pdb')
        path = ctx.emit.entries['detached.pdb']
        assert json.loads(json.dumps(project(path))) == case['expected']
        assert file_sha256(path) == report['sha256']
        assert builder.save('replay.pdb')['sha256'] == report['sha256']

def test_documented_validation_only_task(tmp_path):
    metadata = ROOT/'tests/fixtures/unified_pdb_preflight.json'
    input_path = write_zip(tmp_path/'tutorial.zip',{'image.exe':SOURCE,'metadata.json':metadata})
    output_path = tmp_path/'tutorial-output.zip'
    run = subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(input_path),
                          str(ROOT/'examples/unified_pdb_preflight_task.py'),str(output_path)],
                         cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert run.returncode == 0,run.stdout+run.stderr
    with Archive(output_path) as result:
        report = json.loads(result.read('findings/unified_admission.json'))
        assert report['status'] == 'SEMANTIC_ADMISSION_CHECKED'
        assert report['ready_for_allocation_research'] and not report['authorizes_native_output']
        assert not any(n.endswith('.pdb') for n in result.names())
