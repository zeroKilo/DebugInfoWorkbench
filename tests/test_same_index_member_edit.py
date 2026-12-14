"""Synthetic fixed-layout edit regressions for the shared native transaction."""
import struct
from pathlib import Path

import pytest
from workbench import editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.types import TypeIndex
from workbench.util import file_sha256
from workbench import complete_udt_correction, udt_member_rename, udt_member_split

FIXTURE = Path(__file__).parent / 'fixtures/minimal_pe_pdb/minimal.pdb'
EVIDENCE = dict(declaration='Synthetic scalar fixture declaration', layout='Eight contiguous bytes')
RENAME = [dict(old_name='A', new_name='FirstValue', offset=0)]
CORRECTIONS = [dict(name='A', offset=0, old_type='uint32', new_type='int32')]
SPLIT = dict(old_name='A', offset=0, old_type='uint32', parts=[
    dict(name='Low', type='uint16'), dict(name='High', type='uint16')])


def make_source(root, hashless=False):
    source = root / 'source.pdb'
    editor = editing.Editor(FIXTURE)
    index = editor.add_structure('PilotPair', 8, [editing.Field('A', 'uint32', 0), editing.Field('B', 'uint32', 4)])
    assert editor.save(source)['passed']
    if hashless:
        with PDB(source) as pdb:
            raw = bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
        struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
        dest = root / 'hashless.pdb'
        msf.clone_with_replacements(source, dest, {2: bytes(raw)})
        source = dest
    return source, index

def request(operation):
    return {'rename': {'renames': RENAME}, 'split': {'split': SPLIT},
            'correction': {'corrections': CORRECTIONS}}[operation]

def method(operation):
    return 'complete_udt_correction' if operation == 'correction' else 'udt_member_' + operation

def apply(source, output, index, operation, **override):
    args = dict(expected_source_sha256=file_sha256(source), type_index=index,
                name='PilotPair', evidence=EVIDENCE, **request(operation))
    args.update(override)
    with PDB(source) as pdb:
        return getattr(pdb, 'integrate_' + method(operation))(output, **args)

@pytest.mark.parametrize('operation', ['rename', 'split', 'correction'])
@pytest.mark.parametrize('hashless', [False, True])
def test_member_edit_native_layout_and_repeat(tmp_path, operation, hashless):
    source, index = make_source(tmp_path, hashless)
    pin = file_sha256(source)
    output = tmp_path / 'out.pdb'
    report = apply(source, output, index, operation)
    assert report == apply(source, tmp_path / 'repeat.pdb', index, operation)
    assert output.read_bytes() == (tmp_path / 'repeat.pdb').read_bytes()
    assert report['changed_logical_streams'] == ([2] if hashless else [2, 9])
    with PDB(source) as a, PDB(output) as b:
        old = TypeIndex(a.tpi()['records']); new = TypeIndex(b.tpi()['records'])
        assert len(a.tpi()['records']) == len(b.tpi()['records'])
        prior, current = old.get(index), new.get(index)
        assert (current.size, current.field_list) == (prior.size, prior.field_list)
        members, complete = new.members(current, allow_nested=False)
        assert complete
        assert [(m.name, m.offset, m.type_index) for m in members] == (
            [('FirstValue', 0, 0x75), ('B', 4, 0x75)] if operation == 'rename' else
            [('Low', 0, 0x73), ('High', 2, 0x73), ('B', 4, 0x75)] if operation == 'split' else
            [('A', 0, 0x74), ('B', 4, 0x75)])
        for stream in range(len(a.msf.streams)):
            if stream not in report['changed_logical_streams']:
                assert a.msf.read_stream(stream) == b.msf.read_stream(stream)
        proof = getattr(a, 'compare_candidate_' + method(operation))(output, type_index=index,
                        name='PilotPair', **request(operation))
        assert proof['candidate_sha256'] == file_sha256(output)
    assert file_sha256(source) == pin

@pytest.mark.parametrize('operation', ['rename', 'split', 'correction'])
@pytest.mark.parametrize('failure', ['stale', 'owner', 'evidence', 'occupied', 'oracle'])
def test_member_edit_rejection_and_rollback(tmp_path, monkeypatch, operation, failure):
    source, index = make_source(tmp_path)
    pin = file_sha256(source)
    out = tmp_path / 'out.pdb'
    args = {}
    if failure == 'stale':
        args['expected_source_sha256'] = '0' * 64
    elif failure == 'owner':
        args['name'] = 'Other'
    elif failure == 'evidence':
        args['evidence'] = {}
    elif failure == 'occupied':
        out.write_bytes(b'preserve this file')
    else:
        module = {'rename': udt_member_rename, 'split': udt_member_split,
                  'correction': complete_udt_correction}[operation]
        def fail(*args, **kwargs):
            raise PdbError('INJECTED_ORACLE_FAILURE')
        monkeypatch.setattr(module, 'compare_complete_udt_correction' if operation == 'correction' else
                            'compare_candidate_' + method(operation), fail)
    with pytest.raises(PdbError):
        apply(source, out, index, operation, **args)
    assert file_sha256(source) == pin
    assert not list(tmp_path.glob('.wb-*'))
    if failure == 'occupied':
        assert out.read_bytes() == b'preserve this file'
    else:
        assert not out.exists()

@pytest.mark.parametrize('operation,override', [
    ('rename', {'renames': [dict(old_name='A', new_name='Z', offset=0)]}),
    ('rename', {'renames': [dict(old_name='A', new_name='B', offset=0)]}),
    ('split', {'split': dict(SPLIT, parts=[dict(name='Low', type='uint8'), dict(name='High', type='uint16')])}),
    ('split', {'split': dict(SPLIT, old_type='int32')}),
    ('correction', {'corrections': [dict(CORRECTIONS[0], new_type='uint16')]}),
    ('correction', {'corrections': [dict(CORRECTIONS[0], old_type='int32', new_type='uint32')]}),
])
def test_member_edit_retains_operation_specific_rejections(tmp_path, operation, override):
    source, index = make_source(tmp_path)
    with pytest.raises(PdbError):
        apply(source, tmp_path / 'out.pdb', index, operation, **override)
    assert not (tmp_path / 'out.pdb').exists()
