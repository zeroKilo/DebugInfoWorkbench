"""Compositional context passed into a trusted task.py main(ctx)."""
import csv
import io
import json
from pathlib import Path
from . import pdb as pdb_module
from . import database as database_module
from .archive import safe_name,Archive
from .errors import WorkbenchError
from .util import json_bytes,sha256

class Files:
    def __init__(self,archive,stage):self.archive=archive;self.stage=stage

    def list(self):return self.archive.names()

    def exists(self,name):return self.archive.has(name)

    def open(self,name):return self.archive.open(name)

    def read(self,name,max_bytes=64*1024*1024):return self.archive.read(name,max_bytes=max_bytes)

    def text(self,name):return self.read(name).decode('utf-8-sig')

    def json(self,name):return json.loads(self.text(name))

    def ndjson(self,name):
        with self.open(name) as f:
            for raw in f:
                if raw.strip():yield json.loads(raw)

    def tsv(self,name):
        with self.open(name) as f:
            yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''),delimiter='\t')

    def extract(self,name):return self.archive.extract_one(name,self.stage)

    def nested(self,name,verify=True):return Archive(self.extract(name),verify=verify)

class Emitter:
    def __init__(self,root):self.root=Path(root);self.entries={}

    def path(self,name):
        name=safe_name(name)
        if name.casefold() in (x.casefold() for x in self.entries) and name not in self.entries:
            raise WorkbenchError('Case-colliding output: '+name)
        target=self.root.joinpath(*name.split('/'))
        target.parent.mkdir(parents=True,exist_ok=True)
        self.entries[name]=target
        return target

    def bytes(self,name,data):
        p=self.path(name);p.write_bytes(data);return p

    def text(self,name,value):return self.bytes(name,value.encode('utf-8'))

    def json(self,name,value):return self.bytes(name,json_bytes(value))

    def json_stream(self,name,value):
        """Write byte-identical JSON incrementally; publish only after success."""
        import tempfile
        name=safe_name(name)
        if name.casefold() in (x.casefold() for x in self.entries) and name not in self.entries:
            raise WorkbenchError('Case-colliding output: '+name)
        p=self.root.joinpath(*name.split('/'))
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='\n',dir=p.parent,delete=False) as f:
                tmp=Path(f.name)
                json.dump(value,f,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)
                f.write('\n')
            tmp.replace(p)
            self.entries[name]=p
            return p
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)

    def tsv(self,name,rows,fieldnames=None):
        rows=list(rows)
        if fieldnames is None:
            if not rows:raise WorkbenchError('Provide fieldnames for empty TSV')
            fieldnames=list(rows[0])
        stream=io.StringIO(newline='')
        writer=csv.DictWriter(stream,fieldnames=fieldnames,delimiter='\t',lineterminator='\n',extrasaction='raise')
        writer.writeheader();writer.writerows(rows)
        return self.text(name,stream.getvalue())

    def add_file(self,name,source):
        import shutil
        p=self.path(name);source=Path(source)
        if p.resolve()!=source.resolve():shutil.copyfile(source,p)
        return p

class Report:
    def __init__(self):self.metrics={};self.notes=[]

    def metric(self,name,value):
        if not isinstance(value,(str,int,float,bool)) and value is not None:raise WorkbenchError('Metric must be scalar')
        self.metrics[name]=value

    def note(self,msg):self.notes.append(str(msg))

    def markdown(self,status,inputs):
        lines=['# Workbench task result','','Status: **'+status+'**','','## Inputs','']
        lines.extend('- `'+name+'`: `'+value+'`' for name,value in sorted(inputs.items()))
        lines+=['','## Metrics','']
        lines.extend('- **'+str(k)+'**: '+str(v) for k,v in sorted(self.metrics.items()))
        lines+=['','## Notes','']
        lines.extend('- '+n for n in self.notes)
        return '\n'.join(lines)+'\n'

class Progress:
    def __init__(self):self.phases={}

    def phase(self,name,total,completed=0):
        if total<0 or completed<0 or completed>total:raise WorkbenchError('Invalid progress fraction')
        self.phases[name]={'total':total,'completed':completed}
        return self

    def advance(self,name,amount=1):
        p=self.phases[name];p['completed']+=amount
        if p['completed']>p['total']:raise WorkbenchError('Progress exceeds total')

    def snapshots(self):return {k:dict(v) for k,v in sorted(self.phases.items())}

class Cache:
    def __init__(self,root,input_hash):self.root=Path(root);self.input_hash=input_hash

    def _key(self,namespace,parameters):
        safe_name(namespace)
        from . import __version__,API_VERSION
        return sha256(json_bytes({'namespace':namespace,'input_sha256':self.input_hash,'parameters':parameters,'tool_version':__version__,'api_version':API_VERSION}))

    def get_json(self,namespace,parameters=None):
        p=self.root/(self._key(namespace,parameters)+'.json')
        return json.loads(p.read_text('utf-8')) if p.is_file() else None

    def put_json(self,namespace,value,parameters=None):
        p=self.root/(self._key(namespace,parameters)+'.json')
        self.root.mkdir(parents=True,exist_ok=True)
        tmp=p.with_suffix('.tmp')
        tmp.write_bytes(json_bytes(value));tmp.replace(p)
        return p

class ELFService:
    """V8 ELF inspection, R02 metadata preflight, and R03 fresh DWARF companion."""
    def __init__(self, ctx):
        self.ctx = ctx

    def inspect(self, name, *, expected_sha256=None):
        from .elf import inspect
        return inspect(self.ctx.input(name), expected_sha256=expected_sha256)

    def read_dwarf_graph(self, name, *, expected_sha256=None, max_dies=1_000_000):
        """V10-R07A: independent physical DIE graph from an input ELF."""
        from .elf_dwarf_reader import read
        return read(self.ctx.input(name), expected_sha256=expected_sha256, max_dies=max_dies)

    def read_dwarf_type_catalog(self, name, *, expected_sha256=None, max_dies=1_000_000):
        """V10-R07B: independently projected native type facts, not writer metadata."""
        from .elf_dwarf_catalog import read_catalog
        return read_catalog(self.ctx.input(name), expected_sha256=expected_sha256, max_dies=max_dies)

    def read_dwarf_program_catalog(self, name, *, expected_sha256=None, max_dies=1_000_000):
        """V10-R07C: independent native types, functions and variable facts."""
        from .elf_dwarf_program_catalog import read_catalog
        return read_catalog(self.ctx.input(name), expected_sha256=expected_sha256, max_dies=max_dies)

    def preflight_dwarf_metadata(self, metadata_name, elf_name):
        """V8-R02: validate a source-pinned DWARF catalog without writing data."""
        from .elf_dwarf_metadata import load_document, preflight
        return preflight(load_document(self.ctx.input(metadata_name)),
                         self.ctx.input(elf_name))

    def preflight_recovered_symbols(self, metadata_name, elf_name):
        """V10-R01: opt-in source-pinned symbol admission, no emission."""
        from .elf_recovered_symbols import load_document, preflight
        return preflight(load_document(self.ctx.input(metadata_name)), self.ctx.input(elf_name))

    def preflight_reconstructed_dwarf(self, metadata_name, elf_name):
        """V10-R02: validate selected originals and recovered companion definitions."""
        from .elf_reconstructed_dwarf import load_document, preflight
        return preflight(load_document(self.ctx.input(metadata_name)), self.ctx.input(elf_name))

    def build_reconstructed_dwarf(self, metadata_name, elf_name, *, producer=None):
        """V10-R02: fresh detached symbol and typed-function companion."""
        from .elf_reconstructed_dwarf import load_document, build
        return build(load_document(self.ctx.input(metadata_name)), self.ctx.input(elf_name),
                     producer=producer)

    def build_fresh_dwarf(self, metadata_name, elf_name, *, producer=None):
        """V8-R03: fresh ELF32/ARM detached DWARF v4 bytes and audit report."""
        from .elf_dwarf_metadata import load_document
        from .elf_dwarf_writer import build
        return build(load_document(self.ctx.input(metadata_name)),
                     self.ctx.input(elf_name), producer=producer)


class PDBService:
    def __init__(self,ctx):self.ctx=ctx

    def open(self,name):
        path=Path(name)
        if not path.is_absolute():path=self.ctx.input(name)
        return pdb_module.open(path)

    def preflight_fresh_metadata(self, metadata_name, pe_name):
        """V6 G1: inspect pinned fresh-creation facts; never emit a PDB.

        This is an opt-in read-only operation. It has no original/source PDB
        argument and does not claim index allocation or writer admission.
        """
        from .fresh_metadata import load_document, preflight
        return preflight(load_document(self.ctx.input(metadata_name)),
                         self.ctx.input(pe_name))

    def preflight_fresh_ipi(self, metadata_name, pe_name):
        """V9-R01: verify an opt-in IPI identity catalog; no index or PDB output."""
        from .fresh_ipi_metadata import load_document, preflight
        return preflight(load_document(self.ctx.input(metadata_name)),
                         self.ctx.input(pe_name))

    def build_fresh_pdb_ipi(self, metadata_name, pe_name, *, compiler=None):
        """V9 opt-in fresh linked PDB with meaningful IPI item identities."""
        from .fresh_ipi_metadata import load_document
        from .fresh_pdb_ipi import build
        return build(load_document(self.ctx.input(metadata_name)),
                     self.ctx.input(pe_name), compiler=compiler)

    def build_fresh_pdb_parameters(self, metadata_name, pe_name, *, compiler=None):
        """WBCR-2: opt-in source-pinned, location-free S_LOCAL PDB pilot."""
        from .fresh_parameter_names import load_document
        from .fresh_pdb_parameters import build
        return build(load_document(self.ctx.input(metadata_name)),
                     self.ctx.input(pe_name),compiler=compiler)

    def build_fresh_type_plan(self, metadata_name, pe_name):
        """V6 G2: allocate a standalone raw TPI graph and verified crosswalk.

        No PDB or original PDB data is loaded; this is not a PDB writer.
        """
        from .fresh_metadata import load_document
        from .fresh_type_plan import build
        return build(load_document(self.ctx.input(metadata_name)),
                     self.ctx.input(pe_name))

    def build_fresh_pdb_g3(self, metadata_name, pe_name, *, compiler=None):
        """Experimental G3: build an independent disposable MSF7/PDB stream set.

        No existing PDB is read; final third-party DIA/IDA import and complete
        standards certification remain mandatory before v6 promotion.
        """
        from .fresh_metadata import load_document
        from .fresh_pdb_g3 import build
        return build(load_document(self.ctx.input(metadata_name)),
                     self.ctx.input(pe_name), compiler=compiler)

    def plan_edit(self, source_name, *, expected_source_sha256, intents,
                  source_evidence, producer_profile=None, pe_name=None,
                  expected_pe_sha256=None, max_intents=64,
                  max_source_bytes=256*1024*1024):
        """GW Pass01 read-only generic edit planner (no candidate authorization)."""
        pe_path=self.ctx.input(pe_name) if pe_name is not None else None
        with self.open(source_name) as p:
            return p.plan_edit(expected_source_sha256=expected_source_sha256,
                   intents=intents,source_evidence=source_evidence,
                   producer_profile=producer_profile,pe_path=pe_path,
                   expected_pe_sha256=expected_pe_sha256,
                   max_intents=max_intents,max_source_bytes=max_source_bytes)

    def plan_edit_dependencies(self, source_name, *, pe_name=None, **options):
        """Pass04: bounded read-only whole-producer dependency observations."""
        if pe_name is not None:
            options['pe_path']=self.ctx.input(pe_name)
        with self.open(source_name) as p:
            return p.plan_edit_dependencies(**options)

    def plan_catalog_edits(self, source_name, catalog_name, *, expected_source_sha256, **options):
        """Pass12: import bounded JSON catalog from the task input; research safe."""
        from .generic_catalog_import import decode_json_file
        source=self.ctx.input(catalog_name)
        catalog=decode_json_file(source,max_catalog_bytes=options.get('max_catalog_bytes',512*1024))
        with self.open(source_name) as p:
            return p.plan_catalog_edits(catalog=catalog,
                expected_source_sha256=expected_source_sha256,**options)

    def assess_fixture_catalog(self, source_name, catalog_name, *, plan, expected_source_sha256):
        """Pass12 read-only fixed-fixture preflight."""
        from .generic_catalog_import import decode_json_file
        catalog=decode_json_file(self.ctx.input(catalog_name))
        with self.open(source_name) as p:
            return p.assess_fixture_catalog(plan=plan,catalog=catalog,
                    expected_source_sha256=expected_source_sha256)

    def integrate_fixture_catalog(self, source_name, catalog_name, output_name, *,
                                  plan, expected_source_sha256):
        """Pass12 exact-fixture candidate, disabled in research mode."""
        if self.ctx.mode == 'research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Fixture catalog candidate must be .pdb')
        from .generic_catalog_import import decode_json_file
        catalog=decode_json_file(self.ctx.input(catalog_name))
        from .generic_catalog_fixture import publish_fixture
        return publish_fixture(self.ctx.input(source_name),self.ctx.output(output_name),
                     plan=plan,catalog=catalog,expected_source_sha256=expected_source_sha256)

    def inspect_generic_producer_profiles(self, source_name, **options):
        """GW Pass05 read-only; producer names never grant writing."""
        with self.open(source_name) as p:
            return p.inspect_generic_producer_profiles(**options)

    def inspect_generic_candidate_preflight(self, source_name, *, plan,
                                            pe_name=None, **limits):
        """Pass06: source/target/optional PE pin recheck, always read-only."""
        pe_path=self.ctx.input(pe_name) if pe_name is not None else None
        with self.open(source_name) as p:
            return p.inspect_generic_candidate_preflight(plan=plan,
                        pe_path=pe_path,**limits)

    def integrate_fixture_mixed_candidate(self, source_name, output_name, *,
                                          profile, expected_source_sha256=None):
        """Pass08 narrow exact-test-fixture writer; still unavailable in research mode."""
        if self.ctx.mode == 'research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Fixture mixed candidate must be .pdb')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .generic_mixed_candidate import publish_fixture
        return publish_fixture(self.ctx.input(source_name),self.ctx.output(output_name),
             expected_source_sha256=expected_source_sha256,profile=profile)

    def integrate_fixture_forward_completion(self, source_name, output_name, *,
                                           profile, expected_target_record_sha256,
                                           expected_source_sha256=None):
        """GW Pass09: pinned synthetic source only; research mode refuses edits."""
        if self.ctx.mode == 'research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Fixture forward completion candidate must be .pdb')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .generic_forward_complete_fixture import publish_fixture
        return publish_fixture(self.ctx.input(source_name),self.ctx.output(output_name),
             expected_source_sha256=expected_source_sha256,profile=profile,
             expected_target_record_sha256=expected_target_record_sha256)

    def inspect_producer_geometry(self, name, **limits):
        """Read-only original producer stream/header diagnostics."""
        with self.open(name) as p:
            return p.inspect_producer_geometry(**limits)

    def inspect_tpi_sparse_offsets(self, name, **limits):
        """Research-mode-safe alternate TPI sparse scheme diagnostics."""
        with self.open(name) as p:
            return p.inspect_tpi_sparse_offsets(**limits)

    def inspect_producer_module_reference_compat(self, name, **options):
        """Read-only original producer imod interpretation, never writer admission."""
        from .module_reference_compat import inspect
        with self.open(name) as p:
            return inspect(p, **options)

    def procedure_reference_inventory(self, name, **limits):
        """Read-only S_PROCREF inventory; never a supported writer preflight."""
        with self.open(name) as p:
            return p.procedure_reference_inventory(**limits)

    def inspect_procedure_identity_reconciliation(self, name, **options):
        """Read-only source-pinned procedure/public identity census of task PDB."""
        with self.open(name) as p:
            return p.inspect_procedure_identity_reconciliation(**options)

    def reference_graph_tpi(self,name, **options):
        """Read-only TPI graph from a verified task input, even in research mode."""
        with self.open(name) as p:
            return p.reference_graph_tpi(**options)

    def reference_graph_types(self,name, **options):
        """Combined read-only TPI/IPI graph scoped to a verified task input."""
        with self.open(name) as p:
            return p.reference_graph_types(**options)

    def reference_graph_symbols(self,name, **options):
        """Read-only TPI/IPI/DBI-module and global S_PROCREF graph from task input."""
        with self.open(name) as p:
            return p.reference_graph_symbols(**options)

    def inspect_type_record_views(self, name, **options):
        """WB-11: pinned bounded lazy TPI/IPI records from a task input PDB."""
        with self.open(name) as p:
            return p.inspect_type_record_views(**options)

    def inspect_public_symbol_counts(self, name, **options):
        """Read-only bounded public-symbol counts without Public allocations."""
        with self.open(name) as p:
            return p.inspect_public_symbol_counts(**options)

    def inspect_public_symbol_append_plan(self, name, *, pe_name=None, **options):
        """Read-only source/optional PE pinned public append preflight."""
        if pe_name is not None:
            options["pe_path"] = self.ctx.input(pe_name)
        with self.open(name) as p:
            return p.inspect_public_symbol_append_plan(**options)

    def integrate_public_symbol_append(self, source_name, output_name, *, symbols,
                                       producer_profile, evidence, expected_source_sha256=None):
        """V5-07 source-pinned synthetic candidate, held in research mode."""
        from .errors import WorkbenchError
        from .archive import safe_name
        from .public_append_transaction import publish
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated public append candidate must be .pdb')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish(self.ctx.input(source_name),self.ctx.output(output_name),
                       expected_source_sha256=expected_source_sha256,
                       symbols=symbols, producer_profile=producer_profile,
                       evidence=evidence)

    def compare_candidate_public_symbol_append(self, source_name, candidate_name,
                                               *, symbols, expected_source_sha256=None):
        """Independent PSI/public differential for an archive candidate."""
        from .public_append_differential import compare
        candidate=(self.ctx.input(candidate_name) if self.ctx.files.exists(candidate_name)
                   else self.ctx.output(candidate_name))
        return compare(self.ctx.input(source_name),candidate,symbols=symbols,
                       expected_source_sha256=expected_source_sha256)

    def inspect_producer_public_index(self, name, **budgets):
        """Read-only PSI producer index audit for archive source PDB."""
        with self.open(name) as p:
            return p.inspect_producer_public_index(**budgets)

    def integrate_synthetic_ipi_forward_batch(self, source_name, output_name, *,
                                              producer_profile, targets, evidence,
                                              expected_source_sha256=None):
        """V5-10 synthetic only; research-mode task cannot publish."""
        from .errors import WorkbenchError
        from .archive import safe_name
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .synthetic_ipi_forward_transaction import publish
        return publish(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,
            producer_profile=producer_profile,targets=targets,evidence=evidence)

    def compare_candidate_synthetic_ipi_forward_batch(self, source_name,
            candidate_name, *, targets,producer_profile,expected_source_sha256=None):
        """Independent saved candidate differential (input or output area)."""
        from .synthetic_ipi_forward_differential import compare
        candidate=(self.ctx.input(candidate_name) if self.ctx.files.exists(candidate_name)
                   else self.ctx.output(candidate_name))
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return compare(self.ctx.input(source_name),candidate,
            targets=targets,expected_source_sha256=expected_source_sha256,
            producer_profile=producer_profile)

    def assess_fixture_indexed_ipi_forward(self, name, *, plan,
                                           expected_source_sha256=None):
        """GW Pass10: immutable plan preflight; no generic write authorization."""
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[name]
        from .generic_indexed_ipi_forward import assess
        return assess(self.ctx.input(name),plan=plan,
                      expected_source_sha256=expected_source_sha256)

    def integrate_fixture_indexed_ipi_forward(self, source_name, output_name, *,
                                              plan, expected_source_sha256=None):
        """GW Pass10: fixture-only atomic candidate; original producers held."""
        from .archive import safe_name
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .generic_indexed_ipi_forward import publish_fixture
        return publish_fixture(self.ctx.input(source_name),self.ctx.output(output_name),
                               plan=plan,expected_source_sha256=expected_source_sha256)

    def assess_fixture_enum_method(self, source_name, *, plan, expected_source_sha256=None):
        """GW11 exact fixture preflight, no generic write permission."""
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .generic_family_fixture import assess
        return assess(self.ctx.input(source_name),plan=plan,
                      expected_source_sha256=expected_source_sha256)

    def integrate_fixture_enum_method(self, source_name, output_name, *, plan,
                                      expected_source_sha256=None):
        """GW11 exact fixture candidate, disabled in research mode."""
        from .archive import safe_name
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .generic_family_fixture import publish_fixture
        return publish_fixture(self.ctx.input(source_name),self.ctx.output(output_name),
                               plan=plan,expected_source_sha256=expected_source_sha256)

    def integrate_disposable_forward_format(self, source_name, output_name, *,
                                            plan, expected_plan_sha256,
                                            explicit_format_only_opt_in=False):
        """One exact-pinned, non-admitted ORIGINAL format-only forward candidate.

        This does not grant original-producer writing permission or IDA/DIA
        acceptance.  All producer and record pins are supplied by the task.
        """
        if self.ctx.mode != 'integrate':
            raise WorkbenchError('Format-only PDB candidate requires integrate mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Disposable forward output must be .pdb')
        from .disposable_forward_format import publish_format_only
        return publish_format_only(self.ctx.input(source_name), self.ctx.output(output_name),
                      plan=plan, expected_plan_sha256=expected_plan_sha256,
                      explicit_format_only_opt_in=explicit_format_only_opt_in)

    def inspect_complete_to_forward_plan(self, name, **options):
        """Read-only exact-type forward impact through the canonical task runner."""
        with self.open(name) as p:
            return p.inspect_complete_to_forward_plan(**options)

    def inspect_cross_stream_type_dependencies(self, name, **options):
        """Read-only physical cross-stream TypeIndex inventory of a task PDB."""
        with self.open(name) as p:
            return p.inspect_cross_stream_type_dependencies(**options)

    def inspect_scoped_cross_stream_dependencies(self, name, **options):
        """Read-only source-pinned selection of type/module/global physical slots."""
        with self.open(name) as p:
            return p.inspect_scoped_cross_stream_dependencies(**options)

    def inspect_cross_stream_dependency_witness(self, name, **options):
        """Read-only exact source TI witness in the canonical archive runner."""
        with self.open(name) as p:
            return p.inspect_cross_stream_dependency_witness(**options)

    def validate_reference_graph(self, name, snapshot, *, require_complete=False):
        """Source-byte-backed graph validation in research or integration mode."""
        with self.open(name) as p:
            return p.validate_reference_graph(snapshot, require_complete=require_complete)

    def plan_reference_change(self, name, snapshot, changes, **options):
        """Fail-closed graph-only change impact against verified input PDB."""
        with self.open(name) as p:
            return p.plan_reference_change(snapshot, changes, **options)

    def check_reference_transaction(self, name, snapshot, changes, **options):
        """Fail-closed pre-serialization diagnostic against immutable task PDB."""
        with self.open(name) as p:
            return p.check_reference_transaction(snapshot, changes, **options)

    def inspect_resource_envelope(self, name, **options):
        """Inspect archived PDB size budgets before opening any type streams."""
        from .resource_envelope import inspect_source
        path = self.ctx.input(name)
        return inspect_source(path, **options)

    def integrated_candidate_capabilities(self, operation=None):
        """Pass 6b fixed descriptive matrix; no PDB admission or file writes."""
        from .capability_matrix import integrated_capabilities
        return integrated_capabilities(operation)

    def inspect_candidate_producer(self, name, **limits):
        """Read actual input producer bytes, never authorizes edit eligibility."""
        with self.open(name) as p:
            return p.inspect_candidate_producer(**limits)

    def integrate_tpi_append(self, source_name, output_name, *, name, size, fields,
                             expected_source_sha256=None):
        """Pass 5a: gated output PDB; verified archive source, no source overwrite."""
        from .candidate_transaction import publish_single_structure
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        # Register output only after the name is validated; failed tasks are discarded.
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated TPI candidate must be emitted as a .pdb')
        return publish_single_structure(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256, name=name,size=size,fields=fields)

    def integrate_forward_completion(self, source_name, output_name, *, name,
                                     type_index, size, fields, expected_source_sha256=None):
        """Pass 5b: archived source SHA-pinned forward completion candidate."""
        from .forward_transaction import publish_forward_completion
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated forward candidate must be emitted as a .pdb')
        return publish_forward_completion(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,name=name,
            type_index=type_index,size=size,fields=fields)

    def integrate_enum_forward_completion(self, source_name, output_name, *, name,
                                         type_index, enumerators, underlying, evidence,
                                         expected_source_sha256=None):
        """Pass 5c: pinned, archive-scoped, verified enum-forward candidate PDB."""
        from .enum_transaction import publish_enum_forward_completion
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated enum-forward candidate must be .pdb')
        return publish_enum_forward_completion(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            name=name,type_index=type_index,enumerators=enumerators,
            underlying=underlying,evidence=evidence)

    def compare_candidate_tpi_append(self, source_name, candidate_name, **options):
        """Read-only candidate differential over two verified input ZIP members."""
        from .candidate_differential import compare_tpi_append
        return compare_tpi_append(self.ctx.input(source_name),
                                  self.ctx.input(candidate_name), **options)

    def compare_candidate_forward_completion(self, source_name, candidate_name, *, type_index, **options):
        """Immutable input members, same-index UDT-forward candidate differential."""
        from .candidate_differential import compare_forward_completion
        return compare_forward_completion(self.ctx.input(source_name),self.ctx.input(candidate_name),
                                          type_index=type_index, **options)

    def compare_candidate_procedure_association(self, source_name, candidate_name, *,
                                                name, section, offset, module_index,
                                                type_index, length, **options):
        """Immutable input members, one public/module-procedure differential."""
        from .candidate_differential import compare_procedure_association
        return compare_procedure_association(self.ctx.input(source_name),self.ctx.input(candidate_name),
                 name=name,section=section,offset=offset,module_index=module_index,
                 type_index=type_index,length=length, **options)

    def compare_candidate_enum_forward_completion(self, source_name, candidate_name, *,
                                                  type_index, enumerators, **options):
        """Read-only enum completion verification of two immutable input members."""
        from .candidate_operation_extra import compare_enum_forward_completion
        return compare_enum_forward_completion(self.ctx.input(source_name),
                  self.ctx.input(candidate_name),type_index=type_index,
                  enumerators=enumerators,**options)

    def integrate_direct_procedure_type_patch(self, source_name, output_name, *,
                                              name, section, offset, return_type,
                                              parameters=(), evidence=(),
                                              expected_source_sha256=None):
        """Pass 5d: verified source-archive primitive signature candidate."""
        from .direct_procedure_transaction import publish_direct_procedure_type_patch
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated direct-procedure candidate must be .pdb')
        return publish_direct_procedure_type_patch(
            self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,name=name,
            section=section,offset=offset,return_type=return_type,
            parameters=parameters,evidence=evidence)

    def compare_candidate_direct_procedure_type_patch(self, source_name, candidate_name, *,
                                                      name, section, offset, type_index, **options):
        """Read-only exact procedure-type slot differential of archived PDBs."""
        from .candidate_operation_extra import compare_direct_procedure_type_patch
        return compare_direct_procedure_type_patch(self.ctx.input(source_name),
                 self.ctx.input(candidate_name),name=name,section=section,
                 offset=offset,type_index=type_index,**options)

    def integrate_procedure_batch_association(self, source_name, output_name, *,
                                              associations, return_type, parameters=(),
                                              signature_evidence=(), expected_source_sha256=None):
        """Pass 5e: archive-pinned canonical batch publication; research mode held."""
        from .batch_transaction import publish_procedure_batch_association
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated batch candidate must be .pdb')
        return publish_procedure_batch_association(
            self.ctx.input(source_name), self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,
            associations=associations, return_type=return_type,
            parameters=parameters, signature_evidence=signature_evidence)

    def integrate_heterogeneous_member_batch(self, source_name, output_name, *,
                                             associations, expected_source_sha256=None):
        """V5-03: source-pinned heterogeneous member candidate, never in research mode."""
        from .heterogeneous_member_batch import publish
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Integrated member candidate must be .pdb')
        return publish(self.ctx.input(source_name),self.ctx.output(output_name),
                       expected_source_sha256=expected_source_sha256,
                       associations=associations)

    def compare_candidate_heterogeneous_member_batch(self, source_name, candidate_name,
                                                      *, associations):
        """Independent saved-PDB method and symbol-stream differential."""
        from .heterogeneous_member_differential import compare
        candidate=(self.ctx.input(candidate_name) if self.ctx.files.exists(candidate_name)
                   else self.ctx.output(candidate_name))
        return compare(self.ctx.input(source_name),candidate,
                       associations=associations)

    def compare_candidate_procedure_batch_association(self, source_name, candidate_name, *,
                                                      associations, **options):
        """Read-only canonical multi-procedure candidate differential."""
        from .candidate_operation_extra import compare_procedure_batch_association
        return compare_procedure_batch_association(self.ctx.input(source_name),
                 self.ctx.input(candidate_name),associations=associations,**options)

    def integrate_producer_module_slot_batch(self, source_name, output_name, *,
                                             associations, return_type, parameters=(),
                                             signature_evidence=(),expected_source_sha256=None):
        """Archive-pinned experimental multi-slot candidate; research mode held."""
        from .producer_module_batch import publish
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Module batch candidate must be .pdb')
        return publish(self.ctx.input(source_name),self.ctx.output(output_name),
                       expected_source_sha256=expected_source_sha256,
                       associations=associations,return_type=return_type,
                       parameters=parameters,signature_evidence=signature_evidence)

    def compare_candidate_producer_module_slot_batch(self, source_name, candidate_name,
                                                     *, associations, type_index, **limits):
        """Read-only comparison of two archived PDBs, no writer required."""
        from .producer_module_batch_differential import compare
        return compare(self.ctx.input(source_name),self.ctx.input(candidate_name),
                       associations=associations,type_index=type_index,**limits)

    def integrate_producer_module_type_slot(self, source_name, output_name, *,
                                            name, section, offset, return_type,
                                            parameters=(), evidence=(),
                                            expected_source_sha256=None):
        """Pass 5f: archive-pinned producer-preserving slot publication."""
        from .producer_module_transaction import publish_producer_module_type_slot
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Producer module candidate must be .pdb')
        return publish_producer_module_type_slot(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            name=name,section=section,offset=offset,return_type=return_type,
            parameters=parameters,evidence=evidence)

    def compare_candidate_producer_module_type_slot(self, source_name, candidate_name,
                                                     *, name, section, offset, type_index,
                                                     **options):
        """Read-only producer-module candidate comparison of two input members."""
        from .producer_module_differential import compare_producer_module_type_slot
        return compare_producer_module_type_slot(self.ctx.input(source_name),
            self.ctx.input(candidate_name),name=name,section=section,
            offset=offset,type_index=type_index,**options)

    def integrate_pointer_referent_retarget(self,source_name,output_name,*,
                                          pointer_index,old_target_index,
                                          new_target_index,evidence=(),
                                          expected_source_sha256=None):
        """Archive-scoped, SHA-pinned Pass 5g-b candidate emission."""
        from .pointer_retarget_transaction import publish_pointer_retarget
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Pointer candidate must be .pdb')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_pointer_retarget(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            pointer_index=pointer_index,old_target_index=old_target_index,
            new_target_index=new_target_index,evidence=evidence)

    def compare_candidate_pointer_referent_retarget(self,source_name,candidate_name,*,
                                                    pointer_index,old_target_index,
                                                    new_target_index,**options):
        """Read-only original and candidate archive member differential."""
        from .pointer_retarget_differential import compare_pointer_retarget
        return compare_pointer_retarget(self.ctx.input(source_name),
            self.ctx.input(candidate_name),pointer_index=pointer_index,
            old_target_index=old_target_index,new_target_index=new_target_index,**options)

    def inspect_candidate_producer_partial(self, name, **limits):
        """Read-only per-component producer diagnostics; no candidate admission."""
        with self.open(name) as p:
            return p.inspect_candidate_producer_partial(**limits)

    def inspect_producer_global_index(self, name, **options):
        """Read-only GSI source verification against an archived PDB."""
        with self.open(name) as p:
            return p.inspect_producer_global_index(**options)

    def inspect_producer_compatibility(self, name, **options):
        """Read-only compiler GSI, type-index and module-line inventory."""
        with self.open(name) as p:
            return p.inspect_producer_compatibility(**options)

    def edit(self,name):
        if self.ctx.mode=='research':raise WorkbenchError('PDB editing is disabled in research mode')
        path=Path(name)
        if not path.is_absolute():path=self.ctx.input(name)
        return pdb_module.edit(path)

    def assess_namespace_replacement(self, source_name, graph_name, mapping, *, evidence):
        """Read-only complete-slot replacement preflight for archived PDB + TPI."""
        return pdb_module.assess_namespace_replacement(
            self.ctx.input(source_name),self.ctx.input(graph_name),mapping,evidence=evidence)

    def replace_type_namespace(self, source_name, graph_name, mapping, output_name, *, evidence):
        """Write a disposable PDB to the task output archive; never mutate inputs."""
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        return pdb_module.replace_type_namespace(
            self.ctx.input(source_name),self.ctx.input(graph_name),mapping,
            self.ctx.output(output_name),evidence=evidence)

    def integrate_member_type_retarget(self,source_name,output_name,*,fieldlist_index,
                member_type_byte_offset,old_type_index,new_type_index,evidence=(),
                expected_source_sha256=None):
        """EXPERIMENTAL bounded same-index member-type candidate."""
        from .member_type_transaction import publish_member_type_retarget
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Member candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_member_type_retarget(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,fieldlist_index=fieldlist_index,
            member_type_byte_offset=member_type_byte_offset,old_type_index=old_type_index,
            new_type_index=new_type_index,evidence=evidence)

    def compare_candidate_member_type_retarget(self,source_name,candidate_name,*,
                    fieldlist_index,member_type_byte_offset,old_type_index,new_type_index,**options):
        from .member_type_differential import compare_member_type_retarget
        return compare_member_type_retarget(self.ctx.input(source_name),self.ctx.input(candidate_name),
            fieldlist_index=fieldlist_index,member_type_byte_offset=member_type_byte_offset,
            old_type_index=old_type_index,new_type_index=new_type_index,**options)

    def integrate_complete_udt_correction(self, source_name, output_name, *,
                                          type_index, name, corrections, evidence,
                                          expected_source_sha256=None):
        """Candidate-only scalar correction of an existing complete UDT."""
        from .complete_udt_correction import publish_complete_udt_correction
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Complete UDT candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_complete_udt_correction(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            type_index=type_index,name=name,corrections=corrections,evidence=evidence)

    def integrate_udt_member_rename(self, source_name, output_name, *,
                                    type_index, name, renames, evidence,
                                    expected_source_sha256=None):
        """EXPERIMENTAL source-pinned variable-length complete UDT member rename."""
        from .udt_member_rename import publish_udt_member_rename
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT member rename candidate requires .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_member_rename(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            type_index=type_index,name=name,renames=renames,evidence=evidence)

    def inspect_udt_resize_impact(self, source_name, *, type_index, name, **limits):
        """Read-only, bounded observed inbound TPI dependency audit."""
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_resize_impact(type_index=type_index,
                                                       name=name,**limits)

    def inspect_udt_resize_dependency_paths(self, source_name, *, type_index, name, **limits):
        """EXPERIMENTAL read-only observed TPI pointer/value dependency routes."""
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_resize_dependency_paths(type_index=type_index,
                                                                 name=name,**limits)

    def inspect_udt_forward_mapping(self, source_name, *, forward_index, complete_index):
        """Read-only exact forward/complete type identity; never write approval."""
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_forward_mapping(forward_index=forward_index,
                                                        complete_index=complete_index)

    def integrate_udt_byvalue_growth(self, source_name, output_name, *,
                                    child_index, child_name, parent_index, parent_name,
                                    new_field, evidence, expected_source_sha256=None,
                                    child_forward_index=None):
        """EXPERIMENTAL source-pinned two-owner by-value disposable candidate."""
        from .udt_byvalue_growth import publish_udt_byvalue_growth
        if self.ctx.mode == 'research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT by-value candidate requires .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_byvalue_growth(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            child_index=child_index,child_name=child_name,
            parent_index=parent_index,parent_name=parent_name,
            new_field=new_field,evidence=evidence,
            child_forward_index=child_forward_index)

    def inspect_udt_byvalue_fanout(self, source_name, *, child_index, child_name, parents):
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_byvalue_fanout(child_index=child_index,
                child_name=child_name,parents=parents)

    def integrate_udt_byvalue_fanout(self, source_name, output_name, *,
                                     child_index, child_name, parents, new_field,
                                     evidence, expected_source_sha256=None):
        from .udt_byvalue_fanout import publish_udt_byvalue_fanout
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT by-value fanout requires .pdb destination')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_byvalue_fanout(self.ctx.input(source_name),
                self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
                child_index=child_index,child_name=child_name,parents=parents,
                new_field=new_field,evidence=evidence)

    def inspect_udt_byvalue_chain(self, source_name, *, child_index, child_name,
                                   parent_index, parent_name, grandparent_index, grandparent_name):
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_byvalue_chain(child_index=child_index,child_name=child_name,
                parent_index=parent_index,parent_name=parent_name,
                grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def integrate_udt_byvalue_chain(self, source_name, output_name, *,
                                    child_index, child_name, parent_index, parent_name,
                                    grandparent_index, grandparent_name, new_field, evidence,
                                    expected_source_sha256=None):
        from .udt_byvalue_chain import publish_udt_byvalue_chain
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT by-value chain requires .pdb destination')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_byvalue_chain(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,child_index=child_index,
            child_name=child_name,parent_index=parent_index,parent_name=parent_name,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name,
            new_field=new_field,evidence=evidence)

    def inspect_udt_dependency_dag(self, source_name, *, profile, child_index,
                                   child_name, parents, new_field,
                                   chain_parent_index=None, grandparent_index=None,
                                   grandparent_name=None, expected_source_sha256=None):
        """Read-only source-pinned bounded owner dependency plan."""
        from .pdb import PDB
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_dependency_dag(
                expected_source_sha256=expected_source_sha256,profile=profile,
                child_index=child_index,child_name=child_name,parents=parents,
                new_field=new_field,chain_parent_index=chain_parent_index,
                grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def coordinate_udt_dependency_dag_candidate(self, source_name, output_name, *,
                profile, child_index, child_name, parents, new_field, evidence,
                chain_parent_index=None, grandparent_index=None, grandparent_name=None,
                expected_source_sha256=None):
        """EXPERIMENTAL profile-preserving by-value disposable candidate."""
        if self.ctx.mode == 'research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Dependency DAG candidate requires .pdb destination')
        if expected_source_sha256 is None:
            expected_source_sha256 = self.ctx._archive.hashes[source_name]
        from .udt_dependency_adapter import coordinate_udt_dependency_dag_candidate
        return coordinate_udt_dependency_dag_candidate(self.ctx.input(source_name),
                self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
                profile=profile, child_index=child_index, child_name=child_name,
                parents=parents, new_field=new_field,evidence=evidence,
                chain_parent_index=chain_parent_index,
                grandparent_index=grandparent_index, grandparent_name=grandparent_name)

    def inspect_udt_byvalue_branch_chain(self, source_name, *, child_index, child_name,
                                         parents, chain_parent_index, grandparent_index, grandparent_name):
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as original:
            return original.inspect_udt_byvalue_branch_chain(child_index=child_index,
                child_name=child_name,parents=parents,chain_parent_index=chain_parent_index,
                grandparent_index=grandparent_index,grandparent_name=grandparent_name)

    def integrate_udt_byvalue_branch_chain(self, source_name, output_name, *,
                                           child_index, child_name, parents, chain_parent_index,
                                           grandparent_index, grandparent_name, new_field,
                                           evidence, expected_source_sha256=None):
        from .udt_byvalue_branch_chain import publish_udt_byvalue_branch_chain
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT branch-chain requires .pdb destination')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_byvalue_branch_chain(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,child_index=child_index,
            child_name=child_name,parents=parents,chain_parent_index=chain_parent_index,
            grandparent_index=grandparent_index,grandparent_name=grandparent_name,
            new_field=new_field,evidence=evidence)

    def integrate_udt_tail_growth(self, source_name, output_name, *,
                                  type_index, name, new_field, evidence,
                                  expected_source_sha256=None, allow_observed_pointer_only=False):
        """EXPERIMENTAL candidate-only leaf UDT scalar tail/size extension."""
        from .udt_tail_growth import publish_udt_tail_growth
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT size candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_tail_growth(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,type_index=type_index,
            name=name,new_field=new_field,evidence=evidence,
            allow_observed_pointer_only=allow_observed_pointer_only)

    def integrate_udt_member_split(self, source_name, output_name, *,
                                   type_index, name, split, evidence,
                                   expected_source_sha256=None):
        """EXPERIMENTAL same-index member-count change, candidate only."""
        from .udt_member_split import publish_udt_member_split
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('UDT member split candidate requires .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_udt_member_split(self.ctx.input(source_name),
            self.ctx.output(output_name),expected_source_sha256=expected_source_sha256,
            type_index=type_index,name=name,split=split,evidence=evidence)

    def integrate_typed_vmt_batch(self,source_name,output_name,*,tables,
                                  expected_source_sha256=None):
        """Experimental complete typed VMT candidate, not an ABI or IDA certificate."""
        from .typed_vmt_transaction import publish_typed_vmt_batch
        from .archive import safe_name
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Typed VMT candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_typed_vmt_batch(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,tables=tables)

    def integrate_tpi_typed_append(self,source_name,output_name,*,name,size,fields,
                                   evidence,expected_source_sha256=None):
        """EXPERIMENTAL original-complete-UDT-typed candidate; keeps primitive API unchanged."""
        from .typed_source_transaction import publish_typed_source_append
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Typed TPI candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_typed_source_append(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,name=name,size=size,
            fields=fields,evidence=evidence)

    def integrate_dependency_batch(self,source_name,output_name,*,structures,enums=(),
                                   expected_source_sha256=None,allow_transitive_source_udts=False,
                                   source_forward_mappings=None,source_layout_witnesses=None,
                                   allow_source_tail_padding=False):
        """EXPERIMENTAL source-pinned dependent UDT batch; no research-mode writing."""
        from .batch_type_transaction import publish_dependency_batch
        if self.ctx.mode=='research':
            raise WorkbenchError('PDB editing is disabled in research mode')
        from .archive import safe_name
        safe_name(output_name)
        if not output_name.lower().endswith('.pdb'):
            raise WorkbenchError('Type candidate must have .pdb extension')
        if expected_source_sha256 is None:
            expected_source_sha256=self.ctx._archive.hashes[source_name]
        return publish_dependency_batch(self.ctx.input(source_name),self.ctx.output(output_name),
            expected_source_sha256=expected_source_sha256,structures=structures,enums=enums,
            allow_transitive_source_udts=allow_transitive_source_udts,
            source_forward_mappings=source_forward_mappings,source_layout_witnesses=source_layout_witnesses,
            allow_source_tail_padding=allow_source_tail_padding)

    def inspect_source_udt_closure(self,source_name,index,*,forward_mappings=None,
                                  layout_witnesses=None,allow_tail_padding=False,max_depth=8,max_nodes=64):
        from .pdb import PDB
        with PDB(self.ctx.input(source_name)) as obj:
            return obj.inspect_source_udt_closure(index,forward_mappings=forward_mappings,
                layout_witnesses=layout_witnesses,allow_tail_padding=allow_tail_padding,
                max_depth=max_depth,max_nodes=max_nodes)

    def compare_candidate_dependency_batch(self,source_name,candidate_name,*,
                    structures,expected_indices,expected_pointers,enums=(),expected_enums=None,expected_source_udts=None,
                    allow_transitive_source_udts=False,source_forward_mappings=None,
                    source_layout_witnesses=None,allow_source_tail_padding=False):
        from .batch_type_differential import compare_dependency_batch
        return compare_dependency_batch(self.ctx.input(source_name),self.ctx.input(candidate_name),
            structures=structures,expected_indices=expected_indices,
            expected_pointers=expected_pointers,enums=enums,expected_enums=expected_enums,
            expected_source_udts=expected_source_udts,
            allow_transitive_source_udts=allow_transitive_source_udts,
            source_forward_mappings=source_forward_mappings,source_layout_witnesses=source_layout_witnesses,
            allow_source_tail_padding=allow_source_tail_padding)


class PEService:
    """Read-only PE operations scoped to names in the verified input archive."""
    def __init__(self, ctx):
        self.ctx = ctx

    def open(self, name):
        from .pe import PE
        return PE(self.ctx.input(name))

    def validate_aslr_addresses(self, pe_name, pdb_name, **options):
        """Read-only simulated load-base arithmetic for a matching PE/PDB pair."""
        from .aslr import validate
        return validate(self.ctx.input(pe_name), self.ctx.input(pdb_name), **options)

    def compare_images(self, left_name, right_name, **options):
        from .pe import compare_images
        return compare_images(self.ctx.input(left_name),
                              self.ctx.input(right_name), **options)

    def audit_allowed_changes(self, original_name, candidate_name, **options):
        """Read-only, whole-physical-file, source-pinned PE allowlist audit."""
        from .pe import audit_allowed_changes
        return audit_allowed_changes(self.ctx.input(original_name),
                                     self.ctx.input(candidate_name), **options)

    def audit_reserved_ranges(self, source_name, **options):
        """Source-pinned named PE file and separately declared RAM reservations."""
        from .pe import audit_reserved_ranges
        return audit_reserved_ranges(self.ctx.input(source_name), **options)


class DatabaseService:
    def __init__(self,ctx):self.ctx=ctx

    def open(self,name,read_only=True):
        if not read_only:raise WorkbenchError('Research databases are read-only; writing is not implemented')
        return database_module.open(self.ctx.input(name), read_only=True, cache=self.ctx.cache,
                                    source_hash=self.ctx._archive.hashes[name])

class JournalService:
    def __init__(self,ctx):self.ctx=ctx

    def open(self,name='research/journal.sqlite',**kwargs):
        from .journal import Journal
        return Journal(self.ctx.output(name),source_sha256=self.ctx._archive_hash(),**kwargs)

class Context:
    def __init__(self,archive,stage,outputs,cache,mode='standard'):
        if mode not in ('standard','research','integrate'):raise WorkbenchError('Invalid task mode')
        self.mode=mode
        self._archive=archive
        self.files=Files(archive,stage)
        self.data=self.files
        self.emit=Emitter(outputs)
        self.report=Report()
        self.progress=Progress()
        self.cache=Cache(cache,self._archive_hash())
        self.pdb=PDBService(self)
        self.elf=ELFService(self)
        self.pe=PEService(self)
        self.db=DatabaseService(self)
        self.journal=JournalService(self)
        self.source_manifest=self._archive.manifest
        self.source_manifest_path=self._archive.manifest_path

    def inspect_cooked_blueprint_calls(self, uasset_name, uexp_name, *,
                                       engine_profile='UE4.18.1', target_function_names=(),
                                       max_exports=4096, max_script_bytes=8_000_000,
                                       expected_uasset_sha256=None, expected_uexp_sha256=None):
        """Reserved compatibility entry point; unavailable in the public edition."""
        raise WorkbenchError('PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE')

    def set_mode(self,mode):
        """Select a task guard inside main(ctx), not at the command line.

        Call before editing or emitting outputs. This is an integrity guard,
        not a sandbox for task Python.
        """
        if mode not in ('standard','research','integrate'):
            raise WorkbenchError('Invalid task mode')
        self.mode=mode

    def _archive_hash(self):
        from .util import file_sha256
        return file_sha256(self._archive.path)

    def input(self,name):return self.files.extract(name)

    def output(self,name):return self.emit.path(name)

    def require_source(self, **fields):
        """Assert exact top-level source-manifest values supplied by the task."""
        if self.source_manifest is None:
            raise WorkbenchError('Input ZIP has no validated source manifest')
        for name, expected in fields.items():
            actual = self.source_manifest.get(name)
            if actual != expected:
                raise WorkbenchError('Source identity mismatch for %s: expected %r, got %r' % (name,expected,actual))
        return True

    def require_file(self,name,sha256=None,size=None):
        """Assert a named source member's SHA-256 and/or size from verified ZIP bytes."""
        if not self.files.exists(name):raise WorkbenchError('Required input file is missing: '+name)
        if sha256 is not None and self._archive.hashes[name].lower()!=sha256.lower():
            raise WorkbenchError('Input file SHA-256 mismatch: '+name)
        if size is not None and self._archive.entries[name].file_size!=size:
            raise WorkbenchError('Input file size mismatch: '+name)
        return True
