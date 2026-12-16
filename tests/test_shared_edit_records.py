"""Independent same-index writer/compare invariants using synthetic PDBs."""
import struct

import pytest
from workbench import editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_source import read_edit_tpi
from workbench.pdb_edit_records import append_inline_member, rebuild_same_index_tpi
from workbench.pdb_edit_compare import compare_expected_tpi, compare_stream_changes
from workbench.types import TypeIndex
from test_edit_source_preflight import FIXTURE, OPERATIONS, growth_fixture
from test_same_index_member_edit import make_source, apply, method, request


def load_rows(path, owner):
    with PDB(path) as pdb:
        decoded = pdb.tpi()['records']
        data = read_edit_tpi(pdb, decoded)
        field = TypeIndex(decoded).get(owner).field_list
    return data, field

@pytest.mark.parametrize('hashless', [False, True])
@pytest.mark.parametrize('fault,reason', [
    ('undeclared', 'UNDECLARED_RECORD_CHANGE'), ('no_op', 'DECLARED_RECORD_NOT_CHANGED'),
    ('kind', 'RECORD_KIND_CHANGED'), ('frame', 'INVALID_RECORD_FRAME'),
    ('append', 'TYPE_UNIVERSE_CHANGED'), ('remove', 'TYPE_UNIVERSE_CHANGED'),
    ('duplicate', 'INVALID_REPLACEMENT_INDICES'), ('outside', 'INVALID_REPLACEMENT_INDICES'),
])
def test_exact_replacement_contract(tmp_path, hashless, fault, reason):
    source, owner = make_source(tmp_path, hashless)
    plan, field = load_rows(source, owner)
    rows = list(plan.rows)
    index = field - 0x1000
    rows[index] = append_inline_member(rows[index], 0x75, 8, 'Extra')
    changed = [field]
    if fault == 'undeclared':
        changed = [owner]
    elif fault == 'no_op':
        changed.append(owner)
    elif fault == 'kind':
        row = bytearray(rows[index]); struct.pack_into('<H', row, 2, 0x1505); rows[index] = bytes(row)
    elif fault == 'frame':
        rows[index] += b'x'
    elif fault == 'append':
        rows.append(rows[index])
    elif fault == 'remove':
        rows.pop()
    elif fault == 'duplicate':
        changed.append(field)
    else:
        changed = [0xfff]
    with pytest.raises(PdbError, match=reason):
        rebuild_same_index_tpi(plan, rows, changed)
    assert plan.rows[index] != append_inline_member(plan.rows[index], 0x75, 8, 'Extra')

@pytest.mark.parametrize('name', ['x', 'xy', 'xyz', 'xyzw', 'é'])
def test_member_encoding_padding(name):
    # The old field list is a valid zero-member native record; check complete
    # record length, exact member bytes and descending LF_PAD bytes independently.
    raw = struct.pack('<HH', 2, editing.LF_FIELDLIST)
    encoded = append_inline_member(raw, 0x75, 4, name)
    label = name.encode('utf-8') + b'\0'
    leaf = struct.pack('<HHIH', 0x150d, 3, 0x75, 4) + label
    expected_pad = {0: b'', 1: b'\xf1', 2: b'\xf2\xf1', 3: b'\xf3\xf2\xf1'}[(-len(leaf)) % 4]
    assert encoded[4:] == leaf + expected_pad
    assert len(encoded) % 4 == 0 and struct.unpack_from('<H', encoded)[0] + 2 == len(encoded)

@pytest.mark.parametrize('fault,reason', [
    ('wrong_kind', 'NOT_FIELDLIST'), ('wide_offset', 'INVALID_INLINE_MEMBER'),
    ('null_name', 'INVALID_INLINE_MEMBER'), ('oversize', 'FIELDLIST_LENGTH_UNSUPPORTED'),
    ('surrogate', 'INVALID_MEMBER_NAME'),
])
def test_member_encoding_rejects_bad_geometry(fault, reason):
    raw = struct.pack('<HH', 2, editing.LF_FIELDLIST)
    offset, name = 4, 'Extra'
    if fault == 'wrong_kind':
        raw = struct.pack('<HH', 2, 0x1505)
    elif fault == 'wide_offset':
        offset = 0x8000
    elif fault == 'null_name':
        name = 'x\0y'
    elif fault == 'oversize':
        raw = struct.pack('<HH', 65530, editing.LF_FIELDLIST) + b'\0' * 65528
    else:
        name = '\ud800'
    with pytest.raises(PdbError, match=reason):
        append_inline_member(raw, 0x75, offset, name)

@pytest.mark.parametrize('op', OPERATIONS + ('rename', 'split', 'correction'))
@pytest.mark.parametrize('hashless', [False, True])
def test_actual_oracle_rejects_unrelated_stream(tmp_path, op, hashless):
    output = tmp_path / 'out.pdb'
    if op in OPERATIONS:
        source, args, _ = growth_fixture(tmp_path, op, hashless)
        with PDB(source) as pdb:
            getattr(pdb, 'integrate_udt_' + op)(output, **args)
        args = {k: v for k, v in args.items() if k not in ('expected_source_sha256', 'evidence')}
        comparator = 'compare_candidate_udt_' + op
    else:
        source, owner = make_source(tmp_path, hashless)
        apply(source, output, owner, op)
        args = dict(type_index=owner, name='PilotPair', **request(op))
        comparator = 'compare_candidate_' + method(op)
    with PDB(output) as pdb:
        unrelated = pdb.msf.read_stream(3)
    damaged = tmp_path / 'unrelated.pdb'
    msf.clone_with_replacements(output, damaged, {3: unrelated + b'\0'})
    with PDB(source) as pdb:
        compare = getattr(pdb, comparator)
        assert compare(output, **args)['candidate_sha256']
        with pytest.raises(PdbError, match='PDB_EDIT_COMPARE_UNRELATED_STREAM_CHANGED'):
            compare(damaged, **args)

@pytest.mark.parametrize('fault,reason', [
    ('hash', 'HASH_OR_SPARSE_OFFSET_MISMATCH'), ('sparse', 'HASH_OR_SPARSE_OFFSET_MISMATCH'),
    ('header', 'TPI_HEADER_OR_RECORD_BYTES_CHANGED'), ('record', 'TPI_HEADER_OR_RECORD_BYTES_CHANGED'),
    ('change_set', 'EXPECTED_CHANGE_SET_MISMATCH'),
])
def test_independent_comparison_rejects_damaged_expected_streams(tmp_path, fault, reason):
    source, owner = make_source(tmp_path)
    output = tmp_path / 'out.pdb'
    apply(source, output, owner, 'rename')
    original, field = load_rows(source, owner)
    updated, _ = load_rows(output, owner)
    with PDB(source) as a, PDB(output) as b:
        before = [a.msf.read_stream(i) for i in range(len(a.msf.streams))]
        after = [b.msf.read_stream(i) for i in range(len(b.msf.streams))]
    assert compare_expected_tpi(before, after, original.rows, updated.rows,
                                named={}, fieldlists=(field,)) == [2, original.hash_index]
    fields = (field,)
    if fault == 'change_set':
        fields = (owner,)
    else:
        stream = original.hash_index if fault in ('hash', 'sparse') else 2
        pos = {'hash': (field-0x1000)*4, 'sparse': len(original.rows)*4,
               'header': 0, 'record': len(after[2])-1}[fault]
        modified = bytearray(after[stream]); modified[pos] ^= 1; after[stream] = bytes(modified)
    with pytest.raises(PdbError, match=reason):
        compare_expected_tpi(before, after, original.rows, updated.rows, named={}, fieldlists=fields)

def test_stream_comparison_distinguishes_empty_absent_and_count():
    assert compare_stream_changes([None, b'', b'A'], [b'', None, b'A'], {0, 1}) == [0, 1]
    with pytest.raises(PdbError, match='UNRELATED_STREAM_CHANGED'):
        compare_stream_changes([None], [b''], set())
    with pytest.raises(PdbError, match='STREAM_COUNT_CHANGED'):
        compare_stream_changes([None], [], {0})
