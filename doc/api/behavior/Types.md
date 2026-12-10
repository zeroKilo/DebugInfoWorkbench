# Types — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Types.md) · [Inspection examples](../../../examples/api_reference_type_inspection.py) · [Construction examples](../../../examples/api_reference_type_construction.py)

This category covers all inventoried type inspection, layout and dependency diagnostics, graph planning, candidate editing, and fresh x64/x86 type construction. See [type layout](../../concepts/TYPE_LAYOUT.md), [CodeView](../../concepts/CODEVIEW.md), [ABI](../../concepts/ABI.md) and [evidence](../../concepts/EVIDENCE.md).

**Choose the appropriate path:** use `TypeIndex` to inspect native records; use graph contracts to plan evidence-backed edits; use `Editor` with a separate output path for supported existing-PDB changes; use `FreshTypeGraph` or `X86FreshTypeGraph` for isolated raw TPI candidates. Raw TPI is not a complete PDB. Metadata-driven generation, indexing and independent validation are separate stages. Never interpret a successful layout check as proof of the original source or ABI.

The linked inspection script supplies the variables for the original 51 fragments. The construction script supplies imports and variables for the 65 Editor, FreshTypeGraph, GraphResult and X86FreshTypeGraph fragments. Its declarations and proof strings are explicitly synthetic, not research about the bundled PDB. Existing-PDB examples stage isolated candidates and use temporary paths; the fixture remains unchanged. Negative examples for repair/association APIs demonstrate held input, not a qualified positive transaction. Run the scripts from the repository root before adapting fragments.

## `workbench.dependencies.Graph`

Create a directed dependency graph, where A → B means A depends on B.

**Signature:** `workbench.dependencies.Graph(edges=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L2) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraph)

**Inputs:** edges: iterable of (owner, dependency) pairs with hashable vertices; use mutually sortable identifiers for reporting.

**Returns:** Graph with edges and reverse dictionaries of sets. Only vertices appearing in edges are registered.

**Errors and limitations:** Not a native type parser or a validator; distinguish by-value dependencies from pointer dependencies when constructing the edges.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert dep.Graph([("A", "B")]).dependencies("A") == {"B"}
```

## `workbench.dependencies.Graph.add`

Add a directed edge and ensure both endpoints exist in both maps.

**Signature:** `workbench.dependencies.Graph.add(a, b)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L7) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraphadd)

**Inputs:** a: dependent; b: dependency.

**Returns:** None. Repeated edges collapse in sets.

**Errors and limitations:** Hashable identifiers required; no semantic edge classification or cycle rejection.

**Side effects:** Mutates this in-memory Graph, not the source file.

**Example:**

```python
g = dep.Graph()
g.add("A", "B")
assert g.dependents("B") == {"A"}
```

## `workbench.dependencies.Graph.components`

Group strongly connected vertices, useful for detecting cycles.

**Signature:** `workbench.dependencies.Graph.components()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L46) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraphcomponents)

**Inputs:** No additional arguments.

**Returns:** List of sorted vertex lists, including singleton components. Traversal visits sorted vertices and neighbors.

**Errors and limitations:** Identifiers must be mutually sortable. Recursive traversal may reach Python recursion limits on deep graphs. A singleton may have a self edge.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
g = dep.Graph([("A", "B"), ("B", "A")])
assert g.components() == [["A", "B"]]
```

## `workbench.dependencies.Graph.dependencies`

Find all transitive dependencies of one vertex.

**Signature:** `workbench.dependencies.Graph.dependencies(node)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L21) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraphdependencies)

**Inputs:** node: graph key.

**Returns:** Set of reachable dependencies, excluding node itself even in a cycle. Unknown node gives empty set.

**Errors and limitations:** Does not distinguish incomplete records, edge kinds or pointer versus by-value use.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.dependencies("owner") == {"member", "leaf"}
```

## `workbench.dependencies.Graph.dependents`

Find all vertices transitively depending on one vertex.

**Signature:** `workbench.dependencies.Graph.dependents(node)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L23) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraphdependents)

**Inputs:** node: graph key.

**Returns:** Set of transitive dependents excluding node. Unknown node gives empty set.

**Errors and limitations:** Reverse graph reachability is not evidence that native type edits are safe.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.dependents("leaf") == {"owner", "member"}
```

## `workbench.dependencies.Graph.unresolved`

Find missing transitive dependencies of caller-designated complete vertices.

**Signature:** `workbench.dependencies.Graph.unresolved(complete)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/dependencies.py#L25) · [Declared signature](../inventory/Types.md#workbenchdependenciesgraphunresolved)

**Inputs:** complete: iterable of identifiers considered complete; unknown identifiers are ignored.

**Returns:** Dictionary from complete vertices with missing dependencies to sorted lists of missing vertices. Empty dict when no such gaps.

**Errors and limitations:** Caller defines completeness; does not discover missing vertices absent from the graph or validate type layouts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.unresolved({"owner", "member"})["owner"] == ["leaf"]
```

## `workbench.editing.Base`

Describe an explicitly observed nonvirtual base-class subobject.

**Signature:** `workbench.editing.Base (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L76) · [Declared signature](../inventory/Types.md#workbencheditingbase)

**Inputs:** type: complete class/struct name or index; offset: byte position (default 0); size: optional width assertion; access: public/protected/private.

**Returns:** Base with the four supplied fields.

**Errors and limitations:** No virtual-base ABI inference. Builder rejects incompatible width, invalid access, incomplete base or unapproved overlap.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
base = editing.Base("TutorialBase", offset=0, size=4)
assert base.size == 4
```

## `workbench.editing.BitField`

Describe a bitfield inside a known integral storage unit.

**Signature:** `workbench.editing.BitField (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L55) · [Declared signature](../inventory/Types.md#workbencheditingbitfield)

**Inputs:** name, underlying_type, storage_offset (bytes), bit_length and bit_position (bits within unit), access.

**Returns:** BitField record with those values.

**Errors and limitations:** Builder requires supported integral primitive, positive bit length, in-bounds storage and disjoint masks in each unit. It does not derive compiler bit ordering.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
f = editing.BitField("enabled", "uint32", 0, 1, 0)
assert f.bit_length == 1 and f.storage_offset == 0
```

## `workbench.editing.edit`

Convenience constructor for an existing-PDB Editor.

**Signature:** `workbench.editing.edit(source)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1301) · [Declared signature](../inventory/Types.md#workbencheditingedit)

**Inputs:** source: filesystem PDB path.

**Returns:** Editor instance.

**Errors and limitations:** Same bounded format and immutable-input requirements as Editor.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
assert isinstance(editing.edit(source), editing.Editor)
```

## `workbench.editing.Editor`

Open a supported existing PDB for staged candidate construction.

**Signature:** `workbench.editing.Editor(source)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L186) · [Declared signature](../inventory/Types.md#workbencheditingeditor)

**Inputs:** source: path to PDB on disk, not a ctx archive member name.

**Returns:** Editor with original_stream, header, records, by_index/by_name, appends, replacements, operations and indexed_metadata.

**Errors and limitations:** PdbError for unsupported TPI index base or hash layout, malformed records or missing TPI. Treat source as immutable during editing; do not mutate internal state directly.

**Side effects:** Reads source then closes it; later association/save calls reopen it. Nothing is written by constructor.

**Example:**

```python
ed = editing.Editor(source)
assert ed.next_index == ed.header["end_index"]
```

## `workbench.editing.Editor.add_array`

Describe a fixed-size contiguous array.

**Signature:** `workbench.editing.Editor.add_array(element, count, *, index_type='uint32')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L401) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_array)

**Inputs:** element: complete type with known width; count: positive integer; index_type: resolvable CodeView index type, default uint32.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Rejects forwards even through a modifier, unknown/zero element width and total byte size beyond uint64. Encoded byte count is width × count.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
a = ed.add_array("uint8", 12)
assert ed.by_index[a].kind == editing.LF_ARRAY
```

## `workbench.editing.Editor.add_callable_pointer`

Create an ordinary near64 pointer to an existing callable signature.

**Signature:** `workbench.editing.Editor.add_callable_pointer(signature_index: int, *, pointer_width: int=8) -> int`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L302) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_callable_pointer)

**Inputs:** signature_index: existing LF_PROCEDURE or LF_MFUNCTION index; pointer_width must be 8.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Strict signature and type-reference decoding required; nonzero options and variadic signatures not admitted by this helper. Not a C++ member-pointer representation.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", ["int32"], evidence=proof)
assert ed.add_callable_pointer(s) > s
```

## `workbench.editing.Editor.add_enum`

Author a complete enum with explicit enumerators.

**Signature:** `workbench.editing.Editor.add_enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L619) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_enum)

**Inputs:** name: unique name; values: iterable of (enumerator name, integer value) pairs; underlying: supported integral primitive name; unique_name: optional decorated identity (requires exact_cv); exact_cv: also admits exact CodeView integral primitive names; explicit_empty_fieldlist: emit an empty list when there are no enumerators.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Rejects duplicate names, values outside signed/unsigned range, unsupported primitive and malformed names. Empty complete enums are distinct from forwards; use explicit_empty_fieldlist=True for a semantic-reader-friendly empty definition. Does not verify enumerator completeness.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_enum("TutorialState", [("Ready", 1)], underlying="uint8")
assert not ed.by_index[i].forward
```

## `workbench.editing.Editor.add_enum_forward`

Create an empty forward enum with an explicit underlying primitive.

**Signature:** `workbench.editing.Editor.add_enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L604) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_enum_forward)

**Inputs:** name: unique name; underlying: supported integral primitive; unique_name: optional decorated name; exact_cv: enables exact CV integral names and decorated identity.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Forward has count and field list zero. Default int32 is a requested underlying type, not a discovery of unknown width; choose a width only with evidence. Enum identity is not a complete enumerator inventory.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_enum_forward("TutorialState", underlying="uint8")
assert ed.by_index[i].forward
```

## `workbench.editing.Editor.add_forward`

Reserve an incomplete type identity.

**Signature:** `workbench.editing.Editor.add_forward(name, *, kind='struct')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L426) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_forward)

**Inputs:** name: unique type name; kind: struct, class, union or enum.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** UDT size/field list zero; enum form uses int32 (prefer add_enum_forward for explicit underlying type). No by-value complete layout is established.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_forward("TutorialNode")
assert ed.by_index[i].forward
```

## `workbench.editing.Editor.add_modifier`

Append a modifier that qualifies the target itself.

**Signature:** `workbench.editing.Editor.add_modifier(target, *, const=False, volatile=False, _fresh_void=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L337) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_modifier)

**Inputs:** target: value type/name/index; const and volatile: booleans, at least one true; _fresh_void: internal isolated-profile flag.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Ordinary interface rejects void. May qualify a forward for use through indirection. A modifier does not allocate storage or make an incomplete type complete.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
assert ed.add_modifier("int32", const=True, volatile=True) >= 0x1000
```

## `workbench.editing.Editor.add_pointer`

Append an ordinary eight-byte near64 pointer record.

**Signature:** `workbench.editing.Editor.add_pointer(pointee, *, const=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L294) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_pointer)

**Inputs:** pointee: builtin, unique name or type index; const: qualifies pointer itself.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Permits incomplete pointee; not a callable pointer API. x64 geometry, not PE32.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
assert ed.add_pointer("int32", const=True) >= 0x1000
```

## `workbench.editing.Editor.add_procedure_type`

Author a candidate function or method type without binding a function address.

**Signature:** `workbench.editing.Editor.add_procedure_type(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, evidence=(), _allow_staged_forward=False, _fresh_static_member=False, _forward_static_member=False, function_options=0, option_evidence=(), variadic=False, variadic_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L904) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_procedure_type)

**Inputs:** return_type: builtin name/index/Reference or void; parameters: sequence of fixed argument types; owner: optional class/struct name or index; this_const: qualifier on instance receiver; is_static: static method; evidence: nonempty iterable of reference strings; function_options and option_evidence: explicit ABI assertions; variadic and variadic_evidence: explicit ellipsis assertion. Underscore-prefixed flags are internal metadata integration switches, not recommended task inputs.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Bounded x64 near-C signatures. No void argument, unsupported by-value forward, const static receiver or unverified reference. Nonzero options and variadic flags are isolated-fresh-only, not ordinary existing-PDB edits. Variadic requires 1–4096 fixed parameters and zero options. No inferred source signature or ABI certification.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", ["uint32"], evidence=proof)
assert ed.by_index[s].kind == procedures.LF_PROCEDURE
```

## `workbench.editing.Editor.add_reference`

Build an eight-byte lvalue/rvalue reference record.

**Signature:** `workbench.editing.Editor.add_reference(referent, *, const=False, rvalue=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L353) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_reference)

**Inputs:** referent: type/name/index; const: qualifies referent via LF_MODIFIER; rvalue: selects rvalue mode.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Both flags must be bool. Rejects void including qualified void; may refer to a forward. Not an ordinary pointer.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
assert ed.add_reference("int32", const=True, rvalue=True) >= 0x1000
```

## `workbench.editing.Editor.add_structure`

Author a complete UDT using explicit physical layout.

**Signature:** `workbench.editing.Editor.add_structure(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L538) · [Declared signature](../inventory/Types.md#workbencheditingeditoradd_structure)

**Inputs:** name: unique type name; size: positive native byte size; fields: Field/BitField sequence; bases: Base sequence; kind: struct/class/union; allow_gaps: permits uncovered storage explicitly; overlap_pairs: approved two-name frozensets; udt_properties: 0 or fresh-only 0x0002; property_evidence: nonempty references when asserting properties.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Requires valid referenced types, widths, access, nonoverlapping bitfields and in-bounds storage. Gaps require opt-in and external evidence; ordinary overlaps require explicitly named pairs. Unions require ordinary zero-offset arms with a maximum width equal to size and no bases. Numeric validation does not infer a layout. Nonzero UDT properties are fresh-only.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_structure("TutorialValue", 4, [editing.Field("value", "int32", 0)])
assert ed.by_index[i].size == 4
```

## `workbench.editing.Editor.apply_type_repair_batch`

Stage a batch only after all rows pass repair assessment.

**Signature:** `workbench.editing.Editor.apply_type_repair_batch(plan)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L828) · [Declared signature](../inventory/Types.md#workbencheditingeditorapply_type_repair_batch)

**Inputs:** plan: nonempty list/tuple of dictionaries; name, action (replace_complete or downgrade_forward), evidence with source and abi; optional exact type_index and unique_name for disambiguation. Replacement needs original size, Field/BitField and Base lists; allow_gaps requires gap_source evidence.

**Returns:** Dict: status=staged_candidate_only, count and affected_indices.

**Errors and limitations:** Only supported complete struct/class records; no duplicate targets, unsupported properties or unproved identity. Replacement preserves size and index; downgrade refuses by-value dependencies and nonempty IPI. No general TypeIndex relocation. Raises on held assessment.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
start = ed.next_index
expect_error(lambda: ed.apply_type_repair_batch([]))
assert ed.next_index == start
```

## `workbench.editing.Editor.assess_procedure_association`

Triage an existing S_PROCREF-backed untyped procedure.

**Signature:** `workbench.editing.Editor.assess_procedure_association(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1047) · [Declared signature](../inventory/Types.md#workbencheditingeditorassess_procedure_association)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex. evidence: collection of nonempty proof references; targeted_public: require exact public only for selected procedure when True, rather than all references.

**Returns:** Dict: ready_to_link with reference, otherwise status unsupported/held_missing_evidence/ambiguous and reason (sometimes count or original_type).

**Errors and limitations:** Checks exact identity, reference and untyped slot. Decorated versus undecorated names may fail strict association even at identical address. No inferred extent.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", [], evidence=proof)
assert ed.assess_procedure_association("Absent", 1, 0, s)["status"] == "held_missing_evidence"
```

## `workbench.editing.Editor.assess_public_procedure_association`

Assess one public-only association without creating records.

**Signature:** `workbench.editing.Editor.assess_public_procedure_association(name, segment, offset, procedure_index, *, length=None, module_index=None, evidence=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1119) · [Declared signature](../inventory/Types.md#workbencheditingeditorassess_public_procedure_association)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex. length: verified byte extent; module_index: zero-based DBI module index; evidence: dict with nonblank prototype, range and abi strings. The caller must establish the exact source identity, range and module ownership independently. The assessment allows omitted proof inputs to report a hold.

**Returns:** Dict: ready_to_link with module_index, module_stream and identity; otherwise status and reason.

**Errors and limitations:** Public symbols do not carry a procedure type slot. The admitted public-only path needs independently established range/module ownership and verified evidence, no existing conflicting procedure, and supported DBI/symbol/index geometry. Not a general way to turn names into functions.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
assert ed.assess_public_procedure_association("Absent", 1, 0, 0)["status"] == "unsupported"
```

## `workbench.editing.Editor.assess_public_procedure_batch`

Check every requested public association and cross-row range conflicts.

**Signature:** `workbench.editing.Editor.assess_public_procedure_batch(requests)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1137) · [Declared signature](../inventory/Types.md#workbencheditingeditorassess_public_procedure_batch)

**Inputs:** requests: nonempty list/tuple of dictionaries containing name, segment, offset, procedure_index, length, module_index and evidence; see single-row association contract.

**Returns:** Dict: status ready_to_link/held, rows in canonical order with original row index, identity, status and reason or module_stream; ready_count, held_count. Invalid/empty or conflicting staged input returns unsupported with rows/reason.

**Errors and limitations:** Public symbols do not carry a procedure type slot. The admitted public-only path needs independently established range/module ownership and verified evidence, no existing conflicting procedure, and supported DBI/symbol/index geometry. Not a general way to turn names into functions. Duplicate identities or overlapping byte ranges are held; no rows silently omitted.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
assert ed.assess_public_procedure_batch([])["status"] == "unsupported"
```

## `workbench.editing.Editor.assess_type_repair_batch`

Assess a bounded batch of same-index repairs without applying it.

**Signature:** `workbench.editing.Editor.assess_type_repair_batch(plan)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L735) · [Declared signature](../inventory/Types.md#workbencheditingeditorassess_type_repair_batch)

**Inputs:** plan: nonempty list/tuple of dictionaries; name, action (replace_complete or downgrade_forward), evidence with source and abi; optional exact type_index and unique_name for disambiguation. Replacement needs original size, Field/BitField and Base lists; allow_gaps requires gap_source evidence.

**Returns:** Dict: status ready/held, holds, affected_indices, changed_streams, rows (serialized raw/extras for ready), candidate_only and general_namespace_relocation=False; empty input has shorter held report.

**Errors and limitations:** Only supported complete struct/class records; no duplicate targets, unsupported properties or unproved identity. Replacement preserves size and index; downgrade refuses by-value dependencies and nonempty IPI. No general TypeIndex relocation.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
assert ed.assess_type_repair_batch([])["status"] == "held"
```

## `workbench.editing.Editor.associate_public_procedure`

Stage one qualified public-only association using the batch implementation.

**Signature:** `workbench.editing.Editor.associate_public_procedure(name, segment, offset, procedure_index, *, length, module_index, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1130) · [Declared signature](../inventory/Types.md#workbencheditingeditorassociate_public_procedure)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex. length: verified byte extent; module_index: zero-based DBI module index; evidence: dict with nonblank prototype, range and abi strings. The caller must establish the exact source identity, range and module ownership independently.

**Returns:** Dict: status=linked_candidate_only, identity, module_index, type_index, candidate_only=True.

**Errors and limitations:** Public symbols do not carry a procedure type slot. The admitted public-only path needs independently established range/module ownership and verified evidence, no existing conflicting procedure, and supported DBI/symbol/index geometry. Not a general way to turn names into functions. A held row raises PdbError.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
expect_error(lambda: ed.associate_public_procedure("Absent", 1, 0, 0, length=4, module_index=0, evidence={}))
```

## `workbench.editing.Editor.associate_public_procedure_batch`

Stage all public-only associations atomically after assessment.

**Signature:** `workbench.editing.Editor.associate_public_procedure_batch(requests)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1200) · [Declared signature](../inventory/Types.md#workbencheditingeditorassociate_public_procedure_batch)

**Inputs:** requests: nonempty list/tuple of dictionaries containing name, segment, offset, procedure_index, length, module_index and evidence; see single-row association contract.

**Returns:** Dict: status=linked_candidate_only, count, candidate_only and identities.

**Errors and limitations:** Fails on any held row or conflicting stream build; cannot mix incompatible staged association paths. Requires independently qualified proof for each row.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
expect_error(lambda: ed.associate_public_procedure_batch([]))
assert not ed.public_links
```

## `workbench.editing.Editor.associate_verified_procedure`

Stage a type-slot patch via an exact existing procedure reference.

**Signature:** `workbench.editing.Editor.associate_verified_procedure(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1091) · [Declared signature](../inventory/Types.md#workbencheditingeditorassociate_verified_procedure)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex. evidence and targeted_public: same as assess_procedure_association.

**Returns:** Dict: status=linked, candidate_only=True, module_stream, type_index and identity.

**Errors and limitations:** Requires ready_to_link assessment; any hold raises PdbError. Does not certify the prototype or synthesize missing boundaries.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", [], evidence=proof)
expect_error(lambda: ed.associate_verified_procedure("Absent", 1, 0, s))
assert not ed.module_links
```

## `workbench.editing.Editor.build_tpi`

Serialize the staged original and new type records into a candidate TPI stream.

**Signature:** `workbench.editing.Editor.build_tpi()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1229) · [Declared signature](../inventory/Types.md#workbencheditingeditorbuild_tpi)

**Inputs:** No additional arguments.

**Returns:** bytes, including TPI header and records. Indexed source calls the bounded hash builder; this return value alone is not the matching hash stream or a PDB.

**Errors and limitations:** Only admitted existing TPI geometry. Replacements retain index, appends follow original records; no independent source-semantic certification.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_pointer("int32")
assert codeview.parse_tpi(ed.build_tpi())["records"][-1].index == i
```

## `workbench.editing.Editor.complete_enum_forward`

Complete an enum without moving its existing TypeIndex.

**Signature:** `workbench.editing.Editor.complete_enum_forward(name, enumerators, underlying, evidence)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L635) · [Declared signature](../inventory/Types.md#workbencheditingeditorcomplete_enum_forward)

**Inputs:** name: unique empty forward; enumerators: complete nonempty (name,value) pairs; underlying: exact original integral type; evidence: dict with nonblank source and enumerators references.

**Returns:** Original TypeIndex, with field list appended.

**Errors and limitations:** Rejects mismatching underlying signedness/width/index, unsupported properties, repeated completion and partial/empty inventory. Retains supported unique name.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_enum_forward("TutorialState", underlying="uint8")
assert ed.complete_enum_forward("TutorialState", [("Ready", 1)], "uint8", {"source": "synthetic declaration", "enumerators": "synthetic complete list"}) == i
```

## `workbench.editing.Editor.complete_enum_unknown_underlying_forward`

Repair an empty T_VOID enum forward to an independently established integral type at its original index.

**Signature:** `workbench.editing.Editor.complete_enum_unknown_underlying_forward(name, enumerators, underlying, *, evidence, owners)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L689) · [Declared signature](../inventory/Types.md#workbencheditingeditorcomplete_enum_unknown_underlying_forward)

**Inputs:** name, complete enumerators, underlying; evidence: source/enumerators/abi, enumerator_count, underlying_cv_index and underlying_width; owners: exact proof of every direct by-value owner (see repair.exact_owner_proof).

**Returns:** Original enum TypeIndex.

**Errors and limitations:** Only a unique truly empty T_VOID forward; checks exact primitive and owner proof; nested/unsupported references held. Known-underlying forwards require complete_enum_forward instead.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
ed.add_enum_forward("TutorialState", underlying="uint8")
# Negative control: this enum already has a known underlying type.
expect_error(lambda: ed.complete_enum_unknown_underlying_forward("TutorialState", [("Ready", 1)], "uint8", evidence={"source":"synthetic", "enumerators":"synthetic", "abi":"synthetic", "enumerator_count":1, "underlying_cv_index":0x69, "underlying_width":1}, owners=[]))
```

## `workbench.editing.Editor.complete_forward`

Complete a unique existing or staged UDT forward at the same index.

**Signature:** `workbench.editing.Editor.complete_forward(name, size, fields=(), *, bases=(), allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L553) · [Declared signature](../inventory/Types.md#workbencheditingeditorcomplete_forward)

**Inputs:** name: existing unique forward name; size, fields, bases, allow_gaps, overlap_pairs, udt_properties and property_evidence: same layout contract as add_structure.

**Returns:** Original integer TypeIndex; appends a field list as needed.

**Errors and limitations:** Requires exactly one unmodified forward UDT, not an enum. Existing indexed forwards support only bounded property words; an existing unique name is retained where admitted. Same layout checks as add_structure.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_forward("TutorialNode")
p = ed.add_pointer(i)
assert ed.complete_forward("TutorialNode", 8, [editing.Field("next", p, 0)]) == i
assert not ed.by_index[i].forward
```

## `workbench.editing.Editor.link_direct_procedure`

Stage a type-slot update in an existing untyped inline procedure record.

**Signature:** `workbench.editing.Editor.link_direct_procedure(name, segment, offset, procedure_index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1016) · [Declared signature](../inventory/Types.md#workbencheditingeditorlink_direct_procedure)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex.

**Returns:** The supplied procedure_index.

**Errors and limitations:** Only direct untyped S_GPROC32/S_LPROC32 in supported symbol stream; no S_PROCREF or public-only association, no reassignment of existing types, exact identity required.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", [], evidence=proof)
# The bundled compiler fixture has no such untyped inline procedure.
expect_error(lambda: ed.link_direct_procedure("Absent", 1, 0, s))
```

## `workbench.editing.Editor.next_index`

Inspect the TypeIndex that would be allocated next.

**Signature:** `workbench.editing.Editor.next_index (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L234) · [Declared signature](../inventory/Types.md#workbencheditingeditornext_index)

**Inputs:** No arguments; read property.

**Returns:** Integer end_index of original TPI plus staged append count.

**Errors and limitations:** Not a reservation; additional records such as field lists and argument lists can consume indices first.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
start = ed.next_index
assert ed.add_pointer("int32") == start and ed.next_index == start + 1
```

## `workbench.editing.Editor.save`

Write and validate a separate PDB candidate from staged changes.

**Signature:** `workbench.editing.Editor.save(output)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L1246) · [Declared signature](../inventory/Types.md#workbencheditingeditorsave)

**Inputs:** output: filesystem path distinct from source. Use a new disposable path.

**Returns:** Validation report dict with passed, errors and info (including staged forward/repair counts).

**Errors and limitations:** Never overwrite input. Updates supported TPI hash and symbol/module streams as needed; validation failure raises and unlinks output. Not a publication/promotion step. Existing unrelated output may be overwritten or removed, so do not reuse it.

**Side effects:** Writes a new candidate and reads it back; source unchanged.

**Example:**

```python
ed = editing.edit(source)
i = ed.add_structure("TutorialValue", 4, [editing.Field("value", "int32", 0)])
with TemporaryDirectory() as d:
    target = Path(d) / "candidate.pdb"
    assert ed.save(target)["passed"]
    with PDB(target) as db:
        assert TypeIndex.from_pdb(db).find("TutorialValue")[0].index == i
```

## `workbench.editing.Field`

Describe one physical data member of a UDT.

**Signature:** `workbench.editing.Field (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L47) · [Declared signature](../inventory/Types.md#workbencheditingfield)

**Inputs:** name, type (builtin/name/TypeIndex), offset (bytes), optional size (bytes), access.

**Returns:** Field record.

**Errors and limitations:** Size assertion is not a substitute for source layout evidence; contradictions, duplicate names and disallowed gaps/overlaps are checked by the builder.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
f = editing.Field("value", "int32", 0, size=4)
assert f.offset == 0 and f.access == "public"
```

## `workbench.editing.Reference`

Request an lvalue or rvalue reference in a signature.

**Signature:** `workbench.editing.Reference (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/editing.py#L65) · [Declared signature](../inventory/Types.md#workbencheditingreference)

**Inputs:** target: name/index; const: qualifies referent; rvalue: True selects T&&.

**Returns:** Reference record; passed to add_procedure_type or fresh procedure.

**Errors and limitations:** Not a pointer-level const qualifier; reference to void unsupported. No runtime object is created.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
r = editing.Reference("int32", const=True)
assert r.const and not r.rvalue
```

## `workbench.enum_diagnostics.audit_type_fields`

Inspect enums, direct forward enum dependencies and virtual-function-table references.

**Signature:** `workbench.enum_diagnostics.audit_type_fields(records)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/enum_diagnostics.py#L29) · [Declared signature](../inventory/Types.md#workbenchenum_diagnosticsaudit_type_fields)

**Inputs:** records: reusable sequence of decoded TPI records.

**Returns:** Dictionary enums (headers and enumerators when decoded), forward_enum_dependencies, vfunctabs, holds and complete (no recorded holds). Vfunctab offsets remain None.

**Errors and limitations:** Incomplete field-list decoding, malformed enum identity and dangling references produce holds. No full type closure or ABI validation; complete only refers to this diagnostic.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert any(e["name"] == "ExampleState" for e in ed.audit_type_fields(records)["enums"])
```

## `workbench.enum_diagnostics.decode_enum_header`

Read the original enum identity, underlying type and field-list reference.

**Signature:** `workbench.enum_diagnostics.decode_enum_header(record)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/enum_diagnostics.py#L7) · [Declared signature](../inventory/Types.md#workbenchenum_diagnosticsdecode_enum_header)

**Inputs:** record: decoded LF_ENUM record with raw payload.

**Returns:** Dictionary index, name, unique_name (or None), properties, underlying (numeric TypeIndex), field_list, count and forward.

**Errors and limitations:** PdbError for wrong kind, invalid header or trailing bytes; malformed UTF-8 raises UnicodeError. Does not resolve the underlying type or read enumerators.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert ed.decode_enum_header(enum)["name"] == "ExampleState"
```

## `workbench.fresh.FreshTypeGraph`

Start an empty deterministic x64 CodeView TPI construction graph.

**Signature:** `workbench.fresh.FreshTypeGraph()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L26) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraph)

**Inputs:** No arguments.

**Returns:** FreshTypeGraph with a private empty editor; first user-defined TypeIndex 0x1000.

**Errors and limitations:** Not an indexed PDB writer, no DBI/IPI/symbols. Call order matters; supply verified layout/evidence externally.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
assert g.reserve("TutorialNode") == 0x1000
```

## `workbench.fresh.FreshTypeGraph.array`

Create an array from a complete element type and positive element count.

**Signature:** `workbench.fresh.FreshTypeGraph.array(element, count, *, index_type='uint32')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L90) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegrapharray)

**Inputs:** element: existing sized type; count: positive int; index_type: resolvable type, default uint32.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Same width and forward checks as Editor.add_array; total width fits uint64.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
assert g.array("uint8", 8) >= 0x1000
```

## `workbench.fresh.FreshTypeGraph.build`

Serialize and read back a standalone TPI candidate.

**Signature:** `workbench.fresh.FreshTypeGraph.build()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L274) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphbuild)

**Inputs:** No additional arguments.

**Returns:** GraphResult: tpi_bytes, indices, forward_only, record_count, candidate_only=True.

**Errors and limitations:** Checks decoded record equality, expected count/index and supported field lists; not full PDB assembly, independent LLVM validation or semantic correctness. Name map excludes anonymous records.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = fresh.FreshTypeGraph()
g.define("TutorialValue", 4, [editing.Field("value", "int32", 0)])
a, b = g.build(), g.build()
assert a.tpi_bytes == b.tpi_bytes and a.record_count == 2
```

## `workbench.fresh.FreshTypeGraph.callable_pointer`

Create a near64 pointer to a previously authored validated signature.

**Signature:** `workbench.fresh.FreshTypeGraph.callable_pointer(signature_index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L80) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphcallable_pointer)

**Inputs:** signature_index: existing callable TypeIndex.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Uses strict Editor.add_callable_pointer; no variadic/option-bearing signatures, no member-pointer ABI.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
s = g.procedure("int32", ["int32"], evidence=proof)
assert g.callable_pointer(s) > s
```

## `workbench.fresh.FreshTypeGraph.declare_methods`

Attach nonvirtual non-overloaded declarations to a complete fresh class.

**Signature:** `workbench.fresh.FreshTypeGraph.declare_methods(owner_index, methods)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L103) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphdeclare_methods)

**Inputs:** owner_index: complete fresh struct/class; methods: nonempty sequence of exact dictionaries name, signature_index, access, is_static.

**Returns:** New field-list TypeIndex; existing staged owner index retained.

**Errors and limitations:** Rejects collisions/overloads, mismatched receiver, wrong static/free signature kind, malformed existing list and count overflow. Not existing-PDB editing or vtable inference.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
o = g.define("TutorialValue", 4, [editing.Field("value", "int32", 0)])
s = g.procedure("int32", owner=o, evidence=proof)
assert g.declare_methods(o, [{"name":"get", "signature_index":s, "access":"public", "is_static":False}]) > s
```

## `workbench.fresh.FreshTypeGraph.declare_rich_methods`

Attach explicitly described overload groups and introducing virtual declarations.

**Signature:** `workbench.fresh.FreshTypeGraph.declare_rich_methods(owner_index, methods, *, _static_member=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L174) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphdeclare_rich_methods)

**Inputs:** owner_index: complete fresh struct/class; methods: rows with name, signature_index, access, is_static, method_kind (vanilla/introducing_virtual/pure_introducing_virtual), vftable_offset_bytes (None for vanilla, explicit slot otherwise); _static_member: internal encoding switch.

**Returns:** New field-list TypeIndex; overload groups may add LF_METHODLIST; owner remains at same index.

**Errors and limitations:** 1–1024 rows, up to 128 per overload group, no duplicate signatures or existing-name collisions. Virtual slots 0..65528 in 8-byte increments; no static/variadic/nonzero-option virtuals, overrides or inferred VFTable shapes.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
o = g.define("TutorialValue", 4, [editing.Field("value", "int32", 0)])
s = g.procedure("int32", owner=o, evidence=proof)
assert g.declare_rich_methods(o, [{"name":"get", "signature_index":s, "access":"public", "is_static":False, "method_kind":"vanilla", "vftable_offset_bytes":None}]) > s
```

## `workbench.fresh.FreshTypeGraph.define`

Define a UDT or complete a matching reserved identity.

**Signature:** `workbench.fresh.FreshTypeGraph.define(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L57) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphdefine)

**Inputs:** name: unique type name; size: positive native byte size; fields: Field/BitField sequence; bases: Base sequence; kind: struct/class/union; allow_gaps: permits uncovered storage explicitly; overlap_pairs: approved two-name frozensets; udt_properties: 0 or fresh-only 0x0002; property_evidence: nonempty references when asserting properties.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset). For reserve/define pair returns reserved index.

**Errors and limitations:** Requires valid referenced types, widths, access, nonoverlapping bitfields and in-bounds storage. Gaps require opt-in and external evidence; ordinary overlaps require explicitly named pairs. Unions require ordinary zero-offset arms with a maximum width equal to size and no bases. Numeric validation does not infer a layout. Nonzero UDT properties are fresh-only. A reserved name must match kind; enum reserves cannot be completed here.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
i = g.reserve("TutorialNode")
p = g.pointer(i)
assert g.define("TutorialNode", 8, [editing.Field("next", p, 0)]) == i
assert not g.build().forward_only
```

## `workbench.fresh.FreshTypeGraph.enum`

Construct a complete enum in the new graph.

**Signature:** `workbench.fresh.FreshTypeGraph.enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L69) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphenum)

**Inputs:** name: unique name; values: iterable of (enumerator name, integer value) pairs; underlying: supported integral primitive name; unique_name: optional decorated identity (requires exact_cv); exact_cv: also admits exact CodeView integral primitive names; explicit_empty_fieldlist: emit an empty list when there are no enumerators.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Rejects duplicate names, values outside signed/unsigned range, unsupported primitive and malformed names. Empty complete enums are distinct from forwards; use explicit_empty_fieldlist=True for a semantic-reader-friendly empty definition. Does not verify enumerator completeness.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
i = g.enum("TutorialState", [("Ready", 1)], underlying="uint8")
assert g.build().indices["TutorialState"] == i
```

## `workbench.fresh.FreshTypeGraph.enum_forward`

Construct an explicit empty forward enum in the new graph.

**Signature:** `workbench.fresh.FreshTypeGraph.enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L73) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphenum_forward)

**Inputs:** name: unique name; underlying: supported integral primitive; unique_name: optional decorated name; exact_cv: enables exact CV integral names and decorated identity.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Forward has count and field list zero. Default int32 is a requested underlying type, not a discovery of unknown width; choose a width only with evidence. Enum identity is not a complete enumerator inventory. Not tracked in GraphResult.forward_only (which is for reserve names).

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
i = g.enum_forward("TutorialState", underlying="uint8")
assert g.build().indices["TutorialState"] == i
```

## `workbench.fresh.FreshTypeGraph.modifier`

Qualify a target with const and/or volatile.

**Signature:** `workbench.fresh.FreshTypeGraph.modifier(target, *, const=False, volatile=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L84) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphmodifier)

**Inputs:** target: existing type/name/index; const, volatile: bool; at least one must be true.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Public wrapper rejects void even though an internal metadata profile supports a qualified-void path. Does not complete a forward type.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
assert g.modifier("uint32", volatile=True) >= 0x1000
```

## `workbench.fresh.FreshTypeGraph.operations`

Inspect the sequence of graph construction actions.

**Signature:** `workbench.fresh.FreshTypeGraph.operations (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L302) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphoperations)

**Inputs:** No arguments; read property.

**Returns:** Tuple of operation dictionaries.

**Errors and limitations:** Tuple is not a deep immutable copy; treat nested dicts as read-only. Actions record supplied assertions, not independent evidence.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = fresh.FreshTypeGraph()
g.reserve("TutorialNode")
assert g.operations[-1]["action"] == "add_forward"
```

## `workbench.fresh.FreshTypeGraph.pointer`

Create an ordinary eight-byte pointer to an existing type.

**Signature:** `workbench.fresh.FreshTypeGraph.pointer(pointee, *, const=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L77) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphpointer)

**Inputs:** pointee: builtin/name/index; const: pointer-level qualification.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Can point to incomplete UDT; callable signatures need callable_pointer. x64 only.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
i = g.reserve("TutorialNode")
assert g.pointer(i) > i
```

## `workbench.fresh.FreshTypeGraph.procedure`

Create a fresh x64 candidate function signature.

**Signature:** `workbench.fresh.FreshTypeGraph.procedure(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, allow_fresh_forward_owner=False, evidence=(), _static_member=False, _forward_static_member=False, function_options=0, option_evidence=(), variadic=False, variadic_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L93) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphprocedure)

**Inputs:** Same return_type, parameters, owner, this_const, is_static, evidence, function_options, option_evidence, variadic and variadic_evidence as Editor.add_procedure_type; allow_fresh_forward_owner: explicit receiver-only opt-in. _static_member and _forward_static_member are internal profile controls.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Bounded x64 near-C signatures. No void argument, unsupported by-value forward, const static receiver or unverified reference. Nonzero options and variadic flags are isolated-fresh-only, not ordinary existing-PDB edits. Variadic requires 1–4096 fixed parameters and zero options. No inferred source signature or ABI certification. Option 0x01 requires an admitted aggregate return and 0x02 an admitted constructor shape; options require explicit evidence. Default static encoding is LF_PROCEDURE, not owner-bound LF_MFUNCTION. Held owner/option combinations remain restricted.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
s = g.procedure("int32", ["int32"], evidence=proof)
assert s >= 0x1000
```

## `workbench.fresh.FreshTypeGraph.reference`

Create an eight-byte lvalue or rvalue reference.

**Signature:** `workbench.fresh.FreshTypeGraph.reference(referent, *, const=False, rvalue=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L87) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphreference)

**Inputs:** referent: type/name/index; const: referent qualification; rvalue: selects T&&.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Reference to void unsupported; incomplete UDT can be referenced. Booleans required.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
assert g.reference("int32", const=True) >= 0x1000
```

## `workbench.fresh.FreshTypeGraph.reserve`

Reserve a named incomplete record before constructing recursive pointers.

**Signature:** `workbench.fresh.FreshTypeGraph.reserve(name, *, kind='struct')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L50) · [Declared signature](../inventory/Types.md#workbenchfreshfreshtypegraphreserve)

**Inputs:** name: unique name; kind: struct/class/union/enum (prefer enum_forward for explicit enum width).

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Tracked forward must be completed with matching kind. Incomplete UDT by-value storage held. Enum completion not provided by define().

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = fresh.FreshTypeGraph()
i = g.reserve("TutorialNode")
assert g.build().forward_only == ("TutorialNode",) and i == 0x1000
```

## `workbench.fresh.GraphResult`

Container for a standalone TPI serialization and its name map.

**Signature:** `workbench.fresh.GraphResult (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L15) · [Declared signature](../inventory/Types.md#workbenchfreshgraphresult)

**Inputs:** tpi_bytes: bytes; indices: dict name→TypeIndex; forward_only: tuple of tracked uncompleted reserve names; record_count: int; candidate_only: bool default True. Prefer result from build().

**Returns:** Frozen GraphResult (nested indices dict remains mutable).

**Errors and limitations:** Constructor does not validate supplied bytes. forward_only tracks reserve() names, not an exhaustive list of enum forwards; candidate_only is not a certification.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
g = fresh.FreshTypeGraph()
g.reserve("TutorialNode")
result = g.build()
assert isinstance(result, fresh.GraphResult) and result.candidate_only
```

## `workbench.fresh.GraphResult.write_tpi`

Write raw standalone TPI bytes, not a PDB container.

**Signature:** `workbench.fresh.GraphResult.write_tpi(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L22) · [Declared signature](../inventory/Types.md#workbenchfreshgraphresultwrite_tpi)

**Inputs:** path: filesystem destination; choose a new output file.

**Returns:** None.

**Errors and limitations:** Uses Path.write_bytes; can overwrite existing file, does not independently validate. Parent must exist.

**Side effects:** Writes only the supplied output path.

**Example:**

```python
g = fresh.FreshTypeGraph()
g.reserve("TutorialNode")
result = g.build()
with TemporaryDirectory() as d:
    path = Path(d) / "types.tpi"
    result.write_tpi(path)
    assert path.read_bytes() == result.tpi_bytes
```

## `workbench.fresh_x86_types.X86FreshTypeGraph`

Start a standalone PE32/i386 CodeView graph.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L82) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraph)

**Inputs:** No arguments; inherits the empty graph constructor.

**Returns:** X86FreshTypeGraph; target profile WINDOWS_X86.

**Errors and limitations:** Four-byte near pointers and x86-specific signature readback; inherited layout methods do not alone prove x86 ABI. Not complete PDB assembly. Method declaration emission is held.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
assert g.reserve("TutorialNode") == 0x1000
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.array`

Create an array from a complete element type and positive element count. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.array(element, count, *, index_type='uint32')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L90) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegrapharray)

**Inputs:** element: existing sized type; count: positive int; index_type: resolvable type, default uint32.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Same width and forward checks as Editor.add_array; total width fits uint64. Use x86-sized element types; do not substitute near64 primitives.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
assert g.array("uint8", 8) >= 0x1000
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.build`

Serialize standalone x86 TPI and perform architecture-specific record checks.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.build()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L300) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphbuild)

**Inputs:** No additional arguments.

**Returns:** GraphResult as in FreshTypeGraph.build.

**Errors and limitations:** Checks each LF_POINTER, signature and supported field list against x86 primitive/index rules. Inherited methods may stage unsupported records before build rejects them. Not complete PDB or independent ABI verification.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = x86.X86FreshTypeGraph()
p = g.pointer("int32")
g.define("TutorialValue", 4, [editing.Field("ptr", p, 0)])
assert g.build().candidate_only
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.callable_pointer`

Create a four-byte near32 pointer to a validated x86 signature.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.callable_pointer(signature_index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L112) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphcallable_pointer)

**Inputs:** signature_index: existing signature in this graph.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Requires read_signature success; no inferred signature or member-pointer representation.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
s = g.procedure("void", [], evidence=proof)
assert pointer_width(g, g.callable_pointer(s)) == 4
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.declare_methods`

Reserved compatibility method; x86 method-declaration emission is held.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.declare_methods(*args, **kwargs)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L323) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphdeclare_methods)

**Inputs:** Any args/kwargs; no admitted inputs.

**Returns:** Never returns normally.

**Errors and limitations:** Always raises PdbError FRESH_X86_METHOD_DECLARATION_IPI_PENDING. x86 procedure types can be constructed separately; this is not x86 IPI or declaration support.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = x86.X86FreshTypeGraph()
expect_error(lambda: g.declare_methods(0x1000, []))
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.declare_rich_methods`

Reserved compatibility method; x86 method-declaration emission is held.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.declare_rich_methods(*args, **kwargs)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L326) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphdeclare_rich_methods)

**Inputs:** Any args/kwargs; no admitted inputs.

**Returns:** Never returns normally.

**Errors and limitations:** Always raises PdbError FRESH_X86_METHOD_DECLARATION_IPI_PENDING. x86 procedure types can be constructed separately; this is not x86 IPI or declaration support.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = x86.X86FreshTypeGraph()
expect_error(lambda: g.declare_rich_methods(0x1000, []))
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.define`

Define a UDT or complete a matching reserved identity. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.define(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L57) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphdefine)

**Inputs:** name: unique type name; size: positive native byte size; fields: Field/BitField sequence; bases: Base sequence; kind: struct/class/union; allow_gaps: permits uncovered storage explicitly; overlap_pairs: approved two-name frozensets; udt_properties: 0 or fresh-only 0x0002; property_evidence: nonempty references when asserting properties.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset). For reserve/define pair returns reserved index.

**Errors and limitations:** Requires valid referenced types, widths, access, nonoverlapping bitfields and in-bounds storage. Gaps require opt-in and external evidence; ordinary overlaps require explicitly named pairs. Unions require ordinary zero-offset arms with a maximum width equal to size and no bases. Numeric validation does not infer a layout. Nonzero UDT properties are fresh-only. A reserved name must match kind; enum reserves cannot be completed here. Inherited layout encoder does not itself enforce the x86 evidence dictionary; use define_verified_x86 for that check. Use four-byte pointer fields.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
i = g.reserve("TutorialNode")
p = g.pointer(i)
assert g.define("TutorialNode", 4, [editing.Field("next", p, 0)]) == i
assert not g.build().forward_only
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.define_verified_x86`

Check an explicit physical x86 layout witness before constructing the UDT.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.define_verified_x86(name, size, fields, *, kind='struct', alignment, evidence, bases=(), allow_gaps=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L258) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphdefine_verified_x86)

**Inputs:** name, size, fields (nonempty Field list/tuple), kind, alignment (1/2/4/8/16), evidence dict exactly source/size/alignment/members, each member name/offset in order; bases must be empty; allow_gaps for evidenced padding.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Source label must be nonempty; declared size/alignment and field offsets must match, primitive widths known, union arms offset zero. No bitfields or bases in this evidence helper. Does not validate the actual compiler source.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
p = g.pointer("int32")
i = g.define_verified_x86("TutorialValue", 4, [editing.Field("ptr", p, 0)], alignment=4, evidence={"source":"synthetic layout", "size":4, "alignment":4, "members":[{"name":"ptr", "offset":0}]})
assert g.build().indices["TutorialValue"] == i
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.enum`

Construct a complete enum in the new graph. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L69) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphenum)

**Inputs:** name: unique name; values: iterable of (enumerator name, integer value) pairs; underlying: supported integral primitive name; unique_name: optional decorated identity (requires exact_cv); exact_cv: also admits exact CodeView integral primitive names; explicit_empty_fieldlist: emit an empty list when there are no enumerators.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Rejects duplicate names, values outside signed/unsigned range, unsupported primitive and malformed names. Empty complete enums are distinct from forwards; use explicit_empty_fieldlist=True for a semantic-reader-friendly empty definition. Does not verify enumerator completeness. Choose the actual integral width rather than assuming an architecture default.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
i = g.enum("TutorialState", [("Ready", 1)], underlying="uint8")
assert g.build().indices["TutorialState"] == i
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.enum_forward`

Construct an explicit empty forward enum in the new graph. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L73) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphenum_forward)

**Inputs:** name: unique name; underlying: supported integral primitive; unique_name: optional decorated name; exact_cv: enables exact CV integral names and decorated identity.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Forward has count and field list zero. Default int32 is a requested underlying type, not a discovery of unknown width; choose a width only with evidence. Enum identity is not a complete enumerator inventory. Not tracked in GraphResult.forward_only (which is for reserve names). The x86 signature helper separately rejects by-value forwards.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
i = g.enum_forward("TutorialState", underlying="uint8")
assert g.build().indices["TutorialState"] == i
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.modifier`

Qualify a target with const and/or volatile. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.modifier(target, *, const=False, volatile=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L84) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphmodifier)

**Inputs:** target: existing type/name/index; const, volatile: bool; at least one must be true.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Public wrapper rejects void even though an internal metadata profile supports a qualified-void path. Does not complete a forward type. Use x86 target types; build applies x86-specific reference checks.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
assert g.modifier("uint32", volatile=True) >= 0x1000
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.operations`

Inspect the sequence of graph construction actions. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.operations (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L302) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphoperations)

**Inputs:** No arguments; read property.

**Returns:** Tuple of operation dictionaries.

**Errors and limitations:** Tuple is not a deep immutable copy; treat nested dicts as read-only. Actions record supplied assertions, not independent evidence. Includes x86-specific actions from overridden methods.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = x86.X86FreshTypeGraph()
g.reserve("TutorialNode")
assert g.operations[-1]["action"] == "add_forward"
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.pointer`

Create a four-byte near32 pointer.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.pointer(pointee, *, const=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L86) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphpointer)

**Inputs:** pointee: resolvable builtin/name/index (including void); const: bool pointer qualification.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Rejects unsupported primitive modes/qualifiers; no near64/far/huge. Build checks target existence.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
p = g.pointer("int32")
assert pointer_width(g, p) == 4
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.procedure`

Create and immediately read back a bounded x86 function or member signature.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.procedure(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, calling_convention=None, this_adjust=0, evidence=(), **unsupported)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L136) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphprocedure)

**Inputs:** return_type, parameters (list/tuple), owner, this_const, is_static, calling_convention (numeric), this_adjust=0, evidence (nonempty string collection); extra keyword arguments unsupported.

**Returns:** Integer signature TypeIndex.

**Errors and limitations:** Free cdecl 0, stdcall 7, fastcall 4; instance thiscall 11; static member cdecl with no receiver. Zero adjustment; no variadic/options/unsupported primitive or by-value forward. Not ABI discovery.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
s = g.procedure("int32", ["int32"], calling_convention=x86.CV_STDCALL, evidence=proof)
assert g.read_signature(s)["calling_convention"] == 7
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.read_signature`

Strictly decode an already-authored x86 function type and its references.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.read_signature(index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L201) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphread_signature)

**Inputs:** index: integer LF_PROCEDURE/LF_MFUNCTION TypeIndex in this graph.

**Returns:** Dict: index, return_type, parameters tuple, calling_convention, owner_type, this_type, is_static, argument_list_index, is_member.

**Errors and limitations:** PdbError for unsupported flags/call, missing records, mismatched arg list/receiver. No signature reconstruction from code.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
g = x86.X86FreshTypeGraph()
s = g.procedure("void", ["uint32"], evidence=proof)
assert g.read_signature(s)["return_type"] == 3
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.reference`

Create a four-byte x86 lvalue or rvalue reference.

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.reference(referent, *, const=False, rvalue=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh_x86_types.py#L97) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphreference)

**Inputs:** referent: type/name/index; const: qualifies referent; rvalue: bool.

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Void reference held; qualifiers must be bool. Build checks pointer modes and reference targets.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
p = g.reference("int32", const=True)
assert pointer_width(g, p) == 4
```

## `workbench.fresh_x86_types.X86FreshTypeGraph.reserve`

Reserve a named incomplete record before constructing recursive pointers. (Inherited implementation.)

**Signature:** `workbench.fresh_x86_types.X86FreshTypeGraph.reserve(name, *, kind='struct')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/fresh.py#L50) · [Declared signature](../inventory/Types.md#workbenchfresh_x86_typesx86freshtypegraphreserve)

**Inputs:** name: unique name; kind: struct/class/union/enum (prefer enum_forward for explicit enum width).

**Returns:** Integer TPI TypeIndex of the authored record (not a VA or byte offset).

**Errors and limitations:** Tracked forward must be completed with matching kind. Incomplete UDT by-value storage held. Enum completion not provided by define(). Use the x86 pointer/reference methods for indirection.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
g = x86.X86FreshTypeGraph()
i = g.reserve("TutorialNode")
assert g.build().forward_only == ("TutorialNode",) and i == 0x1000
```

## `workbench.graph_contract.ChangeSet`

Group proposed graph intents under one base snapshot.

**Signature:** `workbench.graph_contract.ChangeSet (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L323) · [Declared signature](../inventory/Types.md#workbenchgraph_contractchangeset)

**Inputs:** snapshot_id starting snapshot:, nonempty intents tuple, nonblank reason.

**Returns:** Frozen ChangeSet with id. Requires unique intents and no repeated non-None subjects.

**Errors and limitations:** Conflicting changes to a subject must be combined and revalidated. Underlying intent payloads can remain mutable. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.ChangeSet(snapshot.id, (intent,), changes.reason).id == changes.id
```

## `workbench.graph_contract.ChangeSet.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.ChangeSet.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L335) · [Declared signature](../inventory/Types.md#workbenchgraph_contractchangesetid)

**Inputs:** No arguments; read property.

**Returns:** String changeset: followed by lowercase SHA-256; derived from current base, intents and reason.

**Errors and limitations:** Not a raw file hash or independent evidence verification. Nested payload mutation can change this property; preflight checks original intent fingerprints.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert changes.id.startswith("changeset:")
```

## `workbench.graph_contract.ContractError`

Identify rejected graph contract assertions.

**Signature:** `workbench.graph_contract.ContractError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L27) · [Declared signature](../inventory/Types.md#workbenchgraph_contractcontracterror)

**Inputs:** Ordinary exception arguments, typically diagnostic text.

**Returns:** ValueError subclass instance.

**Errors and limitations:** Does not catch all Python errors; no implication about native PDB validity.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(gc.ContractError("example"), ValueError)
```

## `workbench.graph_contract.Edge`

Describe a graph reference between nodes, either encoded or semantic-only.

**Signature:** `workbench.graph_contract.Edge (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L188) · [Declared signature](../inventory/Types.md#workbenchgraph_contractedge)

**Inputs:** source_node, relation, target_space, target_node (None only when not supported), state, distinct nonempty evidence_ids, hold_id for partial/held, occurrence >=0. Encoded edges require nonnegative field_offset, positive field_width and byte_origin; semantic_only=True forbids these byte coordinates.

**Returns:** Frozen Edge; stable id is relation occurrence and coordinate identity, not target/state.

**Errors and limitations:** Snapshot checks endpoints, namespace, source identity and span bounds; only raw_record origin is admitted there for encoded edges. No native patch or serialization. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert edge.field_offset == 4 and edge.target_node == node_b.id
```

## `workbench.graph_contract.Edge.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Edge.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L221) · [Declared signature](../inventory/Types.md#workbenchgraph_contractedgeid)

**Inputs:** No arguments; read property.

**Returns:** String edge: followed by lowercase SHA-256; derived from source node, relation, target namespace, occurrence, byte geometry and semantic-only status (not target identity or state).

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert edge.id.startswith("edge:")
```

## `workbench.graph_contract.Edge.writable_candidate`

Check whether an edge has the minimum declared shape for a possible encoded reference edit.

**Signature:** `workbench.graph_contract.Edge.writable_candidate (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L230) · [Declared signature](../inventory/Types.md#workbenchgraph_contractedgewritable_candidate)

**Inputs:** No arguments; read property.

**Returns:** Bool: supported, not semantic_only and target_node is present.

**Errors and limitations:** Does not itself check byte span, actual bytes or transaction safety. True is not permission to write.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert edge.writable_candidate and not planned.emission_authorized
```

## `workbench.graph_contract.EditIntent`

Represent a proposed graph operation, not an applied change.

**Signature:** `workbench.graph_contract.EditIntent (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L301) · [Declared signature](../inventory/Types.md#workbenchgraph_contracteditintent)

**Inputs:** operation: add_node, replace_node, remove_node, retarget_edge, add_edge or remove_edge; subject_id and expected_revision required except adds (must be None); distinct nonempty evidence_ids; payload dict with operation-specific fields.

**Returns:** Frozen EditIntent with id and initial payload fingerprint.

**Errors and limitations:** Nested payload remains mutable; preflight checks drift. Use a fresh intent rather than editing its payload. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert intent.operation == "replace_node" and intent.expected_revision == node_a.revision
```

## `workbench.graph_contract.EditIntent.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.EditIntent.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L320) · [Declared signature](../inventory/Types.md#workbenchgraph_contracteditintentid)

**Inputs:** No arguments; read property.

**Returns:** String intent: followed by lowercase SHA-256; derived from current operation, subject, revision, evidence and payload.

**Errors and limitations:** Not a raw file hash or independent evidence verification. Nested payload mutation can change this property; preflight checks original intent fingerprints.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert intent.id.startswith("intent:")
```

## `workbench.graph_contract.Evidence`

Record the supplied claim and byte coordinates supporting a graph relationship or record.

**Signature:** `workbench.graph_contract.Evidence (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L121) · [Declared signature](../inventory/Types.md#workbenchgraph_contractevidence)

**Inputs:** source_id, claim, record_sha256, record_byte_start >=0, record_byte_width >0; byte_origin: raw_record, payload_after_kind, source_declaration or independent_oracle; optional record_locator: node identity.

**Returns:** Frozen Evidence with content-derived id.

**Errors and limitations:** Validates shape, not bytes or truth of claim. Snapshot validates referenced source and applicable record locator. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert ev_a.record_locator == loc_a.id
```

## `workbench.graph_contract.Evidence.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Evidence.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L142) · [Declared signature](../inventory/Types.md#workbenchgraph_contractevidenceid)

**Inputs:** No arguments; read property.

**Returns:** String evidence: followed by lowercase SHA-256; derived from claim, record hash, coordinate range and provenance.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert ev_a.id.startswith("evidence:")
```

## `workbench.graph_contract.Hold`

Record a reason a graph subject is partial, unresolved or unsupported.

**Signature:** `workbench.graph_contract.Hold (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L146) · [Declared signature](../inventory/Types.md#workbenchgraph_contracthold)

**Inputs:** source_id, kind (one of HOLD_KINDS), subject_id, nonempty reason, distinct evidence_ids tuple (may be empty).

**Returns:** Frozen Hold with id. Kinds include unknown_leaf, unsupported_geometry, ambiguous_identity, malformed_reference, dangling_reference, insufficient_evidence and unverified_abi.

**Errors and limitations:** Snapshot checks that holds are referenced by their subjects; a standalone Hold is not an applied state transition. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert hold.kind == "insufficient_evidence"
```

## `workbench.graph_contract.Hold.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Hold.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L159) · [Declared signature](../inventory/Types.md#workbenchgraph_contractholdid)

**Inputs:** No arguments; read property.

**Returns:** String hold: followed by lowercase SHA-256; derived from source, hold kind, subject, reason and evidence.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert hold.id.startswith("hold:")
```

## `workbench.graph_contract.Location`

Identify a record by its coordinate namespace and original source.

**Signature:** `workbench.graph_contract.Location (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L62) · [Declared signature](../inventory/Types.md#workbenchgraph_contractlocation)

**Inputs:** source_id; space: tpi, ipi, module_symbol, global_symbol, raw_stream, public_index or draft. Optional nonnegative stream/type_index/record_offset/module/ordinal/segment/section_offset; required fields depend on namespace. Types require stream and index >=0x1000; module records require stream/module/offset; stream records require stream/offset; public indexes require stream/ordinal; draft uses ordinal only. Segment and section_offset must be supplied together.

**Returns:** Frozen Location, with identity() and id. Address labels and physical offsets need not be identity components.

**Errors and limitations:** No PE section mapping or record existence check. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Location(source.id, "tpi", stream=2, type_index=0x1000).id == loc_a.id
```

## `workbench.graph_contract.Location.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Location.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L117) · [Declared signature](../inventory/Types.md#workbenchgraph_contractlocationid)

**Inputs:** No arguments; read property.

**Returns:** String node: followed by lowercase SHA-256; derived from namespace-specific identity() components.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert loc_a.id.startswith("node:")
```

## `workbench.graph_contract.Location.identity`

Return the namespace-specific identity components used to identify a graph node.

**Signature:** `workbench.graph_contract.Location.identity() -> dict`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L100) · [Declared signature](../inventory/Types.md#workbenchgraph_contractlocationidentity)

**Inputs:** No arguments beyond Location.

**Returns:** Fresh dict with source_id and space, plus stream/type_index for TPI/IPI, stream/module/record_offset for module symbols, stream/ordinal for public index, ordinal for draft, or stream/record_offset for other stream spaces.

**Errors and limitations:** Excludes address labels and type record offsets from identity; not a runtime address or content fingerprint.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert loc_a.identity()["type_index"] == 0x1000
```

## `workbench.graph_contract.Node`

Represent one source-located graph record and its evidence-backed planning state.

**Signature:** `workbench.graph_contract.Node (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L163) · [Declared signature](../inventory/Types.md#workbenchgraph_contractnode)

**Inputs:** location: Location; record_kind; state supported/partial/held; raw_sha256; positive raw_size; nonempty distinct evidence_ids; hold_id required unless supported.

**Returns:** Frozen Node; id is location.id; revision changes with content/metadata.

**Errors and limitations:** Supplied record hash and size are not checked against actual file bytes. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Node(loc_a, "synthetic A", "supported", raw_a, 8, (ev_a.id,)).id == node_a.id
```

## `workbench.graph_contract.Node.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Node.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L180) · [Declared signature](../inventory/Types.md#workbenchgraph_contractnodeid)

**Inputs:** No arguments; read property.

**Returns:** String node: followed by lowercase SHA-256; derived from Location.id, independent of record revision.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert node_a.id.startswith("node:")
```

## `workbench.graph_contract.Node.revision`

Identify the current declared node contents for optimistic edit-intent checks.

**Signature:** `workbench.graph_contract.Node.revision (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L184) · [Declared signature](../inventory/Types.md#workbenchgraph_contractnoderevision)

**Inputs:** No arguments; read property.

**Returns:** SHA-256 hex of canonical serialized node fields, including location, evidence and hold.

**Errors and limitations:** Revision is not the raw record hash and cannot certify file identity.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert len(node_a.revision) == 64 and node_a.revision != node_a.raw_sha256
```

## `workbench.graph_contract.Preflight`

Hold the result of graph-intent validation.

**Signature:** `workbench.graph_contract.Preflight (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L338) · [Declared signature](../inventory/Types.md#workbenchgraph_contractpreflight)

**Inputs:** changeset_id, base_snapshot_id, valid_for_graph_planning, emission_authorized, reasons, affected_streams, invalidation_domains, draft_node_ids, rollback_required=True.

**Returns:** Frozen Preflight result record. Use preflight() to obtain a computed result.

**Errors and limitations:** Manual construction is not validation. Real preflight always sets emission_authorized=False.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(planned, gc.Preflight) and not planned.emission_authorized
```

## `workbench.graph_contract.preflight`

Evaluate a proposed change set against a pinned graph without applying it.

**Signature:** `workbench.graph_contract.preflight(snapshot: Snapshot, changes: ChangeSet) -> Preflight`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L350) · [Declared signature](../inventory/Types.md#workbenchgraph_contractpreflight)

**Inputs:** snapshot: Snapshot; changes: ChangeSet. Revisions, evidence provenance, operation payload, namespace and supported state are checked; payload fields depend on operation.

**Returns:** Preflight with valid_for_graph_planning, reasons, affected_streams, invalidation_domains, draft_node_ids and rollback_required. emission_authorized is always False.

**Errors and limitations:** Stale snapshot/revision, mutated payload, unsupported edge, unresolved endpoint, unproven deletion or cross-source edits can produce reasons. Does not execute changes, rebuild indexes or validate native bytes.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
result = gc.preflight(snapshot, changes)
assert result.valid_for_graph_planning and not result.emission_authorized
```

## `workbench.graph_contract.Preflight.to_dict`

Export graph-planning outcome for a report or JSON serialization.

**Signature:** `workbench.graph_contract.Preflight.to_dict() -> dict`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L348) · [Declared signature](../inventory/Types.md#workbenchgraph_contractpreflightto_dict)

**Inputs:** No additional arguments.

**Returns:** Dataclass field dictionary; tuple fields remain tuples until serialized.

**Errors and limitations:** A positive planning result is not a native writer authorization.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert planned.to_dict()["emission_authorized"] is False
```

## `workbench.graph_contract.Snapshot`

Validate and group immutable graph facts in canonical identity order.

**Signature:** `workbench.graph_contract.Snapshot (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L234) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsnapshot)

**Inputs:** sources, evidence, holds, nodes, edges: tuples sorted by each item id. Prefer snapshot_of for automatic sorting.

**Returns:** Frozen Snapshot with content-derived id and to_dict report. Checks distinct identities, referenced source/evidence, holds, endpoints, target namespaces, same-source relationships and encoded byte bounds.

**Errors and limitations:** Rejects orphan holds and inconsistent references; does not read underlying PDB, prove graph completeness or authorize edits. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(snapshot, gc.Snapshot)
```

## `workbench.graph_contract.Snapshot.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Snapshot.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L281) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsnapshotid)

**Inputs:** No arguments; read property.

**Returns:** String snapshot: followed by lowercase SHA-256; derived from schema version and canonical contents.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert snapshot.id.startswith("snapshot:")
```

## `workbench.graph_contract.Snapshot.to_dict`

Export the graph and its derived identifiers as a dictionary.

**Signature:** `workbench.graph_contract.Snapshot.to_dict() -> dict`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L284) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsnapshotto_dict)

**Inputs:** No additional arguments.

**Returns:** schema_version, sources, evidence, holds, nodes, edges, snapshot_id. Evidence/hold/node/edge rows carry ids; nodes carry revision; edges carry writable_candidate. asdict preserves tuple values until JSON serialization.

**Errors and limitations:** Not a native PDB, reconstructed metadata writer envelope or independent source validation.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert snapshot.to_dict()["snapshot_id"] == snapshot.id
```

## `workbench.graph_contract.snapshot_of`

Sort graph objects by identity and construct a validated Snapshot.

**Signature:** `workbench.graph_contract.snapshot_of(sources, evidence, holds, nodes, edges) -> Snapshot`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L292) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsnapshot_of)

**Inputs:** sources, evidence, holds, nodes, edges: iterables of the corresponding contract objects.

**Returns:** Snapshot with canonically ordered tuples.

**Errors and limitations:** All Snapshot validation applies; sorting does not repair conflicting or missing evidence.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert gc.snapshot_of([source], [ev_b, ev_a], [], [node_a, node_b], [edge]).id == snapshot.id
```

## `workbench.graph_contract.Source`

Describe one immutable source identity for a graph contract.

**Signature:** `workbench.graph_contract.Source (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L46) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsource)

**Inputs:** pdb_sha256: lowercase SHA-256; producer/provenance: nonempty labels; pe_sha256: optional lowercase SHA-256.

**Returns:** Frozen Source; id derives from all declared fields.

**Errors and limitations:** Does not open or hash the specified file; caller must verify supplied hashes and labels. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Source(source.pdb_sha256, source.producer, source.provenance).id == source.id
```

## `workbench.graph_contract.Source.id`

Read the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Source.id (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/graph_contract.py#L58) · [Declared signature](../inventory/Types.md#workbenchgraph_contractsourceid)

**Inputs:** No arguments; read property.

**Returns:** String source: followed by lowercase SHA-256; derived from all source declaration fields.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert source.id.startswith("source:")
```

## `workbench.layout.align_up`

Round a nonnegative byte count up to a power-of-two boundary.

**Signature:** `workbench.layout.align_up(value, alignment)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/layout.py#L10) · [Declared signature](../inventory/Types.md#workbenchlayoutalign_up)

**Inputs:** value: nonnegative integer; alignment: positive power of two.

**Returns:** Integer rounded value; unchanged if already aligned.

**Errors and limitations:** ValueError for invalid sizes or alignment. This does not discover the target ABI alignment.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout.align_up(5, 4) == 8
```

## `workbench.layout.check_spans`

Report gaps, overlaps and out-of-bounds byte spans.

**Signature:** `workbench.layout.check_spans(size, spans, allow_overlaps=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/layout.py#L15) · [Declared signature](../inventory/Types.md#workbenchlayoutcheck_spans)

**Inputs:** size: declared nonnegative integer; spans: iterable of Span or dictionaries with name/offset/size; allow_overlaps: if true, overlap does not fail no_overlap.

**Returns:** Dictionary: within_bounds, no_overlap, gaps [{offset,size}], overlaps and out_of_bounds [{name,offset,end}], members and declared_size.

**Errors and limitations:** ValueError for negative size/extent; invalid dictionaries may raise TypeError. Gaps can be padding or missing fields. Overlap list remains present even when allowed. No ABI certification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout.check_spans(8, spans)["gaps"] == []
assert layout.check_spans(8, [layout.Span("x", 0, 4)])["gaps"] == [{"offset": 4, "size": 4}]
```

## `workbench.layout.Span`

Describe the byte extent of one named field or storage region.

**Signature:** `workbench.layout.Span (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/layout.py#L5) · [Declared signature](../inventory/Types.md#workbenchlayoutspan)

**Inputs:** name: str label; offset: byte start; size: byte length.

**Returns:** Frozen Span dataclass. Construction alone does not validate the extent.

**Errors and limitations:** check_spans performs extent checks later; no bit-level or alignment semantics.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert layout.Span("field", 4, 2).offset == 4
```

## `workbench.layout_audit.audit`

Inventory encoded native UDT layout facts and explicitly hold unsupported geometry.

**Signature:** `workbench.layout_audit.audit(records)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/layout_audit.py#L7) · [Declared signature](../inventory/Types.md#workbenchlayout_auditaudit)

**Inputs:** records: reusable sequence of decoded TPI records.

**Returns:** Dictionary schema workbench.layout_audit.v1 with candidate_only, type_count, types sorted by index, holds and cannot_certify_from_codeview_alone. Type rows carry size, forward, unknown alignment, members, bases, enum_dependencies, optional nested_declarations and holds.

**Errors and limitations:** Unknown field lists, unresolved indices, virtual-base geometry and vfunctab offsets are held, not guessed. Encoded fields do not certify original source completeness.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout_audit.audit(records)["cannot_certify_from_codeview_alone"]
```

## `workbench.signatures.classify`

Triage supplied public rows for signature review without claiming certification.

**Signature:** `workbench.signatures.classify(publics, certified_owners, existing_addresses=(), *, name='name', address='va', exact_start='exact_pdata_start', owner='simple_method_owner', max_rows=None, known_indirect_types=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/signatures.py#L120) · [Declared signature](../inventory/Types.md#workbenchsignaturesclassify)

**Inputs:** publics: iterable of dictionaries; certified_owners: allowed owner names; existing_addresses: skip set; name/address/exact_start/owner: configurable row keys; max_rows: nonnegative limit or None; known_indirect_types: optional independent name allowlist.

**Returns:** (results, stats). Results include name,address,rva,source_record_id,status REVIEW_READY or HELD,reasons,signature dict or None. Stats: scanned,already_certified,review_ready,held,recognized.

**Errors and limitations:** ValueError for invalid max_rows; required row keys can raise KeyError. Caller must independently establish function starts and owner/type evidence. Skipped existing addresses have no result row.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
rows, counts = sig.classify(publics, [])
assert rows[0]["status"] == "HELD" and counts["held"] == 1
```

## `workbench.signatures.decode_extended`

Extend the bounded member decoder to simple named pointers/references and primitive pointers.

**Signature:** `workbench.signatures.decode_extended(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/signatures.py#L74) · [Declared signature](../inventory/Types.md#workbenchsignaturesdecode_extended)

**Inputs:** name: decorated name string.

**Returns:** Signature or None; indirect_types lists named dependencies, sorted and deduplicated. Up to 12 explicit arguments.

**Errors and limitations:** Unsupported manglings, by-value UDTs, enums, backreferences and complex return forms remain held. Named indirect targets are not independently validated.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert sig.decode_extended(extended).parameters == ("int*",)
```

## `workbench.signatures.decode_member`

Decode a limited MSVC x64 member decorated name with primitive return and fixed primitive parameters.

**Signature:** `workbench.signatures.decode_member(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/signatures.py#L32) · [Declared signature](../inventory/Types.md#workbenchsignaturesdecode_member)

**Inputs:** name: decorated name string, or empty/None for no match.

**Returns:** Signature or None. Access, virtual/member kind, const receiver, prototype and register/stack locations are decoded from the admitted spelling.

**Errors and limitations:** Not a general demangler. Does not support templates, nested owners, constructors, arbitrary ABI or complex return conventions.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert sig.decode_member(decorated).prototype == "int Example::Get() const"
```

## `workbench.signatures.review_decompiler`

Compare a candidate signature with decompiler text using limited heuristics.

**Signature:** `workbench.signatures.review_decompiler(signature, inferred_prototype)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/signatures.py#L156) · [Declared signature](../inventory/Types.md#workbenchsignaturesreview_decompiler)

**Inputs:** signature: Signature or falsey; inferred_prototype: textual prototype or falsey.

**Returns:** Sorted unique list of possible return-width, argument-count or missing indirect-type flags; empty if no detected conflict.

**Errors and limitations:** Naive text parsing is not a C++ parser or ABI authority. No flags is not proof of agreement; decompiler may expose receiver separately.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert "POSSIBLE_RETURN_WIDTH_CONFLICT" in sig.review_decompiler(signature, "__int64 Get()")
```

## `workbench.signatures.Signature`

Represent a decoded candidate signature in the bounded MSVC x64 member grammar.

**Signature:** `workbench.signatures.Signature (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/signatures.py#L17) · [Declared signature](../inventory/Types.md#workbenchsignaturessignature)

**Inputs:** decorated, name, owner, return_type, parameters tuple, receiver_const, access, method_type, prototype; abi defaults to windows_x64_member_this_rcx; argument_locations, return_location, indirect_types optional.

**Returns:** Frozen Signature dataclass. Parameters exclude the receiver; argument locations describe explicit source parameters.

**Errors and limitations:** Manual construction validates no ABI facts. Not a complete C++ type graph or emission input.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(signature, sig.Signature)
```

## `workbench.type_record_views.TypeRecordViews`

Build a bounded on-demand index of original TPI or IPI record locations.

**Signature:** `workbench.type_record_views.TypeRecordViews(pdb, *, stream, expected_source_sha256, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/type_record_views.py#L29) · [Declared signature](../inventory/Types.md#workbenchtype_record_viewstyperecordviews)

**Inputs:** pdb: open PDB; stream: TPI or IPI; expected_source_sha256: exact lowercase 64-character hash; max_source_bytes, max_stream_bytes, max_records and window_bytes: positive budgets (caps 1 GiB, 512 MiB, 2,000,000 and 1 MiB).

**Returns:** TypeRecordViews containing stream geometry, first/end indices, offsets, lengths and kinds. Construction indexes frames without fully decoding the stream.

**Errors and limitations:** PdbError for source mismatch, missing stream, malformed header/framing or exceeded budgets. Keep PDB open and unchanged; does not certify producer hashes.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
v = TypeRecordViews(pdb, stream="TPI", expected_source_sha256=pin)
assert v.first_index <= record.index < v.end_index
```

## `workbench.type_record_views.TypeRecordViews.inspect`

Fetch selected original type records, preserving record identity and bounded raw bytes.

**Signature:** `workbench.type_record_views.TypeRecordViews.inspect(indices, *, include_raw=False, max_selected=32, max_output_bytes=1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/type_record_views.py#L104) · [Declared signature](../inventory/Types.md#workbenchtype_record_viewstyperecordviewsinspect)

**Inputs:** indices: list/tuple of unique integer indices within view; include_raw: bool; max_selected: 1–10,000; max_output_bytes: 1 byte–16 MiB.

**Returns:** Report with source hash, stream geometry, index memory bytes, records_decoded and records in requested order. Each record includes type_index, stream_offset, raw_length, kind, record_sha256, name, size, forward, field_list and optional raw_hex. Flags explicitly deny write/promotion authorization and producer/cross-stream verification.

**Errors and limitations:** PdbError for invalid selection, budget, stale source or malformed record. Budget counts record bytes (double for raw hex), not exact JSON serialized size.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
result = view.inspect([record.index], include_raw=True)
assert not result["write_authorized"] and result["records"][0]["name"] == "ExampleRecord"
```

## `workbench.types.TypeIndex`

Index decoded type records by exact numeric index and original name.

**Signature:** `workbench.types.TypeIndex(records)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/types.py#L5) · [Declared signature](../inventory/Types.md#workbenchtypestypeindex)

**Inputs:** records: iterable of decoded TypeRecord objects. Supply one namespace, normally TPI; the constructor reads records twice, so use a reusable sequence, not a one-shot iterator.

**Returns:** TypeIndex with by_index dictionary and by_name lists. Duplicate index keys overwrite earlier rows in by_index. Names can map to multiple records.

**Errors and limitations:** No uniqueness, namespace or semantic validation. Does not resolve aliases or forward references.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert TypeIndex(records).get(record.index) is record
```

## `workbench.types.TypeIndex.find`

Look up all records with an exact type name.

**Signature:** `workbench.types.TypeIndex.find(name, include_forward=True)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/types.py#L15) · [Declared signature](../inventory/Types.md#workbenchtypestypeindexfind)

**Inputs:** name: case-sensitive key; include_forward: when false, exclude records with forward flag.

**Returns:** List of matching records in original order; empty list if no match.

**Errors and limitations:** Not a demangler or unambiguous resolution; distinguish multiple complete matches and namespaces.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert types.find("ExampleRecord", False)[0].index == record.index
```

## `workbench.types.TypeIndex.from_pdb`

Build a name/index lookup from the PDB’s decoded TPI stream.

**Signature:** `workbench.types.TypeIndex.from_pdb(p)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/types.py#L13) · [Declared signature](../inventory/Types.md#workbenchtypestypeindexfrom_pdb)

**Inputs:** p: open PDB instance.

**Returns:** TypeIndex containing the returned TPI records, not IPI identities.

**Errors and limitations:** Missing or malformed TPI may fail in the PDB reader; no certification of type semantics.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
assert TypeIndex.from_pdb(pdb).find("ExampleRecord", False)[0].index == record.index
```

## `workbench.types.TypeIndex.get`

Look up one numeric TypeIndex in the supplied index.

**Signature:** `workbench.types.TypeIndex.get(index)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/types.py#L18) · [Declared signature](../inventory/Types.md#workbenchtypestypeindexget)

**Inputs:** index: key from the same type namespace.

**Returns:** Decoded record, or None if absent.

**Errors and limitations:** Simple built-in CodeView types are not ordinary TPI records; None does not necessarily mean invalid type.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert types.get(record.index) is record
```

## `workbench.types.TypeIndex.members`

Decode the referenced field list of a complete type.

**Signature:** `workbench.types.TypeIndex.members(record, *, allow_nested=True)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/types.py#L20) · [Declared signature](../inventory/Types.md#workbenchtypestypeindexmembers)

**Inputs:** record: decoded type; allow_nested: permit supported LF_NESTTYPE declarations (default True).

**Returns:** Tuple (list of Member rows, complete_decode boolean). Missing or forward field list yields ([], False). Nested declarations have no instance offset. Dangling nested references make complete_decode false.

**Errors and limitations:** Unknown subrecords stop decoding; a True result is not proof of complete layout, valid alignment or source semantics.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
rows, decoded = types.members(record)
assert decoded and rows[0].offset == 0
```
