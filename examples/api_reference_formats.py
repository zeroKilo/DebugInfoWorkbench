"""Runnable ELF/DWARF, CodeView and text utility examples.

Run from the repository root: python examples/api_reference_formats.py
Uses bundled compiler fixtures, plus clearly synthetic record controls.
No executable is run. All generated companions and caches are temporary.
"""
from pathlib import Path
import struct
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, codeview as cv, procedures as pr, module_symbols as ms
from workbench import elf, elf_dwarf_metadata as dm, elf_dwarf_writer as dw
from workbench import elf_dwarf_reader as dr, elf_dwarf_catalog as dc
from workbench import elf_dwarf_program_catalog as pc, elf_recovered_symbols as rs
from workbench import elf_reconstructed_dwarf as rd, errors, util, textscan
from workbench.errors import WorkbenchError
from workbench.util import file_sha256
from workbench.archive import Archive, bundle
from workbench.pdb import PDB


def main(check_snippets=None):
    fix = REPO / 'tests/fixtures'
    source = fix / 'elf_arm32/fixture.stripped.so'
    fresh_metadata = fix / 'elf_arm32/elf_dwarf_metadata.json'
    witness = fix / 'elf_arm32_recovered/witness.stripped.so'
    recovered_metadata = fix / 'elf_arm32_recovered/recovered.json'
    reconstructed_metadata = fix / 'elf_arm32_recovered/reconstructed_typed.json'
    pdb_path = fix / 'minimal_pe_pdb/minimal.pdb'
    paths = [source, fresh_metadata, witness, recovered_metadata, reconstructed_metadata, pdb_path]
    pins = {path: file_sha256(path) for path in paths}
    source_pin, witness_pin = pins[source], pins[witness]
    inv = elf.inspect(source, expected_sha256=source_pin)
    witness_inv = elf.inspect(witness, expected_sha256=witness_pin)
    assert inv.summary()['elf_class'] == 32
    assert rs.source_identity(witness_inv)['sha256'] == witness_pin
    fresh_doc = dm.load_document(fresh_metadata)
    recovered_doc = rs.load_document(recovered_metadata)
    reconstructed_doc = rd.load_document(reconstructed_metadata)
    fresh_pre = dm.preflight(fresh_doc, source)
    assert fresh_pre['status'] == 'READY_WITH_HELDS' and not fresh_pre['issues']
    recovered_pre = rs.preflight(recovered_doc, witness)
    assert recovered_pre['status'] == 'READY_FOR_R02_SYMBOL_EMISSION'
    reconstructed_pre = rd.preflight(reconstructed_doc, witness)
    assert reconstructed_pre['status'] == 'READY_FOR_RECONSTRUCTED_EMISSION'
    fresh_bytes, fresh_report = dw.build(fresh_doc, source)
    reconstructed_bytes, reconstructed_report = rd.build(reconstructed_doc, witness)
    assert fresh_report['counts']['typed_functions'] == 1
    assert fresh_report['held_types_not_emitted']
    assert reconstructed_report['physical_symbols_written'] == 5
    assert reconstructed_report['dwarf_counts']['typed_functions'] == 3
    assert rd.build(reconstructed_doc, witness) == (reconstructed_bytes, reconstructed_report)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        companion = root / 'companion.debug'
        companion.write_bytes(reconstructed_bytes)
        graph = dr.read(companion, expected_sha256=reconstructed_report['companion_sha256'])
        assert graph['counts'] == {'units': 1, 'dies': 8, 'references': 6}
        types = dc.project(graph)
        program = pc.project(graph)
        assert types == dc.read_catalog(companion)
        assert program == pc.read_catalog(companion)
        assert program['counts']['functions'] == 3
        assert program['held']['symbol_association'] == 'NOT_VERIFIED'
        # Synthetic minimal DWARF v4 unit with one compile-unit DIE.
        info = struct.pack('<IHIB', 8, 4, 0, 4) + b'\x01'
        abbrev = b'\x01\x11\x00\x00\x00\x00'
        assert dr.decode_sections(info, abbrev)['counts']['dies'] == 1
        notes = root / 'notes.txt'
        notes.write_bytes('item:one item:two\n\u00e9 item:one\n'.encode('utf-8'))
        hits = list(textscan.iter_matches(notes, r'item:(\w+)'))
        assert len(hits) == 3 and hits[2].byte_offset == len(b'item:one item:two\n')
        input_zip = bundle(root / 'input.zip', paths + [companion, notes])
        with Archive(input_zip) as archive, PDB(pdb_path) as pdb:
            ctx = Context(archive, root / 'stage', root / 'out', root / 'cache')
            assert ctx.elf.inspect('fixture.stripped.so') == inv
            assert ctx.elf.read_dwarf_graph('companion.debug') == graph
            assert ctx.elf.read_dwarf_type_catalog('companion.debug') == types
            assert ctx.elf.read_dwarf_program_catalog('companion.debug') == program
            assert ctx.elf.preflight_dwarf_metadata('elf_dwarf_metadata.json', 'fixture.stripped.so') == fresh_pre
            assert ctx.elf.preflight_recovered_symbols('recovered.json', 'witness.stripped.so') == recovered_pre
            assert ctx.elf.preflight_reconstructed_dwarf('reconstructed_typed.json', 'witness.stripped.so') == reconstructed_pre
            assert ctx.elf.build_fresh_dwarf('elf_dwarf_metadata.json', 'fixture.stripped.so') == (fresh_bytes, fresh_report)
            assert ctx.elf.build_reconstructed_dwarf('reconstructed_typed.json', 'witness.stripped.so') == (reconstructed_bytes, reconstructed_report)
            tpi_bytes = pdb.msf.read_stream(2)
            symbol_bytes = pdb.msf.read_stream(pdb.dbi()['symbol_stream'])
            type_map = {r.index: r for r in cv.parse_tpi(tpi_bytes)['records']}
            rec = type_map[0x1009]
            field_payload = type_map[rec.field_list].payload
            members, complete = cv.parse_fieldlist(field_payload)
            assert complete and [m.name for m in members] == ['value', 'state', 'reserved']
            publics, total = cv.parse_symbols(symbol_bytes)
            assert cv.count_symbols(symbol_bytes)['total_symbol_records'] == total
            assert len(publics) == 2
            module_rows = ms.modules(pdb)
            refs = ms.references(pdb)
            try:
                ms.association_candidates(pdb)
            except errors.PdbError as exc:
                assert "no exact matching public identity" in str(exc)
            else:
                raise AssertionError("Expected decorated-name mismatch")
            assert {r.name for r in refs} == {'evaluate', 'main'}
            proto = pr.decode_type(0x1004, type_map)
            assert proto.parameters == (0x1002,)
            assert pr.direct_records(symbol_bytes) == []  # native fixture uses PROCREF
            # Explicit synthetic controls for record kinds absent in this fixture.
            method_payload = struct.pack('<HHI', 3, 0, 0x1004)
            ref_index = 0x2000
            ref_map = dict(type_map)
            ref_map[ref_index] = cv.Record(ref_index, pr.LF_POINTER, struct.pack('<II', 0x1001, (8 << 13) | 0x0c | (1 << 5)))
            body = bytearray(35)
            struct.pack_into('<IIH', body, 24, 0x1004, 0x20, 1)
            body += b'example\0'
            direct_bytes = struct.pack('<HH', len(body) + 2, pr.S_GPROC32) + body
            assert pr.decode_reference(ref_index, ref_map).is_const
            assert pr.direct_records(direct_bytes)[0].name == 'example'
            # Negative controls: unsupported form/field leaf, truncated method list.
            assert cv.parse_fieldlist(b'\x00\x00')[1] is False
            try:
                cv.parse_methodlist(b'\x01')
            except errors.PdbError:
                pass
            else:
                raise AssertionError('malformed method list accepted')
            try:
                dr.read(companion, max_dies=1)
            except dr.DwarfReadError:
                pass
            else:
                raise AssertionError('DIE budget ignored')
            assert len(textscan.collect_index(notes, r'item:(\w+)', cache=ctx.cache)['one']) == 2
            # The regression suite also executes each published code fragment
            # against these live variables while the archive and PDB are open.
            if check_snippets is not None:
                check_snippets(dict(globals(), **locals()))
    assert all(file_sha256(path) == digest for path, digest in pins.items())
    print('API reference examples passed (ELF/DWARF, CodeView and Utilities).')


if __name__ == '__main__':
    main()
