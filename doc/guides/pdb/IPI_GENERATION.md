> Historical profile reference. Check the current runtime before using it.

# Fresh indexed PDB with IPI function identities

API_VERSION=1. This guide describes the original IPI envelope. It does not authorize modifying an original producer PDB.

## API

Use `ctx.pdb.preflight_fresh_ipi('ipi_metadata.json','image.exe')` and `ctx.pdb.build_fresh_pdb_ipi('ipi_metadata.json','image.exe')`. Call the returned candidate's `write(ctx.emit.path('candidate.pdb'))` once; its report contains the identity crosswalk. Use `python workbench.py input.zip examples/fresh_pdb_ipi_task.py output.zip` with the source PE and stamped envelope in input.zip. The optional schema `pe_pdb_workbench.fresh_ipi_metadata.v1`, profile `msf7_codeview_pe_x64_linked_direct_tpi_ipi`, wraps an independently supplied v16 catalog and explicit identity items; see [API reference](../../API_REFERENCE.md) and the bundled examples. The unchanged legacy API `build_fresh_pdb_g3` retains its direct-TPI/empty-IPI defaults. Item names, scopes, original public associations and evidence must be supplied; no inference from names alone. Validate every association before emission.

## Supported and held

Fresh linked x64 MSF7 PDB; LF_FUNC_ID, LF_MFUNC_ID and LF_STRING_ID scopes under the admitted grammar, separate indexed IPI and hash streams. Linked S_GPROC32 procedures refer to TPI per compiler-linked witness. Free, overloaded instance (including const), static with complete owner, and nonstatic forward-only receiver owners. No arbitrary lexical scopes, static forward-only owners, ID-referencing linked procedures, fabricated build/source/local records or in-place editing. Legacy output semantics preserved. 262,144-item admission bound is not a stress qualification; synthetic tested capacity is 200,000 mixed functions, 100,000 free and 100,000 instance, 200,000 typed procedures and public symbols. External LLVM and independent raw audit confirm the saved relations; 10k portable ZIP determinism under two hash seeds, 200k direct-vs-portable PDB identity. Independent oracle has explicit held signature expression kinds, not a universal CodeView semantic verifier.

## IDA 7.7 SP1 result

Three automated sessions (legacy, IPI, original compiler PDB) with the same synthetic PE: all eight applied function signatures per session and all eight decompilations present. The missing IPI warning disappears, but legacy and IPI signatures and pseudocode remain identical; all three omit explicit typed receivers in stored method signatures and show return-type/receiver presentation differences in pseudocode. Enum unsigned presentation limitation also present in compiler control. No general improvement in type application asserted. Compiler control differs in some source/local records and complete receiver layout, so not an isolated IPI comparison. External LLVM demangling matches all five decorated C++ names; all 24 physical public/procedure/IDA name-address associations match. IDA's own demangling settings and real argument locations were not captured (exported argloc proxy strings are not register evidence). No changes to correct mangling or signatures to accommodate importer behavior. An optional IDA-only consumer helper is future work, not part of this release.

## Background reading

See [PDB and MSF](../../concepts/PDB.md) and [CodeView references](../../concepts/CODEVIEW.md).
