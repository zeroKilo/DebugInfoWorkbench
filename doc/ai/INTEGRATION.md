# AI-assisted workflows

Start with [AGENTS.md](../../AGENTS.md) for evidence, validation and preservation rules. For a human reviewing an AI-generated task, the [first task](../getting-started/FIRST_TASK.md) and [troubleshooting guide](../getting-started/TROUBLESHOOTING.md) explain exactly the same execution model.

1. Identify the user's objective and available permitted inputs. Check architecture, identity and supported operation before writing metadata.
2. Locate a matching [tutorial](../tutorials/INDEX.md), [API contract](../API_REFERENCE.md) and [metadata guide](../schemas/INDEX.md). Read the exact signature and validator where the reference is abbreviated.
3. Inspect first, preserve evidence and distinguish verified facts from inferences. Use the smallest reproducible task before adding complexity.
4. Run preflight where available. Explain rejected or held data rather than manufacturing a value to satisfy a validator.
5. Save candidates separately and check the emitted records independently. Report source pins, results and unresolved limits.

Workbench runs trusted Python. The task script is not isolated from the host, so review any generated code before executing it. No network service or model key is needed by the core runtime.

## Choose the correct PDB operation

For a new PDB, use the [unified model](../guides/pdb/UNIFIED_CREATION.md) and [field reference](../schemas/PDB_METADATA.md): create once from the exact source, accumulate sealed metadata, export a snapshot during research, and save only after admission. The [generation tutorial](../tutorials/PDB_GENERATION.md) gives source-pinned x86 and x64 inputs. Retain the separate refinement audit and any companion alongside the snapshot. Do not infer native data linkage from a public name or parameter storage from a name-only declaration. For an existing PDB, use the distinct inspection/editing contracts. For historical fresh metadata, use the [offline migration tool](../schemas/PDB_MIGRATION.md); never feed historical envelopes to the new runtime or implement an implicit fallback.

## Shared concept reference

Use the [concept chapters](../concepts/INDEX.md) and [external references](../references/INDEX.md) to explain format and ABI questions to the user. The profile validators remain authoritative for supported input contracts.
