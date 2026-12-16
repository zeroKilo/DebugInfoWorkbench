# Runnable API examples

[API categories](INDEX.md) · [Global A–Z index](A-Z.md)

## Run the examples

From the repository root, using Python 3.10 or later:

```bash
python examples/api_reference_basics.py
python examples/api_reference_formats.py
python examples/api_reference_type_inspection.py
python examples/api_reference_type_construction.py
python examples/api_reference_pdb_inspection.py
python examples/api_reference_pdb_builder.py
python examples/api_reference_pdb_editor.py
python examples/api_reference_pdb_diagnostics.py
python examples/api_reference_pdb_planning.py
python examples/api_reference_pdb_completion.py
python examples/api_reference_pdb_specialized.py
python examples/api_reference_pdb_resize.py
python examples/api_reference_pdb_associations.py
python examples/api_reference_pdb_fixtures.py
python examples/api_reference_pdb_final.py
python examples/api_reference_database.py
python examples/api_reference_journal_validation.py
```

The [example program](../../examples/api_reference_basics.py) creates a temporary input ZIP from the bundled PE/PDB pair and small text/JSON/TSV inputs. It demonstrates the task services and direct PE readers, including output files and an actual task runner invocation. The fixture executable is never run. Temporary files are cleaned up. The example uses explicit assertions so a changed return contract is visible immediately. The regression also executes all 71 literal Markdown fragments in the task-service and PE categories, including the intentional unavailable-interface rejection. Empty import/relocation tables and identical-file audits are deliberate controls; existing regression fixtures exercise additional nonempty and negative cases.

Individual code fragments in each category use the variables established by the example program (`ctx`, `archive`, `image`, `exe`, `pdb`, `pin`, `root`, etc.). They are not independent scripts; some require setup or an open archive. See the [API reference](INDEX.md) for precise import paths and the source. The unavailable compatibility operation always raises and is not a supported workflow.

The [format and utility example](../../examples/api_reference_formats.py) builds two temporary detached ELF/DWARF companions, reads a physical DIE graph and its type/program projections, inspects native CodeView records and demonstrates the strict public-name guard. Some record shapes absent from the bundled PDB are tested using clearly labeled synthetic controls. The 73 fragments in the ELF/DWARF, CodeView and Utilities categories use this script’s imports and live variables; the regression suite executes each fragment separately.

The [type inspection example](../../examples/api_reference_type_inspection.py) uses a native PDB to examine type indices, layouts and enum records. It also demonstrates dependency analysis and explicitly synthetic graph-planning objects. All 51 inspection/planning fragments execute in the shared setup. A valid graph preflight never authorizes native emission.

The [type construction example](../../examples/api_reference_type_construction.py) stages an append to a disposable candidate PDB. All 31 editor fragments execute in its shared setup, including intentional negative controls for held repairs and associations. These examples do not assert source facts about the compiler fixture. The input PDB is hash-checked before and after; raw TPI candidates are not complete PDBs.

The [PDB inspection example](../../examples/api_reference_pdb_inspection.py) executes 48 fragments covering MSF stream access, PDB identity and counts, symbol indexes, procedure references, source-pinned bounded reads and graph validation. It uses a read-only native fixture and a temporary task archive. A decorated-name mismatch is deliberately rejected by the strict association reader; sparse-offset inspection may return an explicit hold.

For automated tooling, [inventory.json](inventory.json) identifies documented API names. The public tests compare the reference directly with the source-derived inventory and verify headings, signatures, classification, source links and example syntax. The regression executes the 514 literal fragments in their respective shared setups; some are deliberate rejection controls. These checks do not prove every supported argument combination or that the descriptions are exhaustive. See the [consolidated qualification record](../schemas/QUALIFICATION.md) for independent readback limits.

The [unified generation examples](../../examples/api_reference_pdb_builder.py) execute 11 public creation/model fragments. They demonstrate incremental staging, refinement, validation, saved PDB generation and companion readback. The permanent extension tests cover neutral typed addresses, bounded ABI assertions and x86 output with pinned PE32 fixtures. The historical generators have been removed from the runtime; use the unified model for new PDBs and the [offline migration guide](../schemas/PDB_MIGRATION.md) for old metadata. The [generation tutorial](../tutorials/PDB_GENERATION.md) runs the same standalone task for the two pinned architectures.

The [PDB diagnostics example](../../examples/api_reference_pdb_diagnostics.py) executes 35 fragments covering strict and partial producer inspection, source budgets, physical cross-stream references and planning holds. The bundled fixture demonstrates successful GSI/PSI verification and a unique observed module convention. The scalar-only resize audit and bounded transitive closure intentionally reject its non-scalar members; a stale record digest is also rejected. No candidate is written.

The [PDB planning and append example](../../examples/api_reference_pdb_planning.py) executes 20 fragments demonstrating digest-pinned generic planning, observed graph impact and prerequisites, and narrow append-only transactions. Synthetic declarations are applied only to temporary candidates. The original fixture remains unchanged.

The [PDB completion and dependency example](../../examples/api_reference_pdb_completion.py) executes 12 fragments, using synthetic forwards and mutually pointing UDTs. Wrong enum values, stale source pins and incorrect index maps are negative controls. Original inputs remain unchanged.

The [specialized transaction example](../../examples/api_reference_pdb_specialized.py) executes 14 API fragments, comparing four independently edited copies of one synthetic staged PDB. It tests stale source pins, wrong member offsets, same-length renaming and unsupported retargets. No fixture executable is run.

The [bounded resize example](../../examples/api_reference_pdb_resize.py) executes 28 direct/task API fragments on synthetic declarations. It validates separate leaf, split, fanout, chain and branch-chain candidates and all four delegated DAG profiles. The original fixture remains unchanged.

The [procedure and symbol association example](../../examples/api_reference_pdb_associations.py) executes 26 API fragments across six writer families and a single-association comparator. The four compiler-derived source/candidate pairs passed LLVM 19.1.7 full readback; the legacy hand-built canonical source and its candidates fail external readback and serve only as internal contract controls. All edits are temporary.

The [fixture and plan examples](../../examples/api_reference_pdb_fixtures.py) exercise the remaining read-only plan and fixture admission controls. Retired GW08, GW09, GW10 and GW12 transactions are preserved under [developer verification tooling](../../dev/pdb_edit_verification/README.md), not a public writer.

The [final PDB examples](../../examples/api_reference_pdb_final.py) cover raw MSF streaming and typed x64 VMT tables. All six remaining PDB entries are documented.

The [database and research example](../../examples/api_reference_database.py) executes all 31 fragments over a disposable SQLite catalog, including source-pinned cache reuse and evidence-aware dependency reevaluation. It never writes to the database through the Workbench reader.

The [journal and validation example](../../examples/api_reference_journal_validation.py) executes the final 20 fragments, including buffered output, rollback, sparse tracking, candidate checks and evidence-neutral audit reports. The legacy canonical procedure controls remain internally tested but not LLVM-qualified. The historical documentation coverage is preserved in the accepted baseline; the active inventory above is authoritative for this package.


The [canonical existing-PDB examples](../../examples/api_reference_pdb_editor.py) exercise all eight public edit entrypoints and model methods. For the actual task-runner lifecycle, see [the existing-PDB contract](../schemas/PDB_EDIT_DRAFT.md) and [the edit task](../../examples/unified_pdb_edit_task.py).
