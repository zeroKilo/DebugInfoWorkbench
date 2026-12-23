# Types — API reference

[API categories](INDEX.md) · [Inspection examples](../../examples/api_reference_type_inspection.py) · [Construction examples](../../examples/api_reference_type_construction.py)

This category covers all inventoried type inspection, layout and dependency diagnostics, graph planning, and candidate editing. See [type layout](../concepts/TYPE_LAYOUT.md), [CodeView](../concepts/CODEVIEW.md), [ABI](../concepts/ABI.md) and [evidence](../concepts/EVIDENCE.md).

**Choose the appropriate path:** use `TypeIndex` to inspect native records; use graph contracts to plan evidence-backed edits; use `Editor` with a separate output path for supported existing-PDB changes; use the [unified in-memory PDB model](../guides/pdb/UNIFIED_CREATION.md) for new x86/x64 type declarations. Metadata-driven generation, indexing and independent validation are separate stages. Never interpret a successful layout check as proof of the original source or ABI.

The linked inspection script supplies the variables for the original 51 fragments. The construction script supplies imports and variables for the 31 Editor fragments. Its declarations and proof strings are explicitly synthetic, not research about the bundled PDB. Existing-PDB examples stage isolated candidates and use temporary paths; the fixture remains unchanged. Negative examples for repair/association APIs demonstrate held input, not a qualified positive transaction. Run the scripts from the repository root before adapting fragments.

## `workbench.dependencies.Graph.add`

workbench.dependencies.Graph.addAdd a directed edge and ensure both endpoints exist in both maps.

**Signature:** `workbench.dependencies.Graph.add(a, b)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:74](../../workbench/dependencies.py#L74)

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

## `workbench.editing.Editor.add_array`

workbench.editing.Editor.add_arrayDescribe a fixed-size contiguous array.

**Signature:** `workbench.editing.Editor.add_array(element, count, *, index_type='uint32')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:464](../../workbench/editing.py#L464)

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

workbench.editing.Editor.add_callable_pointerCreate an ordinary near64 pointer to an existing callable signature.

**Signature:** `workbench.editing.Editor.add_callable_pointer(signature_index: int, *, pointer_width: int=8) -> int`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:365](../../workbench/editing.py#L365)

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

workbench.editing.Editor.add_enumAuthor a complete enum with explicit enumerators.

**Signature:** `workbench.editing.Editor.add_enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:727](../../workbench/editing.py#L727)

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

workbench.editing.Editor.add_enum_forwardCreate an empty forward enum with an explicit underlying primitive.

**Signature:** `workbench.editing.Editor.add_enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:712](../../workbench/editing.py#L712)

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

workbench.editing.Editor.add_forwardReserve an incomplete type identity.

**Signature:** `workbench.editing.Editor.add_forward(name, *, kind='struct')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:489](../../workbench/editing.py#L489)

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

workbench.editing.Editor.add_modifierAppend a modifier that qualifies the target itself.

**Signature:** `workbench.editing.Editor.add_modifier(target, *, const=False, volatile=False, _fresh_void=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:400](../../workbench/editing.py#L400)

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

workbench.editing.Editor.add_pointerAppend an ordinary eight-byte near64 pointer record.

**Signature:** `workbench.editing.Editor.add_pointer(pointee, *, const=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:321](../../workbench/editing.py#L321)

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

workbench.editing.Editor.add_procedure_typeAuthor a candidate function or method type without binding a function address.

**Signature:** `workbench.editing.Editor.add_procedure_type(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, evidence=(), _allow_staged_forward=False, _fresh_static_member=False, _forward_static_member=False, function_options=0, option_evidence=(), variadic=False, variadic_evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1079](../../workbench/editing.py#L1079)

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

workbench.editing.Editor.add_referenceBuild an eight-byte lvalue/rvalue reference record.

**Signature:** `workbench.editing.Editor.add_reference(referent, *, const=False, rvalue=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:416](../../workbench/editing.py#L416)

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

workbench.editing.Editor.add_structureAuthor a complete UDT using explicit physical layout.

**Signature:** `workbench.editing.Editor.add_structure(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:646](../../workbench/editing.py#L646)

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

## `workbench.editing.Editor.add_vtshape`

workbench.editing.Editor.add_vtshapeAppend an LF_VTSHAPE (0x000a) record from generic slot kinds.

**Signature:** `workbench.editing.Editor.add_vtshape(slots)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:336](../../workbench/editing.py#L336)

**Inputs:** slots — a non-empty sequence of slot-kind integers (0 near, 1 far, 2 near32, 3 far32, 4 unused, 5 near64), or one integer count of near64 slots. Descriptors are packed two per byte, the first slot in the high nibble.

**Returns:** Integer TPI TypeIndex of the new LF_VTSHAPE record.

**Errors and limitations:** Rejects non-integers, values outside 0..5 and empty sequences. The caller supplies the slot descriptor evidence; it does not infer a vtable shape from code or certify an ABI.

**Side effects:** Appends one TPI record in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
vts = ed.add_vtshape([5, 5])
assert ed.by_index[vts].kind == codeview.LF_VTSHAPE
```

## `workbench.layout.align_up`

workbench.layout.align_upRound a nonnegative byte count up to a power-of-two boundary.

**Signature:** `workbench.layout.align_up(value, alignment)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/layout.py:10](../../workbench/layout.py#L10)

**Inputs:** value: nonnegative integer; alignment: positive power of two.

**Returns:** Integer rounded value; unchanged if already aligned.

**Errors and limitations:** ValueError for invalid sizes or alignment. This does not discover the target ABI alignment.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout.align_up(5, 4) == 8
```

## `workbench.editing.Editor.apply_type_repair_batch`

workbench.editing.Editor.apply_type_repair_batchStage a batch only after all rows pass repair assessment.

**Signature:** `workbench.editing.Editor.apply_type_repair_batch(plan)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1003](../../workbench/editing.py#L1003)

**Inputs:** plan: nonempty list/tuple of dictionaries; name, action (replace_complete or downgrade_forward), evidence with source and abi; optional exact type_index and unique_name for disambiguation. Replacement needs original size, Field/BitField and Base lists; allow_gaps requires gap_source evidence. A replace_complete row may set same_layout_vfptr_repair=True to admit a same-size/same-layout native vfptr repair on a UDT with by-value (even nested) descendants: the new field list must be the old layout minus exactly one LF_MEMBER pointer field plus VFuncTab/LF_ONEMETHOD entries, with the only gap equal to that pointer field span.

**Returns:** Dict: status=staged_candidate_only, count and affected_indices.

**Errors and limitations:** Only supported complete struct/class records; no duplicate targets, unsupported properties or unproved identity. Replacement preserves size and index; downgrade refuses by-value dependencies and nonempty IPI. No general TypeIndex relocation. same_layout_vfptr_repair holds as same_layout_vfptr_repair_layout_changed, _requires_vfunctab, _requires_onemethod, _removed_field_not_pointer, _coverage_changed or _slot_offset_out_of_range when the exact layout-preservation conditions fail. Raises on held assessment.

**Side effects:** Stages records and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
start = ed.next_index
expect_error(lambda: ed.apply_type_repair_batch([]))
assert ed.next_index == start
```

## `workbench.editing.Editor.assess_procedure_association`

workbench.editing.Editor.assess_procedure_associationTriage an existing S_PROCREF-backed untyped procedure.

**Signature:** `workbench.editing.Editor.assess_procedure_association(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1222](../../workbench/editing.py#L1222)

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

workbench.editing.Editor.assess_public_procedure_associationAssess one public-only association without creating records.

**Signature:** `workbench.editing.Editor.assess_public_procedure_association(name, segment, offset, procedure_index, *, length=None, module_index=None, evidence=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1350](../../workbench/editing.py#L1350)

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

workbench.editing.Editor.assess_public_procedure_batchCheck every requested public association and cross-row range conflicts.

**Signature:** `workbench.editing.Editor.assess_public_procedure_batch(requests)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1368](../../workbench/editing.py#L1368)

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

workbench.editing.Editor.assess_type_repair_batchAssess a bounded batch of same-index repairs without applying it.

**Signature:** `workbench.editing.Editor.assess_type_repair_batch(plan)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:905](../../workbench/editing.py#L905)

**Inputs:** plan: nonempty list/tuple of dictionaries; name, action (replace_complete or downgrade_forward), evidence with source and abi; optional exact type_index and unique_name for disambiguation. Replacement needs original size, Field/BitField and Base lists; allow_gaps requires gap_source evidence. A replace_complete row may set same_layout_vfptr_repair=True to admit a same-size/same-layout native vfptr repair on a UDT with by-value (even nested) descendants: the new field list must be the old layout minus exactly one LF_MEMBER pointer field plus VFuncTab/LF_ONEMETHOD entries, with the only gap equal to that pointer field span.

**Returns:** Dict: status ready/held, holds, affected_indices, changed_streams, rows (serialized raw/extras for ready), candidate_only and general_namespace_relocation=False; empty input has shorter held report.

**Errors and limitations:** Only supported complete struct/class records; no duplicate targets, unsupported properties or unproved identity. Replacement preserves size and index; downgrade refuses by-value dependencies and nonempty IPI. No general TypeIndex relocation. same_layout_vfptr_repair holds as same_layout_vfptr_repair_layout_changed, _requires_vfunctab, _requires_onemethod, _removed_field_not_pointer, _coverage_changed or _slot_offset_out_of_range when the exact layout-preservation conditions fail.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
ed = editing.edit(source)
assert ed.assess_type_repair_batch([])["status"] == "held"
```

## `workbench.editing.Editor.associate_public_procedure`

workbench.editing.Editor.associate_public_procedureStage one qualified public-only association using the batch implementation.

**Signature:** `workbench.editing.Editor.associate_public_procedure(name, segment, offset, procedure_index, *, length, module_index, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1361](../../workbench/editing.py#L1361)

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

workbench.editing.Editor.associate_public_procedure_batchStage all public-only associations atomically after assessment.

**Signature:** `workbench.editing.Editor.associate_public_procedure_batch(requests)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1431](../../workbench/editing.py#L1431)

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

workbench.editing.Editor.associate_verified_procedureStage a type-slot patch via an exact existing procedure reference, optionally with a module-procedure `this` local.

**Signature:** `workbench.editing.Editor.associate_verified_procedure(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False, this_register=None, this_offset=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1266](../../workbench/editing.py#L1266)

**Inputs:** name: exact symbol spelling; segment: one-based section number; offset: section-relative byte offset; procedure_index: newly authored LF_PROCEDURE/LF_MFUNCTION TypeIndex. evidence and targeted_public: same as assess_procedure_association. this_register and this_offset: optional caller-verified `this` local location (MSVC x64 zero-argument control: register 0x14f = RSP, offset 8; this_offset defaults to 0).

**Returns:** Dict: status=linked, candidate_only=True, module_stream, type_index and identity; when a `this` local was inserted also this_local with type_index (the LF_MFUNCTION this type), register, offset and name.

**Errors and limitations:** Requires ready_to_link assessment; any hold raises PdbError. this_offset without this_register, an invalid register/offset, or this_register with a type other than a newly authored non-static member LF_MFUNCTION (LF_PROCEDURE or a static member, this type 0) raise PdbError. When this_register is given, an S_REGREL32 `this` child is inserted before the module procedure's S_END, shifting following scope pParent/pEnd/pNext references, the matching S_PROCREF/S_LPROCREF module offsets in the same module and that module's DBI cbSyms; save() writes the modified module, symbol and DBI (stream 3) streams and validation recomputes them byte-exactly from the recorded this_local descriptor. Without this_register the previous type-slot-only patch is unchanged (and no this local is written). Existing already-typed module procedures still cannot be re-typed. Does not certify the prototype or synthesize missing boundaries.

**Side effects:** Stages records, module/symbol/DBI stream replacements and operation-log entries in memory only; no source file changes.

**Example:**

```python
ed = editing.edit(source)
s = ed.add_procedure_type("int32", [], evidence=proof)
expect_error(lambda: ed.associate_verified_procedure("Absent", 1, 0, s))
assert not ed.module_links
```

## `workbench.layout_audit.audit`

workbench.layout_audit.auditInventory encoded native UDT layout facts and explicitly hold unsupported geometry.

**Signature:** `workbench.layout_audit.audit(records)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/layout_audit.py:7](../../workbench/layout_audit.py#L7)

**Inputs:** records: reusable sequence of decoded TPI records.

**Returns:** Dictionary schema workbench.layout_audit.v1 with candidate_only, type_count, types sorted by index, holds and cannot_certify_from_codeview_alone. Type rows carry size, forward, unknown alignment, members, bases, enum_dependencies, optional nested_declarations and holds.

**Errors and limitations:** Unknown field lists, unresolved indices, virtual-base geometry and vfunctab offsets are held, not guessed. Encoded fields do not certify original source completeness.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout_audit.audit(records)["cannot_certify_from_codeview_alone"]
```

## `workbench.enum_diagnostics.audit_type_fields`

workbench.enum_diagnostics.audit_type_fieldsInspect enums, direct forward enum dependencies and virtual-function-table references.

**Signature:** `workbench.enum_diagnostics.audit_type_fields(records)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/enum_diagnostics.py:29](../../workbench/enum_diagnostics.py#L29)

**Inputs:** records: reusable sequence of decoded TPI records.

**Returns:** Dictionary enums (headers and enumerators when decoded), forward_enum_dependencies, vfunctabs, holds and complete (no recorded holds). Vfunctab offsets remain None.

**Errors and limitations:** Incomplete field-list decoding, malformed enum identity and dangling references produce holds. No full type closure or ABI validation; complete only refers to this diagnostic.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert any(e["name"] == "ExampleState" for e in ed.audit_type_fields(records)["enums"])
```

## `workbench.editing.Base`

workbench.editing.BaseDescribe an explicitly observed nonvirtual base-class subobject.

**Signature:** `workbench.editing.Base (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:102](../../workbench/editing.py#L102)

**Constructor:** dataclass fields.

**Declared fields:** `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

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

workbench.editing.BitFieldDescribe a bitfield inside a known integral storage unit.

**Signature:** `workbench.editing.BitField (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:55](../../workbench/editing.py#L55)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `underlying_type: int | str`, `storage_offset: int`, `bit_length: int`, `bit_position: int`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `underlying_type: int | str`, `storage_offset: int`, `bit_length: int`, `bit_position: int`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `underlying_type: int | str`, `storage_offset: int`, `bit_length: int`, `bit_position: int`, `access: str`.

**Inputs:** name, underlying_type, storage_offset (bytes), bit_length and bit_position (bits within unit), access.

**Returns:** BitField record with those values.

**Errors and limitations:** Builder requires supported integral primitive, positive bit length, in-bounds storage and disjoint masks in each unit. It does not derive compiler bit ordering.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
f = editing.BitField("enabled", "uint32", 0, 1, 0)
assert f.bit_length == 1 and f.storage_offset == 0
```

## `workbench.editing.Editor.build_tpi`

workbench.editing.Editor.build_tpiSerialize the staged original and new type records into a candidate TPI stream.

**Signature:** `workbench.editing.Editor.build_tpi()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1460](../../workbench/editing.py#L1460)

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

## `workbench.graph_contract.ChangeSet`

workbench.graph_contract.ChangeSetGroup proposed graph intents under one base snapshot.

**Signature:** `workbench.graph_contract.ChangeSet (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:323](../../workbench/graph_contract.py#L323)

**Constructor:** dataclass fields.

**Declared fields:** `snapshot_id: str`, `intents: tuple[EditIntent, ...]`, `reason: str`.

**Constructor:** dataclass fields.

**Declared fields:** `snapshot_id: str`, `intents: tuple[EditIntent, ...]`, `reason: str`.

**Constructor:** dataclass fields.

**Declared fields:** `snapshot_id: str`, `intents: tuple[EditIntent, ...]`, `reason: str`.

**Inputs:** snapshot_id starting snapshot:, nonempty intents tuple, nonblank reason.

**Returns:** Frozen ChangeSet with id. Requires unique intents and no repeated non-None subjects.

**Errors and limitations:** Conflicting changes to a subject must be combined and revalidated. Underlying intent payloads can remain mutable. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.ChangeSet(snapshot.id, (intent,), changes.reason).id == changes.id
```

## `workbench.layout.check_spans`

workbench.layout.check_spansReport gaps, overlaps and out-of-bounds byte spans.

**Signature:** `workbench.layout.check_spans(size, spans, allow_overlaps=False)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/layout.py:15](../../workbench/layout.py#L15)

**Inputs:** size: declared nonnegative integer; spans: iterable of Span or dictionaries with name/offset/size; allow_overlaps: if true, overlap does not fail no_overlap.

**Returns:** Dictionary: within_bounds, no_overlap, gaps [{offset,size}], overlaps and out_of_bounds [{name,offset,end}], members and declared_size.

**Errors and limitations:** ValueError for negative size/extent; invalid dictionaries may raise TypeError. Gaps can be padding or missing fields. Overlap list remains present even when allowed. No ABI certification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert layout.check_spans(8, spans)["gaps"] == []
assert layout.check_spans(8, [layout.Span("x", 0, 4)])["gaps"] == [{"offset": 4, "size": 4}]
```

## `workbench.signatures.classify`

workbench.signatures.classifyTriage supplied public rows for signature review without claiming certification.

**Signature:** `workbench.signatures.classify(publics, certified_owners, existing_addresses=(), *, name='name', address='va', exact_start='exact_pdata_start', owner='simple_method_owner', max_rows=None, known_indirect_types=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/signatures.py:120](../../workbench/signatures.py#L120)

**Inputs:** publics: iterable of dictionaries; certified_owners: allowed owner names; existing_addresses: skip set; name/address/exact_start/owner: configurable row keys; max_rows: nonnegative limit or None; known_indirect_types: optional independent name allowlist.

**Returns:** (results, stats). Results include name,address,rva,source_record_id,status REVIEW_READY or HELD,reasons,signature dict or None. Stats: scanned,already_certified,review_ready,held,recognized.

**Errors and limitations:** ValueError for invalid max_rows; required row keys can raise KeyError. Caller must independently establish function starts and owner/type evidence. Skipped existing addresses have no result row.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
rows, counts = sig.classify(publics, [])
assert rows[0]["status"] == "HELD" and counts["held"] == 1
```

## `workbench.editing.Editor.complete_enum_forward`

workbench.editing.Editor.complete_enum_forwardComplete an enum without moving its existing TypeIndex.

**Signature:** `workbench.editing.Editor.complete_enum_forward(name, enumerators, underlying, evidence)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:743](../../workbench/editing.py#L743)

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

workbench.editing.Editor.complete_enum_unknown_underlying_forwardRepair an empty T_VOID enum forward to an independently established integral type at its original index.

**Signature:** `workbench.editing.Editor.complete_enum_unknown_underlying_forward(name, enumerators, underlying, *, evidence, owners)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:797](../../workbench/editing.py#L797)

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

workbench.editing.Editor.complete_forwardComplete a unique existing or staged UDT forward at the same index.

**Signature:** `workbench.editing.Editor.complete_forward(name, size, fields=(), *, bases=(), allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:661](../../workbench/editing.py#L661)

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

## `workbench.dependencies.Graph.components`

workbench.dependencies.Graph.componentsGroup strongly connected vertices in deterministic dependency-first order using iterative traversal, useful for detecting cycles.

**Signature:** `workbench.dependencies.Graph.components()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:113](../../workbench/dependencies.py#L113)

**Inputs:** No additional arguments.

**Returns:** List of sorted vertex lists, including singleton components. Traversal visits sorted vertices and neighbors.

**Errors and limitations:** Identifiers must be mutually sortable. Recursive traversal may reach Python recursion limits on deep graphs. A singleton may have a self edge.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
g = dep.Graph([("A", "B"), ("B", "A")])
assert g.components() == [["A", "B"]]
```

## `workbench.graph_contract.ContractError`

workbench.graph_contract.ContractErrorIdentify rejected graph contract assertions.

**Signature:** `workbench.graph_contract.ContractError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:27](../../workbench/graph_contract.py#L27)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Ordinary exception arguments, typically diagnostic text.

**Returns:** ValueError subclass instance.

**Errors and limitations:** Does not catch all Python errors; no implication about native PDB validity.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(gc.ContractError("example"), ValueError)
```

## `workbench.enum_diagnostics.decode_enum_header`

workbench.enum_diagnostics.decode_enum_headerRead the original enum identity, underlying type and field-list reference.

**Signature:** `workbench.enum_diagnostics.decode_enum_header(record)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/enum_diagnostics.py:7](../../workbench/enum_diagnostics.py#L7)

**Inputs:** record: decoded LF_ENUM record with raw payload.

**Returns:** Dictionary index, name, unique_name (or None), properties, underlying (numeric TypeIndex), field_list, count and forward.

**Errors and limitations:** PdbError for wrong kind, invalid header or trailing bytes; malformed UTF-8 raises UnicodeError. Does not resolve the underlying type or read enumerators.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert ed.decode_enum_header(enum)["name"] == "ExampleState"
```

## `workbench.signatures.decode_extended`

workbench.signatures.decode_extendedExtend the bounded member decoder to simple named pointers/references and primitive pointers.

**Signature:** `workbench.signatures.decode_extended(name)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/signatures.py:74](../../workbench/signatures.py#L74)

**Inputs:** name: decorated name string.

**Returns:** Signature or None; indirect_types lists named dependencies, sorted and deduplicated. Up to 12 explicit arguments.

**Errors and limitations:** Unsupported manglings, by-value UDTs, enums, backreferences and complex return forms remain held. Named indirect targets are not independently validated.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert sig.decode_extended(extended).parameters == ("int*",)
```

## `workbench.signatures.decode_member`

workbench.signatures.decode_memberDecode a limited MSVC x64 member decorated name with primitive return and fixed primitive parameters.

**Signature:** `workbench.signatures.decode_member(name)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/signatures.py:32](../../workbench/signatures.py#L32)

**Inputs:** name: decorated name string, or empty/None for no match.

**Returns:** Signature or None. Access, virtual/member kind, const receiver, prototype and register/stack locations are decoded from the admitted spelling.

**Errors and limitations:** Not a general demangler. Does not support templates, nested owners, constructors, arbitrary ABI or complex return conventions.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert sig.decode_member(decorated).prototype == "int Example::Get() const"
```

## `workbench.dependencies.Graph.dependencies`

workbench.dependencies.Graph.dependenciesFind all transitive dependencies of one vertex.

**Signature:** `workbench.dependencies.Graph.dependencies(node)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:88](../../workbench/dependencies.py#L88)

**Inputs:** node: graph key.

**Returns:** Set of reachable dependencies, excluding node itself even in a cycle. Unknown node gives empty set.

**Errors and limitations:** Does not distinguish incomplete records, edge kinds or pointer versus by-value use.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.dependencies("owner") == {"member", "leaf"}
```

## `workbench.dependencies.Graph.dependents`

workbench.dependencies.Graph.dependentsFind all vertices transitively depending on one vertex.

**Signature:** `workbench.dependencies.Graph.dependents(node)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:90](../../workbench/dependencies.py#L90)

**Inputs:** node: graph key.

**Returns:** Set of transitive dependents excluding node. Unknown node gives empty set.

**Errors and limitations:** Reverse graph reachability is not evidence that native type edits are safe.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.dependents("leaf") == {"owner", "member"}
```

## `workbench.graph_contract.Edge`

workbench.graph_contract.EdgeDescribe a graph reference between nodes, either encoded or semantic-only.

**Signature:** `workbench.graph_contract.Edge (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:188](../../workbench/graph_contract.py#L188)

**Constructor:** dataclass fields.

**Declared fields:** `source_node: str`, `relation: str`, `target_space: str`, `target_node: str | None`, `state: str`, `evidence_ids: tuple[str, ...]`, `field_offset: int | None`, `field_width: int | None`, `byte_origin: str | None`, `semantic_only: bool`, `hold_id: str | None`, `occurrence: int`.

**Constructor:** dataclass fields.

**Declared fields:** `source_node: str`, `relation: str`, `target_space: str`, `target_node: str | None`, `state: str`, `evidence_ids: tuple[str, ...]`, `field_offset: int | None`, `field_width: int | None`, `byte_origin: str | None`, `semantic_only: bool`, `hold_id: str | None`, `occurrence: int`.

**Constructor:** dataclass fields.

**Declared fields:** `source_node: str`, `relation: str`, `target_space: str`, `target_node: str | None`, `state: str`, `evidence_ids: tuple[str, ...]`, `field_offset: int | None`, `field_width: int | None`, `byte_origin: str | None`, `semantic_only: bool`, `hold_id: str | None`, `occurrence: int`.

**Inputs:** source_node, relation, target_space, target_node (None only when not supported), state, distinct nonempty evidence_ids, hold_id for partial/held, occurrence >=0. Encoded edges require nonnegative field_offset, positive field_width and byte_origin; semantic_only=True forbids these byte coordinates.

**Returns:** Frozen Edge; stable id is relation occurrence and coordinate identity, not target/state.

**Errors and limitations:** Snapshot checks endpoints, namespace, source identity and span bounds; only raw_record origin is admitted there for encoded edges. No native patch or serialization. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert edge.field_offset == 4 and edge.target_node == node_b.id
```

## `workbench.editing.edit`

workbench.editing.editConvenience constructor for an existing-PDB Editor.

**Signature:** `workbench.editing.edit(source)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1536](../../workbench/editing.py#L1536)

**Inputs:** source: filesystem PDB path.

**Returns:** Editor instance.

**Errors and limitations:** Same bounded format and immutable-input requirements as Editor.

**Side effects:** Read-only; no candidate is published.

**Example:**

```python
assert isinstance(editing.edit(source), editing.Editor)
```

## `workbench.graph_contract.EditIntent`

workbench.graph_contract.EditIntentRepresent a proposed graph operation, not an applied change.

**Signature:** `workbench.graph_contract.EditIntent (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:301](../../workbench/graph_contract.py#L301)

**Constructor:** dataclass fields.

**Declared fields:** `operation: str`, `subject_id: str | None`, `expected_revision: str | None`, `evidence_ids: tuple[str, ...]`, `payload: dict`.

**Constructor:** dataclass fields.

**Declared fields:** `operation: str`, `subject_id: str | None`, `expected_revision: str | None`, `evidence_ids: tuple[str, ...]`, `payload: dict`.

**Constructor:** dataclass fields.

**Declared fields:** `operation: str`, `subject_id: str | None`, `expected_revision: str | None`, `evidence_ids: tuple[str, ...]`, `payload: dict`.

**Inputs:** operation: add_node, replace_node, remove_node, retarget_edge, add_edge or remove_edge; subject_id and expected_revision required except adds (must be None); distinct nonempty evidence_ids; payload dict with operation-specific fields.

**Returns:** Frozen EditIntent with id and initial payload fingerprint.

**Errors and limitations:** Nested payload remains mutable; preflight checks drift. Use a fresh intent rather than editing its payload. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert intent.operation == "replace_node" and intent.expected_revision == node_a.revision
```

## `workbench.editing.Editor`

workbench.editing.EditorOpen a supported existing PDB for staged candidate construction.

**Signature:** `workbench.editing.Editor(source)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:212](../../workbench/editing.py#L212)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** source: path to PDB on disk, not a ctx archive member name.

**Returns:** Editor with original_stream, header, records, by_index/by_name, appends, replacements, operations and indexed_metadata.

**Errors and limitations:** PdbError for unsupported TPI index base or hash layout, malformed records or missing TPI. Treat source as immutable during editing; do not mutate internal state directly.

**Side effects:** Reads source then closes it; later association/save calls reopen it. Nothing is written by constructor.

**Example:**

```python
ed = editing.Editor(source)
assert ed.next_index == ed.header["end_index"]
```

## `workbench.graph_contract.Evidence`

workbench.graph_contract.EvidenceRecord the supplied claim and byte coordinates supporting a graph relationship or record.

**Signature:** `workbench.graph_contract.Evidence (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:121](../../workbench/graph_contract.py#L121)

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `claim: str`, `record_sha256: str`, `record_byte_start: int`, `record_byte_width: int`, `byte_origin: str`, `record_locator: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `claim: str`, `record_sha256: str`, `record_byte_start: int`, `record_byte_width: int`, `byte_origin: str`, `record_locator: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `claim: str`, `record_sha256: str`, `record_byte_start: int`, `record_byte_width: int`, `byte_origin: str`, `record_locator: str | None`.

**Inputs:** source_id, claim, record_sha256, record_byte_start >=0, record_byte_width >0; byte_origin: raw_record, payload_after_kind, source_declaration or independent_oracle; optional record_locator: node identity.

**Returns:** Frozen Evidence with content-derived id.

**Errors and limitations:** Validates shape, not bytes or truth of claim. Snapshot validates referenced source and applicable record locator. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert ev_a.record_locator == loc_a.id
```

## `workbench.editing.Field`

workbench.editing.FieldDescribe one physical data member of a UDT.

**Signature:** `workbench.editing.Field (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:47](../../workbench/editing.py#L47)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

**Inputs:** name, type (builtin/name/TypeIndex), offset (bytes), optional size (bytes), access.

**Returns:** Field record.

**Errors and limitations:** Size assertion is not a substitute for source layout evidence; contradictions, duplicate names and disallowed gaps/overlaps are checked by the builder.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
f = editing.Field("value", "int32", 0, size=4)
assert f.offset == 0 and f.access == "public"
```

## `workbench.types.TypeIndex.find`

workbench.types.TypeIndex.findLook up all records with an exact type name.

**Signature:** `workbench.types.TypeIndex.find(name, include_forward=True)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/types.py:15](../../workbench/types.py#L15)

**Inputs:** name: case-sensitive key; include_forward: when false, exclude records with forward flag.

**Returns:** List of matching records in original order; empty list if no match.

**Errors and limitations:** Not a demangler or unambiguous resolution; distinguish multiple complete matches and namespaces.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert types.find("ExampleRecord", False)[0].index == record.index
```

## `workbench.types.TypeIndex.from_pdb`

workbench.types.TypeIndex.from_pdbBuild a name/index lookup from the PDB’s decoded TPI stream.

**Signature:** `workbench.types.TypeIndex.from_pdb(p)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/types.py:13](../../workbench/types.py#L13)

**Inputs:** p: open PDB instance.

**Returns:** TypeIndex containing the returned TPI records, not IPI identities.

**Errors and limitations:** Missing or malformed TPI may fail in the PDB reader; no certification of type semantics.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
assert TypeIndex.from_pdb(pdb).find("ExampleRecord", False)[0].index == record.index
```

## `workbench.types.TypeIndex.get`

workbench.types.TypeIndex.getLook up one numeric TypeIndex in the supplied index.

**Signature:** `workbench.types.TypeIndex.get(index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/types.py:18](../../workbench/types.py#L18)

**Inputs:** index: key from the same type namespace.

**Returns:** Decoded record, or None if absent.

**Errors and limitations:** Simple built-in CodeView types are not ordinary TPI records; None does not necessarily mean invalid type.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert types.get(record.index) is record
```

## `workbench.dependencies.Graph`

workbench.dependencies.GraphCreate a directed dependency graph, where A → B means A depends on B.

**Signature:** `workbench.dependencies.Graph(edges=())`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:69](../../workbench/dependencies.py#L69)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** edges: iterable of (owner, dependency) pairs with hashable vertices; use mutually sortable identifiers for reporting.

**Returns:** Graph with edges and reverse dictionaries of sets. Only vertices appearing in edges are registered.

**Errors and limitations:** Not a native type parser or a validator; distinguish by-value dependencies from pointer dependencies when constructing the edges.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert dep.Graph([("A", "B")]).dependencies("A") == {"B"}
```

## `workbench.graph_contract.Hold`

workbench.graph_contract.HoldRecord a reason a graph subject is partial, unresolved or unsupported.

**Signature:** `workbench.graph_contract.Hold (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:146](../../workbench/graph_contract.py#L146)

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `kind: str`, `subject_id: str`, `reason: str`, `evidence_ids: tuple[str, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `kind: str`, `subject_id: str`, `reason: str`, `evidence_ids: tuple[str, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `kind: str`, `subject_id: str`, `reason: str`, `evidence_ids: tuple[str, ...]`.

**Inputs:** source_id, kind (one of HOLD_KINDS), subject_id, nonempty reason, distinct evidence_ids tuple (may be empty).

**Returns:** Frozen Hold with id. Kinds include unknown_leaf, unsupported_geometry, ambiguous_identity, malformed_reference, dangling_reference, insufficient_evidence and unverified_abi.

**Errors and limitations:** Snapshot checks that holds are referenced by their subjects; a standalone Hold is not an applied state transition. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert hold.kind == "insufficient_evidence"
```

## `workbench.graph_contract.ChangeSet.id`

workbench.graph_contract.ChangeSet.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.ChangeSet.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:335](../../workbench/graph_contract.py#L335)

**Inputs:** No arguments; read property.

**Returns:** String changeset: followed by lowercase SHA-256; derived from current base, intents and reason.

**Errors and limitations:** Not a raw file hash or independent evidence verification. Nested payload mutation can change this property; preflight checks original intent fingerprints.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert changes.id.startswith("changeset:")
```

## `workbench.graph_contract.Edge.id`

workbench.graph_contract.Edge.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Edge.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:221](../../workbench/graph_contract.py#L221)

**Inputs:** No arguments; read property.

**Returns:** String edge: followed by lowercase SHA-256; derived from source node, relation, target namespace, occurrence, byte geometry and semantic-only status (not target identity or state).

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert edge.id.startswith("edge:")
```

## `workbench.graph_contract.EditIntent.id`

workbench.graph_contract.EditIntent.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.EditIntent.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:320](../../workbench/graph_contract.py#L320)

**Inputs:** No arguments; read property.

**Returns:** String intent: followed by lowercase SHA-256; derived from current operation, subject, revision, evidence and payload.

**Errors and limitations:** Not a raw file hash or independent evidence verification. Nested payload mutation can change this property; preflight checks original intent fingerprints.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert intent.id.startswith("intent:")
```

## `workbench.graph_contract.Evidence.id`

workbench.graph_contract.Evidence.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Evidence.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:142](../../workbench/graph_contract.py#L142)

**Inputs:** No arguments; read property.

**Returns:** String evidence: followed by lowercase SHA-256; derived from claim, record hash, coordinate range and provenance.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert ev_a.id.startswith("evidence:")
```

## `workbench.graph_contract.Hold.id`

workbench.graph_contract.Hold.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Hold.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:159](../../workbench/graph_contract.py#L159)

**Inputs:** No arguments; read property.

**Returns:** String hold: followed by lowercase SHA-256; derived from source, hold kind, subject, reason and evidence.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert hold.id.startswith("hold:")
```

## `workbench.graph_contract.Location.id`

workbench.graph_contract.Location.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Location.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:117](../../workbench/graph_contract.py#L117)

**Inputs:** No arguments; read property.

**Returns:** String node: followed by lowercase SHA-256; derived from namespace-specific identity() components.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert loc_a.id.startswith("node:")
```

## `workbench.graph_contract.Node.id`

workbench.graph_contract.Node.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Node.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:180](../../workbench/graph_contract.py#L180)

**Inputs:** No arguments; read property.

**Returns:** String node: followed by lowercase SHA-256; derived from Location.id, independent of record revision.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert node_a.id.startswith("node:")
```

## `workbench.graph_contract.Snapshot.id`

workbench.graph_contract.Snapshot.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Snapshot.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:281](../../workbench/graph_contract.py#L281)

**Inputs:** No arguments; read property.

**Returns:** String snapshot: followed by lowercase SHA-256; derived from schema version and canonical contents.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert snapshot.id.startswith("snapshot:")
```

## `workbench.graph_contract.Source.id`

workbench.graph_contract.Source.idRead the deterministic graph contract identifier.

**Signature:** `workbench.graph_contract.Source.id (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:58](../../workbench/graph_contract.py#L58)

**Inputs:** No arguments; read property.

**Returns:** String source: followed by lowercase SHA-256; derived from all source declaration fields.

**Errors and limitations:** Not a raw file hash or independent evidence verification.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert source.id.startswith("source:")
```

## `workbench.graph_contract.Location.identity`

workbench.graph_contract.Location.identityReturn the namespace-specific identity components used to identify a graph node.

**Signature:** `workbench.graph_contract.Location.identity() -> dict`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:100](../../workbench/graph_contract.py#L100)

**Inputs:** No arguments beyond Location.

**Returns:** Fresh dict with source_id and space, plus stream/type_index for TPI/IPI, stream/module/record_offset for module symbols, stream/ordinal for public index, ordinal for draft, or stream/record_offset for other stream spaces.

**Errors and limitations:** Excludes address labels and type record offsets from identity; not a runtime address or content fingerprint.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert loc_a.identity()["type_index"] == 0x1000
```

## `workbench.type_record_views.TypeRecordViews.inspect`

workbench.type_record_views.TypeRecordViews.inspectFetch selected original type records, preserving record identity and bounded raw bytes.

**Signature:** `workbench.type_record_views.TypeRecordViews.inspect(indices, *, include_raw=False, max_selected=32, max_output_bytes=1024 * 1024)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/type_record_views.py:104](../../workbench/type_record_views.py#L104)

**Inputs:** indices: list/tuple of unique integer indices within view; include_raw: bool; max_selected: 1–10,000; max_output_bytes: 1 byte–16 MiB.

**Returns:** Report with source hash, stream geometry, index memory bytes, records_decoded and records in requested order. Each record includes type_index, stream_offset, raw_length, kind, record_sha256, name, size, forward, field_list and optional raw_hex. Flags explicitly deny write/promotion authorization and producer/cross-stream verification.

**Errors and limitations:** PdbError for invalid selection, budget, stale source or malformed record. Budget counts record bytes (double for raw hex), not exact JSON serialized size.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
result = view.inspect([record.index], include_raw=True)
assert not result["write_authorized"] and result["records"][0]["name"] == "ExampleRecord"
```

## `workbench.editing.Editor.link_direct_procedure`

workbench.editing.Editor.link_direct_procedureStage a type-slot update in an existing untyped inline procedure record.

**Signature:** `workbench.editing.Editor.link_direct_procedure(name, segment, offset, procedure_index)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1191](../../workbench/editing.py#L1191)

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

## `workbench.graph_contract.Location`

workbench.graph_contract.LocationIdentify a record by its coordinate namespace and original source.

**Signature:** `workbench.graph_contract.Location (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:62](../../workbench/graph_contract.py#L62)

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `space: str`, `stream: int | None`, `type_index: int | None`, `record_offset: int | None`, `module: int | None`, `ordinal: int | None`, `segment: int | None`, `section_offset: int | None`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `space: str`, `stream: int | None`, `type_index: int | None`, `record_offset: int | None`, `module: int | None`, `ordinal: int | None`, `segment: int | None`, `section_offset: int | None`.

**Constructor:** dataclass fields.

**Declared fields:** `source_id: str`, `space: str`, `stream: int | None`, `type_index: int | None`, `record_offset: int | None`, `module: int | None`, `ordinal: int | None`, `segment: int | None`, `section_offset: int | None`.

**Inputs:** source_id; space: tpi, ipi, module_symbol, global_symbol, raw_stream, public_index or draft. Optional nonnegative stream/type_index/record_offset/module/ordinal/segment/section_offset; required fields depend on namespace. Types require stream and index >=0x1000; module records require stream/module/offset; stream records require stream/offset; public indexes require stream/ordinal; draft uses ordinal only. Segment and section_offset must be supplied together.

**Returns:** Frozen Location, with identity() and id. Address labels and physical offsets need not be identity components.

**Errors and limitations:** No PE section mapping or record existence check. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Location(source.id, "tpi", stream=2, type_index=0x1000).id == loc_a.id
```

## `workbench.types.TypeIndex.members`

workbench.types.TypeIndex.membersDecode the referenced field list of a complete type.

**Signature:** `workbench.types.TypeIndex.members(record, *, allow_nested=True, follow_continuations=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/types.py:55](../../workbench/types.py#L55)

**Inputs:** record: decoded type; allow_nested: permit supported LF_NESTTYPE declarations (default True); follow_continuations: follow LF_INDEX-linked LF_FIELDLIST fragments (default False).

**Returns:** Tuple (list of Member rows, complete_decode boolean). Missing or forward field list yields ([], False). Nested declarations have no instance offset. Dangling nested references make complete_decode false.

**Errors and limitations:** Unknown subrecords stop decoding; a True result is not proof of complete layout, valid alignment or source semantics.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
rows, decoded = types.members(record)
assert decoded and rows[0].offset == 0
```

## `workbench.editing.Editor.next_index`

workbench.editing.Editor.next_indexInspect the TypeIndex that would be allocated next.

**Signature:** `workbench.editing.Editor.next_index (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:261](../../workbench/editing.py#L261)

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

## `workbench.graph_contract.Node`

workbench.graph_contract.NodeRepresent one source-located graph record and its evidence-backed planning state.

**Signature:** `workbench.graph_contract.Node (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:163](../../workbench/graph_contract.py#L163)

**Constructor:** dataclass fields.

**Declared fields:** `location: Location`, `record_kind: str`, `state: str`, `raw_sha256: str`, `raw_size: int`, `evidence_ids: tuple[str, ...]`, `hold_id: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `location: Location`, `record_kind: str`, `state: str`, `raw_sha256: str`, `raw_size: int`, `evidence_ids: tuple[str, ...]`, `hold_id: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `location: Location`, `record_kind: str`, `state: str`, `raw_sha256: str`, `raw_size: int`, `evidence_ids: tuple[str, ...]`, `hold_id: str | None`.

**Inputs:** location: Location; record_kind; state supported/partial/held; raw_sha256; positive raw_size; nonempty distinct evidence_ids; hold_id required unless supported.

**Returns:** Frozen Node; id is location.id; revision changes with content/metadata.

**Errors and limitations:** Supplied record hash and size are not checked against actual file bytes. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Node(loc_a, "synthetic A", "supported", raw_a, 8, (ev_a.id,)).id == node_a.id
```

## `workbench.graph_contract.Preflight`

workbench.graph_contract.PreflightHold the result of graph-intent validation.

**Signature:** `workbench.graph_contract.Preflight (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:338](../../workbench/graph_contract.py#L338)

**Constructor:** dataclass fields.

**Declared fields:** `changeset_id: str`, `base_snapshot_id: str`, `valid_for_graph_planning: bool`, `emission_authorized: bool`, `reasons: tuple[str, ...]`, `affected_streams: tuple[int, ...]`, `invalidation_domains: tuple[str, ...]`, `draft_node_ids: tuple[str, ...]`, `rollback_required: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `changeset_id: str`, `base_snapshot_id: str`, `valid_for_graph_planning: bool`, `emission_authorized: bool`, `reasons: tuple[str, ...]`, `affected_streams: tuple[int, ...]`, `invalidation_domains: tuple[str, ...]`, `draft_node_ids: tuple[str, ...]`, `rollback_required: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `changeset_id: str`, `base_snapshot_id: str`, `valid_for_graph_planning: bool`, `emission_authorized: bool`, `reasons: tuple[str, ...]`, `affected_streams: tuple[int, ...]`, `invalidation_domains: tuple[str, ...]`, `draft_node_ids: tuple[str, ...]`, `rollback_required: bool`.

**Inputs:** changeset_id, base_snapshot_id, valid_for_graph_planning, emission_authorized, reasons, affected_streams, invalidation_domains, draft_node_ids, rollback_required=True.

**Returns:** Frozen Preflight result record. Use preflight() to obtain a computed result.

**Errors and limitations:** Manual construction is not validation. Real preflight always sets emission_authorized=False.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(planned, gc.Preflight) and not planned.emission_authorized
```

## `workbench.graph_contract.preflight`

workbench.graph_contract.preflightEvaluate a proposed change set against a pinned graph without applying it.

**Signature:** `workbench.graph_contract.preflight(snapshot: Snapshot, changes: ChangeSet) -> Preflight`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:350](../../workbench/graph_contract.py#L350)

**Inputs:** snapshot: Snapshot; changes: ChangeSet. Revisions, evidence provenance, operation payload, namespace and supported state are checked; payload fields depend on operation.

**Returns:** Preflight with valid_for_graph_planning, reasons, affected_streams, invalidation_domains, draft_node_ids and rollback_required. emission_authorized is always False.

**Errors and limitations:** Stale snapshot/revision, mutated payload, unsupported edge, unresolved endpoint, unproven deletion or cross-source edits can produce reasons. Does not execute changes, rebuild indexes or validate native bytes.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
result = gc.preflight(snapshot, changes)
assert result.valid_for_graph_planning and not result.emission_authorized
```

## `workbench.editing.Reference`

workbench.editing.ReferenceRequest an lvalue or rvalue reference in a signature.

**Signature:** `workbench.editing.Reference (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:91](../../workbench/editing.py#L91)

**Constructor:** dataclass fields.

**Declared fields:** `target: int | str`, `const: bool`, `rvalue: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `target: int | str`, `const: bool`, `rvalue: bool`.

**Constructor:** dataclass fields.

**Declared fields:** `target: int | str`, `const: bool`, `rvalue: bool`.

**Inputs:** target: name/index; const: qualifies referent; rvalue: True selects T&&.

**Returns:** Reference record; passed to add_procedure_type or fresh procedure.

**Errors and limitations:** Not a pointer-level const qualifier; reference to void unsupported. No runtime object is created.

**Side effects:** Constructs a frozen Python record only; validation of layout occurs when submitted to a builder.

**Example:**

```python
r = editing.Reference("int32", const=True)
assert r.const and not r.rvalue
```

## `workbench.signatures.review_decompiler`

workbench.signatures.review_decompilerCompare a candidate signature with decompiler text using limited heuristics.

**Signature:** `workbench.signatures.review_decompiler(signature, inferred_prototype)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/signatures.py:156](../../workbench/signatures.py#L156)

**Inputs:** signature: Signature or falsey; inferred_prototype: textual prototype or falsey.

**Returns:** Sorted unique list of possible return-width, argument-count or missing indirect-type flags; empty if no detected conflict.

**Errors and limitations:** Naive text parsing is not a C++ parser or ABI authority. No flags is not proof of agreement; decompiler may expose receiver separately.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert "POSSIBLE_RETURN_WIDTH_CONFLICT" in sig.review_decompiler(signature, "__int64 Get()")
```

## `workbench.graph_contract.Node.revision`

workbench.graph_contract.Node.revisionIdentify the current declared node contents for optimistic edit-intent checks.

**Signature:** `workbench.graph_contract.Node.revision (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:184](../../workbench/graph_contract.py#L184)

**Inputs:** No arguments; read property.

**Returns:** SHA-256 hex of canonical serialized node fields, including location, evidence and hold.

**Errors and limitations:** Revision is not the raw record hash and cannot certify file identity.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert len(node_a.revision) == 64 and node_a.revision != node_a.raw_sha256
```

## `workbench.editing.Editor.save`

workbench.editing.Editor.saveWrite and validate a separate PDB candidate from staged changes.

**Signature:** `workbench.editing.Editor.save(output)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:1477](../../workbench/editing.py#L1477)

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

## `workbench.signatures.Signature`

workbench.signatures.SignatureRepresent a decoded candidate signature in the bounded MSVC x64 member grammar.

**Signature:** `workbench.signatures.Signature (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/signatures.py:17](../../workbench/signatures.py#L17)

**Constructor:** dataclass fields.

**Declared fields:** `decorated: str`, `name: str`, `owner: str`, `return_type: str`, `parameters: tuple`, `receiver_const: bool`, `access: str`, `method_type: str`, `prototype: str`, `abi: str`, `argument_locations: tuple`, `return_location: str`, `indirect_types: tuple`.

**Constructor:** dataclass fields.

**Declared fields:** `decorated: str`, `name: str`, `owner: str`, `return_type: str`, `parameters: tuple`, `receiver_const: bool`, `access: str`, `method_type: str`, `prototype: str`, `abi: str`, `argument_locations: tuple`, `return_location: str`, `indirect_types: tuple`.

**Constructor:** dataclass fields.

**Declared fields:** `decorated: str`, `name: str`, `owner: str`, `return_type: str`, `parameters: tuple`, `receiver_const: bool`, `access: str`, `method_type: str`, `prototype: str`, `abi: str`, `argument_locations: tuple`, `return_location: str`, `indirect_types: tuple`.

**Inputs:** decorated, name, owner, return_type, parameters tuple, receiver_const, access, method_type, prototype; abi defaults to windows_x64_member_this_rcx; argument_locations, return_location, indirect_types optional.

**Returns:** Frozen Signature dataclass. Parameters exclude the receiver; argument locations describe explicit source parameters.

**Errors and limitations:** Manual construction validates no ABI facts. Not a complete C++ type graph or emission input.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(signature, sig.Signature)
```

## `workbench.graph_contract.Snapshot`

workbench.graph_contract.SnapshotValidate and group immutable graph facts in canonical identity order.

**Signature:** `workbench.graph_contract.Snapshot (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:234](../../workbench/graph_contract.py#L234)

**Constructor:** dataclass fields.

**Declared fields:** `sources: tuple[Source, ...]`, `evidence: tuple[Evidence, ...]`, `holds: tuple[Hold, ...]`, `nodes: tuple[Node, ...]`, `edges: tuple[Edge, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `sources: tuple[Source, ...]`, `evidence: tuple[Evidence, ...]`, `holds: tuple[Hold, ...]`, `nodes: tuple[Node, ...]`, `edges: tuple[Edge, ...]`.

**Constructor:** dataclass fields.

**Declared fields:** `sources: tuple[Source, ...]`, `evidence: tuple[Evidence, ...]`, `holds: tuple[Hold, ...]`, `nodes: tuple[Node, ...]`, `edges: tuple[Edge, ...]`.

**Inputs:** sources, evidence, holds, nodes, edges: tuples sorted by each item id. Prefer snapshot_of for automatic sorting.

**Returns:** Frozen Snapshot with content-derived id and to_dict report. Checks distinct identities, referenced source/evidence, holds, endpoints, target namespaces, same-source relationships and encoded byte bounds.

**Errors and limitations:** Rejects orphan holds and inconsistent references; does not read underlying PDB, prove graph completeness or authorize edits. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert isinstance(snapshot, gc.Snapshot)
```

## `workbench.graph_contract.snapshot_of`

workbench.graph_contract.snapshot_ofSort graph objects by identity and construct a validated Snapshot.

**Signature:** `workbench.graph_contract.snapshot_of(sources, evidence, holds, nodes, edges) -> Snapshot`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:292](../../workbench/graph_contract.py#L292)

**Inputs:** sources, evidence, holds, nodes, edges: iterables of the corresponding contract objects.

**Returns:** Snapshot with canonically ordered tuples.

**Errors and limitations:** All Snapshot validation applies; sorting does not repair conflicting or missing evidence.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert gc.snapshot_of([source], [ev_b, ev_a], [], [node_a, node_b], [edge]).id == snapshot.id
```

## `workbench.graph_contract.Source`

workbench.graph_contract.SourceDescribe one immutable source identity for a graph contract.

**Signature:** `workbench.graph_contract.Source (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:46](../../workbench/graph_contract.py#L46)

**Constructor:** dataclass fields.

**Declared fields:** `pdb_sha256: str`, `producer: str`, `provenance: str`, `pe_sha256: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `pdb_sha256: str`, `producer: str`, `provenance: str`, `pe_sha256: str | None`.

**Constructor:** dataclass fields.

**Declared fields:** `pdb_sha256: str`, `producer: str`, `provenance: str`, `pe_sha256: str | None`.

**Inputs:** pdb_sha256: lowercase SHA-256; producer/provenance: nonempty labels; pe_sha256: optional lowercase SHA-256.

**Returns:** Frozen Source; id derives from all declared fields.

**Errors and limitations:** Does not open or hash the specified file; caller must verify supplied hashes and labels. ContractError (ValueError subclass) for rejected contract assertions; malformed Python argument types can also raise ordinary Python errors. This checks declared facts, not their authenticity.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert gc.Source(source.pdb_sha256, source.producer, source.provenance).id == source.id
```

## `workbench.layout.Span`

workbench.layout.SpanDescribe the byte extent of one named field or storage region.

**Signature:** `workbench.layout.Span (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/layout.py:5](../../workbench/layout.py#L5)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `offset: int`, `size: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `offset: int`, `size: int`.

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `offset: int`, `size: int`.

**Inputs:** name: str label; offset: byte start; size: byte length.

**Returns:** Frozen Span dataclass. Construction alone does not validate the extent.

**Errors and limitations:** check_spans performs extent checks later; no bit-level or alignment semantics.

**Side effects:** Creates a frozen in-memory record. No file I/O or native record emission.

**Example:**

```python
assert layout.Span("field", 4, 2).offset == 4
```

## `workbench.graph_contract.Preflight.to_dict`

workbench.graph_contract.Preflight.to_dictExport graph-planning outcome for a report or JSON serialization.

**Signature:** `workbench.graph_contract.Preflight.to_dict() -> dict`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:348](../../workbench/graph_contract.py#L348)

**Inputs:** No additional arguments.

**Returns:** Dataclass field dictionary; tuple fields remain tuples until serialized.

**Errors and limitations:** A positive planning result is not a native writer authorization.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert planned.to_dict()["emission_authorized"] is False
```

## `workbench.graph_contract.Snapshot.to_dict`

workbench.graph_contract.Snapshot.to_dictExport the graph and its derived identifiers as a dictionary.

**Signature:** `workbench.graph_contract.Snapshot.to_dict() -> dict`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:284](../../workbench/graph_contract.py#L284)

**Inputs:** No additional arguments.

**Returns:** schema_version, sources, evidence, holds, nodes, edges, snapshot_id. Evidence/hold/node/edge rows carry ids; nodes carry revision; edges carry writable_candidate. asdict preserves tuple values until JSON serialization.

**Errors and limitations:** Not a native PDB, reconstructed metadata writer envelope or independent source validation.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert snapshot.to_dict()["snapshot_id"] == snapshot.id
```

## `workbench.types.TypeIndex`

workbench.types.TypeIndexIndex decoded type records by exact numeric index and original name.

**Signature:** `workbench.types.TypeIndex(records)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/types.py:5](../../workbench/types.py#L5)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** records: iterable of decoded TypeRecord objects. Supply one namespace, normally TPI; the constructor reads records twice, so use a reusable sequence, not a one-shot iterator.

**Returns:** TypeIndex with by_index dictionary and by_name lists. Duplicate index keys overwrite earlier rows in by_index. Names can map to multiple records.

**Errors and limitations:** No uniqueness, namespace or semantic validation. Does not resolve aliases or forward references.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert TypeIndex(records).get(record.index) is record
```

## `workbench.type_record_views.TypeRecordViews`

workbench.type_record_views.TypeRecordViewsBuild a bounded on-demand index of original TPI or IPI record locations.

**Signature:** `workbench.type_record_views.TypeRecordViews(pdb, *, stream, expected_source_sha256, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/type_record_views.py:29](../../workbench/type_record_views.py#L29)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** pdb: open PDB; stream: TPI or IPI; expected_source_sha256: exact lowercase 64-character hash; max_source_bytes, max_stream_bytes, max_records and window_bytes: positive budgets (caps 1 GiB, 512 MiB, 2,000,000 and 1 MiB).

**Returns:** TypeRecordViews containing stream geometry, first/end indices, offsets, lengths and kinds. Construction indexes frames without fully decoding the stream.

**Errors and limitations:** PdbError for source mismatch, missing stream, malformed header/framing or exceeded budgets. Keep PDB open and unchanged; does not certify producer hashes.

**Side effects:** Read-only; does not change the PDB.

**Example:**

```python
v = TypeRecordViews(pdb, stream="TPI", expected_source_sha256=pin)
assert v.first_index <= record.index < v.end_index
```

## `workbench.dependencies.Graph.unresolved`

workbench.dependencies.Graph.unresolvedFind missing transitive dependencies of caller-designated complete vertices.

**Signature:** `workbench.dependencies.Graph.unresolved(complete)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dependencies.py:92](../../workbench/dependencies.py#L92)

**Inputs:** complete: iterable of identifiers considered complete; unknown identifiers are ignored.

**Returns:** Dictionary from complete vertices with missing dependencies to sorted lists of missing vertices. Empty dict when no such gaps.

**Errors and limitations:** Caller defines completeness; does not discover missing vertices absent from the graph or validate type layouts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert graph.unresolved({"owner", "member"})["owner"] == ["leaf"]
```

## `workbench.editing.VFuncTab`

workbench.editing.VFuncTabNon-instance LF_VFUNCTAB (0x1409) field-list entry for a class vfptr.

**Signature:** `workbench.editing.VFuncTab (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:65](../../workbench/editing.py#L65)

**Constructor:** dataclass fields.

**Declared fields:** `pointer_type: int | str`.

**Inputs:** pointer_type — an existing LF_POINTER type index (or a name) whose referent is a complete struct/class (e.g. a caller-authored slot UDT) or an LF_VTSHAPE.

**Returns:** VFuncTab record with that pointer type.

**Errors and limitations:** Only a pointer type to a complete struct/class or LF_VTSHAPE is admitted; at most one LF_VFUNCTAB per field list. The entry is non-instance: no offset and no storage span (use allow_gaps when the vfptr area is otherwise uncovered). It does not create method records, RTTI or vftable symbols and does not claim debugger acceptance.

**Side effects:** Constructs a frozen Python record only; validation happens when submitted to a builder.

**Example:**

```python
tab = editing.VFuncTab(0x1011)
assert tab.pointer_type == 0x1011
```

## `workbench.editing.VirtualMethod`

workbench.editing.VirtualMethodNon-instance LF_ONEMETHOD field-list entry for a class virtual method.

**Signature:** `workbench.editing.VirtualMethod (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/editing.py:75](../../workbench/editing.py#L75)

**Constructor:** dataclass fields.

**Declared fields:** `name: str`, `signature: int | str`, `slot_offset: int | None`, `attributes: int | None`.

**Inputs:** name — method name; signature — an existing LF_MFUNCTION TypeIndex; slot_offset — signed 32-bit vftable slot byte offset (CodeView vbaseoff), emitted only for introducing virtual methods (mprop 4 or 6); attributes — raw CodeView method attribute mask (access bits 0-1, mprop bits 2-4, extra bits 5-9), or None to select 0x7 public virtual, or 0x13 public introducing virtual when slot_offset is given.

**Returns:** VirtualMethod record with those values.

**Errors and limitations:** Requires an existing LF_MFUNCTION signature and a valid attribute mask (mprop 7 rejected). slot_offset is required for introducing virtual attributes (4, 6) and rejected otherwise. Non-instance: no data offset or span; not counted as a layout field. It does not create the LF_MFUNCTION, decide override versus introduction, or certify an ABI.

**Side effects:** Constructs a frozen Python record only; validation happens when submitted to a builder.

**Example:**

```python
m = editing.VirtualMethod("slot0", 0x1010, 0)
assert m.slot_offset == 0 and m.attributes is None
```

## `workbench.graph_contract.Edge.writable_candidate`

workbench.graph_contract.Edge.writable_candidateCheck whether an edge has the minimum declared shape for a possible encoded reference edit.

**Signature:** `workbench.graph_contract.Edge.writable_candidate (record class)`

**Kind:** property · **Scope:** `reference-scope` · **Implementation:** [workbench/graph_contract.py:230](../../workbench/graph_contract.py#L230)

**Inputs:** No arguments; read property.

**Returns:** Bool: supported, not semantic_only and target_node is present.

**Errors and limitations:** Does not itself check byte span, actual bytes or transaction safety. True is not permission to write.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert edge.writable_candidate and not planned.emission_authorized
```
