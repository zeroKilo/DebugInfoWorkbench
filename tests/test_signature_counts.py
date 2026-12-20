"""Physical signature counts, shared lists, malformed controls and edit isolation."""
from dataclasses import replace
from hashlib import sha256
import struct

import pytest
from workbench import msf, procedures
from workbench.errors import PdbError
from workbench.graph_contract import snapshot_of
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_combined_compare import compare_combined
from workbench.pdb_edit_procedure import _check_prior
from workbench.util import file_sha256
from test_edit_source_preflight import FIXTURE
from test_edit_family_budgets import model, wide_struct

def frame(kind, body):
    return struct.pack('<HH',2+len(body),kind)+body

def arguments(*values, count=None):
    n = len(values)
    return frame(0x1201,struct.pack('<%dI' % (1+n),n if count is None else count,*values))

def procedure(count, index=4096, *, cc=0, flags=0, result=0x74):
    return frame(0x1008,struct.pack('<IBBHI',result,cc,flags,count,index))

def method(count, index=4096):
    return frame(0x1009,struct.pack('<IIIBBHIi',0x74,0x75,0x403,0,0,count,index,0))

def sample(tmp, *rows):
    # Independent hashless TPI, preserving the fixture DBI and unrelated streams.
    with PDB(FIXTURE) as db:
        header = bytearray(db.msf.read_stream(2)[:56])
    raw = b''.join(rows)
    struct.pack_into('<IIIHH',header,8,4096,4096+len(rows),len(raw),65535,65535)
    header[32:] = bytes(24)
    path = tmp/'source.pdb'
    msf.clone_with_replacements(FIXTURE,path,{2:bytes(header)+raw})
    return path

def scan(db,index=4096):
    return db.inspect_scoped_cross_stream_dependencies(target_type_indices=[index],
        expected_source_sha256=file_sha256(db.path),include_ipi=False)

@pytest.mark.parametrize('arity,values,member',[
    (0,[],False),(1,[0],False),(1,[0x74],False),(2,[0x74,0],False),
    (3,[0x74,0x74,0],False),(0,[],True),(1,[0],True),(2,[0x74,0],True)])
def test_exact_counts_preserve_all_slots(tmp_path,arity,values,member):
    path = sample(tmp_path,arguments(*values),(method if member else procedure)(arity))
    with PDB(path) as db:
        graph,report = db.reference_graph_tpi()
        assert db.validate_reference_graph(graph)['status']=='validated_with_holds'
        args,sig = report['signature_catalog']
        assert sig['counts_match'] and not sig['signature_abi_certified']
        assert sig['argument_list_index']==4096 and sig['arity']==sig['argument_list_count']==arity
        assert sig['terminal_no_type']==bool(values and values[-1]==0)
        assert args['arity']==args['reference_slots']==arity and args['argument_type_indices']==values
        assert sorted(x.occurrence for x in graph.edges if x.relation=='argument')==list(range(arity))
        assert not report['counts'].get('zero_count_no_type_procedures')
        assert scan(db)['hits'][0]['field_offset']==(20 if member else 12)

@pytest.mark.parametrize('cc',[0,7])
@pytest.mark.parametrize('later',[False,True])
def test_shared_list_is_a_physical_identity(tmp_path,cc,later):
    ix = 4098 if later else 4096
    rows = [procedure(0,ix,cc=cc),procedure(1,ix)]
    rows.insert(ix-4096,arguments(0))
    path = sample(tmp_path,*rows)
    pin = file_sha256(path)
    with PDB(path) as db:
        graph,report = db.reference_graph_tpi()
        assert db.validate_reference_graph(graph)['checked_nodes']==3
        assert graph.id==db.reference_graph_tpi()[0].id and not report['write_authorized']
        with pytest.raises(PdbError,match='UNRESOLVED_HOLDS'):
            db.validate_reference_graph(graph,require_complete=True)
        args = report['signature_catalog'].pop(ix-4096)
        pair = report['signature_catalog']
        assert report['counts']['zero_count_no_type_procedures']==1
        assert args['argument_type_indices']==[0] and args['arity']==1
        assert [x['arity'] for x in pair]==[0,1] and [x['counts_match'] for x in pair]==[False,True]
        assert all(x['terminal_no_type'] and x['argument_list_count']==1 and x['argument_list_index']==ix
                   and not x['signature_abi_certified'] for x in pair)
        edges = [e for e in graph.edges if e.relation=='procedure_arguments']
        assert len(edges)==2 and all(e.target_node==args['node_id'] and e.field_offset==12 for e in edges)
        marker, = [e for e in graph.edges if e.relation=='argument']
        assert marker.state=='held' and marker.target_node is None and not marker.writable_candidate
        assert all(n.state=='partial' for n in graph.nodes)
        assert {h.subject_id for h in graph.holds if h.reason=='SIGNATURE_ZERO_COUNT_NO_TYPE_ABI_UNRESOLVED'}=={pair[0]['node_id']}
        scoped = scan(db,ix)
        assert not scoped['write_authorized'] and not scoped['native_abi_certified']
        assert sorted(h['record_sha256'] for h in scoped['hits'])==sorted(
            sha256(r).hexdigest() for r in rows if r!=arguments(0))
        mapping = {r.index:r for r in db.tpi()['records']}
        for row in pair:
            with pytest.raises(PdbError):
                procedures.decode_type(row['type_index'],mapping,allow_variadic=True)
            with pytest.raises(PdbError):
                _check_prior(row['type_index'],mapping,{0x74})
    assert file_sha256(path)==pin

@pytest.mark.parametrize('rows,code',[
    ([arguments(0x74),procedure(0)],'ARGCOUNT_MISMATCH'),
    ([arguments(),procedure(1)],'ARGCOUNT_MISMATCH'),
    ([arguments(0x74,0),procedure(1)],'ARGCOUNT_MISMATCH'),
    ([arguments(0x74,0),procedure(0)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(2)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),method(0)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(0,cc=1)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(0,cc=255)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(0,flags=1)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(0,result=0)],'ARGCOUNT_MISMATCH'),
    ([arguments(0),procedure(0),procedure(2)],'ARGCOUNT_MISMATCH'),
    ([arguments(0,0),procedure(2)],'NONTERMINAL_NO_TYPE'),
    ([arguments(0,0x74),procedure(2)],'NONTERMINAL_NO_TYPE'),
    ([arguments(0x74,0,0x75),procedure(3)],'NONTERMINAL_NO_TYPE'),
    ([arguments(0,0),method(2)],'NONTERMINAL_NO_TYPE'),
    ([procedure(2,4097),arguments(0,0x74)],'NONTERMINAL_NO_TYPE'),
    ([arguments(0,count=2),procedure(0)],'ARGLIST_LENGTH_MISMATCH'),
    ([arguments(0,count=0),procedure(0)],'ARGLIST_LENGTH_MISMATCH'),
    ([arguments(count=0xffffffff),procedure(0)],'ARGLIST_LENGTH_MISMATCH'),
    ([frame(0x1201,b''),procedure(0)],'SHORT_ARGLIST'),
    ([arguments(0),procedure(0,0x1009)],'MISSING_ARGLIST'),
    ([arguments(0),procedure(0,0x1001)],'WRONG_ARGLIST_KIND'),
    ([arguments(0),frame(0x1008,bytes(8))],'SIGNATURE_LENGTH_MISMATCH'),
    ([arguments(0),frame(0x1009,bytes(20))],'SIGNATURE_LENGTH_MISMATCH')])
def test_malformed_signatures_stay_held(tmp_path,rows,code):
    path = sample(tmp_path,*rows)
    pin = file_sha256(path)
    with PDB(path) as db:
        for reader in (db.reference_graph_tpi,lambda:scan(db)):
            with pytest.raises(PdbError,match='TPI_GRAPH_.*'+code):
                reader()
    editor = model(path)
    editor.add_metadata(editor.fragment(additions=[wide_struct(2)]))
    dest = tmp_path/'refused.pdb'
    with pytest.raises(PdbError,match='TPI_GRAPH_.*'+code):
        _save_combined(editor,dest)
    assert not dest.exists() and file_sha256(path)==pin

def test_missing_return_reference(tmp_path):
    with PDB(sample(tmp_path,arguments(0),procedure(0,result=0x1002))) as db:
        with pytest.raises(PdbError,match='DANGLING_INDEX'):
            db.reference_graph_tpi()

@pytest.mark.parametrize('damage',['count_hold','omit_argument','omit_list_link','omit_prototype_hold'])
def test_validate_checks_signature_claims(tmp_path,damage):
    with PDB(sample(tmp_path,arguments(0),procedure(0))) as db:
        graph,_ = db.reference_graph_tpi()
        nodes,edges,holds,ev = [list(v) for v in (graph.nodes,graph.edges,graph.holds,graph.evidence)]
        proc, = [n for n in nodes if n.location.type_index==4097]
        if damage in ('count_hold','omit_prototype_hold'):
            hold, = [h for h in holds if h.id==proc.hold_id]
            holds.remove(hold)
            nodes.remove(proc)
            if damage=='count_hold':
                new = replace(hold,reason='UNRELATED')
                holds.append(new)
                nodes.append(replace(proc,hold_id=new.id))
            else:
                nodes.append(replace(proc,state='supported',hold_id=None))
        else:
            rel = 'argument' if damage=='omit_argument' else 'procedure_arguments'
            bad, = [e for e in edges if e.relation==rel]
            edges.remove(bad)
            holds = [h for h in holds if h.id!=bad.hold_id]
            ev = [v for v in ev if v.id not in bad.evidence_ids]
        poisoned = snapshot_of(graph.sources,ev,holds,nodes,edges)
        with pytest.raises(PdbError,match='REFERENCE_VALIDATOR_(SIGNATURE|ARGLIST)'):
            db.validate_reference_graph(poisoned)

def test_unrelated_append_preserves_shared_records(tmp_path):
    path = sample(tmp_path,arguments(0),procedure(0),procedure(1))
    original = file_sha256(path)
    dest = tmp_path/'copy.pdb'
    editor = model(path)
    editor.add_metadata(editor.fragment(additions=[wide_struct(2)]))
    plan = editor.validate()
    proof = _save_combined(editor,dest)
    assert proof['changed_logical_streams']==[2] and not proof['changed_type_indices']
    assert compare_combined(path,dest,plan)['candidate_sha256']==file_sha256(dest)
    with PDB(path) as src,PDB(dest) as after:
        assert src.msf.read_stream(2)[56:]==after.msf.read_stream(2)[56:56+44]
        assert after.reference_graph_tpi()[1]['counts']['zero_count_no_type_procedures']==1
    assert file_sha256(path)==original
