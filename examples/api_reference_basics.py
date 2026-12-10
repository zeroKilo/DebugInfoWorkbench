"""Runnable examples for task services and PE inspection.

From the repository root: python examples/api_reference_basics.py
All outputs are temporary. The shipped executable is inspected, never run.
"""
from pathlib import Path
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
# Direct script execution places examples/, rather than the repo, on sys.path.
sys.path.insert(0, str(REPO))
from workbench import Context
from workbench.context import Context as DirectContext
from workbench.archive import Archive, bundle, safe_name, write_zip
from workbench.runner import run
from workbench.errors import WorkbenchError
from workbench.pe import PE, audit_allowed_changes, audit_reserved_ranges, compare_images
from workbench.pe_target_profile import for_pe, PETargetProfile
from workbench.aslr import validate
from workbench.util import file_sha256


def main(check_snippets=None):
    fixtures = REPO / 'tests/fixtures/minimal_pe_pdb'
    exe, pdb = fixtures / 'minimal.exe', fixtures / 'minimal.pdb'
    pin = file_sha256(exe)
    pdb_pin = file_sha256(pdb)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source_text = root / 'notes.txt'
        source_text.write_text('hello', encoding='utf-8')
        (root / 'sample.json').write_text('{"count": 2}', encoding='utf-8')
        (root / 'rows.ndjson').write_text('{"count": 2}\n\n{"count": 3}\n', encoding='utf-8')
        (root / 'rows.tsv').write_text('name\tcount\none\t2\n', encoding='utf-8')
        nested = write_zip(root / 'nested.zip', {'a.txt': b'hello'})
        assert safe_name('findings/report.json') == 'findings/report.json'
        input_zip = bundle(root / 'input.zip', [exe, pdb, source_text, root / 'sample.json',
                                              root / 'rows.ndjson', root / 'rows.tsv', nested])
        with Archive(input_zip) as archive:
            assert archive.has('minimal.exe')
            assert archive.names() == sorted(archive.names())
            with archive.open('minimal.exe') as f:
                assert f.read(2) == b'MZ'
            assert archive.read('minimal.exe', max_bytes=4096) == exe.read_bytes()
            assert archive.extract_one('minimal.exe', root / 'extracted').read_bytes() == exe.read_bytes()
            assert archive.verify()['minimal.exe'] == pin
            ctx = Context(archive, root / 'stage', root / 'outputs', root / 'cache')
            assert Context is DirectContext
            ctx.set_mode('research')
            assert ctx.require_file('minimal.exe', sha256=pin, size=exe.stat().st_size)
            assert ctx.require_source(format='pdb-workbench-input')
            assert ctx.files.list() == archive.names()
            assert ctx.files.exists('minimal.exe')
            with ctx.files.open('minimal.exe') as f:
                assert f.read(2) == b'MZ'
            assert ctx.files.read('minimal.exe', max_bytes=4096) == exe.read_bytes()
            assert ctx.files.text('notes.txt') == 'hello'
            assert ctx.files.json('sample.json') == {'count': 2}
            assert list(ctx.files.ndjson('rows.ndjson')) == [{'count': 2}, {'count': 3}]
            assert list(ctx.files.tsv('rows.tsv')) == [{'name': 'one', 'count': '2'}]
            assert ctx.files.extract('minimal.pdb').read_bytes() == pdb.read_bytes()
            assert ctx.input('minimal.exe').read_bytes() == exe.read_bytes()
            with ctx.files.nested('nested.zip') as child:
                assert child.names() == ['a.txt']
            child.close()
            assert ctx.cache.get_json('sample', {'revision': 1}) is None
            assert ctx.cache.put_json('sample', {'count': 2}, {'revision': 1}).is_file()
            assert ctx.cache.get_json('sample', {'revision': 1}) == {'count': 2}
            ctx.output('findings/manual.txt').write_text('hello', encoding='utf-8')
            assert ctx.emit.add_file('findings/copy.txt', source_text).read_text() == 'hello'
            assert ctx.emit.bytes('findings/raw.bin', b'abc').read_bytes() == b'abc'
            normal = ctx.emit.json('findings/result.json', {'count': 2})
            streamed = ctx.emit.json_stream('findings/stream.json', {'count': 2})
            assert normal.read_bytes() == streamed.read_bytes()
            ctx.emit.path('findings/custom.txt').write_text('ok', encoding='utf-8')
            assert ctx.emit.text('findings/notes.txt', 'hello').read_text() == 'hello'
            assert ctx.emit.tsv('findings/table.tsv', [{'name': 'one', 'count': 2}]).read_text() == 'name\tcount\none\t2\n'
            ctx.progress.phase('scan', 2)
            ctx.progress.advance('scan')
            assert ctx.progress.snapshots() == {'scan': {'total': 2, 'completed': 1}}
            ctx.report.metric('records', 2)
            ctx.report.note('Inspection complete')
            assert 'records**: 2' in ctx.report.markdown('success', {'input': 'fixture'})
            try:
                ctx.inspect_cooked_blueprint_calls('sample.uasset', 'sample.uexp')
            except WorkbenchError as error:
                assert str(error) == 'PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE'
            else:
                raise AssertionError('Unavailable compatibility interface unexpectedly returned')
            image = PE(exe)
            assert ctx.pe.open('minimal.exe').sections == image.sections
            assert image.rva_to_offset(image.entry_point_rva) == 0x420
            assert image.va_to_rva(image.image_base + image.entry_point_rva) == image.entry_point_rva
            assert image.sections_by_name('.text')[0]['rva'] == 0x1000
            assert list(image.iter_rva_runs(image.entry_point_rva, 8))[0]['status'] == 'file_backed'
            assert len(image.read_rva(image.entry_point_rva, 8)['data']) == 8
            assert image.directory_inventory()[3]['status'] == 'file_backed'
            assert list(image.iter_base_relocations()) == []  # absent in this fixture
            assert list(image.iter_imports()) == []  # dependency-free fixture
            assert image.exception_table_location()['complete_rows'] == 2
            assert len(list(image.iter_exception_records())) == 2
            assert image.audit_exception_directory(limit=1)['omitted_records'] == 1
            assert len(image.runtime_functions()) == 2
            assert image.runtime_function_at(image.entry_point_rva, exact_start=True)[0] == image.entry_point_rva
            assert image.unwind_chain(image.entry_point_rva)[0]['begin_rva'] == image.entry_point_rva
            assert for_pe(image, allow_x86=True).pointer_size == 8
            assert isinstance(for_pe(image), PETargetProfile)
            assert compare_images(image, image, start_rva=image.entry_point_rva, size=8)['counts']['raw_equal'] == 8
            assert ctx.pe.compare_images('minimal.exe', 'minimal.exe', start_rva=0x1000, size=8)['counts']['raw_equal'] == 8
            assert audit_allowed_changes(exe, exe, allowed=[], expected_source_sha256=pin)['status'] == 'pass'
            assert ctx.pe.audit_allowed_changes('minimal.exe', 'minimal.exe', allowed=[], expected_source_sha256=pin)['status'] == 'pass'
            assert audit_reserved_ranges(exe, expected_source_sha256=pin, reservations=[], occupied=[], candidates=[])['status'] == 'pass'
            assert ctx.pe.audit_reserved_ranges('minimal.exe', expected_source_sha256=pin, reservations=[], occupied=[], candidates=[])['status'] == 'pass'
            bases = [0x180000000, 0x7ff6a8fc0000]
            result = validate(exe, pdb, load_bases=bases)
            assert result['status'] == 'resolved'
            assert result['counts']['public'] == 2
            assert ctx.pe.validate_aslr_addresses('minimal.exe', 'minimal.pdb', load_bases=bases) == result
            if check_snippets is not None:
                script = root / 'snippet-task.py'
                script.write_text('def main(ctx):\n    ctx.emit.json("findings/sample.json", {"members": len(ctx.files.list())})\n', encoding='utf-8')
                check_snippets(dict(globals(), **locals()))
        # Exercise the actual runner rather than assuming a manually created Context
        # performs all of its preservation and output-publication checks.
        script = root / 'task.py'
        script.write_text('def main(ctx):\n    ctx.emit.json("findings/sample.json", {"members": len(ctx.files.list())})\n', encoding='utf-8')
        assert run(input_zip, script, root / 'baseline-result.zip') is True
        with Archive(root / 'baseline-result.zip') as output:
            assert 'findings/sample.json' in output.names()
            assert output.manifest['status'] == 'success'
        assert file_sha256(exe) == pin and file_sha256(pdb) == pdb_pin
    print('API reference examples passed (task services and PE).')


if __name__ == '__main__':
    main()
