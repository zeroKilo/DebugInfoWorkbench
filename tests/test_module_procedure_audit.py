"""Compiler PDBs, scope boundaries and one-to-one global/module references."""
import json
from pathlib import Path
import struct
import subprocess
import sys

import pytest

from tools import inspect_module_procedures as audit
from workbench import gsi_producer_audit, module_symbols, msf
from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.pdb_edit_combined import _CombinedEdit, _save_combined
from workbench.util import file_sha256

FIXTURES = Path(__file__).parent / 'fixtures'
PAIR = FIXTURES / 'module_procedures'
SOURCE = PAIR / 'multi-x64.pdb'
PINS = {
    'x64': '0e425fe4d35cc8f52b6a1596ef1e63aa5fc701204aa8b75e46e9d13b2d413846',
    'x86': 'c8529060ea078e443783b7a2521a5f7939414cead841d0968b9c839e2236ac33',
}

def _read(path):
    return audit.inspect(path, file_sha256(path))

def _variant(tmp_path, source, patches):
    changes = {}
    with PDB(source) as db:
        for sid, offset, fmt, value in patches:
            if sid not in changes:
                changes[sid] = bytearray(db.msf.read_stream(sid))
            struct.pack_into('<' + fmt, changes[sid], offset, value)
    target = tmp_path / 'variant.pdb'
    msf.clone_with_replacements(source, target, {k: bytes(v) for k, v in changes.items()})
    return target

@pytest.mark.parametrize('arch', ['x86', 'x64'])
def test_local_overloads_and_module_ordinals(arch):
    source = PAIR / ('multi-' + arch + '.pdb')
    report = audit.inspect(source, PINS[arch])
    assert report['architecture'] == arch and report['read_only'] and not report['write_authorized']
    assert [m['procedures'] for m in report['modules']] == [3, 4, 0]
    assert report['global_references'] == 5 and report['local_references'] == 2
    assert report['reference_count'] == report['typed_references'] == report['gsi_entries'] == 7
    rows = report['entries']
    helpers = [r for r in rows if r['name'] == 'helper']
    overloads = [r for r in rows if r['name'] == 'scale']
    assert len(helpers) == len(overloads) == 2
    assert {r['raw_imod'] for r in helpers} == {1, 2}
    assert all(r['reference_kind'] == 0x1127 and r['procedure_kind'] == 0x110f
               and r['public_status'] == 'NO_PUBLIC' for r in helpers)
    assert {r['signature']['arity'] for r in overloads} == {1, 2}
    assert all(r['public_status'] == 'DIFFERENT_NAME' for r in overloads)
    assert all(r['raw_imod'] == r['module_index'] + 1 and r['c13_range_multiplicity'] == 1
               and r['type_field_offset'] == r['module_offset'] + 28 for r in rows)
    assert len({(r['module_stream'], r['module_offset']) for r in rows}) == 7
    assert len({r['module_offset'] for r in rows}) < 7
    with PDB(source) as db:
        assert len(db.procedure_references()) == 5
        gsi_report = gsi_producer_audit.inspect(db)
        assert gsi_report['status'] == 'source_global_index_verified'
        assert gsi_report['indexed_symbol_families'] == {
            'S_LPROCREF': 2, 'S_PROCREF': 5}
    assert file_sha256(source) == PINS[arch]

@pytest.mark.parametrize('arch', ['x86', 'x64'])
def test_shared_ranges_preserve_distinct_references(arch):
    path = FIXTURES / 'psi_icf_aliases' / ('aliases-x86.pdb' if arch == 'x86' else 'aliases.pdb')
    folded = [r for r in _read(path)['entries'] if r['name'].startswith('folded_')]
    assert len(folded) == 2 and folded[0]['module_offset'] != folded[1]['module_offset']
    assert all(r['public_status'] == 'MULTIPLE_PUBLICS' and r['public_count'] == 2
               and r['c13_range_multiplicity'] == 2 for r in folded)

def test_member_and_free_signatures():
    report = _read(FIXTURES / 'native_inheritance_compiler.pdb')
    assert sum(r['signature']['kind'] == 0x1009 for r in report['entries']) == 6
    assert sum(r['signature']['kind'] == 0x1008 for r in report['entries']) == 1

def test_zero_slot_has_no_auto_signature(tmp_path):
    ref = next(r for r in _read(SOURCE)['entries'] if r['name'] == 'alpha')
    path = _variant(tmp_path, SOURCE, [(ref['module_stream'], ref['type_field_offset'], 'I', 0)])
    report = _read(path)
    assert report['reference_count'] == 7 and report['typed_references'] == 6
    assert next(r for r in report['entries'] if r['name'] == 'alpha')['signature'] is None
    assert not report['write_authorized']

@pytest.mark.parametrize('fault,diagnostic', [
    ('block', 'nested block scope'), ('later', 'scope terminator'), ('c13', 'outside symbol region'),
    ('parent', 'nested procedure'), ('block-parent', 'nested block'), ('embed', 'framed module'),
    ('missing-end', 'scope end'), ('signature', 'symbol region'), ('range-wrap', 'range'),
    ('utf8', 'UTF-8'), ('empty', 'Empty procedure'), ('bad-frame', 'symbol frame')])
@pytest.mark.parametrize('arch', ['x64', 'x86'])
def test_reader_rejects_mislinked_scope(tmp_path, fault, diagnostic, arch):
    source = PAIR / ('multi-' + arch + '.pdb')
    with PDB(source) as db:
        refs = {r.name: r for r in db.procedure_references()}
        ref = refs['alpha']
        sid, first, end = ref.module_stream, ref.module_offset, ref.record_end
        gid = db.dbi()['symbol_stream']
        raw = db.msf.read_stream(sid)
        syms, _, c13 = struct.unpack_from('<III', db.msf.read_stream(3), 64 + 36)
        cut = refs['entry'].record_end
        assert raw[end - 4:end + 4] == b'\x02\0\x06\0' * 2
        block = raw.index(struct.pack('<HH', 22, 0x1103), first, end)
    changes = {
        'block': [(sid, first + 8, 'I', end - 4)],
        'later': [(sid, first + 8, 'I', cut)],
        'parent': [(sid, first + 4, 'I', 4)],
        'block-parent': [(sid, block + 4, 'I', 4)],
        'c13': [(3, 64 + 36, 'I', cut), (3, 64 + 44, 'I', c13 + syms - cut)],
        'embed': [(sid, 32, '48s', raw[first:first + 48]), (gid, ref.reference_offset + 8, 'I', 32)],
        'missing-end': [(sid, end + 2, 'H', 0x1101)],
        'signature': [(sid, 0, 'I', 3)],
        'range-wrap': [(sid, first + 32, 'I', 0xffffffff)],
        'utf8': [(sid, first + 39, 'B', 0xff), (gid, ref.reference_offset + 14, 'B', 0xfe)],
        'empty': [(sid, first + 39, 'B', 0), (gid, ref.reference_offset + 14, 'B', 0)],
        'bad-frame': [(sid, first, 'H', 0xffff)],
    }
    target = _variant(tmp_path, source, changes[fault])
    with PDB(target) as db, pytest.raises(PdbError, match=diagnostic):
        db.procedure_references()
    with pytest.raises(PdbError):
        _read(target)

@pytest.mark.parametrize('fault,diagnostic', [
    ('zero', 'REFERENCE_TARGET'), ('range', 'REFERENCE_TARGET'), ('wrong-object', 'REFERENCE_NAME'),
    ('wrong-kind', 'REFERENCE_KIND'), ('duplicate', 'DUPLICATE_TARGET'), ('offset', 'REFERENCE_TARGET'),
    ('bad-type', 'LF_PROCEDURE'), ('bad-args', 'LF_ARGLIST'), ('name', 'REFERENCE_NAME'),
    ('sum', 'REFERENCE_CHECKSUM'), ('gsi', 'PRODUCER_GSI'), ('psi', 'PRODUCER_PSI'),
    ('contribution', 'OUTSIDE_MODULE'), ('contribution-owner', 'OUTSIDE_MODULE'),
    ('c13-range', 'C13_PROCEDURE_RANGES'), ('c13-size', 'C13_EXTENT'), ('block-off', 'Block outside'),
    ('next', 'PROCEDURE_NEXT'), ('trailer', 'MODULE_LAYOUT'), ('role', 'STREAM_ROLE'),
    ('machine', 'MACHINE'), ('role-debug', 'STREAM_ROLE')])
def test_module_audit_rejects_inconsistent_evidence(tmp_path, fault, diagnostic):
    report = _read(SOURCE)
    rows = report['entries']
    a = next(r for r in rows if r['name'] == 'alpha')
    helper = next(r for r in rows if r['name'] == 'helper')
    left, right = [r for r in rows if r['name'] == 'scale']
    mod, start, ref = a['module_stream'], a['module_offset'], a['reference_offset']
    shared = report['symbol_stream']
    with PDB(SOURCE) as db:
        dbi = db.msf.read_stream(3)
        data = db.msf.read_stream(mod)
        sym = db.modules()[0].symbol_bytes
        c13 = data.index(struct.pack('<I', 0xf2), sym)
        block = data.index(struct.pack('<HH', 22, 0x1103), start, a['scope_end'])
        debug = len(dbi) - struct.unpack_from('<I', dbi, 48)[0]
        tpi = db.msf.read_stream(2)
        args = 56 + struct.unpack_from('<H', tpi, 56)[0] + 2 + 12
    changes = {
        'zero': (shared, ref + 12, 'H', 0), 'range': (shared, ref + 12, 'H', 5),
        'wrong-object': (shared, ref + 12, 'H', 2),
        'wrong-kind': (shared, helper['reference_offset'] + 2, 'H', 0x1125),
        'duplicate': (shared, right['reference_offset'] + 8, 'I', left['module_offset']),
        'offset': (shared, ref + 8, 'I', start + 4),
        'name': (mod, start + 39, 'B', ord('z')),
        'bad-type': (mod, start + 28, 'I', 0x1000), 'bad-args': (2, args, 'I', 0x1001),
        'sum': (shared, ref + 4, 'I', 1),
        'gsi': (report['gsi_stream'], 16, 'I', 0), 'psi': (report['psi_stream'], 44, 'I', 0),
        'contribution': (3, a['contribution_offset'] + 8, 'I', 1),
        'contribution-owner': (3, a['contribution_offset'] + 16, 'H', 1),
        'c13-range': (mod, c13 + 8, 'I', 1), 'c13-size': (mod, c13 + 4, 'I', 0xffffffff),
        'block-off': (mod, block + 16, 'I', 0xffffffff),
        'next': (mod, start + 12, 'I', 4), 'trailer': (mod, len(data) - 4, 'I', 1),
        'role': (3, 12, 'H', mod), 'machine': (3, 58, 'H', 0xaa64),
        'role-debug': (3, debug, 'H', mod),
    }
    target = _variant(tmp_path, SOURCE, [changes[fault]])
    with pytest.raises(PdbError, match=diagnostic):
        _read(target)

def test_cache_succeeds_once_per_referenced_module(monkeypatch):
    visits = []
    original = module_symbols._procedure_starts

    def counted(*args, **kw):
        visits.append(args[1])
        return original(*args, **kw)

    monkeypatch.setattr(module_symbols, '_procedure_starts', counted)
    with PDB(FIXTURES / 'p05a2_x86_compiler.pdb') as db:
        assert len(db.procedure_references()) == 65
        assert visits == [db.modules()[0].symbol_bytes]

def test_preserve_line_free_legacy_convention():
    # Signature excluded, no trailer, one framed procedure and a closing S_END.
    proc = struct.pack('<HHIIIIIIIIHB', 42, 0x1110, 0, 48, 0, 7, 0, 0, 0, 1, 1, 0) + b'Test\0'
    raw = struct.pack('<I', 4) + proc + struct.pack('<HH', 2, 6)
    assert module_symbols._record_at(raw, 4, 48)[0] == 'Test'
    with pytest.raises(PdbError):
        module_symbols._procedure_starts(raw, 48, modern_only=True)

@pytest.mark.parametrize('options', [
    {'max_records': True}, {'max_records': 5}, {'max_records': 20}, {'max_report_entries': 0},
    {'max_report_entries': 100001}, {'max_records': 1000001}])
def test_limits(options):
    with pytest.raises(PdbError, match='BUDGET|budget'):
        audit.inspect(SOURCE, PINS['x64'], **options)

def test_truncated_display_still_checks_all_rows(tmp_path):
    r = audit.inspect(SOURCE, PINS['x64'], max_report_entries=1)
    assert len(r['entries']) == 1 and r['entries_omitted'] == 6 and r['typed_references'] == 7
    last = _read(SOURCE)['entries'][-1]
    bad = _variant(tmp_path, SOURCE, [(last['module_stream'], last['type_field_offset'], 'I', 0xffffffff)])
    with pytest.raises(PdbError, match='LF_PROCEDURE'):
        audit.inspect(bad, file_sha256(bad), max_report_entries=1)

def test_source_drift(monkeypatch):
    hashes = iter([PINS['x64'], '0' * 64])
    monkeypatch.setattr(audit, 'file_sha256', lambda path: next(hashes))
    with pytest.raises(PdbError, match='SOURCE_DRIFT'):
        audit.inspect(SOURCE, PINS['x64'])

def test_command_line(tmp_path):
    command = [sys.executable, audit.__file__, str(SOURCE.resolve()), '--sha256']
    before = set(tmp_path.iterdir())
    bad = subprocess.run(command + ['0' * 64], cwd=tmp_path, capture_output=True, timeout=30)
    assert bad.returncode == 2 and b'SOURCE_PIN' in bad.stderr and not bad.stdout
    good = subprocess.run(command + [PINS['x64']], cwd=tmp_path, capture_output=True, timeout=30)
    assert good.returncode == 0 and not good.stderr
    assert json.loads(good.stdout) == audit.inspect(SOURCE, PINS['x64'])
    assert set(tmp_path.iterdir()) == before

@pytest.mark.parametrize('arch', ['x86', 'x64'])
@pytest.mark.parametrize('name', ['alpha', 'helper'])
def test_module_pin_never_authorizes_direct_edit(arch, name, tmp_path):
    source = PAIR / ('multi-' + arch + '.pdb')
    r = next(row for row in _read(source)['entries'] if row['name'] == name)
    row = dict(name=name, section=r['section'], offset=r['section_offset'],
               record_sha256=r['procedure_sha256'], expected_type_index=r['type_index'],
               return_type='int32', parameters=['int32'], evidence=['module slot negative control'])
    editor = _CombinedEdit(source, expected_source_sha256=PINS[arch])
    editor.add_metadata(editor.fragment(procedure=row))
    with pytest.raises(PdbError, match='PDB_EDIT_PROCEDURE_OLD_TYPE_PIN'):
        _save_combined(editor, tmp_path / 'rejected.pdb')
    assert not list(tmp_path.iterdir()) and file_sha256(source) == PINS[arch]

def test_duplicate_module_stream(tmp_path):
    with PDB(SOURCE) as db:
        alias = db.modules()[1].stream
    with pytest.raises(PdbError, match='STREAM_ROLE'):
        _read(_variant(tmp_path, SOURCE, [(3, 64 + 34, 'H', alias)]))

def test_unreferenced_slot(tmp_path):
    # Keep one physical procedure without any reference by changing only
    # a shared-stream record kind. S_GDATA32 uses the same name offset.
    ref = _read(SOURCE)['entries'][0]
    with pytest.raises(PdbError, match='INCOMPLETE_PROCEDURE_COVERAGE'):
        _read(_variant(tmp_path, SOURCE, [(8, ref['reference_offset'] + 2, 'H', 0x110d)]))
