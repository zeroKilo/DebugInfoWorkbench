"""Synthetic existing-UDT resize and bounded dependency transactions."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, editing
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.types import TypeIndex
from workbench.util import file_sha256


def resize_fragments():
    text = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    names = json.loads((REPO / 'doc/api/behavior/pdb_resize_examples.json').read_text())
    parts = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        if name in names:
            snippets = re.findall(r'```python\n(.*?)\n```', body, re.S)
            assert len(snippets) == 1, name
            yield name, snippets[0]

def expect_pdb_error(operation):
    try:
        operation()
    except PdbError:
        return
    raise AssertionError('Expected PdbError')

def main(check_snippets=None, witness_dir=None):
    fixture = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    fixture_pin = file_sha256(fixture)
    methods = dict(tail='udt_tail_growth', split='udt_member_split', growth='udt_byvalue_growth', fanout='udt_byvalue_fanout', chain='udt_byvalue_chain', branch_chain='udt_byvalue_branch_chain')
    with TemporaryDirectory() as temp, ExitStack() as stack:
        root = Path(temp)
        dbs, pins, args, evidence, candidates, paths, dag, inspect_args = {}, {}, {}, {}, {}, {}, {}, {}
        field = dict(name='C', type='uint32')
        for tag in methods:
            e = editing.Editor(fixture)
            child_name = 'DocChild'
            c = e.add_structure(child_name, 8, [editing.Field('A','uint32',0), editing.Field('B','uint32',4)])
            parents = []
            owners = [c]
            sizes = [8]
            if tag in ('growth','fanout','chain','branch_chain'):
                a = e.add_structure('DocParentA', 12, [editing.Field('Tag','uint32',0),editing.Field('Child',c,4)])
                parents.append(dict(index=a,name='DocParentA')); owners.append(a); sizes.append(12)
                if tag in ('fanout','branch_chain'):
                    b = e.add_structure('DocParentB', 16, [editing.Field('Tag','uint32',0),editing.Field('Tag2','uint32',4),editing.Field('Child',c,8)])
                    parents.append(dict(index=b,name='DocParentB')); owners.append(b); sizes.append(16)
                grand = None
                if tag in ('chain','branch_chain'):
                    grand = e.add_structure('DocGrand', 16, [editing.Field('Tag','uint32',0),editing.Field('Parent',a,4)])
                    owners.append(grand); sizes.append(16)
                identities = dict(child_index=c, child_name=child_name)
                if tag in ('growth','chain'):
                    identities.update(parent_index=a,parent_name='DocParentA')
                else:
                    identities.update(parents=parents)
                if grand is not None:
                    identities.update(grandparent_index=grand,grandparent_name='DocGrand')
                if tag=='branch_chain': identities['chain_parent_index']=a
                inspect_args[tag]=dict(identities)
                args[tag]=dict(identities,new_field=field)
                dag[tag]=dict(profile=tag,child_index=c,child_name=child_name,parents=parents,new_field=field,chain_parent_index=a if grand is not None else None,grandparent_index=grand,grandparent_name='DocGrand' if grand is not None else None)
                keys=['declaration','layout','dependent_layout','dependency_review']
                if tag in ('fanout','branch_chain'):keys.append('fanout_review')
                if tag in ('chain','branch_chain'):keys.append('chain_review')
            elif tag=='tail':
                args[tag]=dict(type_index=c,name=child_name,new_field=field)
                keys=['declaration','layout','dependency_review']
            else:
                args[tag]=dict(type_index=c,name=child_name,split=dict(old_name='A',offset=0,old_type='uint32',parts=[dict(name='ALow',type='uint16'),dict(name='AHigh',type='uint16')]))
                keys=['declaration','layout']
            evidence[tag]={k:f'Synthetic {tag} example; explicit contiguous scalar and terminal owner geometry, not original program evidence' for k in keys}
            paths[tag]=root/f'{tag}-source.pdb'; assert e.save(paths[tag])['passed']
            pins[tag]=file_sha256(paths[tag]); dbs[tag]=stack.enter_context(PDB(paths[tag]))
            candidates[tag]=root/f'{tag}-candidate.pdb'
            report=getattr(dbs[tag],'integrate_'+methods[tag])(candidates[tag],expected_source_sha256=pins[tag],evidence=evidence[tag],**args[tag])
            assert report['changed_logical_streams']==[2,9] and not report['native_abi_certified']
            proof=getattr(dbs[tag],'compare_candidate_'+methods[tag])(candidates[tag],**args[tag])
            assert proof['candidate_sha256']==file_sha256(candidates[tag])
            with PDB(candidates[tag]) as candidate:
                idx=TypeIndex(candidate.tpi()['records'])
                assert [idx.get(i).size for i in owners]==[n+(0 if tag=='split' else 4) for n in sizes]
            if tag in dag:
                plan=dbs[tag].inspect_udt_dependency_dag(expected_source_sha256=pins[tag],**dag[tag])
                assert plan['observed_tpi_owner_edges_exact'] and not plan['write_authorized']
                coord=root/f'{tag}-coordinated.pdb'
                report=dbs[tag].coordinate_udt_dependency_dag_candidate(coord,expected_source_sha256=pins[tag],evidence=evidence[tag],**dag[tag])
                assert report['independent_raw_stream_oracle'] and file_sha256(coord)==file_sha256(candidates[tag])
        rejected=root/'rejected.pdb'
        expect_pdb_error(lambda:dbs['tail'].integrate_udt_tail_growth(rejected,expected_source_sha256='0'*64,evidence=evidence['tail'],**args['tail']))
        expect_pdb_error(lambda:dbs['fanout'].integrate_udt_byvalue_fanout(rejected,expected_source_sha256=pins['fanout'],evidence=evidence['fanout'],**dict(args['fanout'],parents=args['fanout']['parents'][:1])))
        expect_pdb_error(lambda:dbs['chain'].coordinate_udt_dependency_dag_candidate(rejected,expected_source_sha256=pins['chain'],evidence={},**dag['chain']))
        expect_pdb_error(lambda:dbs['growth'].compare_candidate_udt_byvalue_growth(candidates['growth'],**dict(args['growth'],new_field=dict(name='Wrong',type='uint32'))))
        expect_pdb_error(lambda:dbs['split'].integrate_udt_member_split(rejected,expected_source_sha256=pins['split'],evidence=evidence['split'],**dict(args['split'],split=dict(args['split']['split'],parts=[dict(name='ALow',type='uint8'),dict(name='AHigh',type='uint16')]))))
        assert not rejected.exists()
        all_paths=list(paths.values())+list(candidates.values())
        with Archive(bundle(root/'input.zip',all_paths)) as archive:
            ctx=Context(archive,root/'stage',root/'output',root/'cache')
            values=dict(globals(),**locals())
            if check_snippets is None:
                fragments=list(resize_fragments()); assert len(fragments)==28
                for name,snippet in fragments:exec(compile(snippet,name,'exec'),dict(values))
            else:check_snippets(values)
            for tag in methods:
                assert file_sha256(root/f'{tag}-direct.pdb')==file_sha256(root/'output'/f'{tag}-task.pdb')==file_sha256(candidates[tag])
            assert file_sha256(root/'branch_chain-dag-direct.pdb')==file_sha256(root/'output'/'branch_chain-dag-task.pdb')==file_sha256(candidates['branch_chain'])
        assert all(file_sha256(paths[k])==pins[k] for k in methods)
        if witness_dir is not None:
            target=Path(witness_dir);target.mkdir(parents=True,exist_ok=True)
            for p in all_paths:(target/p.name).write_bytes(p.read_bytes())
    assert file_sha256(fixture)==fixture_pin
    print('Bounded resize and dependency API examples passed')

if __name__=='__main__':main()
