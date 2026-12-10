# Types — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.dependencies.Graph.add`

```python
workbench.dependencies.Graph.add(a, b)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:7](../../../workbench/dependencies.py#L7)

## `workbench.editing.Editor.add_array`

```python
workbench.editing.Editor.add_array(element, count, *, index_type='uint32')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:401](../../../workbench/editing.py#L401)

## `workbench.editing.Editor.add_callable_pointer`

```python
workbench.editing.Editor.add_callable_pointer(signature_index: int, *, pointer_width: int=8) -> int
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:302](../../../workbench/editing.py#L302)

## `workbench.editing.Editor.add_enum`

```python
workbench.editing.Editor.add_enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:619](../../../workbench/editing.py#L619)

## `workbench.editing.Editor.add_enum_forward`

```python
workbench.editing.Editor.add_enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:604](../../../workbench/editing.py#L604)

## `workbench.editing.Editor.add_forward`

```python
workbench.editing.Editor.add_forward(name, *, kind='struct')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:426](../../../workbench/editing.py#L426)

## `workbench.editing.Editor.add_modifier`

```python
workbench.editing.Editor.add_modifier(target, *, const=False, volatile=False, _fresh_void=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:337](../../../workbench/editing.py#L337)

## `workbench.editing.Editor.add_pointer`

```python
workbench.editing.Editor.add_pointer(pointee, *, const=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:294](../../../workbench/editing.py#L294)

## `workbench.editing.Editor.add_procedure_type`

```python
workbench.editing.Editor.add_procedure_type(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, evidence=(), _allow_staged_forward=False, _fresh_static_member=False, _forward_static_member=False, function_options=0, option_evidence=(), variadic=False, variadic_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:904](../../../workbench/editing.py#L904)

## `workbench.editing.Editor.add_reference`

```python
workbench.editing.Editor.add_reference(referent, *, const=False, rvalue=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:353](../../../workbench/editing.py#L353)

## `workbench.editing.Editor.add_structure`

```python
workbench.editing.Editor.add_structure(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:538](../../../workbench/editing.py#L538)

## `workbench.layout.align_up`

```python
workbench.layout.align_up(value, alignment)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/layout.py:10](../../../workbench/layout.py#L10)

## `workbench.editing.Editor.apply_type_repair_batch`

```python
workbench.editing.Editor.apply_type_repair_batch(plan)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:828](../../../workbench/editing.py#L828)

## `workbench.fresh.FreshTypeGraph.array`

```python
workbench.fresh.FreshTypeGraph.array(element, count, *, index_type='uint32')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:90](../../../workbench/fresh.py#L90)

## `workbench.fresh_x86_types.X86FreshTypeGraph.array`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.array(element, count, *, index_type='uint32')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:90](../../../workbench/fresh.py#L90)

Implementation: `workbench.fresh.FreshTypeGraph.array`.

## `workbench.editing.Editor.assess_procedure_association`

```python
workbench.editing.Editor.assess_procedure_association(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1047](../../../workbench/editing.py#L1047)

## `workbench.editing.Editor.assess_public_procedure_association`

```python
workbench.editing.Editor.assess_public_procedure_association(name, segment, offset, procedure_index, *, length=None, module_index=None, evidence=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1119](../../../workbench/editing.py#L1119)

## `workbench.editing.Editor.assess_public_procedure_batch`

```python
workbench.editing.Editor.assess_public_procedure_batch(requests)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1137](../../../workbench/editing.py#L1137)

## `workbench.editing.Editor.assess_type_repair_batch`

```python
workbench.editing.Editor.assess_type_repair_batch(plan)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:735](../../../workbench/editing.py#L735)

## `workbench.editing.Editor.associate_public_procedure`

```python
workbench.editing.Editor.associate_public_procedure(name, segment, offset, procedure_index, *, length, module_index, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1130](../../../workbench/editing.py#L1130)

## `workbench.editing.Editor.associate_public_procedure_batch`

```python
workbench.editing.Editor.associate_public_procedure_batch(requests)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1200](../../../workbench/editing.py#L1200)

## `workbench.editing.Editor.associate_verified_procedure`

```python
workbench.editing.Editor.associate_verified_procedure(name, segment, offset, procedure_index, *, evidence=(), targeted_public=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1091](../../../workbench/editing.py#L1091)

## `workbench.layout_audit.audit`

```python
workbench.layout_audit.audit(records)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/layout_audit.py:7](../../../workbench/layout_audit.py#L7)

## `workbench.enum_diagnostics.audit_type_fields`

```python
workbench.enum_diagnostics.audit_type_fields(records)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/enum_diagnostics.py:29](../../../workbench/enum_diagnostics.py#L29)

## `workbench.editing.Base`

```python
workbench.editing.Base
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/editing.py:76](../../../workbench/editing.py#L76)

Constructor: dataclass fields.

Declared fields: `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

## `workbench.editing.BitField`

```python
workbench.editing.BitField
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/editing.py:55](../../../workbench/editing.py#L55)

Constructor: dataclass fields.

Declared fields: `name: str`, `underlying_type: int | str`, `storage_offset: int`, `bit_length: int`, `bit_position: int`, `access: str`.

## `workbench.fresh.FreshTypeGraph.build`

```python
workbench.fresh.FreshTypeGraph.build()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:274](../../../workbench/fresh.py#L274)

## `workbench.fresh_x86_types.X86FreshTypeGraph.build`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.build()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:300](../../../workbench/fresh_x86_types.py#L300)

## `workbench.editing.Editor.build_tpi`

```python
workbench.editing.Editor.build_tpi()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1229](../../../workbench/editing.py#L1229)

## `workbench.fresh.FreshTypeGraph.callable_pointer`

```python
workbench.fresh.FreshTypeGraph.callable_pointer(signature_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:80](../../../workbench/fresh.py#L80)

## `workbench.fresh_x86_types.X86FreshTypeGraph.callable_pointer`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.callable_pointer(signature_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:112](../../../workbench/fresh_x86_types.py#L112)

## `workbench.graph_contract.ChangeSet`

```python
workbench.graph_contract.ChangeSet
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:323](../../../workbench/graph_contract.py#L323)

Constructor: dataclass fields.

Declared fields: `snapshot_id: str`, `intents: tuple[EditIntent, ...]`, `reason: str`.

## `workbench.layout.check_spans`

```python
workbench.layout.check_spans(size, spans, allow_overlaps=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/layout.py:15](../../../workbench/layout.py#L15)

## `workbench.signatures.classify`

```python
workbench.signatures.classify(publics, certified_owners, existing_addresses=(), *, name='name', address='va', exact_start='exact_pdata_start', owner='simple_method_owner', max_rows=None, known_indirect_types=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/signatures.py:120](../../../workbench/signatures.py#L120)

## `workbench.editing.Editor.complete_enum_forward`

```python
workbench.editing.Editor.complete_enum_forward(name, enumerators, underlying, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:635](../../../workbench/editing.py#L635)

## `workbench.editing.Editor.complete_enum_unknown_underlying_forward`

```python
workbench.editing.Editor.complete_enum_unknown_underlying_forward(name, enumerators, underlying, *, evidence, owners)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:689](../../../workbench/editing.py#L689)

## `workbench.editing.Editor.complete_forward`

```python
workbench.editing.Editor.complete_forward(name, size, fields=(), *, bases=(), allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:553](../../../workbench/editing.py#L553)

## `workbench.dependencies.Graph.components`

```python
workbench.dependencies.Graph.components()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:46](../../../workbench/dependencies.py#L46)

## `workbench.graph_contract.ContractError`

```python
workbench.graph_contract.ContractError
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:27](../../../workbench/graph_contract.py#L27)

Constructor: inherited or implicit; inspect source.

## `workbench.fresh.FreshTypeGraph.declare_methods`

```python
workbench.fresh.FreshTypeGraph.declare_methods(owner_index, methods)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:103](../../../workbench/fresh.py#L103)

## `workbench.fresh_x86_types.X86FreshTypeGraph.declare_methods`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.declare_methods(*args, **kwargs)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:323](../../../workbench/fresh_x86_types.py#L323)

## `workbench.fresh.FreshTypeGraph.declare_rich_methods`

```python
workbench.fresh.FreshTypeGraph.declare_rich_methods(owner_index, methods, *, _static_member=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:174](../../../workbench/fresh.py#L174)

## `workbench.fresh_x86_types.X86FreshTypeGraph.declare_rich_methods`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.declare_rich_methods(*args, **kwargs)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:326](../../../workbench/fresh_x86_types.py#L326)

## `workbench.enum_diagnostics.decode_enum_header`

```python
workbench.enum_diagnostics.decode_enum_header(record)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/enum_diagnostics.py:7](../../../workbench/enum_diagnostics.py#L7)

## `workbench.signatures.decode_extended`

```python
workbench.signatures.decode_extended(name)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/signatures.py:74](../../../workbench/signatures.py#L74)

## `workbench.signatures.decode_member`

```python
workbench.signatures.decode_member(name)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/signatures.py:32](../../../workbench/signatures.py#L32)

## `workbench.fresh.FreshTypeGraph.define`

```python
workbench.fresh.FreshTypeGraph.define(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:57](../../../workbench/fresh.py#L57)

## `workbench.fresh_x86_types.X86FreshTypeGraph.define`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.define(name, size, fields=(), *, bases=(), kind='struct', allow_gaps=False, overlap_pairs=None, udt_properties=0, property_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:57](../../../workbench/fresh.py#L57)

Implementation: `workbench.fresh.FreshTypeGraph.define`.

## `workbench.fresh_x86_types.X86FreshTypeGraph.define_verified_x86`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.define_verified_x86(name, size, fields, *, kind='struct', alignment, evidence, bases=(), allow_gaps=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:258](../../../workbench/fresh_x86_types.py#L258)

## `workbench.dependencies.Graph.dependencies`

```python
workbench.dependencies.Graph.dependencies(node)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:21](../../../workbench/dependencies.py#L21)

## `workbench.dependencies.Graph.dependents`

```python
workbench.dependencies.Graph.dependents(node)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:23](../../../workbench/dependencies.py#L23)

## `workbench.graph_contract.Edge`

```python
workbench.graph_contract.Edge
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:188](../../../workbench/graph_contract.py#L188)

Constructor: dataclass fields.

Declared fields: `source_node: str`, `relation: str`, `target_space: str`, `target_node: str | None`, `state: str`, `evidence_ids: tuple[str, ...]`, `field_offset: int | None`, `field_width: int | None`, `byte_origin: str | None`, `semantic_only: bool`, `hold_id: str | None`, `occurrence: int`.

## `workbench.editing.edit`

```python
workbench.editing.edit(source)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/editing.py:1301](../../../workbench/editing.py#L1301)

## `workbench.graph_contract.EditIntent`

```python
workbench.graph_contract.EditIntent
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:301](../../../workbench/graph_contract.py#L301)

Constructor: dataclass fields.

Declared fields: `operation: str`, `subject_id: str | None`, `expected_revision: str | None`, `evidence_ids: tuple[str, ...]`, `payload: dict`.

## `workbench.editing.Editor`

```python
workbench.editing.Editor(source)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/editing.py:186](../../../workbench/editing.py#L186)

Constructor: explicit.

## `workbench.fresh.FreshTypeGraph.enum`

```python
workbench.fresh.FreshTypeGraph.enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:69](../../../workbench/fresh.py#L69)

## `workbench.fresh_x86_types.X86FreshTypeGraph.enum`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.enum(name, values, *, underlying='int32', unique_name=None, exact_cv=False, explicit_empty_fieldlist=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:69](../../../workbench/fresh.py#L69)

Implementation: `workbench.fresh.FreshTypeGraph.enum`.

## `workbench.fresh.FreshTypeGraph.enum_forward`

```python
workbench.fresh.FreshTypeGraph.enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:73](../../../workbench/fresh.py#L73)

## `workbench.fresh_x86_types.X86FreshTypeGraph.enum_forward`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.enum_forward(name, *, underlying='int32', unique_name=None, exact_cv=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:73](../../../workbench/fresh.py#L73)

Implementation: `workbench.fresh.FreshTypeGraph.enum_forward`.

## `workbench.graph_contract.Evidence`

```python
workbench.graph_contract.Evidence
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:121](../../../workbench/graph_contract.py#L121)

Constructor: dataclass fields.

Declared fields: `source_id: str`, `claim: str`, `record_sha256: str`, `record_byte_start: int`, `record_byte_width: int`, `byte_origin: str`, `record_locator: str | None`.

## `workbench.editing.Field`

```python
workbench.editing.Field
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/editing.py:47](../../../workbench/editing.py#L47)

Constructor: dataclass fields.

Declared fields: `name: str`, `type: int | str`, `offset: int`, `size: int | None`, `access: str`.

## `workbench.types.TypeIndex.find`

```python
workbench.types.TypeIndex.find(name, include_forward=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/types.py:15](../../../workbench/types.py#L15)

## `workbench.fresh.FreshTypeGraph`

```python
workbench.fresh.FreshTypeGraph()
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh.py:26](../../../workbench/fresh.py#L26)

Constructor: explicit.

## `workbench.types.TypeIndex.from_pdb`

```python
workbench.types.TypeIndex.from_pdb(p)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/types.py:13](../../../workbench/types.py#L13)

## `workbench.types.TypeIndex.get`

```python
workbench.types.TypeIndex.get(index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/types.py:18](../../../workbench/types.py#L18)

## `workbench.dependencies.Graph`

```python
workbench.dependencies.Graph(edges=())
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:2](../../../workbench/dependencies.py#L2)

Constructor: explicit.

## `workbench.fresh.GraphResult`

```python
workbench.fresh.GraphResult
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh.py:15](../../../workbench/fresh.py#L15)

Constructor: dataclass fields.

Declared fields: `tpi_bytes: bytes`, `indices: dict`, `forward_only: tuple`, `record_count: int`, `candidate_only: bool`.

## `workbench.graph_contract.Hold`

```python
workbench.graph_contract.Hold
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:146](../../../workbench/graph_contract.py#L146)

Constructor: dataclass fields.

Declared fields: `source_id: str`, `kind: str`, `subject_id: str`, `reason: str`, `evidence_ids: tuple[str, ...]`.

## `workbench.graph_contract.ChangeSet.id`

```python
workbench.graph_contract.ChangeSet.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:335](../../../workbench/graph_contract.py#L335)

## `workbench.graph_contract.Edge.id`

```python
workbench.graph_contract.Edge.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:221](../../../workbench/graph_contract.py#L221)

## `workbench.graph_contract.EditIntent.id`

```python
workbench.graph_contract.EditIntent.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:320](../../../workbench/graph_contract.py#L320)

## `workbench.graph_contract.Evidence.id`

```python
workbench.graph_contract.Evidence.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:142](../../../workbench/graph_contract.py#L142)

## `workbench.graph_contract.Hold.id`

```python
workbench.graph_contract.Hold.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:159](../../../workbench/graph_contract.py#L159)

## `workbench.graph_contract.Location.id`

```python
workbench.graph_contract.Location.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:117](../../../workbench/graph_contract.py#L117)

## `workbench.graph_contract.Node.id`

```python
workbench.graph_contract.Node.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:180](../../../workbench/graph_contract.py#L180)

## `workbench.graph_contract.Snapshot.id`

```python
workbench.graph_contract.Snapshot.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:281](../../../workbench/graph_contract.py#L281)

## `workbench.graph_contract.Source.id`

```python
workbench.graph_contract.Source.id
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:58](../../../workbench/graph_contract.py#L58)

## `workbench.graph_contract.Location.identity`

```python
workbench.graph_contract.Location.identity() -> dict
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:100](../../../workbench/graph_contract.py#L100)

## `workbench.type_record_views.TypeRecordViews.inspect`

```python
workbench.type_record_views.TypeRecordViews.inspect(indices, *, include_raw=False, max_selected=32, max_output_bytes=1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/type_record_views.py:104](../../../workbench/type_record_views.py#L104)

## `workbench.editing.Editor.link_direct_procedure`

```python
workbench.editing.Editor.link_direct_procedure(name, segment, offset, procedure_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1016](../../../workbench/editing.py#L1016)

## `workbench.graph_contract.Location`

```python
workbench.graph_contract.Location
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:62](../../../workbench/graph_contract.py#L62)

Constructor: dataclass fields.

Declared fields: `source_id: str`, `space: str`, `stream: int | None`, `type_index: int | None`, `record_offset: int | None`, `module: int | None`, `ordinal: int | None`, `segment: int | None`, `section_offset: int | None`.

## `workbench.types.TypeIndex.members`

```python
workbench.types.TypeIndex.members(record, *, allow_nested=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/types.py:20](../../../workbench/types.py#L20)

## `workbench.fresh.FreshTypeGraph.modifier`

```python
workbench.fresh.FreshTypeGraph.modifier(target, *, const=False, volatile=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:84](../../../workbench/fresh.py#L84)

## `workbench.fresh_x86_types.X86FreshTypeGraph.modifier`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.modifier(target, *, const=False, volatile=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:84](../../../workbench/fresh.py#L84)

Implementation: `workbench.fresh.FreshTypeGraph.modifier`.

## `workbench.editing.Editor.next_index`

```python
workbench.editing.Editor.next_index
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/editing.py:234](../../../workbench/editing.py#L234)

## `workbench.graph_contract.Node`

```python
workbench.graph_contract.Node
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:163](../../../workbench/graph_contract.py#L163)

Constructor: dataclass fields.

Declared fields: `location: Location`, `record_kind: str`, `state: str`, `raw_sha256: str`, `raw_size: int`, `evidence_ids: tuple[str, ...]`, `hold_id: str | None`.

## `workbench.fresh.FreshTypeGraph.operations`

```python
workbench.fresh.FreshTypeGraph.operations
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/fresh.py:302](../../../workbench/fresh.py#L302)

## `workbench.fresh_x86_types.X86FreshTypeGraph.operations`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.operations
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/fresh.py:302](../../../workbench/fresh.py#L302)

Implementation: `workbench.fresh.FreshTypeGraph.operations`.

## `workbench.fresh.FreshTypeGraph.pointer`

```python
workbench.fresh.FreshTypeGraph.pointer(pointee, *, const=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:77](../../../workbench/fresh.py#L77)

## `workbench.fresh_x86_types.X86FreshTypeGraph.pointer`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.pointer(pointee, *, const=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:86](../../../workbench/fresh_x86_types.py#L86)

## `workbench.graph_contract.Preflight`

```python
workbench.graph_contract.Preflight
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:338](../../../workbench/graph_contract.py#L338)

Constructor: dataclass fields.

Declared fields: `changeset_id: str`, `base_snapshot_id: str`, `valid_for_graph_planning: bool`, `emission_authorized: bool`, `reasons: tuple[str, ...]`, `affected_streams: tuple[int, ...]`, `invalidation_domains: tuple[str, ...]`, `draft_node_ids: tuple[str, ...]`, `rollback_required: bool`.

## `workbench.graph_contract.preflight`

```python
workbench.graph_contract.preflight(snapshot: Snapshot, changes: ChangeSet) -> Preflight
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:350](../../../workbench/graph_contract.py#L350)

## `workbench.fresh.FreshTypeGraph.procedure`

```python
workbench.fresh.FreshTypeGraph.procedure(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, allow_fresh_forward_owner=False, evidence=(), _static_member=False, _forward_static_member=False, function_options=0, option_evidence=(), variadic=False, variadic_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:93](../../../workbench/fresh.py#L93)

## `workbench.fresh_x86_types.X86FreshTypeGraph.procedure`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.procedure(return_type, parameters=(), *, owner=None, this_const=False, is_static=False, calling_convention=None, this_adjust=0, evidence=(), **unsupported)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:136](../../../workbench/fresh_x86_types.py#L136)

## `workbench.fresh_x86_types.X86FreshTypeGraph.read_signature`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.read_signature(index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:201](../../../workbench/fresh_x86_types.py#L201)

## `workbench.editing.Reference`

```python
workbench.editing.Reference
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/editing.py:65](../../../workbench/editing.py#L65)

Constructor: dataclass fields.

Declared fields: `target: int | str`, `const: bool`, `rvalue: bool`.

## `workbench.fresh.FreshTypeGraph.reference`

```python
workbench.fresh.FreshTypeGraph.reference(referent, *, const=False, rvalue=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:87](../../../workbench/fresh.py#L87)

## `workbench.fresh_x86_types.X86FreshTypeGraph.reference`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.reference(referent, *, const=False, rvalue=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:97](../../../workbench/fresh_x86_types.py#L97)

## `workbench.fresh.FreshTypeGraph.reserve`

```python
workbench.fresh.FreshTypeGraph.reserve(name, *, kind='struct')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:50](../../../workbench/fresh.py#L50)

## `workbench.fresh_x86_types.X86FreshTypeGraph.reserve`

```python
workbench.fresh_x86_types.X86FreshTypeGraph.reserve(name, *, kind='struct')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:50](../../../workbench/fresh.py#L50)

Implementation: `workbench.fresh.FreshTypeGraph.reserve`.

## `workbench.signatures.review_decompiler`

```python
workbench.signatures.review_decompiler(signature, inferred_prototype)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/signatures.py:156](../../../workbench/signatures.py#L156)

## `workbench.graph_contract.Node.revision`

```python
workbench.graph_contract.Node.revision
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:184](../../../workbench/graph_contract.py#L184)

## `workbench.editing.Editor.save`

```python
workbench.editing.Editor.save(output)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/editing.py:1246](../../../workbench/editing.py#L1246)

## `workbench.signatures.Signature`

```python
workbench.signatures.Signature
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/signatures.py:17](../../../workbench/signatures.py#L17)

Constructor: dataclass fields.

Declared fields: `decorated: str`, `name: str`, `owner: str`, `return_type: str`, `parameters: tuple`, `receiver_const: bool`, `access: str`, `method_type: str`, `prototype: str`, `abi: str`, `argument_locations: tuple`, `return_location: str`, `indirect_types: tuple`.

## `workbench.graph_contract.Snapshot`

```python
workbench.graph_contract.Snapshot
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:234](../../../workbench/graph_contract.py#L234)

Constructor: dataclass fields.

Declared fields: `sources: tuple[Source, ...]`, `evidence: tuple[Evidence, ...]`, `holds: tuple[Hold, ...]`, `nodes: tuple[Node, ...]`, `edges: tuple[Edge, ...]`.

## `workbench.graph_contract.snapshot_of`

```python
workbench.graph_contract.snapshot_of(sources, evidence, holds, nodes, edges) -> Snapshot
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:292](../../../workbench/graph_contract.py#L292)

## `workbench.graph_contract.Source`

```python
workbench.graph_contract.Source
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:46](../../../workbench/graph_contract.py#L46)

Constructor: dataclass fields.

Declared fields: `pdb_sha256: str`, `producer: str`, `provenance: str`, `pe_sha256: str | None`.

## `workbench.layout.Span`

```python
workbench.layout.Span
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/layout.py:5](../../../workbench/layout.py#L5)

Constructor: dataclass fields.

Declared fields: `name: str`, `offset: int`, `size: int`.

## `workbench.graph_contract.Preflight.to_dict`

```python
workbench.graph_contract.Preflight.to_dict() -> dict
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:348](../../../workbench/graph_contract.py#L348)

## `workbench.graph_contract.Snapshot.to_dict`

```python
workbench.graph_contract.Snapshot.to_dict() -> dict
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:284](../../../workbench/graph_contract.py#L284)

## `workbench.types.TypeIndex`

```python
workbench.types.TypeIndex(records)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/types.py:5](../../../workbench/types.py#L5)

Constructor: explicit.

## `workbench.type_record_views.TypeRecordViews`

```python
workbench.type_record_views.TypeRecordViews(pdb, *, stream, expected_source_sha256, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/type_record_views.py:29](../../../workbench/type_record_views.py#L29)

Constructor: explicit.

## `workbench.dependencies.Graph.unresolved`

```python
workbench.dependencies.Graph.unresolved(complete)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/dependencies.py:25](../../../workbench/dependencies.py#L25)

## `workbench.graph_contract.Edge.writable_candidate`

```python
workbench.graph_contract.Edge.writable_candidate
```

**Kind:** property · **Scope:** reference-scope · **Source:** [workbench/graph_contract.py:230](../../../workbench/graph_contract.py#L230)

## `workbench.fresh.GraphResult.write_tpi`

```python
workbench.fresh.GraphResult.write_tpi(path)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh.py:22](../../../workbench/fresh.py#L22)

## `workbench.fresh_x86_types.X86FreshTypeGraph`

```python
workbench.fresh_x86_types.X86FreshTypeGraph
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_types.py:82](../../../workbench/fresh_x86_types.py#L82)

Constructor: inherited or implicit; inspect source.
