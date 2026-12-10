# AI-assisted workflows

Start with [AGENTS.md](../../AGENTS.md) for evidence, validation and preservation rules. For a human reviewing an AI-generated task, the [first task](../getting-started/FIRST_TASK.md) and [troubleshooting guide](../getting-started/TROUBLESHOOTING.md) explain exactly the same execution model.

1. Identify the user's objective and available permitted inputs. Check architecture, identity and supported operation before writing metadata.
2. Locate a matching [tutorial](../tutorials/INDEX.md), [API contract](../API_REFERENCE.md) and [metadata guide](../schemas/INDEX.md). Read the exact signature and validator where the reference is abbreviated.
3. Inspect first, preserve evidence and distinguish verified facts from inferences. Use the smallest reproducible task before adding complexity.
4. Run preflight where available. Explain rejected or held data rather than manufacturing a value to satisfy a validator.
5. Save candidates separately and check the emitted records independently. Report source pins, results and unresolved limits.

Workbench runs trusted Python. The task script is not isolated from the host, so review any generated code before executing it. No network service or model key is needed by the core runtime.

## Shared concept reference

Use the [concept chapters](../concepts/INDEX.md) and [external references](../references/INDEX.md) to explain format and ABI questions to the user. The profile validators remain authoritative for supported input contracts.
