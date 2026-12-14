"""Complete development-only unified PDB assembly, not legacy carrier substitution."""
from pdb_base_fixture import extension_model, x86_model
from dataclasses import replace
import struct
import json
import pytest
from workbench._pdb_model.assemble import assemble, check_saved
from workbench._pdb_model.model import MetadataModel
from workbench import msf
from workbench.errors import PdbError
from workbench.util import file_sha256
from test_pdb_model_prototype import FIX, fragment
from test_pdb_unified_admission import stage
from test_pdb_unified_native_data import static_data
from test_pdb_unified_data import typed_native
from test_pdb_unified_symbols import flat
from test_pdb_unified_type_graph import udt


def saved(model, path, **options):
    before = model.snapshot()
    plan = assemble(model,**options)
    assert plan == assemble(model,**options)
    assert model.snapshot() == before and not path.exists()
    result = plan.write(model,path)
    assert result['sha256'] == file_sha256(path)
    assert result['procedures'] == len(before.get('functions',[]))
    assert result['modules'] == len(before.get('modules',[]))
    assert not result['independent_verification'] and not result['seed_promotion_authorized']
    assert check_saved(path,plan.streams,plan.report)['stream_count'] == len(plan.streams)
    assert len(plan.report['publics']) == result['publics']
    path.with_suffix('.json').write_text(json.dumps({'snapshot':before,'assembly':plan.report,'saved':result},indent=2)+'\n',encoding='utf8')
    return plan

def test_empty_and_no_publics(tmp_path):
    model = MetadataModel(FIX)
    plan = saved(model,tmp_path/'empty.pdb')
    assert plan.report['roles']['psi'] is None
    assert struct.unpack_from('<H',plan.streams[3],16)[0] == 0xffff
    assert not plan.streams[7] and len(plan.streams[2]) == len(plan.streams[4]) == 56
    d = flat()
    d.pop('publics')
    plan = saved(stage(d),tmp_path/'no_publics.pdb')
    assert plan.report['functions'] and not plan.report['publics']

def test_types_only(tmp_path):
    plan = saved(stage({'types':[udt('Only')]}),tmp_path/'types.pdb')
    assert plan.report['roles']['tpi_hash'] == 9
    assert plan.report['roles']['ipi_hash'] is None
    assert not plan.report['modules']

@pytest.mark.parametrize('fixture',['witness','rich_witness'])
def test_x86(fixture, tmp_path):
    model = x86_model(fixture)
    plan = saved(model,tmp_path/'x86.pdb')
    assert struct.unpack_from('<H',plan.streams[3],58)[0] == 0x14c
    if fixture == 'witness':
        assert plan.report['items']['parameters']
    else:
        assert len(plan.report['items']['items']) == 2 and len(plan.report['items']['holds']) == 1

@pytest.mark.parametrize('kind',['static','internal','external'])
def test_data(kind, tmp_path):
    d = static_data() if kind == 'static' else typed_native()
    if kind == 'external':
        d['data_symbols'][0].update(linkage='external',scope={'kind':'global','name':None})
    plan = saved(stage(d),tmp_path/'data.pdb')
    assert plan.report['data']['typed_record_count'] == 1
    assert plan.report['data']['module_record_count'] == (kind == 'internal')

def test_multiple_modules_order_and_determinism(tmp_path):
    d = flat()
    d['modules'].append({'id':'aaa','name':'empty.obj','evidence':['synthetic']})
    a,b = stage(d),stage({k:list(reversed(v)) for k,v in d.items()})
    first = saved(a,tmp_path/'one.pdb'); second = saved(b,tmp_path/'two.pdb')
    assert first == second
    assert (tmp_path/'one.pdb').read_bytes() == (tmp_path/'two.pdb').read_bytes()
    assert first.report['modules']['aaa']['contribution_count'] == 0

def test_compiler_metadata(tmp_path):
    m = stage(flat())
    spec = dict(name='Declared compiler',language='cpp',frontend_version=[1,2,3,4],backend_version=[5,6,7,8])
    p = saved(m,tmp_path/'compiler.pdb',compiler=spec)
    assert b'Declared compiler\0' in p.streams[11]
    with pytest.raises(PdbError,match='COMPILER_CPU'):
        assemble(m,compiler=spec,compiler_cpu=3)

def test_atomic_and_stale_controls(tmp_path, monkeypatch):
    model = stage(flat())
    plan = assemble(model)
    target = tmp_path/'output.pdb'; target.write_bytes(b'old')
    with pytest.raises(PdbError,match='OUTPUT_MUST_BE_ABSENT'):
        plan.write(model,target)
    assert target.read_bytes() == b'old'
    target.unlink()
    with pytest.raises(PdbError,match='STREAM_PIN'):
        replace(plan,streams=plan.streams[:-1]).write(model,target)
    original = msf.rebuild
    def corrupt(streams,output):
        changed = list(streams); changed[10] += b'bad'
        original(changed,output)
    monkeypatch.setattr(msf,'rebuild',corrupt)
    with pytest.raises(PdbError,match='STREAM_READBACK'):
        plan.write(model,target)
    assert not list(tmp_path.iterdir())
    model.add_metadata(fragment(model,types=[udt('More')]))
    with pytest.raises(PdbError,match='STALE_CANDIDATE'):
        plan.write(model,target)
    assert not list(tmp_path.iterdir())

def test_source_drift(tmp_path):
    source = tmp_path/'input.exe'; source.write_bytes(FIX.read_bytes())
    model = MetadataModel(source); plan = assemble(model)
    source.write_bytes(source.read_bytes()+b'x')
    with pytest.raises(PdbError,match='SOURCE_DRIFT'):
        plan.write(model,tmp_path/'output.pdb')
    assert not (tmp_path/'output.pdb').exists()

def test_contribution_and_scope_readback(tmp_path):
    model = extension_model('parameters'); plan = assemble(model)
    streams = list(plan.streams)
    dbi = bytearray(streams[3]); start = 64+struct.unpack_from('<I',dbi,24)[0]+4
    struct.pack_into('<I',dbi,start+8,0)
    streams[3] = bytes(dbi)
    bad = tmp_path/'bad_contribution.pdb'
    msf.rebuild(streams,bad)
    with pytest.raises(PdbError,match='CONTRIBUTION_READBACK'):
        check_saved(bad,streams,plan.report)
    streams = list(plan.streams)
    fid, fn = next((fid,r) for fid,r in plan.report['functions'].items() if fid in plan.report['items']['parameters'])
    idx = fn['module_index']+11
    raw = bytearray(streams[idx]); pos = fn['module_offset']
    param = pos+struct.unpack_from('<H',raw,pos)[0]+2
    struct.pack_into('<H',raw,param+8,0)
    streams[idx] = bytes(raw)
    bad = tmp_path/'bad_local.pdb'; msf.rebuild(streams,bad)
    with pytest.raises(PdbError,match='PARAMETER_READBACK'):
        check_saved(bad,streams,plan.report)

def test_no_overwrite_race(tmp_path, monkeypatch):
    import os
    model = stage(flat()); plan = assemble(model)
    target = tmp_path/'race.pdb'
    original = os.link
    def race(staged, output):
        target.write_bytes(b'competing output')
        return original(staged,output)
    monkeypatch.setattr(os,'link',race)
    with pytest.raises(PdbError,match='OUTPUT_MUST_BE_ABSENT'):
        plan.write(model,target)
    assert target.read_bytes() == b'competing output'
    assert list(tmp_path.iterdir()) == [target]
