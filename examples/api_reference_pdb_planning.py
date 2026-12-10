"""Generic planning and narrowly bounded append examples, using synthetic declarations.
Run from the repository root. No original file is modified or executable run.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, editing, graph_contract as gc
from workbench.archive import Archive, bundle
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.typed_source_differential import inspect_source_udt
from workbench.util import file_sha256


def planning_fragments():
    text = (REPO / 'doc/api/behavior/PDB.md').read_text(encoding='utf-8')
    names = json.loads((REPO / 'doc/api/behavior/pdb_planning_examples.json').read_text())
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
    pin = file_sha256(source)
    with TemporaryDirectory() as temp, PDB(source) as db:
        root = Path(temp)
        declaration = dict(name='ExampleScalar', udt_kind='structure', size=4,
                           fields=[dict(name='value', offset=0, type='uint32')])
        explanation = 'Synthetic documentation declaration, not recovered source facts.'
        plan_args = dict(expected_source_sha256=pin,
                         intents=[dict(intent_id='sample', kind='udt_add', data=declaration)],
                         source_evidence=explanation)
        plan = db.plan_edit(**plan_args)
        catalog = dict(schema='pe_pdb_workbench.generic_catalog.v1', source_sha256=pin,
                       source_evidence=explanation, types=[dict(id='sample', **declaration)],
                       enums=[], publics=[], methods=[])
        catalog_path = root / 'catalog.json'
        catalog_path.write_text(json.dumps(catalog), encoding='utf-8')
        snapshot, summary = db.reference_graph_tpi()
        node = next(n for n in snapshot.nodes if n.state == 'supported' and n.evidence_ids)
        intent = gc.EditIntent('replace_node', node.id, node.revision, node.evidence_ids,
                               {'new_raw_sha256': hashlib.sha256(b'synthetic proposed bytes').hexdigest()})
        changes = gc.ChangeSet(snapshot.id, (intent,), 'Hypothetical change, no native serialization')
        scalar_fields = [editing.Field('value', 'uint32', 0)]
        scalar_pdb = root / 'scalar.pdb'
        result = db.integrate_tpi_append(scalar_pdb, expected_source_sha256=pin,
                                         name='ExampleScalar', size=4, fields=scalar_fields)
        scalar_index = result['new_type_index']
        scalar_pin = file_sha256(scalar_pdb)
        typed_fields = [editing.Field('inner', scalar_index, 0)]
        evidence = {'declaration': 'Synthetic ExampleWrapper contains one ExampleScalar by value.',
                    'layout': 'Synthetic four-byte scalar member at offset zero.'}
        typed_pdb = root / 'typed.pdb'
        with PDB(scalar_pdb) as prior:
            source_udts = {scalar_index: inspect_source_udt(prior.tpi()['records'], scalar_index)}
            typed = prior.integrate_tpi_typed_append(typed_pdb, expected_source_sha256=scalar_pin,
                name='ExampleWrapper', size=4, fields=typed_fields, evidence=evidence)
            typed_index = typed['new_type_index']
        typed_pin = file_sha256(typed_pdb)
        # Explicit negative controls: a forged plan digest, stale source pin,
        # occupied destination and a missing index/rebuild declaration.
        tampered_plan = dict(plan, plan_sha256='0' * 64)
        expect_pdb_error(lambda: db.inspect_generic_candidate_preflight(plan=tampered_plan))
        missing = root / 'stale.pdb'
        expect_pdb_error(lambda: db.integrate_tpi_append(missing,
            expected_source_sha256='0' * 64, name='Stale', size=4, fields=scalar_fields))
        assert not missing.exists()
        expect_pdb_error(lambda: db.integrate_tpi_append(scalar_pdb,
            expected_source_sha256=pin, name='Occupied', size=4, fields=scalar_fields))
        assert file_sha256(scalar_pdb) == scalar_pin
        prerequisites = db.check_reference_transaction(snapshot, changes)
        assert not prerequisites['serializer_eligible']
        assert not prerequisites['declarations_cover_observed_impact']
        with Archive(bundle(root / 'input.zip', [source, catalog_path, scalar_pdb, typed_pdb])) as archive:
            ctx = Context(archive, root / 'stage', root / 'output', root / 'cache')
            values = dict(globals(), **locals())
            if check_snippets is None:
                count = 0
                for name, snippet in planning_fragments():
                    exec(compile(snippet, name, 'exec'), dict(values))
                    count += 1
                print(f'{count} PDB planning and append documentation fragments passed')
            else:
                check_snippets(values)
        assert file_sha256(scalar_pdb) == scalar_pin and file_sha256(typed_pdb) == typed_pin
        if witness_dir is not None:
            witness_dir = Path(witness_dir)
            witness_dir.mkdir(parents=True, exist_ok=True)
            for path in (scalar_pdb, typed_pdb):
                (witness_dir / path.name).write_bytes(path.read_bytes())
    assert file_sha256(source) == pin
    print('PDB planning and append API reference examples passed')


if __name__ == '__main__':
    main()
