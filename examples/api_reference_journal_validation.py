"""Output journals and evidence-neutral candidate validation examples."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, re, sqlite3, sys
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from workbench import Context, pdb, editing, public_procedures
from workbench.archive import Archive, bundle
from workbench.errors import WorkbenchError
from workbench.journal import Journal
from workbench.validation import (check_pdb, compare_pdb, require_metrics,
    certified_type_regression, validate_type_candidate, validate_procedure_candidate,
    validate_public_procedure_candidate, validate_public_procedure_batch_candidate)
from workbench.capability_matrix import integrated_capabilities, producer_readonly_capabilities
from workbench.seed_audit import audit_seed_candidate, write_audit
from workbench.util import file_sha256
from examples.api_reference_pdb_associations import multi_fixture, direct_fixture


def reject(fn):
    try:
        fn()
    except (WorkbenchError, ValueError):
        return
    raise AssertionError('Expected rejection')

def count_rows(path, table):
    assert table in ('entities','evidence','dependencies')
    connection = sqlite3.connect(path)
    try:
        return connection.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0]
    finally:
        connection.close()

def fragments():
    for category in ('Journal','Validation'):
        text = (REPO / f'doc/api/behavior/{category}.md').read_text(encoding='utf-8')
        sections = re.split(r'^## `([^`]+)`\s*$', text, flags=re.M)
        for name, body in zip(sections[1::2], sections[2::2]):
            yield name, re.findall(r'```python\n(.*?)\n```', body, re.S)[0]

def main(check_snippets=None, witness_dir=None):
    source = REPO / 'tests/fixtures/minimal_pe_pdb/minimal.pdb'
    pin = file_sha256(source)
    with TemporaryDirectory() as temp:
        root = Path(temp)
        with pdb.open(source) as obj:
            public_count = len(obj.publics())
        type_name = 'ExampleRecord'
        e = pdb.edit(source)
        e.add_structure('DocValidationValue', 4, [editing.Field('Value','uint32',0)])
        type_candidate = root/'type-candidate.pdb'
        assert e.save(type_candidate)['passed']
        direct_source = direct_fixture(source, root/'direct-source.pdb')
        e = pdb.edit(direct_source)
        ev = ['Synthetic documentation declaration, not original native ABI evidence']
        typ = e.add_procedure_type('uint32',['uint8'],evidence=ev)
        e.link_direct_procedure('Example::Method',1,0x123,typ)
        direct_links = e.direct_links
        direct_candidate = root/'direct-candidate.pdb'
        assert e.save(direct_candidate)['passed']
        # Legacy canonical fixture is intentionally an internal transaction control.
        canonical_dir = root/'canonical'; canonical_dir.mkdir()
        canonical = multi_fixture(canonical_dir,count=2)
        canonical_pin = file_sha256(canonical)
        direct_pin = file_sha256(direct_source)
        evidence = {k:'Synthetic fixture '+k for k in ('prototype','range','abi')}
        e = pdb.edit(canonical)
        typ = e.add_procedure_type('uint32',['uint8'],evidence=ev)
        identity = ('SampleSymbol',1,0x123)
        with pdb.open(canonical) as obj:
            prepared = public_procedures.prepare(obj, identity, typ,16,0,evidence)
            assert prepared['status']=='ready_to_link'
            single_link = public_procedures.build(prepared,identity,typ,16,0)
        e.associate_public_procedure(*identity,typ,length=16,module_index=0,evidence=evidence)
        single_candidate = root/'single-candidate.pdb'
        assert e.save(single_candidate)['passed']
        e = pdb.edit(canonical)
        typ = e.add_procedure_type('uint32',['uint8'],evidence=ev)
        e.associate_public_procedure_batch([dict(name=n,segment=1,offset=o,procedure_index=typ,length=16,module_index=0,evidence=evidence) for n,o in [('SampleSymbol',0x123),('Example001',0x1040)]])
        batch_links = e.public_links
        batch_candidate = root/'batch-candidate.pdb'
        assert e.save(batch_candidate)['passed']
        audit = audit_seed_candidate(source,type_candidate)
        assert audit['gate']=='BLOCKED_EXTERNAL_CERTIFICATION'
        with Archive(bundle(root/'input.zip',[source])) as archive:
            ctx = Context(archive,root/'stage',root/'output',root/'cache')
            values = dict(globals(),**locals())
            if check_snippets is None:
                fs = list(fragments()); assert len(fs)==20
                for name, snippet in fs:
                    exec(compile(snippet,name,'exec'),dict(values))
            else:
                check_snippets(values)
        # Context-manager exception rolls back row writes, but leaves schema.
        try:
            with Journal(root/'exception.sqlite',source_sha256=pin,batch_size=1,vacuum=False) as j:
                j.record('type','A','PROPOSED')
                raise RuntimeError('intentional rollback')
        except RuntimeError:
            pass
        assert count_rows(root/'exception.sqlite','entities')==0
        assert file_sha256(source)==pin and file_sha256(canonical)==canonical_pin and file_sha256(direct_source)==direct_pin
        if witness_dir is not None:
            target = Path(witness_dir); target.mkdir(parents=True,exist_ok=True)
            for path in [source,type_candidate,direct_source,direct_candidate,canonical,single_candidate,batch_candidate,root/'audit.json',root/'audit.md',root/'record.sqlite',root/'rollback.sqlite',root/'exception.sqlite',root/'output/research/task.sqlite']:
                (target/path.name).write_bytes(path.read_bytes())
        print('20 Journal and Validation API fragments passed; source inputs unchanged')


if __name__=='__main__':
    main(witness_dir=sys.argv[1] if len(sys.argv)>1 else None)
