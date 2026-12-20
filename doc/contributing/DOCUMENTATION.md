# Writing documentation

Human and AI users share a single reference. Keep an accessible learning path separate from exact API and data contracts, and link between them rather than duplicating behavior descriptions.

The normative vocabulary and formatting rules (two audience standards, status wording, version
references, release checklist) are in
[Documentation standards and definitions](DOCUMENTATION_STANDARDS.md). Read it before changing a
status statement or a version reference; `python tools/check_doc_standards.py` enforces the
machine-checkable parts.

## Organizing a change

Use the [documentation index](../INDEX.md). Put learning tasks in `getting-started/` or `tutorials/`, format explanations in `concepts/`, technical profile guides in `guides/`, API contracts in the API reference, schema contracts in `schemas/`, and AI-specific orchestration in `ai/`. Prefer descriptive names over internal ticket numbers. Preserve real schema IDs and public compatibility identifiers; explain legacy labels rather than silently changing the contract.

## API entry template

Use one entry for each supported public function or method. Sort alphabetically within its category, and use the exact qualified API name as the heading. Do not present an internal implementation helper as a supported entry merely because its name is public-looking.

- **Signature:** exact parameters, keyword-only arguments, defaults and return annotation (where provided).
- **Purpose:** plain-language explanation, and when to choose it instead of related methods.
- **Inputs:** parameter type, units, archive member versus path, valid values, identity and evidence requirements.
- **Returns:** structure or object type, meaningful fields, status values, and how to inspect the result.
- **Errors and holds:** exceptions, explicit status results, preconditions and common causes.
- **Side effects:** read-only, writes new candidate files, updates task state, or another documented effect.
- **Support:** architecture, metadata profile, known limits, and compatibility aliases if applicable.
- **Example:** small executable task or Python usage, with input prerequisites and expected result; mark illustrative fragments as such.
- **Related material:** links to concepts, metadata contract, source, relevant tests and authoritative external specifications.

## Data-contract entry template

Identify schema/profile, source identity requirements, required and optional keys, types, ranges and defaults. Explain cross-field constraints, reference semantics, validation outcomes and unsupported combinations. Supply a fixture-backed example. Describe output reports as well as inputs. Machine-readable schemas are useful only where they faithfully represent the validator; semantic checks remain in Python.

## Review checklist

Run the documented commands on the supplied neutral fixtures. Check return values and errors against the implementation. For independent native readback, inspect stdout and stderr as well as the exit code: some LLVM module errors are printed on stdout even with a zero exit status. Verify links, avoid private research material, use precise terminology and distinguish historical qualification from newly executed tests. Explain why unknown or unsupported information remains unresolved. Do not claim that a passing offline test proves live debugger import.

## Keeping the API reference current

Run `python tools/build_api_inventory.py` after changing an interface and review the resulting changes. The generator reads Python source using the standard-library AST; it never runs input tasks or imports runtime modules. `python tools/build_api_inventory.py --check` verifies that the committed inventory and its navigation match the current source. Public tests check actual Python bindings and parameter shapes, including re-exports and inherited methods.

The documentation scope is explicit in the generator. A new task method or a method on a selected class is automatically inventoried; a new direct-import function or class requires a scope decision. Other declarations are tracked by a discovery count and name fingerprint, not automatically presented as supported APIs. Mark restricted or unavailable paths accurately. Include the corresponding behavioral documentation, examples and validation tests in the same change; the static inventory is not a semantic certification.

The [categorized API reference](../api/INDEX.md) has one authored entry per inventoried API name. When changing a documented signature, update the corresponding category entry, including the source-derived details produced by `entry_metadata(row)` in the inventory tool. The generator updates only machine-readable discovery and navigation; it does not overwrite authored behavior. Coverage tests compare every entry directly with the inventory and execute the examples; review semantic changes manually.
