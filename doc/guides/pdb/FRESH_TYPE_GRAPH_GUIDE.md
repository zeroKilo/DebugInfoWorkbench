> Historical profile reference. Check the current runtime before using it.

## Installing a fresh graph into an indexed PDB

`FreshTypeGraph.build()` still returns a standalone TPI stream, not an importable PDB. You can now submit that stream to `pdb.assess_namespace_replacement()` and `pdb.replace_type_namespace()` **only** if the graph has precisely as many records as the destination existing TPI and you supply a proven one-to-one mapping for *all* original record indices. Named type identities, properties and sizes must match. This is not general namespace relocation or IPI rewriting; other graph shapes remain unsupported. Consult the current implementation for the supported replacement contract.

## Type modifiers and references

`graph.modifier(target, const=True)` and `graph.reference(referent, const=True, rvalue=False)` create LF_MODIFIER and LF_POINTER reference leaves; bounded `T&`/`const T&` strings and explicit `editing.Reference(...)` work in `graph.procedure` too. Standalone TPI remains a candidate, not an import-ready PDB. See [API reference](../../API_REFERENCE.md).

# Fresh CodeView type graph

`workbench.fresh.FreshTypeGraph` is a **new TPI stream author**, not a hash-indexed PDB editor or a native-layout certification engine. It starts at type index `0x1000` with **zero inherited types**. Operations are deterministic in the order supplied; use caller-controlled stable ordering when producing reproducible inventories. All declared layouts, signatures, and evidence are supplied by the research task, not inferred by the workbench.

```python
from workbench import fresh, editing, codeview

graph = fresh.FreshTypeGraph()
node = graph.reserve('ExampleNode')
node_ptr = graph.pointer(node, const=True)
graph.define('ExampleNode', 8, [editing.Field('Next', node_ptr, 0)])
graph.enum('ExampleFlag', [('Off', 0), ('On', 1)], underlying='uint8')
method = graph.procedure('uint32', ['uint8'], owner='ExampleNode',
                         this_const=True, evidence=['external:verified-declaration'])
result = graph.build()
assert result.indices['ExampleNode'] == node
assert result.forward_only == ()
assert result.candidate_only
parsed = codeview.parse_tpi(result.tpi_bytes)
result.write_tpi('candidate_type_stream.bin')
```

## Supported standalone graph operations

- Fresh `LF_STRUCTURE` / `LF_CLASS` definitions, fieldlists and base classes using the existing strict storage-layout checks.
- Explicit incomplete forward declarations, pointer types (Windows x64 fixed 8-byte representation), fixed-size arrays and integral enums.
- Pointer cycles using `reserve()` followed by `define()`, preserving the reserved type index. Incomplete by-value dependencies remain blocked.
- Standalone `LF_ARGLIST` / `LF_PROCEDURE` / `LF_MFUNCTION` records via the existing candidate-only procedure API.
- Parsing the newly emitted raw TPI stream independently through `codeview.parse_tpi`; returning a stable semantic name -> type-index mapping.

## Important limits — not yet a hash-indexed PDB writer

This API **does not** install a newly built TPI into an existing PDB, reconstruct TPI/IPI hash/index substreams, repair all pre-existing TPI/IPI/DBI/module/GSI/PSI references, or link `S_PROCREF` symbols. Unions, bitfields, large fieldlist continuation, complex CodeView encodings and broad ABI semantics remain unsupported. The separate existing `pdb.edit()` is still append/forward-completion only on hashless TPI. Do not promote any PDB using this stream without explicit independent structural and importer validation.

**Never use `msf.clone_with_replacements()` to insert this standalone TPI into a hash-indexed source:** doing so without full reference remapping is not a safe integration workflow.

## Background reading

See [type layout and dependencies](../../concepts/TYPE_LAYOUT.md), [CodeView](../../concepts/CODEVIEW.md) and [PDB streams](../../concepts/PDB.md).
