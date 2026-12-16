"""Read-only explicit layout validation, no native write authorization."""
import copy
import hashlib

import pytest
from workbench import editing
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_resize import _plan_resize
from workbench.pdb_edit_source import read_edit_tpi
from workbench.pdb_edit_dependencies import inspect_dependencies
from workbench.types import TypeIndex
from workbench.util import file_sha256
from test_edit_source_preflight import FIXTURE, OPERATIONS, growth_fixture
from test_edit_dependency_inventory import make_complex

UINT = editing.BUILTINS['uint32'][0]


def declarations(source, root, sizes, new_members=None):
    with PDB(source) as pdb:
        decoded = pdb.tpi()['records']
        native = read_edit_tpi(pdb, decoded)
        idx = TypeIndex(decoded)
        specs = []
        for ix, size in sorted(sizes.items()):
            record = idx.get(ix)
            members, complete = idx.members(record, allow_nested=False)
            assert complete
            rows = [{'name': m.name, 'type_index': m.type_index, 'offset': m.offset} for m in members]
            if ix == root:
                rows.append({'name': 'Extra', 'type_index': UINT, 'offset': record.size})
            if new_members and ix in new_members:
                rows = new_members[ix]
            specs.append({'index': ix, 'name': record.name,
                          'record_sha256': hashlib.sha256(native.rows[ix-0x1000]).hexdigest(),
                          'field_list_index': record.field_list,
                          'field_list_sha256': hashlib.sha256(native.rows[record.field_list-0x1000]).hexdigest(),
                          'old_size': record.size, 'size': size, 'alignment': 4, 'members': rows,
                          'evidence': {k: 'Explicit synthetic C++ layout witness' for k in
                                       ('declaration', 'layout', 'dependency_review')}})
        return specs

def validate(source, root, rows):
    return _plan_resize(source, expected_source_sha256=file_sha256(source), root_index=root, layouts=rows)

@pytest.mark.parametrize('operation', OPERATIONS)
@pytest.mark.parametrize('hashless', [False, True])
def test_legacy_growth_geometries(tmp_path, operation, hashless):
    source, request, old = growth_fixture(tmp_path, operation, hashless)
    root = min(old)
    rows = declarations(source, root, {i:s+4 for i,s in old.items()})
    report = validate(source, root, rows)
    assert report == validate(source, root, list(reversed(rows)))
    assert {r['index']:r['size'] for r in report['layouts']} == {i:s+4 for i,s in old.items()}
    assert not report['write_authorized'] and not report['candidate_bytes_generated']
    assert not report['complete_dependency_closure_certified']
    assert file_sha256(source) == request['expected_source_sha256']
    assert not (tmp_path/'out.pdb').exists()

def make_diamond(tmp_path):
    ed = editing.Editor(FIXTURE)
    a = ed.add_structure('ResizeA', 4, [editing.Field('X', 'uint32', 0)])
    b = ed.add_structure('ResizeB', 8, [editing.Field('A', a, 0), editing.Field('B', 'uint32', 4)])
    c = ed.add_structure('ResizeC', 4, [editing.Field('A', a, 0)])
    d = ed.add_structure('ResizeD', 12, [editing.Field('B', b, 0), editing.Field('C', c, 8)])
    e = ed.add_structure('ResizeRepeated', 8, [editing.Field('A1', a, 0), editing.Field('A2', a, 4)])
    pointer = ed.add_pointer(a)
    p = ed.add_structure('ResizePointer', 8, [editing.Field('P', pointer, 0)])
    source = tmp_path/'diamond.pdb'
    assert ed.save(source)['passed']
    desired = {b:[{'name':'A','type_index':a,'offset':0},{'name':'B','type_index':UINT,'offset':8}],
               d:[{'name':'B','type_index':b,'offset':0},{'name':'C','type_index':c,'offset':12}],
               e:[{'name':'A1','type_index':a,'offset':0},{'name':'A2','type_index':a,'offset':8}]}
    specs = declarations(source,a,{a:8,b:12,c:8,d:20,e:16},desired)
    return source,a,specs,p

def test_diamond_repeated_nonterminal_and_pointer(tmp_path):
    source, root, specs, p = make_diamond(tmp_path)
    report = validate(source,root,specs)
    assert len(report['layouts']) == 5
    assert len(report['observed_owner_edges']) == 6
    assert p not in report['owner_order']
    assert any(p in edge['direct_member_owners'] for edge in report['pointer_boundaries'])
    positions = {i:j for j,i in enumerate(report['owner_order'])}
    assert all(positions[e['from']] < positions[e['to']] for e in report['observed_owner_edges'])
    assert max(r['size']-r['old_size'] for r in report['layouts']) == 8

@pytest.mark.parametrize('case,reason', [
    ('omit','EXACT_OWNER_SET'),('extra','EXACT_OWNER_SET'),('duplicate','OWNER_INDEX'),
    ('record','RECORD_PIN_MISMATCH'),('field','RECORD_PIN_MISMATCH'),('offset','MEMBER_GEOMETRY'),
    ('size','LAYOUT_SIZE_ALIGNMENT'),('align','LAYOUT_SIZE_ALIGNMENT'),('identity','DEPENDENT_MEMBER_IDENTITY'),
    ('type','DEPENDENT_MEMBER_IDENTITY'),('evidence','EVIDENCE_REQUIRED'),('root','ROOT_TAIL_APPEND_ONLY'),
    ('boolean','MEMBER_VALUE'),('name','DUPLICATE_MEMBER')])
def test_reject_invalid_declarations(tmp_path,case,reason):
    source, root, specs, _ = make_diamond(tmp_path)
    digest = file_sha256(source)
    bad = copy.deepcopy(specs)
    if case == 'omit': bad.pop()
    elif case == 'extra': bad.append(dict(bad[-1], index=0xfffffffe))
    elif case == 'duplicate': bad.append(bad[0])
    elif case == 'record': bad[0]['record_sha256']='0'*64
    elif case == 'field': bad[0]['field_list_sha256']='0'*64
    elif case == 'offset': bad[1]['members'][-1]['offset']=4
    elif case == 'size': bad[-1]['size']+=4
    elif case == 'align': bad[0]['alignment']=2
    elif case == 'identity': bad[1]['members'][0]['name']='Changed'
    elif case == 'type': bad[1]['members'][0]['type_index']=UINT
    elif case == 'evidence': bad[0]['evidence']['layout']=''
    elif case == 'root': bad[0]['members'][0]['name']='Changed'
    elif case == 'boolean': bad[0]['members'][0]['offset']=False
    elif case == 'name': bad[0]['members'][1]['name']=bad[0]['members'][0]['name']
    with pytest.raises(PdbError,match=reason): validate(source,root,bad)
    assert file_sha256(source)==digest

def test_held_complex_storage_and_alias(tmp_path):
    source, ids = make_complex(tmp_path)
    rows = declarations(source,ids['a'],{ids['a']:8})
    with pytest.raises(PdbError,match='DEPENDENCY_HELD:.*COMPLEX_STORAGE_PATH'):
        validate(source,ids['a'],rows)

def test_stale_source(tmp_path):
    source, root, specs, _ = make_diamond(tmp_path)
    with pytest.raises(PdbError,match='STALE_SOURCE_PIN'):
        _plan_resize(source,expected_source_sha256='0'*64,root_index=root,layouts=specs)

@pytest.mark.parametrize('case', ['shared', 'cycle', 'unknown_field', 'unknown_leaf'])
def test_held_invalid_source_dependencies(tmp_path, case):
    from test_edit_dependency_inventory import patch_hashless
    source, _, sizes = growth_fixture(tmp_path, 'byvalue_fanout')
    child, parent, other = sorted(sizes)
    rows = declarations(source, child, {i:s+4 for i,s in sizes.items()})
    with PDB(source) as pdb:
        idx = TypeIndex(pdb.tpi()['records'])
        fl = idx.get(parent).field_list
        if case == 'shared':
            patches = {other: [(8, '<I', fl)]}
        elif case == 'cycle':
            patches = {idx.get(child).field_list: [(8, '<I', parent)]}
        elif case == 'unknown_field':
            patches = {fl: [(4, '<H', 0x7777)]}
        else:
            patches = {other: [(2, '<H', 0x7777)]}
    corrupted = patch_hashless(source, tmp_path/'corrupted.pdb', patches)
    with pytest.raises(PdbError, match='DEPENDENCY_HELD:'):
        validate(corrupted, child, rows)

def test_independent_forward_hold(tmp_path):
    from workbench import msf
    import struct
    ed = editing.Editor(FIXTURE)
    a = ed.add_structure('AliasA', 4, [editing.Field('X', 'uint32', 0)])
    ed.add_forward('AliasB')
    path = tmp_path/'source.pdb'
    assert ed.save(path)['passed']
    with PDB(path) as pdb:
        raw = bytearray(pdb.msf.read_stream(2))
    assert raw.count(b'AliasB\0') == 1
    raw = raw.replace(b'AliasB\0', b'AliasA\0')
    struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
    struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
    out = tmp_path/'alias.pdb'
    msf.clone_with_replacements(path, out, {2:bytes(raw)})
    rows = declarations(out, a, {a:8})
    with pytest.raises(PdbError, match='FORWARD_NAME_CANDIDATES_NOT_PROVEN'):
        validate(out, a, rows)

def test_source_pin_rechecked_after_planning(tmp_path, monkeypatch):
    from workbench import pdb_edit_resize as module
    source, root, specs, _ = make_diamond(tmp_path)
    digest = file_sha256(source)
    monkeypatch.setattr(module, 'file_sha256', lambda path: '0'*64)
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        _plan_resize(source, expected_source_sha256=digest, root_index=root, layouts=specs)
