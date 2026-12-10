# Python API behavior reference

Use this reference after the [first task tutorial](../../getting-started/FIRST_TASK.md). A task gets its `ctx` object from the runner; direct Python imports work with filesystem paths instead. Each documented category is alphabetical by callable name, and includes the exact signature, inputs, return contract, errors, side effects, scope and a short example. The [global A–Z signature index](../A-Z.md) includes all inventoried names, all of which now have behavior entries.

| Category | Documented entries |
| --- | ---: |
| [Cache](Cache.md) | 2 |
| [CodeView](CodeView.md) | 22 |
| [Context](Context.md) | 9 |
| [Database](Database.md) | 31 |
| [ELF / DWARF](ELF-DWARF.md) | 31 |
| [Files](Files.md) | 21 |
| [Journal](Journal.md) | 8 |
| [Output](Output.md) | 7 |
| [PDB](PDB.md) | 273 (complete PDB API inventory) |
| [PE](PE.md) | 26 |
| [Progress](Progress.md) | 3 |
| [Reports](Reports.md) | 3 |
| [Types](Types.md) | 116 |
| [Utilities](Utilities.md) | 11 |
| [Validation](Validation.md) | 12 |

## Run the examples

From the repository root, using Python 3.10 or later:

```bash
python examples/api_reference_basics.py
python examples/api_reference_formats.py
python examples/api_reference_type_inspection.py
python examples/api_reference_type_construction.py
python examples/api_reference_pdb_inspection.py
python examples/api_reference_pdb_generation.py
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

The [example program](../../../examples/api_reference_basics.py) creates a temporary input ZIP from the bundled PE/PDB pair and small text/JSON/TSV inputs. It demonstrates the task services and direct PE readers, including output files and an actual task runner invocation. The fixture executable is never run. Temporary files are cleaned up. The example uses explicit assertions so a changed return contract is visible immediately. The regression also executes all 71 literal Markdown fragments in the task-service and PE categories, including the intentional unavailable-interface rejection. Empty import/relocation tables and identical-file audits are deliberate controls; existing regression fixtures exercise additional nonempty and negative cases.

Individual code fragments in each category use the variables established by the example program (`ctx`, `archive`, `image`, `exe`, `pdb`, `pin`, `root`, etc.). They are not independent scripts; some require setup or an open archive. See the [API signature inventory](../INDEX.md) for precise import paths and the source. The unavailable compatibility operation always raises and is not a supported workflow.

The [format and utility example](../../../examples/api_reference_formats.py) builds two temporary detached ELF/DWARF companions, reads a physical DIE graph and its type/program projections, inspects native CodeView records and demonstrates the strict public-name guard. Some record shapes absent from the bundled PDB are tested using clearly labeled synthetic controls. The 64 fragments in the ELF/DWARF, CodeView and Utilities categories use this script’s imports and live variables; the regression suite executes each fragment separately.

The [type inspection example](../../../examples/api_reference_type_inspection.py) uses a native PDB to examine type indices, layouts and enum records. It also demonstrates dependency analysis and explicitly synthetic graph-planning objects. All 51 inspection/planning fragments execute in the shared setup. A valid graph preflight never authorizes native emission.

The [type construction example](../../../examples/api_reference_type_construction.py) constructs synthetic recursive types for x64 and x86, checks native pointer widths and stages an append to a disposable candidate PDB. All 65 construction/editor fragments execute in its shared setup, including intentional negative controls for held repairs and associations. These examples do not assert source facts about the compiler fixture. The input PDB is hash-checked before and after; raw TPI candidates are not complete PDBs.

The [PDB inspection example](../../../examples/api_reference_pdb_inspection.py) executes 48 fragments covering MSF stream access, PDB identity and counts, symbol indexes, procedure references, source-pinned bounded reads and graph validation. It uses a read-only native fixture and a temporary task archive. A decorated-name mismatch is deliberately rejected by the strict association reader; sparse-offset inspection may return an explicit hold.

For automated tooling, [coverage.json](coverage.json) identifies the entries with behavioral descriptions. The public tests compare it with the source-derived inventory and verify the corresponding headings, signatures and example syntax. The regression executes the 575 literal fragments in their respective shared setups; some are deliberate rejection controls. These checks do not prove every supported argument combination or that the descriptions are exhaustive. See the [consolidated qualification record](../../schemas/QUALIFICATION.md) for independent readback limits.

The [fresh PDB generation example](../../../examples/api_reference_pdb_generation.py) executes 46 fragments covering base JSON loading, stamping, source identity, preflight, raw TPI and indexed IPI plans, native candidate writing, source-backed parameter names, ABI envelopes, scoped data and typed-address catalogs. It uses the original fixture PE and source and verifies the unchanged input hashes. The v1 data example is an empty-catalog control. The v2 example labels known initialization bytes with unknown linkage, and its companion supplies a byte-array type without inventing a native typed symbol. The separate x86 assembly example is covered in the final PDB batch.

The legacy v1 PDB control has a known full-module readback limitation with LLVM 19.1.7 (stream too short). Its raw structural oracle and selected type/public/global/section dump pass. Prefer the qualified modern base profile or the appropriate extended envelope for new generation; six modern example variants passed LLVM full readback. This is format verification, not proof of debugger display or original evidence.

The [PDB diagnostics example](../../../examples/api_reference_pdb_diagnostics.py) executes 35 fragments covering strict and partial producer inspection, source budgets, physical cross-stream references and planning holds. The bundled fixture demonstrates successful GSI/PSI verification and a unique observed module convention. The scalar-only resize audit and bounded transitive closure intentionally reject its non-scalar members; a stale record digest is also rejected. No candidate is written.

The [PDB planning and append example](../../../examples/api_reference_pdb_planning.py) executes 20 fragments demonstrating digest-pinned generic planning, observed graph impact and prerequisites, and narrow append-only transactions. Synthetic declarations are applied only to temporary candidates. The original fixture remains unchanged.

The [PDB completion and dependency example](../../../examples/api_reference_pdb_completion.py) executes 12 fragments, using synthetic forwards and mutually pointing UDTs. Wrong enum values, stale source pins and incorrect index maps are negative controls. Original inputs remain unchanged.

The [specialized transaction example](../../../examples/api_reference_pdb_specialized.py) executes 14 API fragments, comparing four independently edited copies of one synthetic staged PDB. It tests stale source pins, wrong member offsets, same-length renaming and unsupported retargets. No fixture executable is run.

The [bounded resize example](../../../examples/api_reference_pdb_resize.py) executes 28 direct/task API fragments on synthetic declarations. It validates separate leaf, split, fanout, chain and branch-chain candidates and all four delegated DAG profiles. The original fixture remains unchanged.

The [procedure and symbol association example](../../../examples/api_reference_pdb_associations.py) executes 26 API fragments across six writer families and a single-association comparator. The four compiler-derived source/candidate pairs passed LLVM 19.1.7 full readback; the legacy hand-built canonical source and its candidates fail external readback and serve only as internal contract controls. All edits are temporary.

The [fixture and plan examples](../../../examples/api_reference_pdb_fixtures.py) distinguish positive exact-source mixed/catalog operations from intentional admission rejections for historical fixture-only APIs.

The [final PDB examples](../../../examples/api_reference_pdb_final.py) cover raw MSF streaming, typed x64 VMT tables and optional compiler-derived x86 assembly. All seven remaining PDB entries are documented; the invalid x86 plan control runs even without the optional compiler tools.

The [database and research example](../../../examples/api_reference_database.py) executes all 31 fragments over a disposable SQLite catalog, including source-pinned cache reuse and evidence-aware dependency reevaluation. It never writes to the database through the Workbench reader.

The [journal and validation example](../../../examples/api_reference_journal_validation.py) executes the final 20 fragments, including buffered output, rollback, sparse tracking, candidate checks and evidence-neutral audit reports. The legacy canonical procedure controls remain internally tested but not LLVM-qualified. All 575 inventoried API entries now have behavioral descriptions and runnable fragments, within the documented scopes.
