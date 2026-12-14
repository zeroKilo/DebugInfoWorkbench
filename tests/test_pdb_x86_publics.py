"""Compiler-backed 32-bit function publics without speculative signatures."""
from pathlib import Path
import hashlib
import struct

import pytest
from workbench.archive import Archive, write_zip
from workbench.context import Context
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pe import PE
from workbench.util import file_sha256

SOURCE = Path(__file__).parent / 'fixtures/unified_pdb_x86/public_functions.dll'
SOURCE_SHA = '314a94c26ccab8a32df83a5eaf7f613e7d31b919261c2efebf4921aeda550c58'
EXPECTED = [('@combine@8', 1, 32, 2), ('_increment', 1, 0, 2), ('_twice@4', 1, 16, 2)]

def public_rows():
    return [dict(id=name, name=name, rva=0x1000+offset, flags=flags,
                 evidence=['compiler PDB public record; public_functions.cpp'])
            for name, _, offset, flags in EXPECTED]

def typed_rows():
    pe = PE(SOURCE)
    code = SOURCE.read_bytes()[pe.rva_to_offset(0x1000):pe.rva_to_offset(0x1000)+14]
    return {'modules': [dict(id='mod', name='public_functions.obj', evidence=['compiler object'])],
            'functions': [dict(id='increment', name='increment', rva=0x1000, length=14,
                               module_id='mod', return_type={'builtin':'uint32'},
                               parameters=[{'builtin':'uint32'}], calling_convention='cdecl',
                               code_sha256=hashlib.sha256(code).hexdigest(),
                               evidence=['compiler procedure'], signature_evidence=['compiler declaration'])]}

@pytest.fixture
def builder(tmp_path):
    assert file_sha256(SOURCE) == SOURCE_SHA
    with Archive(write_zip(tmp_path/'input.zip', {'image.dll': SOURCE})) as archive:
        ctx = Context(archive, tmp_path/'stage', tmp_path/'outputs', tmp_path/'cache')
        yield ctx, ctx.pdb.create('image.dll')

@pytest.mark.parametrize('mode', ['public-only', 'mixed', 'publics-and-unused-module'])
def test_native_publics(builder, mode):
    ctx, pdb = builder
    publics = public_rows()
    if mode == 'mixed':
        next(row for row in publics if row['name'] == '_increment')['function_id'] = 'increment'
        pdb.add_metadata(pdb.fragment(**typed_rows()))
    elif mode == 'publics-and-unused-module':
        pdb.add_metadata(pdb.fragment(modules=typed_rows()['modules']))
    # Stage individual rows independently to model incremental discovery.
    for row in reversed(publics):
        pdb.add_metadata(pdb.fragment(publics=[row]))
    before = pdb.snapshot()
    assert pdb.validate()['ready_for_allocation_research']
    assert not ctx.emit.entries
    saved = pdb.save('publics.pdb')
    assert saved['publics'] == 3 and saved['psi_entries'] == 3
    assert saved['procedures'] == (mode == 'mixed')
    assert saved['gsi_entries'] == (mode == 'mixed')
    assert saved['modules'] == (mode != 'public-only')
    with PDB(ctx.emit.entries['publics.pdb']) as native:
        assert sorted((p.name, p.segment, p.offset, p.flags) for p in native.publics()) == EXPECTED
        assert struct.unpack_from('<H', native.msf.read_stream(3), 58)[0] == 0x14c
        assert native.msf.read_stream(10) == b''.join(PE(SOURCE).raw_section_headers)
        assert len(native.procedure_references()) == (mode == 'mixed')
        if mode != 'mixed':
            assert len(native.msf.read_stream(2)) == len(native.msf.read_stream(4)) == 56
    assert pdb.save('repeat.pdb')['sha256'] == saved['sha256']
    assert ctx.emit.entries['repeat.pdb'].read_bytes() == ctx.emit.entries['publics.pdb'].read_bytes()
    assert pdb.snapshot() == before and file_sha256(SOURCE) == SOURCE_SHA

@pytest.mark.parametrize('change,reason', [
    ({'rva': 0x2000}, 'NOT_EXECUTABLE'),
    ({'rva': 0x9000}, 'RVA_NOT_UNIQUE'),
    ({'flags': 0}, 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ({'flags': 1}, 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ({'flags': 3}, 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ({'function_id': 'missing'}, 'PUBLIC_FUNCTION_LINK'),
    ({'evidence': []}, 'EVIDENCE'),
])
def test_public_rejection(builder, change, reason):
    ctx, pdb = builder
    rows = public_rows()
    rows[0].update(change)
    pdb.add_metadata(pdb.fragment(publics=rows))
    with pytest.raises(PdbError, match=reason):
        pdb.save('invalid.pdb')
    assert not ctx.emit.entries and not ctx.emit.root.exists()

@pytest.mark.parametrize('kind,reason', [
    ('duplicate-record', 'DUPLICATE_PUBLIC'),
    ('duplicate-name', 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ('multiple-modules', 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ('missing-typed-link', 'X86_PUBLIC_PROJECTION_UNQUALIFIED'),
    ('wrong-typed-address', 'PUBLIC_FUNCTION_LINK'),
])
def test_existing_boundaries(builder, kind, reason):
    ctx, pdb = builder
    rows = public_rows()
    extra = {}
    if kind == 'duplicate-record':
        rows.append(dict(rows[0], id='extra'))
    elif kind == 'duplicate-name':
        rows.append(dict(rows[0], id='extra', rva=0x1000))
    elif kind == 'multiple-modules':
        extra['modules'] = typed_rows()['modules'] + [dict(id='second', name='second.obj', evidence=['control'])]
    elif kind == 'missing-typed-link':
        extra = typed_rows()
    else:
        extra = typed_rows()
        rows[0]['function_id'] = 'increment'
    pdb.add_metadata(pdb.fragment(publics=rows, **extra))
    with pytest.raises(PdbError, match=reason):
        pdb.save('invalid.pdb')
    assert not ctx.emit.entries and not ctx.emit.root.exists()
