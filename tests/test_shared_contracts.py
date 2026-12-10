"""Shared data contracts: planning only; no native output or original edits."""
import copy
import hashlib
import json
from pathlib import Path

import pytest
from workbench.pdb import PDB
from workbench import generic_catalog_import as cat, generic_edit_plan as plan
from workbench import graph_contract as graph, editing, research, layout
from workbench.errors import PdbError

ROOT = Path(__file__).resolve().parents[1]
PDB_PATH = ROOT/'tests/fixtures/minimal_pe_pdb/minimal.pdb'
PIN = hashlib.sha256(PDB_PATH.read_bytes()).hexdigest()


def catalog():
    return dict(schema=cat.SCHEMA, source_sha256=PIN,
                source_evidence='Synthetic documentation planning example only.',
                types=[dict(id='doc_type', name='DocType', udt_kind='structure', size=4,
                            fields=[dict(name='value', offset=0, type='uint32')]),
                       dict(id='doc_owner', name='DocOwner', udt_kind='class', size=4,
                            fields=[dict(name='child', offset=0, type={'catalog_id':'doc_type'})])],
                enums=[dict(id='doc_enum', name='DocEnum', underlying='uint8',
                            enumerators=[dict(name='A', value=1)])],
                publics=[dict(id='doc_public', name='DocPublic', segment=1, offset=0, flags=0)],
                methods=[dict(id='doc_method', public=dict(name='DocMethod', segment=1, offset=4, flags=2),
                              module_index=0, receiver={'catalog_id':'doc_owner'}, return_type='void',
                              arguments=[{'catalog_id':'doc_enum'}])])

def test_catalog_four_families_and_reordering():
    c = catalog()
    p = PDB(PDB_PATH).plan_catalog_edits(catalog=c, expected_source_sha256=PIN)
    assert p['intent_count']==5 and p['status']=='HELD_READ_ONLY_CATALOG_PLAN'
    assert p['kind_counts']=={'udt_add':2,'enum_add':1,'public_append':1,'method_associate':1}
    order = p['execution_order']
    assert order.index('doc_type') < order.index('doc_owner') < order.index('doc_method')
    assert order.index('doc_enum') < order.index('doc_method')
    assert all(not p[k] for k in ('catalog_admission','original_producer_admitted','candidate_publication_authorized','native_abi_certified','windows_importer_certified'))
    c['types'].reverse()
    q = PDB(PDB_PATH).plan_catalog_edits(catalog=c, expected_source_sha256=PIN)
    assert p==q and hashlib.sha256(PDB_PATH.read_bytes()).hexdigest()==PIN
    assert plan.EditPlan.from_dict(p['base_plan']).to_dict()==p['base_plan']

@pytest.mark.parametrize('change,error', [
    (lambda c:c.update(profile='unexpected'),'INVALID_SCHEMA'),
    (lambda c:c.update(source_sha256='0'*64),'SOURCE_PIN_MISMATCH'),
    (lambda c:c['enums'][0]['enumerators'][0].update(value=256),'ENUM_VALUE_EXCEEDS_DECLARED_WIDTH'),
    (lambda c:c['publics'][0].update(flags=4),'PUBLIC_FLAGS_UNSUPPORTED'),
    (lambda c:c['types'][0].update(id='doc_enum'),'DUPLICATE_ID'),
    (lambda c:c['types'][1]['fields'][0].update(type={'namespace':'IPI','index':4096}),'CROSS_NAMESPACE_REF'),
])
def test_catalog_rejections(change,error):
    c=catalog();change(c)
    with pytest.raises(PdbError,match=error):cat.normalize(c,expected_source_sha256=PIN)

def test_catalog_unresolved_and_stale_plan():
    c=catalog();c['types'][1]['fields'][0]['type']={'catalog_id':'missing'}
    with pytest.raises(PdbError,match='UNRESOLVED_NEW_TYPE_REF'):
        PDB(PDB_PATH).plan_catalog_edits(catalog=c,expected_source_sha256=PIN)
    p=PDB(PDB_PATH).plan_catalog_edits(catalog=catalog(),expected_source_sha256=PIN)['base_plan']
    p['writer_admission']=True
    with pytest.raises(PdbError,match='PLAN_DIGEST_MISMATCH'):plan.EditPlan.from_dict(p)

@pytest.mark.parametrize('raw,error', [(b'{"a":1,"a":2}','JSON_DUPLICATE_KEY'),(b'{"a":NaN}','JSON_NONFINITE'),(b'\xff','INVALID_JSON')])
def test_catalog_strict_json(tmp_path,raw,error):
    path=tmp_path/'catalog.json';path.write_bytes(raw)
    with pytest.raises(PdbError,match=error):cat.decode_json_file(path)

def graph_example():
    s=graph.Source(PIN,'synthetic example','Hypothetical graph record locations')
    a=graph.Location(s.id,'tpi',stream=2,type_index=0x1000,record_offset=10)
    b=graph.Location(s.id,'tpi',stream=2,type_index=0x1001,record_offset=20)
    ev=graph.Evidence(s.id,'Hypothetical byte span','1'*64,0,4,record_locator=a.id)
    ev2=graph.Evidence(s.id,'Hypothetical target span','2'*64,0,4,record_locator=b.id)
    na=graph.Node(a,'synthetic','supported','1'*64,8,(ev.id,))
    nb=graph.Node(b,'synthetic','supported','2'*64,8,(ev2.id,))
    edge=graph.Edge(na.id,'type','tpi',nb.id,'supported',(ev.id,),0,4,'raw_record')
    snap=graph.snapshot_of([s],[ev2,ev],[],[nb,na],[edge])
    return s,ev,na,nb,edge,snap

def test_graph_identity_and_preflight():
    s,ev,na,nb,edge,snap=graph_example()
    assert edge.writable_candidate
    assert graph.Location(s.id,'tpi',stream=2,type_index=0x1000,record_offset=99).id==na.id
    assert snap.to_dict()['schema_version']=='1.0'
    i=graph.EditIntent('add_node',None,None,(ev.id,),{'source_id':s.id,'target_space':'tpi','record_kind':'synthetic'})
    changes=graph.ChangeSet(snap.id,(i,),'Documentation-only plan')
    result=graph.preflight(snap,changes)
    assert result.valid_for_graph_planning and not result.emission_authorized and len(result.draft_node_ids)==1
    i.payload['record_kind']='changed'
    r=graph.preflight(snap,changes)
    assert not r.valid_for_graph_planning and 'MUTATED_INTENT_PAYLOAD' in r.reasons

def test_graph_bad_origin_and_semantic_edges():
    s,ev,na,nb,edge,snap=graph_example()
    semantic=graph.Edge(na.id,'semantic','tpi',nb.id,'supported',(ev.id,),semantic_only=True)
    assert not semantic.writable_candidate
    bad=graph.Edge(na.id,'type','tpi',nb.id,'supported',(ev.id,),0,4,'payload_after_kind')
    with pytest.raises(graph.ContractError,match='origin translation'):
        graph.snapshot_of(snap.sources,snap.evidence,[],snap.nodes,[bad])
    with pytest.raises(graph.ContractError,match='namespace mismatch'):
        bad=graph.Edge(na.id,'type','ipi',nb.id,'supported',(ev.id,),0,4,'raw_record')
        graph.snapshot_of(snap.sources,snap.evidence,[],snap.nodes,[bad])

def test_graph_held_state_and_evidence_locator():
    s,ev,na,nb,edge,snap=graph_example()
    with pytest.raises(graph.ContractError,match='require hold'):
        graph.Node(na.location,'synthetic','held',na.raw_sha256,8,(ev.id,))
    h=graph.Hold(s.id,'insufficient_evidence',na.id,'Hypothetical unresolved record',(ev.id,))
    node=graph.Node(na.location,'synthetic','held',na.raw_sha256,8,(ev.id,),h.id)
    held=graph.snapshot_of(snap.sources,snap.evidence,[h],[node,nb],[])
    assert held.to_dict()['holds'][0]['id']==h.id
    with pytest.raises(graph.ContractError,match='provenance mismatch'):
        wrong=graph.Node(nb.location,'synthetic','supported',nb.raw_sha256,8,(ev.id,))
        graph.snapshot_of(snap.sources,snap.evidence,[],[wrong],[])

def test_direct_declarations_and_dependency_policy():
    assert editing.Reference('uint32',const=True,rvalue=True).target=='uint32'
    assert editing.BitField('flag','uint32',0,1,3).bit_position==3
    assert editing.Field('value','uint32',0).access=='public'
    assert editing.Base('Base').offset==0
    deps=research.DependencyIndex([research.Dependency('Owner','Child'),research.Dependency('Owner','Ptr','pointer')])
    assert deps.blockers('Owner',{'Child'})==[]
    assert 'Owner' in deps.affected({'Child'})

def test_data_structure_reference_matches_inventory():
    inv=json.loads((ROOT/'doc/schemas/inventory.json').read_text())
    doc=(ROOT/'doc/schemas/DATA_STRUCTURES.md').read_text()
    headings={part.splitlines()[0]:part for part in doc.split('\n## ')[1:]}
    assert set(headings)=={x['name'] for x in inv['dataclasses']}
    for record in inv['dataclasses']:
        part=headings[record['name']]
        field_rows=[line for line in part.splitlines() if line.startswith('| `')]
        assert len(field_rows)==len(record['fields'])
        for field,row in zip(record['fields'],field_rows):
            assert row.startswith(f"| `{field['name']}` | `{field['annotation'].replace('|',chr(92)+'|')}` | ")
            default='Required' if field['default'] is None else '`'+field['default'].replace('|',chr(92)+'|')+'`'
            assert f' | {default} | ' in row
    assert sum(len(x['fields']) for x in inv['dataclasses'])==217
