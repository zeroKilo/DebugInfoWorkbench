"""Representative source-backed report checks; no executable execution."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest
from workbench.pdb import PDB
from workbench.archive import Archive, write_zip
from workbench.context import Context
from pdb_base_fixture import extension_model, base_rows
from workbench import elf_dwarf_reader, elf_dwarf_catalog, elf_dwarf_program_catalog
from workbench import graph_contract, module_reference_compat, seed_audit
from workbench._dwarf_model.native_generation import generate_companion
from test_dwarf_source_admission import make as dwarf_model
from test_shared_contracts import catalog
from dwarf_canonical_fixtures import catalog as frozen, FRESH
from test_aslr_address_validation import make_pair
from workbench.aslr import validate

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/minimal_pe_pdb'
SOURCE=FIX/'minimal.pdb'
PIN=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
INDEX=json.loads((ROOT/'doc/schemas/returned_records.json').read_text())

def check(report):
    variants=INDEX[report['schema']]
    keys=set(report)
    assert any((set(row['keys'])-{'**'}) <= keys for row in variants), (report['schema'],keys)
    # These are certification/permission flags, not general success flags.
    for key in ('writer_admission','write_authorized','seed_promotion_authorized',
                'native_abi_certified','candidate_publication_authorized','promotion_authorized',
                'external_ida_certified','evidence_certified','complete_dependency_closure_certified'):
        if key in report:
            assert report[key] is False, (report['schema'],key)
    return report

def test_exact_inventory_and_regeneration():
    inv=json.loads((ROOT/'doc/schemas/inventory.json').read_text())
    assert set(INDEX)=={r['schema'] for r in inv['schemas'] if r['role']=='output'}
    assert len(INDEX)==25 and sum(map(len,INDEX.values()))==27
    subprocess.run([sys.executable,str(ROOT/'tools/build_returned_reference.py'),'--check'],check=True,cwd=ROOT)

def test_reference_rendering_uses_source_not_ast_unparse(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('AST pretty-printing must not affect the reference')

    monkeypatch.setattr(ast, 'unparse', forbidden)
    generate=runpy.run_path(str(ROOT/'tools/build_returned_reference.py'))['generate']
    render=generate.__globals__['expr']
    source='dict(number=0x10, label="example", value=(\n    1 + 2\n))'
    assert render(source, ast.parse(source, mode='eval').body)==(
        'dict(number=0x10, label="example", value=( 1 + 2 ))')
    text,index=generate()
    assert text==(ROOT/'doc/schemas/RETURNED_RECORDS.md').read_text(encoding='utf-8')
    assert index==INDEX

@pytest.mark.parametrize('method,options',[
    ('inspect_public_symbol_counts',{'expected_source_sha256':PIN}),
    ('inspect_type_record_views',{'indices':[0x1000], 'expected_source_sha256':PIN}),
    ('inspect_generic_producer_profiles',{'expected_source_sha256':PIN}),
    ('inspect_procedure_identity_reconciliation',{'expected_source_sha256':PIN,'max_report_entries':1}),
    ('inspect_candidate_producer',{}),
    ('inspect_candidate_producer_partial',{}),
    ('integrated_candidate_capabilities',{}),
    ('inspect_resource_envelope',{}),
    ('native_layout_audit',{}),
    ('inspect_public_symbol_append_plan',{'expected_source_sha256':PIN,'symbols':[dict(name='DocOnly',segment=1,offset=0,flags=0)]}),
])
def test_readonly_reports(method,options):
    with PDB(SOURCE) as db:
        result=check(getattr(db,method)(**options))
        if method=='inspect_public_symbol_counts':
            assert result['public_objects_created']==0 and result['public_symbols']==len(db.publics())
        if method=='inspect_type_record_views':
            assert result['records_decoded']==1 and not result['producer_hash_verified']
        if method=='inspect_procedure_identity_reconciliation':
            assert result['entries_returned'] <= 1 and result['all_references_counted']
        if method=='inspect_public_symbol_append_plan':
            assert not result['candidate_emitted'] and result['requested_count']==1
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==PIN

def test_readonly_reference_convention():
    with PDB(SOURCE) as db:
        report=check(module_reference_compat.inspect(db,expected_source_sha256=PIN))
    assert not report['original_pdb_write_authorized']

def test_catalog_and_held_plans():
    with PDB(SOURCE) as db:
        report=check(db.plan_catalog_edits(catalog=catalog(),expected_source_sha256=PIN))
        plan=check(report['base_plan'])
        dep=check(report['dependency_plan'])
        recheck=check(db.inspect_generic_candidate_preflight(plan=plan))
        assert recheck['status']=='HELD_VERIFIED_PREFLIGHT'
        assert dep['status']=='HELD_READ_ONLY_PLAN'
        assert 'plan_sha256' in plan and 'plan_sha256' in dep
        assert report['execution_order']==dep['intent_execution_order']

def test_reference_transaction_held():
    with PDB(SOURCE) as db:
        snapshot,_=db.reference_graph_tpi()
        node=next(n for n in snapshot.nodes if n.state=='supported' and n.evidence_ids)
        intent=graph_contract.EditIntent('replace_node',node.id,node.revision,node.evidence_ids,{'new_raw_sha256':hashlib.sha256(b'synthetic proposed bytes').hexdigest()})
        changes=graph_contract.ChangeSet(snapshot.id,(intent,),'Hypothetical change, no native serialization')
        report=check(db.check_reference_transaction(snapshot,changes))
        assert not report['serializer_eligible'] and not report['declarations_cover_observed_impact']

def test_unified_stage_reports(tmp_path):
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':FIX/'minimal.exe'})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        pdb = ctx.pdb.create('image.exe')
        pdb.add_metadata(pdb.fragment(**base_rows()))
        pre = pdb.validate()
        assert pre['status']=='SEMANTIC_ADMISSION_CHECKED' and not pre['authorizes_native_output']
        assert not ctx.emit.entries
        saved = pdb.save('stage.pdb')
        assert saved['status']=='NATIVE_CANDIDATE_SAVED_INTERNAL_READBACK'
        assert not saved['independent_verification'] and 'companion' not in saved

@pytest.mark.parametrize('name',['typed','combined'])
def test_side_catalogs(tmp_path, name):
    with Archive(write_zip(tmp_path/'input.zip', {'image.exe':FIX/'minimal.exe'})) as archive:
        ctx = Context(archive,tmp_path/'stage',tmp_path/'outputs',tmp_path/'cache')
        pdb = ctx.pdb.create('image.exe')
        pdb.add_metadata(extension_model(name).snapshot())
        side = check(pdb.save('side.pdb')['companion'])
        assert 'payload_sha256' in side['manifest']
        assert side['counts']['native_typed_storage_for_companion']==0
        assert side['counts']['companion_typed_storage']==1
        assert pdb.verify_companion('side.pdb',side)['counts']==side['counts']

def test_dwarf_projection_stages(tmp_path):
    native_result=generate_companion(dwarf_model(frozen("collision"), source=FRESH))
    data=native_result.data
    path=tmp_path/'doc.debug';path.write_bytes(data)
    physical=check(elf_dwarf_reader.read(path))
    native=check(elf_dwarf_catalog.read_catalog(path))
    program=check(elf_dwarf_program_catalog.read_catalog(path))
    assert physical['counts']['dies']==len(physical['dies'])
    assert native['held']['layout_completeness']=='NOT_VERIFIED'
    assert program['held']['symbol_association']=='NOT_VERIFIED'
    assert program['held']['expression_semantics']=='SINGLE_DW_OP_ADDR_ONLY'
    assert native_result.source_sha256 == frozen('collision')['source']['sha256']

def test_seed_audit_is_not_promotion():
    report=check(seed_audit.audit_seed_candidate(SOURCE,SOURCE))
    assert report['gate']=='BLOCKED_EXTERNAL_CERTIFICATION'
    assert not report['promotion_authorized']

def test_aslr_report_status(tmp_path):
    pe,pdb,base,keys=make_pair(tmp_path,64)
    r=check(validate(pe,pdb,load_bases=[0x180000000],expected_rvas=dict(zip(keys,[0x1234,0x1234,0x3400]))))
    assert r['status']=='resolved' and not r['loader_verified']
    bad=check(validate(pe,pdb,load_bases=[0x180000000],expected_rvas={keys[0]:0x9999}))
    assert bad['status']=='invalid'

def test_forward_impact_exact_record():
    from workbench.reference_graph import _raw_rows
    with PDB(SOURCE) as db:
        idx,_,kind,raw,record=next(row for row in _raw_rows(db.msf.read_stream(2),db.tpi()) if row[2] in (0x1504,0x1505) and not row[4].forward)
        report=check(db.inspect_complete_to_forward_plan(expected_source_sha256=PIN,targets=[dict(type_index=idx,kind=kind,name=record.name,raw_record_sha256=hashlib.sha256(raw).hexdigest(),evidence='Synthetic read-only target control')]))
    assert report['target_count']==1 and not report['conversion_candidate_emitted']

def test_disposable_rehearsal_shape():
    from shutil import copyfile
    from workbench.generic_candidate_host import GenericCandidateHost
    with PDB(SOURCE) as db:
        plan=db.plan_catalog_edits(catalog=catalog(),expected_source_sha256=PIN)['base_plan']
    host=GenericCandidateHost(SOURCE,plan)
    def build(path):
        copyfile(SOURCE,path)

    def oracle(source,candidate):
        assert source.read_bytes()==candidate.read_bytes()
        return {'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'changed_logical_streams':[]}
    result=check(host.rehearse(build,oracle,allowed_streams=[2]))
    assert result['status']=='VERIFIED_DISPOSABLE_REHEARSAL' and not result['candidate_published']
    assert result['changed_logical_streams']==[]
