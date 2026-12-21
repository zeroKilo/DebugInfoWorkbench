"""V20 P02: LF_INDEX continuation writing for large canonical additions."""
import struct

from workbench.pdb import PDB
from workbench.pdb_edit_combined import _save_combined
from workbench.pdb_edit_source import read_edit_tpi
from workbench.types import TypeIndex
from test_edit_family_budgets import model, wide_struct

def _rows(source):
    with PDB(source) as pdb:
        return read_edit_tpi(pdb, pdb.tpi()['records']).rows

def test_large_addition_splits_into_lf_index_linked_fieldlist(tmp_path):
    m = model(limits={'type_members': 469})
    m.add_metadata(m.fragment(additions=[wide_struct(469, name_width=128)]))
    plan = m.validate()
    addition = plan['additions'][0]
    assert addition['fragment_count'] == 2
    dest = tmp_path / 'out.pdb'
    proof = _save_combined(m, dest)
    rows = _rows(dest)
    first, second, owner = rows[-3], rows[-2], rows[-1]
    assert struct.unpack_from('<H', first, 2)[0] == 0x1203
    assert struct.unpack_from('<H', second, 2)[0] == 0x1203
    assert struct.unpack_from('<H', owner, 2)[0] == 0x1505
    assert struct.unpack_from('<I', owner, 8)[0] == addition['field_list_index']
    assert first[-8:] == struct.pack('<HHI', 0x1404, 0, addition['field_list_index'] + 1)
    with PDB(dest) as db:
        graph, summary = db.reference_graph_tpi()
        assert db.validate_reference_graph(graph)['source_sha256'] == proof['candidate_sha256']
        refs = [e for e in graph.edges if e.relation == 'field_continuation']
        assert len(refs) == 1
        types = TypeIndex(db.tpi()['records'])
        members, complete = types.members(types.get(addition['index']), allow_nested=False,
                                          follow_continuations=True)
        assert complete and len(members) == 469
