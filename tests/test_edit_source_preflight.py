"""Shared existing-PDB source preparation, using only synthetic fixtures."""
import struct
from pathlib import Path
from types import SimpleNamespace

import pytest
from workbench import codeview, editing, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_source import check_edit_paths, read_edit_tpi
from workbench.types import TypeIndex
from workbench.util import file_sha256

FIXTURE = Path(__file__).parent / 'fixtures/minimal_pe_pdb/minimal.pdb'
OPERATIONS = ('tail_growth', 'byvalue_growth', 'byvalue_fanout', 'byvalue_chain', 'byvalue_branch_chain')


def growth_fixture(root, operation, hashless=False):
    editor = editing.Editor(FIXTURE)
    child = editor.add_structure('PilotChild', 4, [editing.Field('Value', 'uint32', 0)])
    sizes = {child: 4}
    evidence = {k: 'Synthetic layout fixture' for k in ('declaration', 'layout', 'dependency_review')}
    if operation == 'tail_growth':
        identities = dict(type_index=child, name='PilotChild')
    else:
        parent = editor.add_structure('PilotParent', 8, [editing.Field('Prefix', 'uint32', 0), editing.Field('Child', child, 4)])
        sizes[parent] = 8
        evidence['dependent_layout'] = 'Terminal embedded child'
        identities = dict(child_index=child, child_name='PilotChild', parent_index=parent, parent_name='PilotParent')
        if operation in ('byvalue_fanout', 'byvalue_branch_chain'):
            other = editor.add_structure('PilotOther', 8, [editing.Field('Prefix', 'uint32', 0), editing.Field('Child', child, 4)])
            sizes[other] = 8
            identities.pop('parent_index'); identities.pop('parent_name')
            identities['parents'] = [dict(index=parent, name='PilotParent'), dict(index=other, name='PilotOther')]
            evidence['fanout_review'] = 'Two terminal parents'
        if operation in ('byvalue_chain', 'byvalue_branch_chain'):
            grand = editor.add_structure('PilotGrand', 12, [editing.Field('Prefix', 'uint32', 0), editing.Field('Parent', parent, 4)])
            sizes[grand] = 12
            identities.update(grandparent_index=grand, grandparent_name='PilotGrand')
            evidence['chain_review'] = 'Terminal grandparent'
            if operation == 'byvalue_branch_chain':
                identities['chain_parent_index'] = parent
    source = root / 'source.pdb'
    assert editor.save(source)['passed']
    if hashless:
        with PDB(source) as pdb:
            raw = bytearray(pdb.msf.read_stream(2))
        struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
        struct.pack_into('<6i', raw, 32, 0, 0, 0, 0, 0, 0)
        destination = root / 'hashless.pdb'
        msf.clone_with_replacements(source, destination, {2: bytes(raw)})
        source = destination
    request = dict(identities, new_field=dict(name='Extra', type='uint32'), evidence=evidence,
                   expected_source_sha256=file_sha256(source))
    return source, request, sizes

@pytest.mark.parametrize('operation', OPERATIONS)
@pytest.mark.parametrize('hashless', [False, True])
def test_growth_preflight_native(tmp_path, operation, hashless):
    source, request, sizes = growth_fixture(tmp_path, operation, hashless)
    output = tmp_path / 'out.pdb'
    with PDB(source) as original:
        getattr(original, 'integrate_udt_' + operation)(output, **request)
        with PDB(output) as candidate:
            types = TypeIndex(candidate.tpi()['records'])
            for index, size in sizes.items():
                assert types.get(index).size == size + 4
            assert len(candidate.tpi()['records']) == len(original.tpi()['records'])
    assert file_sha256(source) == request['expected_source_sha256']

@pytest.mark.parametrize('problem,reason', [
    ('short', 'TPI_HEADER_TRUNCATED'), ('first', 'TPI_HEADER_GEOMETRY'),
    ('size', 'TPI_HEADER_GEOMETRY'), ('aux', 'HASH_AUX_UNSUPPORTED'),
    ('hash', 'HASH_STREAM_UNSUPPORTED'), ('framing', 'HASHLESS_RECORD_FRAMING'),
    ('count', 'TPI_RECORD_COUNT_MISMATCH'), ('payload', 'TPI_DECODED_RECORD_MISMATCH'),
])
def test_invalid_raw_source(problem, reason):
    with PDB(FIXTURE) as pdb:
        raw = bytearray(pdb.msf.read_stream(2))
        decoded = list(pdb.tpi()['records'])
    struct.pack_into('<HH', raw, 20, 0xffff, 0xffff)
    if problem == 'short': raw = raw[:10]
    elif problem == 'first': struct.pack_into('<I', raw, 8, 0x1001)
    elif problem == 'size': struct.pack_into('<I', raw, 16, 0)
    elif problem == 'aux': struct.pack_into('<H', raw, 22, 6)
    elif problem == 'hash': struct.pack_into('<H', raw, 20, 9)
    elif problem == 'framing': struct.pack_into('<H', raw, 56, 1)
    elif problem == 'count': decoded.pop()
    elif problem == 'payload': raw[60] ^= 1
    dummy = SimpleNamespace(msf=SimpleNamespace(read_stream=lambda _: bytes(raw), streams=[None]*5))
    with pytest.raises(PdbError, match=reason):
        read_edit_tpi(dummy, decoded)

@pytest.mark.parametrize('problem', ['stale', 'same', 'occupied', 'missing_parent'])
def test_source_paths(tmp_path, problem):
    source = tmp_path / 'source.pdb'
    source.write_bytes(b'original')
    output = tmp_path / 'out.pdb'
    digest = file_sha256(source)
    if problem == 'stale': digest = '0'*64
    elif problem == 'same': output = source
    elif problem == 'occupied': output.write_bytes(b'preserve')
    else: output = tmp_path / 'absent' / 'out.pdb'
    with pytest.raises(PdbError, match='PDB_EDIT_SOURCE_'):
        check_edit_paths(source, output, digest)
    assert source.read_bytes() == b'original'
    if problem == 'occupied': assert output.read_bytes() == b'preserve'
