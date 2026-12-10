# Python API signature inventory

Generated from source. This inventory lists exact declared signatures (without `self`/`cls`), source locations, and reference scope. It is not a complete behavioral API reference. An unannotated return is not assumed to be `None`. Class fields are declared annotations; see the [data structure reference](../schemas/DATA_STRUCTURES.md) for field meanings. See [detailed behavior reference](behavior/INDEX.md), [API overview](../API_REFERENCE.md) and [documentation standards](../contributing/DOCUMENTATION.md).

## Classification

- `reference-scope`: included in the documentation scope, subject to the actual profile, evidence and producer limits. Not a new compatibility guarantee.
- `fixture-limited`: restricted synthetic/compiler-fixture paths; not a generic writer.
- `experimental`: opt-in experimental path; check the current source and guide.
- `unavailable`: retained compatibility name that cannot be used in the public edition.

Other importable declarations are implementation details or not yet classified for documentation; importability alone is not a support claim. `ctx.data` is an existing alias for `ctx.files`, not a separate service. Old CLI verbs are described in the [task interface](../guides/TASK_INTERFACE.md).

## Categories

| Category | Entries |
| --- | ---: |
| [Cache](inventory/Cache.md) | 2 |
| [CodeView](inventory/CodeView.md) | 22 |
| [Context](inventory/Context.md) | 9 |
| [Database](inventory/Database.md) | 31 |
| [ELF-DWARF](inventory/ELF-DWARF.md) | 31 |
| [Files](inventory/Files.md) | 21 |
| [Journal](inventory/Journal.md) | 8 |
| [Output](inventory/Output.md) | 7 |
| [PDB](inventory/PDB.md) | 273 |
| [PE](inventory/PE.md) | 26 |
| [Progress](inventory/Progress.md) | 3 |
| [Reports](inventory/Reports.md) | 3 |
| [Types](inventory/Types.md) | 116 |
| [Utilities](inventory/Utilities.md) | 11 |
| [Validation](inventory/Validation.md) | 12 |

[Machine-readable inventory](inventory.json) · [Global A–Z index](A-Z.md)
