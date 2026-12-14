# Python API reference

One authoritative entry per documented API name, combining source-derived signatures, scope, implementation links, inputs, returns, errors, side effects and runnable examples. Entries are sorted by callable name, then qualified name. An unannotated return is not assumed to be `None`. Class fields are declared annotations; see the [data structure reference](../schemas/DATA_STRUCTURES.md) for field meanings.

Start with the [first task tutorial](../getting-started/FIRST_TASK.md), [API overview](../API_REFERENCE.md) or [runnable example guide](EXAMPLES.md). A task gets its `ctx` object from the runner; direct Python imports work with filesystem paths instead.

## Classification

- `reference-scope`: included in the documentation scope, subject to the actual profile, evidence and producer limits. Not a new compatibility guarantee.
- `fixture-limited`: restricted synthetic/compiler-fixture paths; not a generic writer.
- `experimental`: opt-in experimental path; check the current source and guide.
- `unavailable`: retained compatibility name that cannot be used in the public edition.

Other importable declarations are implementation details or not yet classified for documentation; importability alone is not a support claim. `ctx.data` is an existing alias for `ctx.files`, not a separate service. Old CLI verbs are described in the [task interface](../guides/TASK_INTERFACE.md).

## Categories

| Category | Entries |
| --- | ---: |
| [Cache](Cache.md) | 2 |
| [CodeView](CodeView.md) | 22 |
| [Context](Context.md) | 9 |
| [Database](Database.md) | 31 |
| [ELF-DWARF](ELF-DWARF.md) | 25 |
| [Files](Files.md) | 21 |
| [Journal](Journal.md) | 8 |
| [Output](Output.md) | 7 |
| [PDB](PDB.md) | 237 |
| [PE](PE.md) | 26 |
| [Progress](Progress.md) | 3 |
| [Reports](Reports.md) | 3 |
| [Types](Types.md) | 82 |
| [Utilities](Utilities.md) | 12 |
| [Validation](Validation.md) | 12 |

[Machine-readable inventory](inventory.json) · [Global A–Z index](A-Z.md) · [Documentation standards](../contributing/DOCUMENTATION.md)
