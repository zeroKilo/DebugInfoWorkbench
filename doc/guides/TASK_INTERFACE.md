# Unified task runner

The command line exposes **one** operation:

```bash
python workbench.py input.zip task.py output.zip
```

The ordinary `-h` / `--help` text is the only optional CLI help facility. There are **no task flags or alternate Workbench commands**: no `run`, `bundle`, `validate`, `inspect`, `inspect-pe`, `compare-pe`, `audit-seed`, `--mode`, `--cache`, or `--workspace` CLI parameters. These interfaces were present in earlier releases and are no longer supported. Automation relying on them must migrate to a trusted Python task script (see below).

All domain functionality stays in importable Python modules and the `main(ctx)` task, so PE/PDB/mixed operations can be combined without adding command-line switches. No source ZIP/PDB/PE is overwritten by a normal result. Task Python is **trusted code**, not a sandbox.

## Archive preparation and validation

Use the Python library `workbench.archive` for packaging outside of the three-argument runner:

```python
from workbench.archive import bundle, Archive
bundle('input.zip', ['left.exe', 'right.exe'])
with Archive('input.zip') as source:
    print(source.names(), source.manifest_path)
```

The runner checks input archive CRC, filename integrity, and supported root manifest SHA-256/size automatically. Result archives include `results/manifest.json`; open them through `Archive` for verification.

## Task modes

`standard` is the default. For optional *workflow guards*, select a mode in the script, before editing or writing outputs:

```python
def main(ctx):
    ctx.set_mode('research')  # or 'integrate', or leave standard
    # research mode permits canonical edit staging but rejects save and low-level edit_types()
```

This replaces the former CLI `--mode` switch. Research/integration modes are not a sandbox. Programmatic `workbench.runner.run(...)` retains optional `workspace`, `cache`, and `mode` keyword parameters for Python-only use; none are CLI flags. Task scripts can also use `ctx.cache` without a command-line cache path.

## PE comparison and inventory

Place `left.exe` and `right.exe` in input ZIP, then write:

```python
def main(ctx):
    left=ctx.pe.open('left.exe')
    ctx.emit.json('findings/left_directories.json',left.directory_inventory())
    ctx.emit.json('findings/left_relocations.json',list(left.iter_base_relocations(max_entries=1000000)))
    result=ctx.pe.compare_images('left.exe','right.exe',start_rva=0x1000,size=0x20000,
        normalize_relocations=True,max_relocation_entries=1000000,
        max_relocation_blocks=100000,chunk_size=65536,max_regions=300)
    ctx.emit.json('findings/compare.json',result)
```

Do not treat base-relative pointer-looking differences without validated relocation metadata as proven relocation matches. For very large relocation inventories, stream records to NDJSON or SQLite instead of calling `list(...)`.

## Fresh PDB generation

Use [the unified creation API](pdb/UNIFIED_CREATION.md) to build a new native PDB without an existing debug file. The same task works for bounded x86 and x64 sources. See the [generation tutorial](../tutorials/PDB_GENERATION.md) for exact input archive names and the [metadata reference](../schemas/PDB_METADATA.md) for accepted rows. `validate()` is read-only and `save()` produces a new registered `.pdb` output; research mode cannot save. Existing-PDB inspection and transactions below are separate APIs.

## PDB inspection and release-gate audit

```python
from workbench import seed_audit

def main(ctx):
    with ctx.pdb.open('source.pdb') as p:
        ctx.emit.json('findings/pdb.json',p.info())
    report=seed_audit.audit_seed_candidate(
        ctx.input('source.pdb'),ctx.input('candidate.pdb'),
        evidence_manifest=ctx.input('evidence.json') if ctx.files.exists('evidence.json') else None,
        ida_types_export=ctx.input('ida.tsv') if ctx.files.exists('ida.tsv') else None)
    seed_audit.write_audit(report,ctx.output('findings/seed_gate.json'),
                          ctx.output('findings/seed_gate.md'))
```

Candidate validation is diagnostic only: no automatic seed promotion, source-backed native ABI certification or importer acceptance.

## Full indexed TPI candidate replacement

`main(ctx)` scripts can now call `ctx.pdb.assess_namespace_replacement(...)` and `ctx.pdb.replace_type_namespace(...)` using files in `input.zip`. Use `ctx.set_mode('integrate')`. Mapping and evidence live inside the task or input archive; there are **no new CLI verbs or switches**. Consult the current `workbench/pdb.py` implementation and [API reference](../API_REFERENCE.md) for the exact contract.

## Migration from previous command verbs

| Historical CLI | Replacement |
|---|---|
| `run input.zip task.py output.zip` | `input.zip task.py output.zip` |
| `bundle` | `workbench.archive.bundle(output, files)` in Python |
| `validate` | `with workbench.archive.Archive(path): ...` |
| `inspect` | `ctx.pdb.open(name)` or `workbench.pdb.open(path)` |
| `inspect-pe` | `ctx.pe.open(name)` / `workbench.pe.PE(path)` |
| `compare-pe` and all its flags | `ctx.pe.compare_images(..., **options)` |
| `audit-seed` and all its flags | `workbench.seed_audit.audit_seed_candidate(...)` |
| `--mode` | `ctx.set_mode('research'|'integrate'|'standard')` |
| `--workspace`, `--cache` | Python-only `workbench.runner.run(..., workspace=..., cache=...)` or `ctx.cache` |

## Scope

The PE hardening fixes are scoped to checked disk PE32+ AMD64 mappings and validated DIR64 metadata. Unaligned DIR64 sites are permitted if their entire eight-byte interval is file-backed and nonoverlapping; unsupported relocations and malformed ranges remain holds. The default relocation inventory remains bounded at 250,000 entries; callers can opt into a larger explicit budget. No patch authoring or executable-state certification is performed by these read-only APIs.
