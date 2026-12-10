"""Exact-fixture examples; public negative controls are not writer acceptance."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,re,sys,shutil
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO))
from workbench import Context,pdb
from workbench.archive import Archive,bundle
from workbench.errors import PdbError
from workbench.generic_edit_plan import EditIntent,EditPlan,ProducerRegistry
from workbench.generic_catalog_fixture import fixture_catalog,create_plan
from workbench.util import file_sha256

def reject(fn):
    try: fn()
    except PdbError: return
    raise AssertionError('Expected PdbError')

def fragments():
    names=json.loads((REPO/'doc/api/behavior/pdb_fixture_examples.json').read_text())
    parts=re.split(r'^## `([^`]+)`\s*$',(REPO/'doc/api/behavior/PDB.md').read_text(),flags=re.M)
    for name,body in zip(parts[1::2],parts[2::2]):
        if name in names:
            snippets=re.findall(r'```python\n(.*?)\n```',body,re.S)
            assert len(snippets)==1,name
            yield name,snippets[0]

def main(check_snippets=None,witness_dir=None):
    source=REPO/'tests/fixtures/minimal_pe_pdb/minimal.pdb';pin=file_sha256(source)
    with TemporaryDirectory() as temp,pdb.open(source) as db:
        root=Path(temp)
        explanation='Synthetic documentation declaration, not recovered native ABI evidence.'
        intent_row=dict(intent_id='demo',kind='udt_add',data=dict(name='DocValue',udt_kind='structure',size=4,fields=[dict(name='value',offset=0,type='uint32')]))
        intent=EditIntent.from_mapping(intent_row)
        profile=dict(family='DOC_DECLARATION',source_sha256=pin,operations=['udt_add'])
        registry=ProducerRegistry.from_mapping(profile,pin)
        plan=db.plan_edit(expected_source_sha256=pin,intents=[intent],source_evidence=explanation,producer_profile=profile)
        snapshot=EditPlan.from_dict(plan)
        catalog=fixture_catalog();catalog_plan=create_plan(db)
        catalog_path=root/'catalog.json';catalog_path.write_text(json.dumps(catalog))
        mixed_profile='SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80'
        forward_profile='GW09_FIXTURE_CANONICAL_INDEXED_FWD_POINTER_V1'
        graph=db.msf.read_stream(2);graph_path=root/'graph.tpi';graph_path.write_bytes(graph)
        ns_evidence=dict(source='synthetic documentation fixture',abi='synthetic only',mapping='intentionally incomplete negative mapping',indices={})
        with Archive(bundle(root/'input.zip',[source,catalog_path,graph_path])) as archive:
            ctx=Context(archive,root/'stage',root/'output',root/'cache',mode='integrate')
            values=dict(globals(),**locals())
            if check_snippets is None:
                for name,snippet in fragments(): exec(compile(snippet,name,'exec'),dict(values))
            else: check_snippets(values)
            for tag in ('mixed','catalog'):
                assert (root/f'{tag}-direct.pdb').read_bytes()==(root/'output'/f'{tag}-task.pdb').read_bytes()
            assert sorted(p.name for p in (root/'output').glob('*.pdb'))==['catalog-task.pdb','mixed-task.pdb']
            assert sorted(p.name for p in root.glob('*.pdb'))==['catalog-direct.pdb','mixed-direct.pdb']
        assert file_sha256(source)==pin
        if witness_dir:
            dst=Path(witness_dir);dst.mkdir(parents=True,exist_ok=True)
            for p in [source,root/'mixed-direct.pdb',root/'catalog-direct.pdb']:shutil.copyfile(p,dst/p.name)
        print(f'{len(list(fragments()))} fixture and plan fragments passed')
if __name__=='__main__':main(witness_dir=sys.argv[1] if len(sys.argv)>1 else None)
