"""WBCR-4: Editor hook + validation for the module-procedure `this` local.

Uses the pinned Clang multi-x64 module-procedure fixture with the type slots of
exact-public procedures zeroed, so the existing untyped-slot association path
can stage newly authored non-static member LF_MFUNCTIONs.
"""
from pathlib import Path
import struct

import pytest

from workbench import editing, module_symbols, msf, procedures
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.validation import validate_procedure_candidate, validate_type_candidate

PAIR = Path(__file__).parent / 'fixtures' / 'module_procedures'
SOURCE = PAIR / 'multi-x64.pdb'
IDENTITIES = {'alpha': (1, 0), 'entry': (1, 0x50), 'beta': (1, 0xd0)}
PROOF = ('fixture: synthetic member-this regression; not target ABI evidence',)
S_REGREL32 = 0x1111

def _untyped_source(tmp_path, names, name='untyped-x64.pdb'):
    with PDB(SOURCE) as db:
        refs = {}
        for ref in module_symbols.references(db):
            refs.setdefault(ref.name, ref)
        changes = {}
        for symbol in names:
            ref = refs[symbol]
            raw = changes.setdefault(ref.module_stream, bytearray(db.msf.read_stream(ref.module_stream)))
            assert struct.unpack_from('<I', raw, ref.type_field_offset)[0] != 0
            struct.pack_into('<I', raw, ref.type_field_offset, 0)
    target = tmp_path / name
    msf.clone_with_replacements(SOURCE, target, {key: bytes(value) for key, value in changes.items()})
    return target

def _stage(source, symbols, *, this_register=0x14f, this_offset=8):
    editor = editing.edit(source)
    owner = editor.add_structure('WbThisOwner', 4, [editing.Field('x', 'uint32', 0)])
    member = editor.add_procedure_type('uint32', (), owner=owner, evidence=PROOF)
    record = editor.by_index[member]
    assert record.kind == procedures.LF_MFUNCTION
    this_type = struct.unpack_from('<I', record.payload, 8)[0]
    assert this_type >= 0x1000
    results = []
    for symbol in symbols:
        section, offset = IDENTITIES[symbol]
        results.append(editor.associate_verified_procedure(
            symbol, section, offset, member, evidence=PROOF, targeted_public=True,
            this_register=this_register, this_offset=this_offset))
    return editor, member, this_type, results

def test_editor_stages_this_local_fixups_and_roundtrip(tmp_path):
    source = _untyped_source(tmp_path, ('alpha', 'entry'))
    with PDB(source) as db:
        before = {r.name: r for r in module_symbols.references(db)}
        before_modules = {m.index: m for m in module_symbols.modules(db)}
    editor, member, this_type, results = _stage(source, ('alpha', 'entry'))
    assert [r['status'] for r in results] == ['linked', 'linked']
    assert editor.module_links[0]['this_local'] == {
        'type_index': this_type, 'register': 0x14f, 'offset': 8, 'name': 'this'}
    assert editor.module_links[1]['this_local']['offset'] == 8
    assert all(op['action'] != 'link_direct_procedure' for op in editor.operations)
    candidate = tmp_path / 'candidate.pdb'
    report = editor.save(candidate)
    assert report['passed']

    with PDB(candidate) as db:
        by_name = {r.name: r for r in module_symbols.references(db)}
        after_modules = {m.index: m for m in module_symbols.modules(db)}
        assert by_name['alpha'].type_index == member
        assert by_name['entry'].type_index == member
        # Insertion at alpha's S_END shifts the later entry scope and type field,
        # then entry's own insertion shifts its S_END by one more record.
        assert by_name['alpha'].module_offset == before['alpha'].module_offset
        assert by_name['alpha'].record_end == before['alpha'].record_end + 20
        assert by_name['entry'].module_offset == before['entry'].module_offset + 20
        assert by_name['entry'].type_field_offset == before['entry'].type_field_offset + 20
        assert by_name['entry'].record_end == before['entry'].record_end + 40
        for symbol in ('alpha', 'entry'):
            assert by_name[symbol].reference_offset == before[symbol].reference_offset
        sid = by_name['alpha'].module_stream
        raw = db.msf.read_stream(sid)
        start = before['alpha'].record_end
        assert raw[start:start + 4] == struct.pack('<HH', 18, S_REGREL32)
        offset, typ, register = struct.unpack_from('<IIH', raw, start + 4)
        assert (offset, typ, register) == (8, this_type, 0x14f)
        assert raw[start + 14:start + 19] == b'this\x00'
        assert raw[start + 20:start + 24] == struct.pack('<HH', 2, 0x0006)
        second = before['entry'].record_end + 20
        assert raw[second:second + 4] == struct.pack('<HH', 18, S_REGREL32)
        assert struct.unpack_from('<IIH', raw, second + 4) == (8, this_type, 0x14f)
        primary = before['alpha'].module_index
        assert after_modules[primary].symbol_bytes == before_modules[primary].symbol_bytes + 40
        other = next(i for i in before_modules if i != primary)
        assert after_modules[other].symbol_bytes == before_modules[other].symbol_bytes

def test_editor_multiple_this_locals_across_modules_keep_procref_scopes(tmp_path):
    source = _untyped_source(tmp_path, ('alpha', 'entry', 'beta'))
    with PDB(source) as db:
        before_list = module_symbols.references(db)
        before = {r.name: r for r in before_list if r.name != 'scale'}
        scales = sorted((r for r in before_list if r.name == 'scale'), key=lambda r: r.offset)
        before_modules = {m.index: m for m in module_symbols.modules(db)}
    editor, member, this_type, _ = _stage(source, ('alpha', 'entry', 'beta'))
    candidate = tmp_path / 'candidate.pdb'
    assert editor.save(candidate)['passed']
    with PDB(candidate) as db:
        after_list = module_symbols.references(db)
        after = {r.name: r for r in after_list if r.name != 'scale'}
        after_scales = sorted((r for r in after_list if r.name == 'scale'), key=lambda r: r.offset)
        modules = {m.index: m for m in module_symbols.modules(db)}
        # alpha (+20), entry (+40), beta's own scope (+20); module-1 scale refs keep
        # their module offsets even though they are numerically at/after the insert.
        assert after['alpha'].module_offset == before['alpha'].module_offset
        assert after['alpha'].record_end == before['alpha'].record_end + 20
        assert after['entry'].module_offset == before['entry'].module_offset + 20
        assert after['entry'].record_end == before['entry'].record_end + 40
        assert after['beta'].module_offset == before['beta'].module_offset
        assert after['beta'].record_end == before['beta'].record_end + 20
        assert all(r.type_index == member for r in after.values())
        assert [(r.module_offset, r.record_end, r.type_index) for r in after_scales] == [
            (r.module_offset, r.record_end, r.type_index) for r in scales]
        assert all(after[n].reference_offset == before[n].reference_offset for n in before)
        # DBI cbSyms: module 0 received two insertions, module 1 one.
        assert modules[0].symbol_bytes == before_modules[0].symbol_bytes + 40
        assert modules[1].symbol_bytes == before_modules[1].symbol_bytes + 20
        # The beta insertion is inside module 1 only; module-1 offsets did not move.
        raw = db.msf.read_stream(before['beta'].module_stream)
        start = before['beta'].record_end
        assert raw[start:start + 4] == struct.pack('<HH', 18, S_REGREL32)
        assert struct.unpack_from('<IIH', raw, start + 4) == (8, this_type, 0x14f)

def test_editor_plain_member_association_without_register_is_unchanged(tmp_path):
    source = _untyped_source(tmp_path, ('alpha',))
    with PDB(source) as db:
        before = {r.name: r for r in module_symbols.references(db)}
        raw_before = db.msf.read_stream(before['alpha'].module_stream)
        dbi_before = db.msf.read_stream(3)
    editor = editing.edit(source)
    owner = editor.add_structure('WbPlainOwner', 4, [editing.Field('x', 'uint32', 0)])
    member = editor.add_procedure_type('uint32', (), owner=owner, evidence=PROOF)
    result = editor.associate_verified_procedure('alpha', 1, 0, member, evidence=PROOF,
                                                 targeted_public=True)
    assert 'this_local' not in result and 'this_local' not in editor.module_links[0]
    candidate = tmp_path / 'candidate.pdb'
    assert editor.save(candidate)['passed']
    with PDB(candidate) as db:
        raw_after = db.msf.read_stream(before['alpha'].module_stream)
        dbi_after = db.msf.read_stream(3)
        refs = {r.name: r for r in module_symbols.references(db)}
        assert refs['alpha'].type_index == member
        assert refs['alpha'].record_end == before['alpha'].record_end
    # Only the four-byte typind changed: no S_REGREL32, no offset or DBI change.
    assert len(raw_after) == len(raw_before)
    off = before['alpha'].type_field_offset
    assert raw_after[:off] == raw_before[:off]
    assert raw_after[off + 4:] == raw_before[off + 4:]
    assert dbi_after == dbi_before

def test_editor_this_register_validation_fail_closed(tmp_path):
    source = _untyped_source(tmp_path, ('alpha',))
    editor = editing.edit(source)
    free = editor.add_procedure_type('uint32', (), evidence=PROOF)
    owner = editor.add_structure('WbBadOwner', 4, [editing.Field('x', 'uint32', 0)])
    member = editor.add_procedure_type('uint32', (), owner=owner, evidence=PROOF)
    snapshot = (editor.module_links[:], editor.operations[:], dict(editor._module_data))
    with pytest.raises(PdbError, match='this_offset requires this_register'):
        editor.associate_verified_procedure('alpha', 1, 0, member, evidence=PROOF,
                                            targeted_public=True, this_offset=8)
    with pytest.raises(PdbError, match='Invalid this-local register'):
        editor.associate_verified_procedure('alpha', 1, 0, member, evidence=PROOF,
                                            targeted_public=True, this_register=-1)
    with pytest.raises(PdbError, match='Invalid this-local register'):
        editor.associate_verified_procedure('alpha', 1, 0, member, evidence=PROOF,
                                            targeted_public=True, this_register=True)
    with pytest.raises(PdbError, match='non-static member LF_MFUNCTION'):
        editor.associate_verified_procedure('alpha', 1, 0, free, evidence=PROOF,
                                            targeted_public=True, this_register=0x14f)
    assert editor.module_links == snapshot[0] and editor.operations == snapshot[1]
    assert editor._module_data == snapshot[2]

def _saved_candidate(tmp_path):
    source = _untyped_source(tmp_path, ('alpha', 'entry'))
    editor, member, this_type, _ = _stage(source, ('alpha', 'entry'))
    candidate = tmp_path / 'candidate.pdb'
    assert editor.save(candidate)['passed']
    links = [dict(item) for item in editor.module_links]
    return source, candidate, editor, links

def test_validation_accepts_authorized_this_local_and_rejects_tampering(tmp_path):
    source, candidate, editor, links = _saved_candidate(tmp_path)
    allowed = set(editor.replacements)
    report = validate_procedure_candidate(source, candidate, allow_changed_indices=allowed,
                                          module_links=links)
    assert report['passed'], report['errors']
    assert validate_type_candidate(source, candidate, allow_changed_indices=allowed,
                                   allowed_module_patches=links)['passed']
    with PDB(candidate) as db:
        sid = links[0]['module_stream']
        raw = bytearray(db.msf.read_stream(sid))
    with PDB(source) as db:
        old_ref = next(r for r in module_symbols.references(db) if r.name == 'alpha')
        dbi = db.msf.read_stream(3)
    # 1) An insertion with no matching this_local authorization is rejected.
    bare = [dict(item) for item in links]
    bare[0].pop('this_local')
    result = validate_procedure_candidate(source, candidate, allow_changed_indices=allowed,
                                          module_links=bare)
    assert not result['passed']
    assert 'Unexpected module procedure stream bytes modified' in result['errors']
    # 2) A changed register/type/name in the authorization is rejected byte-exactly.
    for field, value in (('register', 0x14e), ('offset', 16), ('type_index', 0x1000), ('name', 'self')):
        bad_links = [dict(item) for item in links]
        bad_links[0]['this_local'] = dict(bad_links[0]['this_local'], **{field: value})
        result = validate_procedure_candidate(source, candidate, allow_changed_indices=allowed,
                                              module_links=bad_links)
        assert not result['passed'], field
        assert 'Unexpected module procedure stream bytes modified' in result['errors'], field
    # 3) Tampered S_REGREL32 payload in the candidate is rejected.
    tampered = bytearray(raw)
    struct.pack_into('<H', tampered, old_ref.record_end + 4 + 8, 0x14e)
    bad = tmp_path / 'tampered-reg.pdb'
    msf.clone_with_replacements(candidate, bad, {sid: bytes(tampered)})
    result = validate_procedure_candidate(source, bad, allow_changed_indices=allowed,
                                          module_links=links)
    assert not result['passed']
    assert 'Unexpected module procedure stream bytes modified' in result['errors']
    # 4) A tampered DBI module cbSyms is rejected.
    tampered_dbi = bytearray(dbi)
    struct.pack_into('<I', tampered_dbi, 64 + 36, struct.unpack_from('<I', dbi, 64 + 36)[0] + 20)
    bad = tmp_path / 'tampered-dbi.pdb'
    msf.clone_with_replacements(candidate, bad, {3: bytes(tampered_dbi)})
    result = validate_procedure_candidate(source, bad, allow_changed_indices=allowed,
                                          module_links=links)
    assert not result['passed']
    assert any('DBI' in message or 'module' in message.lower() for message in result['errors'])
    # 5) A tampered S_PROCREF module offset is rejected (references no longer resolve
    #    or the expected symbol-stream bytes differ).
    with PDB(source) as db:
        symbol_index = db.dbi()['symbol_stream']
        symbols = bytearray(db.msf.read_stream(symbol_index))
        entry_ref = next(r for r in module_symbols.references(db) if r.name == 'entry')
    struct.pack_into('<I', symbols, entry_ref.reference_offset + 8,
                     entry_ref.module_offset + 20 - 4)
    bad = tmp_path / 'tampered-procref.pdb'
    msf.clone_with_replacements(candidate, bad, {symbol_index: bytes(symbols)})
    result = validate_procedure_candidate(source, bad, allow_changed_indices=allowed,
                                          module_links=links)
    assert not result['passed']
