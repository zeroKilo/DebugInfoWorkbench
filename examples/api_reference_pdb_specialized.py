"""Four narrowly admitted existing-PDB transactions, on synthetic data only."""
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


def specialized_fragments():
    text = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    names = json.loads((REPO / 'doc/api/behavior/pdb_specialized_examples.json').read_text())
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
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    original_pin = file_sha256(source)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        staged = root / 'staged.pdb'
        editor = editing.Editor(source)
        udt_index = editor.add_structure('DocPair', 8, [editing.Field('X', 'uint32', 0), editing.Field('Y', 'uint32', 4)])
        old_modifier = editor.add_modifier('uint32', const=True)
        new_modifier = editor.add_modifier('uint16', const=True)
        pointer_index = editor.add_pointer(old_modifier)
        assert editor.save(staged)['passed']
        pin = file_sha256(staged)
        with PDB(staged) as db:
            index = TypeIndex(db.tpi()['records'])
            fieldlist_index = index.get(udt_index).field_list
            correction_args = dict(type_index=udt_index, name='DocPair', corrections=[
                dict(name='X', offset=0, old_type='uint32', new_type='int32'),
                dict(name='Y', offset=4, old_type='uint32', new_type='float32')])
            rename_args = dict(type_index=udt_index, name='DocPair', renames=[dict(old_name='X', new_name='FirstValue', offset=0)])
            pointer_args = dict(pointer_index=pointer_index, old_target_index=old_modifier, new_target_index=new_modifier)
            member_args = dict(fieldlist_index=fieldlist_index, member_type_byte_offset=8, old_type_index=0x75, new_type_index=0x74)
            correction_evidence = rename_evidence = dict(declaration='Synthetic example declaration', layout='Two four-byte scalar slots, size eight')
            pointer_evidence = member_evidence = ['Synthetic example intent, not original program evidence']
            correction_candidate, rename_candidate, pointer_candidate, member_candidate = [root / f'{n}.pdb' for n in ('correction','rename','pointer','member')]
            operations = [('complete_udt_correction', correction_candidate, correction_args, correction_evidence), ('udt_member_rename', rename_candidate, rename_args, rename_evidence), ('pointer_referent_retarget', pointer_candidate, pointer_args, pointer_evidence), ('member_type_retarget', member_candidate, member_args, member_evidence)]
            for method, candidate, args, evidence in operations:
                report = getattr(db, 'integrate_'+method)(candidate, expected_source_sha256=pin, evidence=evidence, **args)
                assert report['changed_logical_streams'] == [2, 9]
                assert not report['seed_promotion_authorized']
            # Negative controls for actual admission limits and independent comparison.
            rejected = root / 'rejected.pdb'
            expect_pdb_error(lambda: db.integrate_complete_udt_correction(rejected, expected_source_sha256='0'*64, evidence=correction_evidence, **correction_args))
            expect_pdb_error(lambda: db.integrate_udt_member_rename(rejected, expected_source_sha256=pin, evidence=rename_evidence, **dict(rename_args, renames=[dict(old_name='X',new_name='Z',offset=0)])))
            expect_pdb_error(lambda: db.integrate_pointer_referent_retarget(rejected, expected_source_sha256=pin, evidence=pointer_evidence, **dict(pointer_args,new_target_index=udt_index)))
            expect_pdb_error(lambda: db.integrate_member_type_retarget(rejected, expected_source_sha256=pin, evidence=member_evidence, **dict(member_args,member_type_byte_offset=9)))
            assert not rejected.exists()
            expect_pdb_error(lambda: db.compare_candidate_complete_udt_correction(correction_candidate, **dict(correction_args,corrections=correction_args['corrections'][:1])))
            paths = [staged, correction_candidate, rename_candidate, pointer_candidate, member_candidate]
            hashes = {p: file_sha256(p) for p in paths}
            with Archive(bundle(root / 'input.zip', paths)) as archive:
                ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
                values = dict(globals(), **locals())
                if check_snippets is None:
                    count = 0
                    for name, snippet in specialized_fragments():
                        exec(compile(snippet, name, 'exec'), dict(values))
                        count += 1
                    assert count == 14
                    print(f'{count} specialized transaction fragments passed')
                else:
                    check_snippets(values)
                for name in ('correction','rename','pointer','member'):
                    assert file_sha256(root / f'direct-{name}.pdb') == file_sha256(root / 'output' / f'task-{name}.pdb') == file_sha256(root / f'{name}.pdb')
                with ctx.pdb.open('staged.pdb') as task_db:
                    assert task_db.compare_candidate_complete_udt_correction(ctx.input('correction.pdb'), **correction_args)['exact_record_byte_differential']
                    assert task_db.compare_candidate_udt_member_rename(ctx.input('rename.pdb'), **rename_args)['fieldlist_byte_length_changed']
            assert all(file_sha256(p) == h for p,h in hashes.items())
            if witness_dir is not None:
                witness_dir = Path(witness_dir)
                witness_dir.mkdir(parents=True, exist_ok=True)
                for p in paths:
                    (witness_dir / p.name).write_bytes(p.read_bytes())
    assert file_sha256(source) == original_pin
    print('Specialized existing-PDB API reference examples passed')


if __name__ == '__main__':
    main()
