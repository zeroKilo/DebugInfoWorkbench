"""Profile-free observed TPI dependency analysis, not a layout/write permit."""
import struct

import pytest
from workbench import editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_dependencies import inspect_dependencies
from workbench.udt_dependency_dag import inspect_udt_dependency_dag
from workbench.util import file_sha256
from test_edit_source_preflight import FIXTURE, OPERATIONS, growth_fixture


def inspect(source, root, **kwargs):
    return inspect_dependencies(source, expected_source_sha256=file_sha256(source),
                                type_index=root, **kwargs)

@pytest.mark.parametrize('operation', OPERATIONS)
@pytest.mark.parametrize('hashless', [False, True])
def test_discover_existing_shapes(tmp_path, operation, hashless):
    source, request, sizes = growth_fixture(tmp_path, operation, hashless)
    root = min(sizes)
    report = inspect(source, root)
    assert report == inspect(source, root)
    assert report['observed_aggregate_indices'] == sorted(sizes)
    assert {r['index']: r['size'] for r in report['aggregate_records']} == sizes
    assert not report['write_authorized'] and not report['complete_dependency_closure_certified']
    if operation == 'tail_growth':
        assert not report['direct_member_owner_edges']
    else:
        profile = operation.removeprefix('byvalue_')
        args = {k: v for k, v in request.items() if k != 'evidence'}
        if 'parent_index' in args:
            args['parents'] = [dict(index=args.pop('parent_index'), name=args.pop('parent_name'))]
        if profile == 'chain':
            args['chain_parent_index'] = args['parents'][0]['index']
        with PDB(source) as pdb:
            old = inspect_udt_dependency_dag(pdb, profile=profile, **args)
        project = lambda edges: {(e['from'], e['to'], e['owner_fieldlist_index']) for e in edges}
        assert project(report['direct_member_owner_edges']) == project(old['dependency_edges'])
        assert set(report['observed_aggregate_order']) == set(old['topological_owner_indices'])
    assert file_sha256(source) == request['expected_source_sha256']
    assert not (tmp_path / 'out.pdb').exists()

def make_complex(tmp_path):
    editor = editing.Editor(FIXTURE)
    a = editor.add_structure('ShapeA', 4, [editing.Field('X', 'uint32', 0)])
    b = editor.add_structure('ShapeB', 4, [editing.Field('A', a, 0)])
    c = editor.add_structure('ShapeC', 4, [editing.Field('A', a, 0)])
    d = editor.add_structure('ShapeD', 8, [editing.Field('B', b, 0), editing.Field('C', c, 4)])
    pointer = editor.add_pointer(a)
    indirect = editor.add_structure('ShapeIndirect', 8, [editing.Field('P', pointer, 0)])
    arr = editor.add_array(a, 2)
    array_owner = editor.add_structure('ShapeArray', 8, [editing.Field('Items', arr, 0)])
    const = editor.add_modifier(a, const=True)
    const_owner = editor.add_structure('ShapeConst', 4, [editing.Field('Item', const, 0)])
    forward = editor.add_forward('ShapeZ')
    source = tmp_path / 'complex.pdb'
    assert editor.save(source)['passed']
    # Preserve distinct physical indices; create a same-name forward candidate
    # by patching a synthetic hashless stream, not by weakening writer rules.
    with PDB(source) as pdb:
        raw = bytearray(pdb.msf.read_stream(2))
    assert raw.count(b'ShapeZ\0') == 1
    raw = raw.replace(b'ShapeZ\0', b'ShapeA\0')
    struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
    struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
    patched = tmp_path / 'complex-hashless.pdb'
    msf.clone_with_replacements(source, patched, {2: bytes(raw)})
    return patched, dict(a=a,b=b,c=c,d=d,pointer=pointer,indirect=indirect,arr=arr,
                        array_owner=array_owner,const=const,const_owner=const_owner,forward=forward)

def test_diamond_pointer_wrappers_and_forward(tmp_path):
    source, ids = make_complex(tmp_path)
    report = inspect(source, ids['a'])
    assert set(report['observed_aggregate_indices']) == {ids[k] for k in ('a','b','c','d','array_owner','const_owner')}
    edges = {(e['from'], e['to']) for e in report['direct_member_owner_edges']}
    assert edges == {(ids['a'],ids['b']), (ids['a'],ids['c']), (ids['b'],ids['d']), (ids['c'],ids['d'])}
    boundary = next(e for e in report['other_inbound_references'] if e['referencing_index'] == ids['pointer'])
    assert boundary['classification'] == 'pointer_boundary'
    assert boundary['direct_member_owners'] == [ids['indirect']]
    assert 'COMPLEX_STORAGE_PATH_REQUIRES_LAYOUT_EVIDENCE' in report['explicit_holds']
    assert 'FORWARD_NAME_CANDIDATES_NOT_PROVEN' in report['explicit_holds']
    assert report['forward_name_candidates'][0]['forward_candidates'][0]['index'] == ids['forward']
    assert not report['forward_name_candidates'][0]['identity_proven']
    order = report['observed_aggregate_order']
    assert all(order.index(a) < order.index(b) for a,b in edges)
    assert not report['candidate_bytes_generated']

@pytest.mark.parametrize('bad,reason', [('pin','STALE_SOURCE_PIN'), ('root','COMPLETE_AGGREGATE_REQUIRED'),
    ('records','RECORD_BUDGET'), ('edges','EDGE_BUDGET'), ('bytes','SOURCE_BYTE_BUDGET'),
    ('limit','INVALID_RESOURCE_LIMIT'), ('hash','SOURCE_HASH_PIN_REQUIRED')])
def test_bounds(tmp_path, bad, reason):
    source, request, sizes = growth_fixture(tmp_path, 'tail_growth')
    opts = dict(expected_source_sha256=request['expected_source_sha256'], type_index=min(sizes))
    if bad == 'pin': opts['expected_source_sha256'] = '0'*64
    elif bad == 'root': opts['type_index'] = 0xffffffff
    elif bad == 'records': opts['max_records'] = 1
    elif bad == 'edges': opts['max_edges'] = 1
    elif bad == 'bytes': opts['max_source_bytes'] = 1
    elif bad == 'limit': opts['max_records'] = True
    else: opts['expected_source_sha256'] = None
    with pytest.raises(PdbError, match=reason):
        inspect_dependencies(source, **opts)
    assert file_sha256(source) == request['expected_source_sha256']

def patch_hashless(source, output, patches):
    with PDB(source) as pdb:
        raw = bytearray(pdb.msf.read_stream(2))
        rows = pdb.tpi()['records']
    pos = struct.unpack_from('<I', raw, 4)[0]
    for record in rows:
        length = struct.unpack_from('<H', raw, pos)[0] + 2
        for offset, fmt, value in patches.get(record.index, ()):
            assert offset + struct.calcsize(fmt) <= length
            struct.pack_into(fmt, raw, pos + offset, value)
        pos += length
    struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
    struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
    msf.clone_with_replacements(source, output, {2: bytes(raw)})
    return output

@pytest.mark.parametrize('case', ['shared', 'cycle', 'unknown_field', 'wrong_kind', 'unknown_leaf'])
def test_held_or_invalid_physical_relations(tmp_path, case):
    source, request, sizes = growth_fixture(tmp_path, 'byvalue_fanout')
    child, parent, other = sorted(sizes)
    with PDB(source) as pdb:
        rows = {r.index: r for r in pdb.tpi()['records']}
    fl = rows[parent].field_list
    if case == 'shared':
        patches = {other: [(8, '<I', fl)]}
    elif case == 'cycle':
        patches = {rows[child].field_list: [(8, '<I', parent)]}
    elif case == 'unknown_field':
        patches = {fl: [(4, '<H', 0x7777)]}
    elif case == 'wrong_kind':
        patches = {parent: [(8, '<I', child)]}
    else:
        # Avoid a dangling ownership-kind mismatch, preserve other as an
        # unsupported leaf itself instead of changing its fieldlist kind.
        patches = {other: [(2, '<H', 0x7777)]}
    patched = patch_hashless(source, tmp_path / 'patched.pdb', patches)
    if case == 'wrong_kind':
        with pytest.raises(PdbError, match='WRONG_FIELDLIST_KIND'):
            inspect(patched, child)
        return
    report = inspect(patched, child)
    if case == 'shared':
        assert set(report['observed_aggregate_indices']) == set(sizes)
        assert 'AMBIGUOUS_OR_UNOWNED_FIELDLIST' in report['explicit_holds']
        assert not report['direct_member_owner_edges']
    elif case == 'cycle':
        assert 'STORAGE_DEPENDENCY_CYCLE' in report['explicit_holds']
        assert child in report['blocked_record_indices']
    elif case == 'unknown_field':
        assert 'PARTIALLY_DECODED_FIELDLISTS' in report['explicit_holds']
        assert fl in {r['index'] for r in report['unresolved_tpi_records']}
        assert parent not in report['observed_aggregate_indices']
    else:
        assert 'UNKNOWN_TPI_LEAVES' in report['explicit_holds']
        assert other in {r['index'] for r in report['unresolved_tpi_records']}
    assert not report['write_authorized']

def test_multiple_occurrences_and_base(tmp_path):
    editor = editing.Editor(FIXTURE)
    a = editor.add_structure('RepeatA', 4, [editing.Field('X', 'uint32', 0)])
    b = editor.add_structure('RepeatB', 8, [editing.Field('First', a, 0), editing.Field('Second', a, 4)])
    c = editor.add_structure('RepeatC', 8, [editing.Field('Y', 'uint32', 4)], bases=[editing.Base(a)])
    path = tmp_path / 'repeat.pdb'
    assert editor.save(path)['passed']
    report = inspect(path, a)
    assert set(report['observed_aggregate_indices']) == {a,b,c}
    edges = report['direct_member_owner_edges']
    assert len(edges) == 2 and {e['to'] for e in edges} == {b}
    assert len({e['record_byte_offset'] for e in edges}) == 2
    assert any(e['relation'] == 'field_base' and e['classification'] == 'held_complex_storage_path'
               for e in report['storage_reference_paths'])

def test_source_drift(tmp_path, monkeypatch):
    from workbench import pdb_edit_dependencies as module
    source, request, sizes = growth_fixture(tmp_path, 'tail_growth')
    original = module.file_sha256
    calls = []
    def drift(path):
        calls.append(path)
        return original(path) if len(calls) == 1 else '0'*64
    monkeypatch.setattr(module, 'file_sha256', drift)
    with pytest.raises(PdbError, match='SOURCE_CHANGED_DURING_INSPECTION'):
        module.inspect_dependencies(source, type_index=min(sizes),
                                    expected_source_sha256=request['expected_source_sha256'])

def test_forward_candidates_are_not_physical_identity(tmp_path):
    source, ids = make_complex(tmp_path)
    with PDB(source) as pdb:
        rows = {r.index: r for r in pdb.tpi()['records']}
    # ShapeB embeds the forward index, not the complete A index.
    patched = patch_hashless(source, tmp_path / 'alias-path.pdb',
        {rows[ids['b']].field_list: [(8, '<I', ids['forward'])]})
    report = inspect(patched, ids['a'])
    assert ids['b'] not in report['observed_aggregate_indices']
    candidate = report['held_forward_candidate_analysis']
    assert candidate['status'] == 'HELD_NAME_ONLY_PATHS'
    assert {r['index'] for r in candidate['possible_additional_aggregates']} == {ids['b']}
    assert not candidate['identity_proven']
    assert not report['write_authorized']

def test_case_sensitive_forward_candidates(tmp_path):
    source, ids = make_complex(tmp_path)
    # Patch the name of the forward record to differ only in case.
    with PDB(source) as pdb:
        row = next(r for r in pdb.tpi()['records'] if r.index == ids['forward'])
        offset = row.payload.index(b'ShapeA\0') + 4
    patched = patch_hashless(source, tmp_path / 'case.pdb', {ids['forward']: [(offset, '<c', b's')]})
    report = inspect(patched, ids['a'])
    assert report['forward_name_candidates'] == []
    assert report['held_forward_candidate_analysis'] is None
