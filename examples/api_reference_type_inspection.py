"""Read-only type inspection and synthetic graph-planning examples.

Run from the repository root: python examples/api_reference_type_inspection.py
The native PDB is never edited. Synthetic contract objects do not represent
verified claims about that PDB or authorize any native serialization.
"""
from pathlib import Path
import hashlib
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench.pdb import PDB
from workbench.types import TypeIndex
from workbench import dependencies as dep, layout, layout_audit, enum_diagnostics as ed
from workbench import signatures as sig, graph_contract as gc
from workbench.type_record_views import TypeRecordViews
from workbench.util import file_sha256
from workbench.errors import PdbError


def main(check_snippets=None):
    path = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pin = file_sha256(path)
    with PDB(path) as pdb:
        records = pdb.tpi()['records']
        types = TypeIndex(records)
        record = types.find('ExampleRecord', include_forward=False)[0]
        enum = types.find('ExampleState', include_forward=False)[0]
        members, complete = types.members(record)
        assert complete and [(m.name, m.offset) for m in members] == [('value', 0), ('state', 4), ('reserved', 5)]
        view = TypeRecordViews(pdb, stream='TPI', expected_source_sha256=pin)
        selected = view.inspect([record.index], include_raw=True)
        assert selected['records'][0]['name'] == 'ExampleRecord'
        assert not selected['write_authorized']
        assert ed.decode_enum_header(enum)['name'] == 'ExampleState'
        audited = layout_audit.audit(records)
        assert audited['candidate_only']
        spans = [layout.Span('value', 0, 4), layout.Span('state', 4, 1), layout.Span('reserved', 5, 3)]
        assert not layout.check_spans(8, spans)['gaps']
        graph = dep.Graph([('owner', 'member'), ('member', 'leaf')])
        assert graph.unresolved({'owner', 'member'}) == {'owner': ['leaf'], 'member': ['leaf']}
        # Synthetic decorated names; no target function is inferred from these.
        decorated = '?Get@Example@@QEBAHXZ'
        extended = '?Set@Example@@QEAAXPEAH@Z'
        signature = sig.decode_member(decorated)
        assert signature.return_type == 'int' and signature.receiver_const
        assert sig.decode_extended(extended).parameters == ('int*',)
        publics = [{'name': decorated, 'va': 0x140001000, 'exact_pdata_start': True}]
        reviewed, stats = sig.classify(publics, ['Example'])
        assert reviewed[0]['status'] == 'REVIEW_READY' and stats['review_ready'] == 1
        # All hashes and claims below belong to a synthetic planning exercise.
        h = lambda data: hashlib.sha256(data).hexdigest()
        source = gc.Source(h(b'synthetic PDB'), 'synthetic', 'documentation control')
        loc_a = gc.Location(source.id, 'tpi', stream=2, type_index=0x1000)
        loc_b = gc.Location(source.id, 'tpi', stream=2, type_index=0x1001)
        raw_a, raw_b = h(b'\x00' * 8), h(b'\x01' * 8)
        ev_a = gc.Evidence(source.id, 'synthetic record A', raw_a, 0, 8, record_locator=loc_a.id)
        ev_b = gc.Evidence(source.id, 'synthetic record B', raw_b, 0, 8, record_locator=loc_b.id)
        node_a = gc.Node(loc_a, 'synthetic A', 'supported', raw_a, 8, (ev_a.id,))
        node_b = gc.Node(loc_b, 'synthetic B', 'supported', raw_b, 8, (ev_b.id,))
        edge = gc.Edge(node_a.id, 'synthetic reference', 'tpi', node_b.id, 'supported', (ev_a.id,), field_offset=4, field_width=4, byte_origin='raw_record')
        snapshot = gc.snapshot_of([source], [ev_a, ev_b], [], [node_b, node_a], [edge])
        intent = gc.EditIntent('replace_node', node_a.id, node_a.revision, (ev_a.id,), {'new_raw_sha256': h(b'\x02' * 8)})
        changes = gc.ChangeSet(snapshot.id, (intent,), 'synthetic planning only')
        planned = gc.preflight(snapshot, changes)
        assert planned.valid_for_graph_planning and not planned.emission_authorized
        hold = gc.Hold(source.id, 'insufficient_evidence', node_a.id, 'illustrative hold', (ev_a.id,))
        if check_snippets is not None:
            check_snippets(dict(globals(), **locals()))
    assert file_sha256(path) == pin
    print('Type inspection and planning examples passed')


if __name__ == '__main__':
    main()
