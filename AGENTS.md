# AGENTS.md — DebugInfo Workbench for AI

## Purpose and scope

This repository provides a programmable Python toolkit for inspecting native binaries, reconstructing debug information from evidence, generating PDB or DWARF files, and independently validating the results. It is intended for human researchers and AI coding assistants working together. It is not a decompiler, debugger, autonomous source recovery system, or a mechanism for certifying unknown program behavior.

Use these instructions both when working on the library itself and when using it to research a separate program. Respect the user's authorization, the surrounding environment's rules, and the provenance and permitted use of inputs. Do not execute target binaries merely to inspect them.

The initial public documentation is based on **13.246.442 STABLE** (formerly PDB Workbench). Check the actual release and implementation available to you before assuming any capability. The public-facing rename does not change the existing Python imports (`workbench`) or the `workbench.py` entry point. The optional engine-specific reader is not shipped in this edition; its compatibility method explicitly raises an unavailable-component error. See [source provenance](SOURCE_PROVENANCE.md).

## Start here

1. Read [README.md](README.md) for the human-facing overview.
2. Read [the detailed AI starting guide](doc/CHATGPT_START_HERE.md), [API reference](doc/API_REFERENCE.md), and [unified task interface](doc/UNIFIED_TASK_INTERFACE.md).
3. Check [the documentation index](doc/INDEX.md), [snapshot notes](doc/CHANGELOG.md), [version history](VERSION_HISTORY.json), and relevant source and tests for the installed release. Older guide headings may describe historical releases or experimental states; they do not establish current support.
4. Identify the input format, machine architecture, producer identity where available, and requested operation. Select an explicitly qualified metadata profile or reader, not merely a similarly named API.
5. Inspect a minimal relevant example in `examples/` before writing a task. If a capability is absent or unqualified, record a hold or prepare a change request rather than inventing an API or bypassing validation.

## Running tasks

The runtime is Python 3.10+ and uses the standard library. Development tests and independent native verifiers may require additional tools. The canonical CLI has exactly three positional arguments:

```sh
python workbench.py input.zip task.py output.zip
```

Place input files and any task-specific metadata inside `input.zip`. Define `main(ctx)` in a trusted Python task. Use archive member names with context services, `ctx.input(name)` when an API requires a filesystem path, and `ctx.emit` for outputs. Do not introduce CLI verbs or switches for research operations.

For example, with `minimal.exe` and `minimal.pdb` from `tests/fixtures/minimal_pe_pdb/` at the root of `input.zip`, run:

```sh
python workbench.py input.zip examples/minimal_pe_pdb_task.py output.zip
```

A small read-only task can be written as follows:

```python
def main(ctx):
    ctx.set_mode('research')
    image = ctx.pe.open('minimal.exe')
    with ctx.pdb.open('minimal.pdb') as pdb:
        ctx.emit.json('findings/pdb.json', pdb.info())
        ctx.report.metric('public_symbols', len(pdb.publics()))
    ctx.emit.json('findings/image.json', {
        'machine': image.machine,
        'image_base': image.image_base,
        'entry_point_rva': image.entry_point_rva,
    })
```

The output ZIP includes `results/manifest.json` and a report. Verify the archive and inspect the actual findings before reporting success. `research` and `integrate` modes provide workflow guards, **not a security sandbox**. Only run trusted task scripts. Write candidates to new paths; never overwrite frozen inputs.

## Choose a supported workflow

| Goal | Starting point |
| --- | --- |
| PE/PDB inspection | `examples/minimal_pe_pdb_task.py` |
| Fresh PDB with indexed types and IDs | `examples/fresh_pdb_ipi_task.py` |
| ABI properties, scoped data and typed-address companions | `examples/fresh_combined_abi_task.py` |
| Existing PDB update | `doc/API_REFERENCE.md` and the relevant guarded integration example |
| ELF32 ARM inspection | `examples/elf_r01_inventory_task.py` |
| Detached ELF/DWARF generation | `examples/elf_reconstructed_dwarf_task.py` |
| Offline ASLR address checks | `examples/aslr_address_validation_task.py` and [ASLR guide](doc/ASLR_ADDRESS_VALIDATION.md) |

Qualified architectures in the reference release: x86/x86-64 PE/PDB and ARM32 ELF/DWARF (including Thumb). Support is operation- and profile-specific. Do not assume ELF64, ARM64, arbitrary producers, remapped PDB sections, or every debug record family are supported. A reader accepting a record does not imply the writer supports it. A typed-address companion is not a native typed-data record.

## Research and evidence rules

- **Preserve sources.** Record the release, input hashes, architecture, identity and provenance. Keep accepted baselines immutable and retain the metadata required to reproduce them. Use separate candidate outputs.
- **Inspect before inferring.** Use verified binary records, source declarations, reference compiler builds, and documented format semantics. Reference builds are evidence, not proof that the target has identical behavior or layouts.
- **Separate observations from conclusions.** Distinguish parsed facts, independently verified facts, inferred candidates, unresolved conflicts and held records. State the reason for every consequential hold. Never fabricate names, addresses, fields, sizes, linkage, owners, parameters or enum values to fill a gap.
- **Metadata first.** Accumulate source-pinned, schema-valid research metadata. Resolve dependency closure and conflicting evidence before generating a consolidated debug candidate. Avoid generating intermediate PDB/DWARF files merely to report research progress; isolated compiler fixtures and writer tests are appropriate.
- **Count honestly.** Distinguish function identities from typed functions, complete definitions from forward declarations, physical records from unique addresses, and native records from companion-only metadata. Do not count unexplained layout gaps as complete types; evidenced alignment padding is acceptable.
- **Keep address spaces explicit.** Distinguish file offsets, RVAs, VAs, section-relative offsets and architecture-specific conventions. For direct PE/PDB mappings derive runtime VA from current image base plus canonical RVA. The ASLR validator checks identity, geometry and arithmetic, not live loader behavior or OMAP layouts.
- **Respect admission rules.** Check width, layout, reference integrity, scope, source identity and supported ABI combinations. Do not weaken validators, silently replace unsupported types with integers, or promote a held record to make a target count pass.

## Validation and reporting

Validate each saved candidate, not just its input metadata. Reopen it with the Workbench and check the actual emitted records, references, section mappings and applicable source-preservation invariants. Repeat generation with identical qualified inputs and compare bytes/hashes where determinism is required.

Use independent tools for format acceptance: LLVM `llvm-pdbutil` for PDB/CodeView and LLVM `llvm-dwarfdump` and/or GNU `readelf` for ELF/DWARF, according to the relevant profile. Check diagnostic output and compare the expected records; a zero exit status alone is not proof of correct semantics. Record commands, tool versions, input/output hashes and actual results. If a verifier is unavailable, state that qualification is incomplete.

Debugger/decompiler import and display behavior (including IDA) is a separate consumer check. Do not confuse it with native format validity, target-specific evidence, or live loader verification. Report limitations separately; no parser, writer or report automatically authorizes a project's acceptance or promotion.

In handoffs, report the actual work completed, output paths, validated counts, failures/skips, evidence limitations and next steps. Never claim that a test ran, a file was created or a release was accepted when that did not occur.

## Maintaining the library

Keep `workbench/`, `workbench.py`, generic tests and API documentation project-neutral. Application-specific addresses, names, layouts, evidence databases, debugger scripts and research acceptance policies belong in external tasks or clearly identified fixtures, not core invariants.

For a change, reproduce the smallest case, use compiler-produced and negative fixtures when appropriate, preserve existing APIs and historical references, and add tests for the precise behavior. Run the included focused public regression during development. The complete historical suite remains in the private development distribution and must be run separately before claiming equivalent stable qualification:

```sh
python -m pytest tests -q
```

For a formal release, use the full private development distribution and its release tools, or an explicitly qualified replacement release process. The public snapshot manifest is an inventory of this export, not the historical stable-release manifest. Update affected documentation and version ledgers; verify clean extraction and reproducible packaging. Do not delete accepted baselines or required dependency evidence, publish private inputs, or change licensing or release status without authorization.

## Requesting a missing capability

If a research task exposes a genuine tooling limitation, consult [Workbench requests](doc/WORKBENCH_REQUESTS.md) and use the [WBCR-1 template](doc/WORKBENCH_CHANGE_REQUEST_TEMPLATE.md). Include the exact tested version, minimal reproduction, observed and expected outcomes, evidence status, proposed generic scope, and acceptance tests. Attach only the necessary, permitted fixture material. Keep unrelated project-specific work outside the request.

The goal is not to produce the largest possible debug file. The goal is to produce **useful, evidence-backed, reproducible native debug information whose validity can be independently checked**.
