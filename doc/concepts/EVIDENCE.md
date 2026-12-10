# Evidence, metadata and validation

The Workbench is a tool for expressing and checking information about a particular compiled program. It is not an oracle for original names or types. This chapter explains how to keep a human or AI-generated task reviewable.

## Separate the claim from its representation

Imagine a reference build suggests an eight-byte structure at a given location. Before recording it, identify exactly what is observed: the reference build's identity, the source declaration or record, the corresponding target evidence, and which fields and sizes have been checked. If the target is another build, matching names alone do not prove matching layouts.

```text
Input identity + observations
             │
             ▼
     Structured metadata       (reviewable assertions)
             │
             ▼
          Preflight            (shape, bounds, references, profile)
             │
             ▼
       Candidate output        (separate file, original preserved)
             │
             ▼
     Independent readback      (actual encoded records)
             │
             ▼
   Review against assertions   (not automatic acceptance)
```

| Distinction | Example |
| --- | --- |
| Verified fact | A particular PDB record contains an offset of 4 |
| Interpretation | The offset might correspond to a source member |
| Unresolved fact | The member's original name is unknown |
| Format assertion | A generated field list stores the requested offset |
| Consumer result | A particular debugger displayed that member correctly |

These are different levels of evidence. A SHA-256 pin verifies byte identity, not ownership, correctness or the truth of an accompanying assertion. A matching GUID and age is a pair-association check, not a semantic certification.

## Metadata and profile admission

Metadata is structured data, often JSON, with explicit identities and evidence. A schema describes accepted shape and meaning. A profile narrows the representation and architecture. Check required fields, references, units and supported combinations against the [schema entry point](../schemas/INDEX.md) and the specific guide. The validators check more than syntactic JSON correctness.

Preserve holds rather than filling gaps with assumptions. A forward type can legitimately represent unknown layout; a recovered symbol can legitimately be named but untyped. A companion-only type assertion must not be reported as a native typed symbol. Deterministic output means the same qualified inputs and ordering yield the same result under the relevant tool contract, not that every generated declaration is true.

## What to validate

1. Verify the input identity and the relevant address spaces, section maps and source declarations.
2. Run the exact preflight for the metadata profile. Read holds and failures, not only a Boolean summary.
3. Generate to a new file, preserving source files. Compare input hashes before and after if relevant.
4. Inspect the emitted records with an independent tool. For native PDBs, use LLVM's `llvm-pdbutil`; for ELF/DWARF use GNU `readelf` or a suitable LLVM tool. Compare names, types, ranges and references with the intended evidence. An exit code alone is not enough.
5. Keep consumer behavior separate: a valid debug file can encounter an importer limitation; a successful import cannot by itself prove the file is correct. Live process mapping and loader behavior need their own validation.

For runnable examples see [DWARF companion generation](../tutorials/ELF_DWARF_COMPANION.md), [PDB metadata preflight](../tutorials/PDB_METADATA_PREFLIGHT.md), and [simulated ASLR validation](../guides/pe/ASLR_ADDRESS_VALIDATION.md). If a task fails, [Troubleshooting](../getting-started/TROUBLESHOOTING.md) explains where to find the traceback and how to reduce the failing input.

External tool references: [llvm-pdbutil documentation](https://llvm.org/docs/CommandGuide/llvm-pdbutil.html), [readelf documentation](https://sourceware.org/binutils/docs/binutils/readelf.html).
