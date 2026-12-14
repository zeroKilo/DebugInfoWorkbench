# PDB — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.pdb_builder.PDBBuilder.add_metadata`

```python
workbench.pdb_builder.PDBBuilder.add_metadata(metadata)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:37](../../../workbench/pdb_builder.py#L37)

## `workbench.symbols.SymbolIndex.aliases`

```python
workbench.symbols.SymbolIndex.aliases(p)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/symbols.py:15](../../../workbench/symbols.py#L15)

## `workbench.generic_edit_plan.ProducerRegistry.assess`

```python
workbench.generic_edit_plan.ProducerRegistry.assess(intent)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:258](../../../workbench/generic_edit_plan.py#L258)

## `ctx.pdb.assess_fixture_catalog`

```python
ctx.pdb.assess_fixture_catalog(source_name, catalog_name, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:242](../../../workbench/context.py#L242)

## `workbench.pdb.PDB.assess_fixture_catalog`

```python
workbench.pdb.PDB.assess_fixture_catalog(*, plan, catalog, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:95](../../../workbench/pdb.py#L95)

## `ctx.pdb.assess_fixture_enum_method`

```python
ctx.pdb.assess_fixture_enum_method(source_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:451](../../../workbench/context.py#L451)

## `workbench.pdb.PDB.assess_fixture_enum_method`

```python
workbench.pdb.PDB.assess_fixture_enum_method(*, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:79](../../../workbench/pdb.py#L79)

## `ctx.pdb.assess_fixture_indexed_ipi_forward`

```python
ctx.pdb.assess_fixture_indexed_ipi_forward(name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:427](../../../workbench/context.py#L427)

## `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward`

```python
workbench.pdb.PDB.assess_fixture_indexed_ipi_forward(*, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:67](../../../workbench/pdb.py#L67)

## `ctx.pdb.assess_namespace_replacement`

```python
ctx.pdb.assess_namespace_replacement(source_name, graph_name, mapping, *, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:803](../../../workbench/context.py#L803)

## `workbench.pdb.assess_namespace_replacement`

```python
workbench.pdb.assess_namespace_replacement(source, graph_tpi, mapping, *, evidence)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:836](../../../workbench/pdb.py#L836)

## `workbench.symbols.SymbolIndex.at`

```python
workbench.symbols.SymbolIndex.at(segment, offset)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/symbols.py:13](../../../workbench/symbols.py#L13)

## `ctx.pdb.check_reference_transaction`

```python
ctx.pdb.check_reference_transaction(name, snapshot, changes, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:522](../../../workbench/context.py#L522)

## `workbench.pdb.PDB.check_reference_transaction`

```python
workbench.pdb.PDB.check_reference_transaction(snapshot, changes, *, index_maps=None, stream_rebuilds=None, draft_assignments=None, max_nodes=50000, max_edges=200000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:348](../../../workbench/pdb.py#L348)

## `workbench.msf.clone_with_replacements`

```python
workbench.msf.clone_with_replacements(source, output, replacements=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/msf.py:282](../../../workbench/msf.py#L282)

## `workbench.msf.MSF.close`

```python
workbench.msf.MSF.close()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:145](../../../workbench/msf.py#L145)

## `workbench.pdb.PDB.close`

```python
workbench.pdb.PDB.close()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:533](../../../workbench/pdb.py#L533)

## `workbench.pdb.PDB.compare_candidate_complete_udt_correction`

```python
workbench.pdb.PDB.compare_candidate_complete_udt_correction(candidate, *, type_index, name, corrections)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:565](../../../workbench/pdb.py#L565)

## `ctx.pdb.compare_candidate_dependency_batch`

```python
ctx.pdb.compare_candidate_dependency_batch(source_name, candidate_name, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1124](../../../workbench/context.py#L1124)

## `workbench.pdb.PDB.compare_candidate_dependency_batch`

```python
workbench.pdb.PDB.compare_candidate_dependency_batch(candidate, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:803](../../../workbench/pdb.py#L803)

## `ctx.pdb.compare_candidate_direct_procedure_type_patch`

```python
ctx.pdb.compare_candidate_direct_procedure_type_patch(source_name, candidate_name, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:642](../../../workbench/context.py#L642)

## `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch`

```python
workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch(candidate, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:413](../../../workbench/pdb.py#L413)

## `ctx.pdb.compare_candidate_enum_forward_completion`

```python
ctx.pdb.compare_candidate_enum_forward_completion(source_name, candidate_name, *, type_index, enumerators, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:614](../../../workbench/context.py#L614)

## `workbench.pdb.PDB.compare_candidate_enum_forward_completion`

```python
workbench.pdb.PDB.compare_candidate_enum_forward_completion(candidate, *, type_index, enumerators, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:397](../../../workbench/pdb.py#L397)

## `ctx.pdb.compare_candidate_forward_completion`

```python
ctx.pdb.compare_candidate_forward_completion(source_name, candidate_name, *, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:599](../../../workbench/context.py#L599)

## `workbench.pdb.PDB.compare_candidate_forward_completion`

```python
workbench.pdb.PDB.compare_candidate_forward_completion(candidate, *, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:385](../../../workbench/pdb.py#L385)

## `ctx.pdb.compare_candidate_heterogeneous_member_batch`

```python
ctx.pdb.compare_candidate_heterogeneous_member_batch(source_name, candidate_name, *, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:685](../../../workbench/context.py#L685)

## `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch`

```python
workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch(candidate, *, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:437](../../../workbench/pdb.py#L437)

## `ctx.pdb.compare_candidate_member_type_retarget`

```python
ctx.pdb.compare_candidate_member_type_retarget(source_name, candidate_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:834](../../../workbench/context.py#L834)

## `workbench.pdb.PDB.compare_candidate_member_type_retarget`

```python
workbench.pdb.PDB.compare_candidate_member_type_retarget(candidate, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:549](../../../workbench/pdb.py#L549)

## `ctx.pdb.compare_candidate_pointer_referent_retarget`

```python
ctx.pdb.compare_candidate_pointer_referent_retarget(source_name, candidate_name, *, pointer_index, old_target_index, new_target_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:773](../../../workbench/context.py#L773)

## `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget`

```python
workbench.pdb.PDB.compare_candidate_pointer_referent_retarget(candidate, *, pointer_index, old_target_index, new_target_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:492](../../../workbench/pdb.py#L492)

## `ctx.pdb.compare_candidate_procedure_association`

```python
ctx.pdb.compare_candidate_procedure_association(source_name, candidate_name, *, name, section, offset, module_index, type_index, length, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:605](../../../workbench/context.py#L605)

## `workbench.pdb.PDB.compare_candidate_procedure_association`

```python
workbench.pdb.PDB.compare_candidate_procedure_association(candidate, *, name, section, offset, module_index, type_index, length, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:390](../../../workbench/pdb.py#L390)

## `ctx.pdb.compare_candidate_procedure_batch_association`

```python
ctx.pdb.compare_candidate_procedure_batch_association(source_name, candidate_name, *, associations, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:694](../../../workbench/context.py#L694)

## `workbench.pdb.PDB.compare_candidate_procedure_batch_association`

```python
workbench.pdb.PDB.compare_candidate_procedure_batch_association(candidate, *, associations, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:442](../../../workbench/pdb.py#L442)

## `ctx.pdb.compare_candidate_producer_module_slot_batch`

```python
ctx.pdb.compare_candidate_producer_module_slot_batch(source_name, candidate_name, *, associations, type_index, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:719](../../../workbench/context.py#L719)

## `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch`

```python
workbench.pdb.PDB.compare_candidate_producer_module_slot_batch(candidate, *, associations, type_index, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:457](../../../workbench/pdb.py#L457)

## `ctx.pdb.compare_candidate_producer_module_type_slot`

```python
ctx.pdb.compare_candidate_producer_module_type_slot(source_name, candidate_name, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:745](../../../workbench/context.py#L745)

## `workbench.pdb.PDB.compare_candidate_producer_module_type_slot`

```python
workbench.pdb.PDB.compare_candidate_producer_module_type_slot(candidate, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:474](../../../workbench/pdb.py#L474)

## `ctx.pdb.compare_candidate_public_symbol_append`

```python
ctx.pdb.compare_candidate_public_symbol_append(source_name, candidate_name, *, symbols, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:383](../../../workbench/context.py#L383)

## `workbench.pdb.PDB.compare_candidate_public_symbol_append`

```python
workbench.pdb.PDB.compare_candidate_public_symbol_append(candidate, *, symbols, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:290](../../../workbench/pdb.py#L290)

## `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch`

```python
ctx.pdb.compare_candidate_synthetic_ipi_forward_batch(source_name, candidate_name, *, targets, producer_profile, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:415](../../../workbench/context.py#L415)

## `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch`

```python
workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch(candidate, *, expected_source_sha256, targets, producer_profile)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:310](../../../workbench/pdb.py#L310)

## `ctx.pdb.compare_candidate_tpi_append`

```python
ctx.pdb.compare_candidate_tpi_append(source_name, candidate_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:593](../../../workbench/context.py#L593)

## `workbench.pdb.PDB.compare_candidate_tpi_append`

```python
workbench.pdb.PDB.compare_candidate_tpi_append(candidate, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:380](../../../workbench/pdb.py#L380)

## `workbench.pdb.PDB.compare_candidate_tpi_typed_append`

```python
workbench.pdb.PDB.compare_candidate_tpi_typed_append(candidate, *, name, size, fields, expected_new_index, expected_source_udts)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:776](../../../workbench/pdb.py#L776)

## `workbench.pdb.PDB.compare_candidate_typed_vmt_batch`

```python
workbench.pdb.PDB.compare_candidate_typed_vmt_batch(candidate, *, tables, expected_indices)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:763](../../../workbench/pdb.py#L763)

## `workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chain`

```python
workbench.pdb.PDB.compare_candidate_udt_byvalue_branch_chain(candidate, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:717](../../../workbench/pdb.py#L717)

## `workbench.pdb.PDB.compare_candidate_udt_byvalue_chain`

```python
workbench.pdb.PDB.compare_candidate_udt_byvalue_chain(candidate, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:665](../../../workbench/pdb.py#L665)

## `workbench.pdb.PDB.compare_candidate_udt_byvalue_fanout`

```python
workbench.pdb.PDB.compare_candidate_udt_byvalue_fanout(candidate, *, child_index, child_name, parents, new_field)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:638](../../../workbench/pdb.py#L638)

## `workbench.pdb.PDB.compare_candidate_udt_byvalue_growth`

```python
workbench.pdb.PDB.compare_candidate_udt_byvalue_growth(candidate, *, child_index, child_name, parent_index, parent_name, new_field, child_forward_index=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:613](../../../workbench/pdb.py#L613)

## `workbench.pdb.PDB.compare_candidate_udt_member_rename`

```python
workbench.pdb.PDB.compare_candidate_udt_member_rename(candidate, *, type_index, name, renames)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:579](../../../workbench/pdb.py#L579)

## `workbench.pdb.PDB.compare_candidate_udt_member_split`

```python
workbench.pdb.PDB.compare_candidate_udt_member_split(candidate, *, type_index, name, split)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:751](../../../workbench/pdb.py#L751)

## `workbench.pdb.PDB.compare_candidate_udt_tail_growth`

```python
workbench.pdb.PDB.compare_candidate_udt_tail_growth(candidate, *, type_index, name, new_field)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:736](../../../workbench/pdb.py#L736)

## `ctx.pdb.coordinate_udt_dependency_dag_candidate`

```python
ctx.pdb.coordinate_udt_dependency_dag_candidate(source_name, output_name, *, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:982](../../../workbench/context.py#L982)

## `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate`

```python
workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate(output, *, expected_source_sha256, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:685](../../../workbench/pdb.py#L685)

## `ctx.pdb.create`

```python
ctx.pdb.create(source, *, detached_identity=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:208](../../../workbench/context.py#L208)

## `workbench.pdb.PDB.dbi`

```python
workbench.pdb.PDB.dbi()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:140](../../../workbench/pdb.py#L140)

## `ctx.pdb.edit`

```python
ctx.pdb.edit(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:797](../../../workbench/context.py#L797)

## `workbench.pdb.edit`

```python
workbench.pdb.edit(source)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:818](../../../workbench/pdb.py#L818)

## `workbench.pdb.edit_capabilities`

```python
workbench.pdb.edit_capabilities(source)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:822](../../../workbench/pdb.py#L822)

## `workbench.generic_edit_plan.EditIntent`

```python
workbench.generic_edit_plan.EditIntent
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:190](../../../workbench/generic_edit_plan.py#L190)

Constructor: dataclass fields.

Declared fields: `intent_id: str`, `kind: str`.

## `workbench.generic_edit_plan.EditPlan`

```python
workbench.generic_edit_plan.EditPlan
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:212](../../../workbench/generic_edit_plan.py#L212)

Constructor: dataclass fields.

Declared fields: `plan_sha256: str`.

## `workbench.pdb.PDB.enum_field_audit`

```python
workbench.pdb.PDB.enum_field_audit()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:250](../../../workbench/pdb.py#L250)

## `workbench.pdb_builder.PDBBuilder.export_refinement_audit`

```python
workbench.pdb_builder.PDBBuilder.export_refinement_audit()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:55](../../../workbench/pdb_builder.py#L55)

## `workbench.symbols.SymbolIndex.find`

```python
workbench.symbols.SymbolIndex.find(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/symbols.py:11](../../../workbench/symbols.py#L11)

## `workbench.pdb_builder.PDBBuilder.fragment`

```python
workbench.pdb_builder.PDBBuilder.fragment(**collections)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:29](../../../workbench/pdb_builder.py#L29)

## `workbench.generic_edit_plan.EditPlan.from_dict`

```python
workbench.generic_edit_plan.EditPlan.from_dict(document)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:223](../../../workbench/generic_edit_plan.py#L223)

## `workbench.generic_edit_plan.EditIntent.from_mapping`

```python
workbench.generic_edit_plan.EditIntent.from_mapping(row)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:197](../../../workbench/generic_edit_plan.py#L197)

## `workbench.generic_edit_plan.ProducerRegistry.from_mapping`

```python
workbench.generic_edit_plan.ProducerRegistry.from_mapping(profile, source_sha256)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:245](../../../workbench/generic_edit_plan.py#L245)

## `workbench.pdb.PDB.info`

```python
workbench.pdb.PDB.info()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:14](../../../workbench/pdb.py#L14)

## `ctx.pdb.inspect_candidate_producer`

```python
ctx.pdb.inspect_candidate_producer(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:538](../../../workbench/context.py#L538)

## `workbench.pdb.PDB.inspect_candidate_producer`

```python
workbench.pdb.PDB.inspect_candidate_producer(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:511](../../../workbench/pdb.py#L511)

## `ctx.pdb.inspect_candidate_producer_partial`

```python
ctx.pdb.inspect_candidate_producer_partial(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:782](../../../workbench/context.py#L782)

## `workbench.pdb.PDB.inspect_candidate_producer_partial`

```python
workbench.pdb.PDB.inspect_candidate_producer_partial(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:516](../../../workbench/pdb.py#L516)

## `ctx.pdb.inspect_complete_to_forward_plan`

```python
ctx.pdb.inspect_complete_to_forward_plan(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:492](../../../workbench/context.py#L492)

## `workbench.pdb.PDB.inspect_complete_to_forward_plan`

```python
workbench.pdb.PDB.inspect_complete_to_forward_plan(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:318](../../../workbench/pdb.py#L318)

## `ctx.pdb.inspect_cross_stream_dependency_witness`

```python
ctx.pdb.inspect_cross_stream_dependency_witness(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:507](../../../workbench/context.py#L507)

## `workbench.pdb.PDB.inspect_cross_stream_dependency_witness`

```python
workbench.pdb.PDB.inspect_cross_stream_dependency_witness(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:333](../../../workbench/pdb.py#L333)

## `ctx.pdb.inspect_cross_stream_type_dependencies`

```python
ctx.pdb.inspect_cross_stream_type_dependencies(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:497](../../../workbench/context.py#L497)

## `workbench.pdb.PDB.inspect_cross_stream_type_dependencies`

```python
workbench.pdb.PDB.inspect_cross_stream_type_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:323](../../../workbench/pdb.py#L323)

## `ctx.pdb.inspect_generic_candidate_preflight`

```python
ctx.pdb.inspect_generic_candidate_preflight(source_name, *, plan, pe_name=None, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:269](../../../workbench/context.py#L269)

## `workbench.pdb.PDB.inspect_generic_candidate_preflight`

```python
workbench.pdb.PDB.inspect_generic_candidate_preflight(*, plan, pe_path=None, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:43](../../../workbench/pdb.py#L43)

## `ctx.pdb.inspect_generic_producer_profiles`

```python
ctx.pdb.inspect_generic_producer_profiles(source_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:264](../../../workbench/context.py#L264)

## `workbench.pdb.PDB.inspect_generic_producer_profiles`

```python
workbench.pdb.PDB.inspect_generic_producer_profiles(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:220](../../../workbench/pdb.py#L220)

## `ctx.pdb.inspect_procedure_identity_reconciliation`

```python
ctx.pdb.inspect_procedure_identity_reconciliation(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:328](../../../workbench/context.py#L328)

## `workbench.pdb.PDB.inspect_procedure_identity_reconciliation`

```python
workbench.pdb.PDB.inspect_procedure_identity_reconciliation(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:245](../../../workbench/pdb.py#L245)

## `ctx.pdb.inspect_producer_compatibility`

```python
ctx.pdb.inspect_producer_compatibility(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:792](../../../workbench/context.py#L792)

## `workbench.pdb.PDB.inspect_producer_compatibility`

```python
workbench.pdb.PDB.inspect_producer_compatibility(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:526](../../../workbench/pdb.py#L526)

## `ctx.pdb.inspect_producer_geometry`

```python
ctx.pdb.inspect_producer_geometry(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:307](../../../workbench/context.py#L307)

## `workbench.pdb.PDB.inspect_producer_geometry`

```python
workbench.pdb.PDB.inspect_producer_geometry(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:225](../../../workbench/pdb.py#L225)

## `ctx.pdb.inspect_producer_global_index`

```python
ctx.pdb.inspect_producer_global_index(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:787](../../../workbench/context.py#L787)

## `workbench.pdb.PDB.inspect_producer_global_index`

```python
workbench.pdb.PDB.inspect_producer_global_index(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:521](../../../workbench/pdb.py#L521)

## `ctx.pdb.inspect_producer_module_reference_compat`

```python
ctx.pdb.inspect_producer_module_reference_compat(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:317](../../../workbench/context.py#L317)

## `ctx.pdb.inspect_producer_public_index`

```python
ctx.pdb.inspect_producer_public_index(name, **budgets)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:392](../../../workbench/context.py#L392)

## `workbench.pdb.PDB.inspect_producer_public_index`

```python
workbench.pdb.PDB.inspect_producer_public_index(**budgets)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:297](../../../workbench/pdb.py#L297)

## `ctx.pdb.inspect_public_symbol_append_plan`

```python
ctx.pdb.inspect_public_symbol_append_plan(name, *, pe_name=None, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:358](../../../workbench/context.py#L358)

## `workbench.pdb.PDB.inspect_public_symbol_append_plan`

```python
workbench.pdb.PDB.inspect_public_symbol_append_plan(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:277](../../../workbench/pdb.py#L277)

## `ctx.pdb.inspect_public_symbol_counts`

```python
ctx.pdb.inspect_public_symbol_counts(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:353](../../../workbench/context.py#L353)

## `workbench.pdb.PDB.inspect_public_symbol_counts`

```python
workbench.pdb.PDB.inspect_public_symbol_counts(*, expected_source_sha256=None, max_source_bytes=256 * 1024 * 1024, max_symbol_bytes=128 * 1024 * 1024, max_symbols=1000000, max_publics=1000000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:155](../../../workbench/pdb.py#L155)

## `ctx.pdb.inspect_resource_envelope`

```python
ctx.pdb.inspect_resource_envelope(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:527](../../../workbench/context.py#L527)

## `workbench.pdb.PDB.inspect_resource_envelope`

```python
workbench.pdb.PDB.inspect_resource_envelope(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:501](../../../workbench/pdb.py#L501)

## `ctx.pdb.inspect_scoped_cross_stream_dependencies`

```python
ctx.pdb.inspect_scoped_cross_stream_dependencies(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:502](../../../workbench/context.py#L502)

## `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies`

```python
workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:328](../../../workbench/pdb.py#L328)

## `ctx.pdb.inspect_source_udt_closure`

```python
ctx.pdb.inspect_source_udt_closure(source_name, index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1116](../../../workbench/context.py#L1116)

## `workbench.pdb.PDB.inspect_source_udt_closure`

```python
workbench.pdb.PDB.inspect_source_udt_closure(index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:796](../../../workbench/pdb.py#L796)

## `ctx.pdb.inspect_tpi_sparse_offsets`

```python
ctx.pdb.inspect_tpi_sparse_offsets(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:312](../../../workbench/context.py#L312)

## `workbench.pdb.PDB.inspect_tpi_sparse_offsets`

```python
workbench.pdb.PDB.inspect_tpi_sparse_offsets(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:230](../../../workbench/pdb.py#L230)

## `ctx.pdb.inspect_type_record_views`

```python
ctx.pdb.inspect_type_record_views(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:348](../../../workbench/context.py#L348)

## `workbench.pdb.PDB.inspect_type_record_views`

```python
workbench.pdb.PDB.inspect_type_record_views(*, stream='TPI', indices=(), expected_source_sha256, include_raw=False, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024, max_selected=32, max_output_bytes=1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:107](../../../workbench/pdb.py#L107)

## `ctx.pdb.inspect_udt_byvalue_branch_chain`

```python
ctx.pdb.inspect_udt_byvalue_branch_chain(source_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1003](../../../workbench/context.py#L1003)

## `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain`

```python
workbench.pdb.PDB.inspect_udt_byvalue_branch_chain(*, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:697](../../../workbench/pdb.py#L697)

## `ctx.pdb.inspect_udt_byvalue_chain`

```python
ctx.pdb.inspect_udt_byvalue_chain(source_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:940](../../../workbench/context.py#L940)

## `workbench.pdb.PDB.inspect_udt_byvalue_chain`

```python
workbench.pdb.PDB.inspect_udt_byvalue_chain(*, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:645](../../../workbench/pdb.py#L645)

## `ctx.pdb.inspect_udt_byvalue_fanout`

```python
ctx.pdb.inspect_udt_byvalue_fanout(source_name, *, child_index, child_name, parents)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:917](../../../workbench/context.py#L917)

## `workbench.pdb.PDB.inspect_udt_byvalue_fanout`

```python
workbench.pdb.PDB.inspect_udt_byvalue_fanout(*, child_index, child_name, parents)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:623](../../../workbench/pdb.py#L623)

## `ctx.pdb.inspect_udt_dependency_dag`

```python
ctx.pdb.inspect_udt_dependency_dag(source_name, *, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:967](../../../workbench/context.py#L967)

## `workbench.pdb.PDB.inspect_udt_dependency_dag`

```python
workbench.pdb.PDB.inspect_udt_dependency_dag(*, expected_source_sha256, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:673](../../../workbench/pdb.py#L673)

## `ctx.pdb.inspect_udt_forward_mapping`

```python
ctx.pdb.inspect_udt_forward_mapping(source_name, *, forward_index, complete_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:889](../../../workbench/context.py#L889)

## `workbench.pdb.PDB.inspect_udt_forward_mapping`

```python
workbench.pdb.PDB.inspect_udt_forward_mapping(*, forward_index, complete_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:595](../../../workbench/pdb.py#L595)

## `ctx.pdb.inspect_udt_resize_dependency_paths`

```python
ctx.pdb.inspect_udt_resize_dependency_paths(source_name, *, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:882](../../../workbench/context.py#L882)

## `workbench.pdb.PDB.inspect_udt_resize_dependency_paths`

```python
workbench.pdb.PDB.inspect_udt_resize_dependency_paths(*, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:589](../../../workbench/pdb.py#L589)

## `ctx.pdb.inspect_udt_resize_impact`

```python
ctx.pdb.inspect_udt_resize_impact(source_name, *, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:875](../../../workbench/context.py#L875)

## `workbench.pdb.PDB.inspect_udt_resize_impact`

```python
workbench.pdb.PDB.inspect_udt_resize_impact(*, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:584](../../../workbench/pdb.py#L584)

## `ctx.pdb.integrate_complete_udt_correction`

```python
ctx.pdb.integrate_complete_udt_correction(source_name, output_name, *, type_index, name, corrections, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:841](../../../workbench/context.py#L841)

## `workbench.pdb.PDB.integrate_complete_udt_correction`

```python
workbench.pdb.PDB.integrate_complete_udt_correction(output, *, expected_source_sha256, type_index, name, corrections, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:557](../../../workbench/pdb.py#L557)

## `ctx.pdb.integrate_dependency_batch`

```python
ctx.pdb.integrate_dependency_batch(source_name, output_name, *, structures, enums=(), expected_source_sha256=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1096](../../../workbench/context.py#L1096)

## `workbench.pdb.PDB.integrate_dependency_batch`

```python
workbench.pdb.PDB.integrate_dependency_batch(output, *, expected_source_sha256, structures, enums=(), allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:784](../../../workbench/pdb.py#L784)

## `ctx.pdb.integrate_direct_procedure_type_patch`

```python
ctx.pdb.integrate_direct_procedure_type_patch(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:622](../../../workbench/context.py#L622)

## `workbench.pdb.PDB.integrate_direct_procedure_type_patch`

```python
workbench.pdb.PDB.integrate_direct_procedure_type_patch(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:403](../../../workbench/pdb.py#L403)

## `ctx.pdb.integrate_disposable_forward_format`

```python
ctx.pdb.integrate_disposable_forward_format(source_name, output_name, *, plan, expected_plan_sha256, explicit_format_only_opt_in=False)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:474](../../../workbench/context.py#L474)

## `ctx.pdb.integrate_enum_forward_completion`

```python
ctx.pdb.integrate_enum_forward_completion(source_name, output_name, *, name, type_index, enumerators, underlying, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:575](../../../workbench/context.py#L575)

## `workbench.pdb.PDB.integrate_enum_forward_completion`

```python
workbench.pdb.PDB.integrate_enum_forward_completion(output, *, expected_source_sha256, name, type_index, enumerators, underlying, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:371](../../../workbench/pdb.py#L371)

## `ctx.pdb.integrate_fixture_catalog`

```python
ctx.pdb.integrate_fixture_catalog(source_name, catalog_name, output_name, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:250](../../../workbench/context.py#L250)

## `workbench.pdb.PDB.integrate_fixture_catalog`

```python
workbench.pdb.PDB.integrate_fixture_catalog(output, *, plan, catalog, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:101](../../../workbench/pdb.py#L101)

## `ctx.pdb.integrate_fixture_enum_method`

```python
ctx.pdb.integrate_fixture_enum_method(source_name, output_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:459](../../../workbench/context.py#L459)

## `workbench.pdb.PDB.integrate_fixture_enum_method`

```python
workbench.pdb.PDB.integrate_fixture_enum_method(output, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:84](../../../workbench/pdb.py#L84)

## `ctx.pdb.integrate_fixture_forward_completion`

```python
ctx.pdb.integrate_fixture_forward_completion(source_name, output_name, *, profile, expected_target_record_sha256, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:291](../../../workbench/context.py#L291)

## `workbench.pdb.PDB.integrate_fixture_forward_completion`

```python
workbench.pdb.PDB.integrate_fixture_forward_completion(output, *, expected_source_sha256, profile, expected_target_record_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:59](../../../workbench/pdb.py#L59)

## `ctx.pdb.integrate_fixture_indexed_ipi_forward`

```python
ctx.pdb.integrate_fixture_indexed_ipi_forward(source_name, output_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:436](../../../workbench/context.py#L436)

## `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward`

```python
workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward(output, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:72](../../../workbench/pdb.py#L72)

## `ctx.pdb.integrate_fixture_mixed_candidate`

```python
ctx.pdb.integrate_fixture_mixed_candidate(source_name, output_name, *, profile, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:277](../../../workbench/context.py#L277)

## `workbench.pdb.PDB.integrate_fixture_mixed_candidate`

```python
workbench.pdb.PDB.integrate_fixture_mixed_candidate(output, *, expected_source_sha256, profile)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:50](../../../workbench/pdb.py#L50)

## `ctx.pdb.integrate_forward_completion`

```python
ctx.pdb.integrate_forward_completion(source_name, output_name, *, name, type_index, size, fields, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:559](../../../workbench/context.py#L559)

## `workbench.pdb.PDB.integrate_forward_completion`

```python
workbench.pdb.PDB.integrate_forward_completion(output, *, expected_source_sha256, name, type_index, size, fields)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:363](../../../workbench/pdb.py#L363)

## `ctx.pdb.integrate_heterogeneous_member_batch`

```python
ctx.pdb.integrate_heterogeneous_member_batch(source_name, output_name, *, associations, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:669](../../../workbench/context.py#L669)

## `workbench.pdb.PDB.integrate_heterogeneous_member_batch`

```python
workbench.pdb.PDB.integrate_heterogeneous_member_batch(output, *, expected_source_sha256, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:430](../../../workbench/pdb.py#L430)

## `ctx.pdb.integrate_member_type_retarget`

```python
ctx.pdb.integrate_member_type_retarget(source_name, output_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:816](../../../workbench/context.py#L816)

## `workbench.pdb.PDB.integrate_member_type_retarget`

```python
workbench.pdb.PDB.integrate_member_type_retarget(output, *, expected_source_sha256, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:539](../../../workbench/pdb.py#L539)

## `ctx.pdb.integrate_pointer_referent_retarget`

```python
ctx.pdb.integrate_pointer_referent_retarget(source_name, output_name, *, pointer_index, old_target_index, new_target_index, evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:754](../../../workbench/context.py#L754)

## `workbench.pdb.PDB.integrate_pointer_referent_retarget`

```python
workbench.pdb.PDB.integrate_pointer_referent_retarget(output, *, expected_source_sha256, pointer_index, old_target_index, new_target_index, evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:482](../../../workbench/pdb.py#L482)

## `ctx.pdb.integrate_procedure_batch_association`

```python
ctx.pdb.integrate_procedure_batch_association(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:650](../../../workbench/context.py#L650)

## `workbench.pdb.PDB.integrate_procedure_batch_association`

```python
workbench.pdb.PDB.integrate_procedure_batch_association(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:420](../../../workbench/pdb.py#L420)

## `ctx.pdb.integrate_producer_module_slot_batch`

```python
ctx.pdb.integrate_producer_module_slot_batch(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:701](../../../workbench/context.py#L701)

## `workbench.pdb.PDB.integrate_producer_module_slot_batch`

```python
workbench.pdb.PDB.integrate_producer_module_slot_batch(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:448](../../../workbench/pdb.py#L448)

## `ctx.pdb.integrate_producer_module_type_slot`

```python
ctx.pdb.integrate_producer_module_type_slot(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:726](../../../workbench/context.py#L726)

## `workbench.pdb.PDB.integrate_producer_module_type_slot`

```python
workbench.pdb.PDB.integrate_producer_module_type_slot(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:464](../../../workbench/pdb.py#L464)

## `ctx.pdb.integrate_public_symbol_append`

```python
ctx.pdb.integrate_public_symbol_append(source_name, output_name, *, symbols, producer_profile, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:365](../../../workbench/context.py#L365)

## `workbench.pdb.PDB.integrate_public_symbol_append`

```python
workbench.pdb.PDB.integrate_public_symbol_append(output, *, expected_source_sha256, symbols, producer_profile, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:282](../../../workbench/pdb.py#L282)

## `ctx.pdb.integrate_synthetic_ipi_forward_batch`

```python
ctx.pdb.integrate_synthetic_ipi_forward_batch(source_name, output_name, *, producer_profile, targets, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:397](../../../workbench/context.py#L397)

## `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch`

```python
workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch(output, *, expected_source_sha256, producer_profile, targets, evidence)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:302](../../../workbench/pdb.py#L302)

## `ctx.pdb.integrate_tpi_append`

```python
ctx.pdb.integrate_tpi_append(source_name, output_name, *, name, size, fields, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:543](../../../workbench/context.py#L543)

## `workbench.pdb.PDB.integrate_tpi_append`

```python
workbench.pdb.PDB.integrate_tpi_append(output, *, expected_source_sha256, name, size, fields)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:357](../../../workbench/pdb.py#L357)

## `ctx.pdb.integrate_tpi_typed_append`

```python
ctx.pdb.integrate_tpi_typed_append(source_name, output_name, *, name, size, fields, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1080](../../../workbench/context.py#L1080)

## `workbench.pdb.PDB.integrate_tpi_typed_append`

```python
workbench.pdb.PDB.integrate_tpi_typed_append(output, *, expected_source_sha256, name, size, fields, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:769](../../../workbench/pdb.py#L769)

## `ctx.pdb.integrate_typed_vmt_batch`

```python
ctx.pdb.integrate_typed_vmt_batch(source_name, output_name, *, tables, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1065](../../../workbench/context.py#L1065)

## `workbench.pdb.PDB.integrate_typed_vmt_batch`

```python
workbench.pdb.PDB.integrate_typed_vmt_batch(output, *, expected_source_sha256, tables)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:757](../../../workbench/pdb.py#L757)

## `ctx.pdb.integrate_udt_byvalue_branch_chain`

```python
ctx.pdb.integrate_udt_byvalue_branch_chain(source_name, output_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1011](../../../workbench/context.py#L1011)

## `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain`

```python
workbench.pdb.PDB.integrate_udt_byvalue_branch_chain(output, *, expected_source_sha256, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:705](../../../workbench/pdb.py#L705)

## `ctx.pdb.integrate_udt_byvalue_chain`

```python
ctx.pdb.integrate_udt_byvalue_chain(source_name, output_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:948](../../../workbench/context.py#L948)

## `workbench.pdb.PDB.integrate_udt_byvalue_chain`

```python
workbench.pdb.PDB.integrate_udt_byvalue_chain(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:653](../../../workbench/pdb.py#L653)

## `ctx.pdb.integrate_udt_byvalue_fanout`

```python
ctx.pdb.integrate_udt_byvalue_fanout(source_name, output_name, *, child_index, child_name, parents, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:923](../../../workbench/context.py#L923)

## `workbench.pdb.PDB.integrate_udt_byvalue_fanout`

```python
workbench.pdb.PDB.integrate_udt_byvalue_fanout(output, *, expected_source_sha256, child_index, child_name, parents, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:629](../../../workbench/pdb.py#L629)

## `ctx.pdb.integrate_udt_byvalue_growth`

```python
ctx.pdb.integrate_udt_byvalue_growth(source_name, output_name, *, child_index, child_name, parent_index, parent_name, new_field, evidence, expected_source_sha256=None, child_forward_index=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:896](../../../workbench/context.py#L896)

## `workbench.pdb.PDB.integrate_udt_byvalue_growth`

```python
workbench.pdb.PDB.integrate_udt_byvalue_growth(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, new_field, evidence, child_forward_index=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:601](../../../workbench/pdb.py#L601)

## `ctx.pdb.integrate_udt_member_rename`

```python
ctx.pdb.integrate_udt_member_rename(source_name, output_name, *, type_index, name, renames, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:858](../../../workbench/context.py#L858)

## `workbench.pdb.PDB.integrate_udt_member_rename`

```python
workbench.pdb.PDB.integrate_udt_member_rename(output, *, expected_source_sha256, type_index, name, renames, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:571](../../../workbench/pdb.py#L571)

## `ctx.pdb.integrate_udt_member_split`

```python
ctx.pdb.integrate_udt_member_split(source_name, output_name, *, type_index, name, split, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1048](../../../workbench/context.py#L1048)

## `workbench.pdb.PDB.integrate_udt_member_split`

```python
workbench.pdb.PDB.integrate_udt_member_split(output, *, expected_source_sha256, type_index, name, split, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:743](../../../workbench/pdb.py#L743)

## `ctx.pdb.integrate_udt_tail_growth`

```python
ctx.pdb.integrate_udt_tail_growth(source_name, output_name, *, type_index, name, new_field, evidence, expected_source_sha256=None, allow_observed_pointer_only=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1030](../../../workbench/context.py#L1030)

## `workbench.pdb.PDB.integrate_udt_tail_growth`

```python
workbench.pdb.PDB.integrate_udt_tail_growth(output, *, expected_source_sha256, type_index, name, new_field, evidence, allow_observed_pointer_only=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:726](../../../workbench/pdb.py#L726)

## `ctx.pdb.integrated_candidate_capabilities`

```python
ctx.pdb.integrated_candidate_capabilities(operation=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:533](../../../workbench/context.py#L533)

## `workbench.pdb.PDB.integrated_candidate_capabilities`

```python
workbench.pdb.PDB.integrated_candidate_capabilities(operation=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:506](../../../workbench/pdb.py#L506)

## `workbench.pdb.PDB.ipi`

```python
workbench.pdb.PDB.ipi()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:25](../../../workbench/pdb.py#L25)

## `workbench.msf.MSF.iter_stream_chunks`

```python
workbench.msf.MSF.iter_stream_chunks(index, chunk_size=1 << 20)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:151](../../../workbench/msf.py#L151)

## `workbench.pdb.PDB.modules`

```python
workbench.pdb.PDB.modules()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:212](../../../workbench/pdb.py#L212)

## `workbench.msf.MSF`

```python
workbench.msf.MSF(path)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/msf.py:10](../../../workbench/msf.py#L10)

Constructor: explicit.

## `workbench.pdb.PDB.native_layout_audit`

```python
workbench.pdb.PDB.native_layout_audit()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:255](../../../workbench/pdb.py#L255)

## `ctx.pdb.open`

```python
ctx.pdb.open(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:203](../../../workbench/context.py#L203)

## `workbench.pdb.open`

```python
workbench.pdb.open(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:816](../../../workbench/pdb.py#L816)

## `workbench.msf.MSF.overview`

```python
workbench.msf.MSF.overview()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:141](../../../workbench/msf.py#L141)

## `workbench.pdb.PDB`

```python
workbench.pdb.PDB(path)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/pdb.py:8](../../../workbench/pdb.py#L8)

Constructor: explicit.

## `workbench.pdb_builder.PDBBuilder`

```python
workbench.pdb_builder.PDBBuilder(ctx, source, *, detached_identity=None)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:13](../../../workbench/pdb_builder.py#L13)

Constructor: explicit.

## `ctx.pdb.plan_catalog_edits`

```python
ctx.pdb.plan_catalog_edits(source_name, catalog_name, *, expected_source_sha256, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:233](../../../workbench/context.py#L233)

## `workbench.pdb.PDB.plan_catalog_edits`

```python
workbench.pdb.PDB.plan_catalog_edits(*, catalog, expected_source_sha256, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:89](../../../workbench/pdb.py#L89)

## `ctx.pdb.plan_edit`

```python
ctx.pdb.plan_edit(source_name, *, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_name=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:213](../../../workbench/context.py#L213)

## `workbench.pdb.PDB.plan_edit`

```python
workbench.pdb.PDB.plan_edit(*, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_path=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:27](../../../workbench/pdb.py#L27)

## `ctx.pdb.plan_edit_dependencies`

```python
ctx.pdb.plan_edit_dependencies(source_name, *, pe_name=None, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:226](../../../workbench/context.py#L226)

## `workbench.pdb.PDB.plan_edit_dependencies`

```python
workbench.pdb.PDB.plan_edit_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:38](../../../workbench/pdb.py#L38)

## `ctx.pdb.plan_reference_change`

```python
ctx.pdb.plan_reference_change(name, snapshot, changes, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:517](../../../workbench/context.py#L517)

## `workbench.pdb.PDB.plan_reference_change`

```python
workbench.pdb.PDB.plan_reference_change(snapshot, changes, *, max_nodes=50000, max_edges=200000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:343](../../../workbench/pdb.py#L343)

## `ctx.pdb.procedure_reference_inventory`

```python
ctx.pdb.procedure_reference_inventory(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:323](../../../workbench/context.py#L323)

## `workbench.pdb.PDB.procedure_reference_inventory`

```python
workbench.pdb.PDB.procedure_reference_inventory(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:240](../../../workbench/pdb.py#L240)

## `workbench.pdb.PDB.procedure_references`

```python
workbench.pdb.PDB.procedure_references(*, require_public=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:216](../../../workbench/pdb.py#L216)

## `workbench.generic_edit_plan.ProducerRegistry`

```python
workbench.generic_edit_plan.ProducerRegistry
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:236](../../../workbench/generic_edit_plan.py#L236)

Constructor: dataclass fields.

## `workbench.pdb.PDB.publics`

```python
workbench.pdb.PDB.publics()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:148](../../../workbench/pdb.py#L148)

## `workbench.msf.MSF.read_stream`

```python
workbench.msf.MSF.read_stream(index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:88](../../../workbench/msf.py#L88)

## `workbench.msf.MSF.read_stream_range`

```python
workbench.msf.MSF.read_stream_range(index, offset, length)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:94](../../../workbench/msf.py#L94)

## `workbench.msf.rebuild`

```python
workbench.msf.rebuild(streams, output, block_size=4096)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/msf.py:190](../../../workbench/msf.py#L190)

## `ctx.pdb.reference_graph_symbols`

```python
ctx.pdb.reference_graph_symbols(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:343](../../../workbench/context.py#L343)

## `workbench.pdb.PDB.reference_graph_symbols`

```python
workbench.pdb.PDB.reference_graph_symbols(*, producer='unknown', provenance='workbench PDB input', require_public=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:270](../../../workbench/pdb.py#L270)

## `ctx.pdb.reference_graph_tpi`

```python
ctx.pdb.reference_graph_tpi(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:333](../../../workbench/context.py#L333)

## `workbench.pdb.PDB.reference_graph_tpi`

```python
workbench.pdb.PDB.reference_graph_tpi(*, producer='unknown', provenance='workbench PDB input')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:260](../../../workbench/pdb.py#L260)

## `ctx.pdb.reference_graph_types`

```python
ctx.pdb.reference_graph_types(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:338](../../../workbench/context.py#L338)

## `workbench.pdb.PDB.reference_graph_types`

```python
workbench.pdb.PDB.reference_graph_types(*, producer='unknown', provenance='workbench PDB input')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:265](../../../workbench/pdb.py#L265)

## `workbench.pdb_builder.PDBBuilder.refine`

```python
workbench.pdb_builder.PDBBuilder.refine(*, expected_revision, changes)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:51](../../../workbench/pdb_builder.py#L51)

## `ctx.pdb.replace_type_namespace`

```python
ctx.pdb.replace_type_namespace(source_name, graph_name, mapping, output_name, *, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:808](../../../workbench/context.py#L808)

## `workbench.pdb.replace_type_namespace`

```python
workbench.pdb.replace_type_namespace(source, graph_tpi, mapping, candidate, *, evidence)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:841](../../../workbench/pdb.py#L841)

## `workbench.pdb_builder.PDBBuilder.row_digest`

```python
workbench.pdb_builder.PDBBuilder.row_digest(family, ident)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:47](../../../workbench/pdb_builder.py#L47)

## `workbench.pdb_builder.PDBBuilder.save`

```python
workbench.pdb_builder.PDBBuilder.save(output, *, compiler=None, compiler_cpu=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:63](../../../workbench/pdb_builder.py#L63)

## `workbench.pdb_builder.PDBBuilder.snapshot`

```python
workbench.pdb_builder.PDBBuilder.snapshot()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:43](../../../workbench/pdb_builder.py#L43)

## `workbench.symbols.SymbolIndex.stats`

```python
workbench.symbols.SymbolIndex.stats()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/symbols.py:17](../../../workbench/symbols.py#L17)

## `workbench.msf.MSF.stream_size`

```python
workbench.msf.MSF.stream_size(index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:137](../../../workbench/msf.py#L137)

## `workbench.msf.StreamSource`

```python
workbench.msf.StreamSource(size, chunks)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/msf.py:181](../../../workbench/msf.py#L181)

Constructor: explicit.

## `workbench.pdb.PDB.symbol_record_count`

```python
workbench.pdb.PDB.symbol_record_count()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:201](../../../workbench/pdb.py#L201)

## `workbench.symbols.SymbolIndex`

```python
workbench.symbols.SymbolIndex(publics)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/symbols.py:3](../../../workbench/symbols.py#L3)

Constructor: explicit.

## `workbench.generic_edit_plan.EditIntent.to_dict`

```python
workbench.generic_edit_plan.EditIntent.to_dict()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:206](../../../workbench/generic_edit_plan.py#L206)

## `workbench.generic_edit_plan.EditPlan.to_dict`

```python
workbench.generic_edit_plan.EditPlan.to_dict()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:217](../../../workbench/generic_edit_plan.py#L217)

## `workbench.generic_edit_plan.ProducerRegistry.to_dict`

```python
workbench.generic_edit_plan.ProducerRegistry.to_dict()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/generic_edit_plan.py:267](../../../workbench/generic_edit_plan.py#L267)

## `workbench.pdb.PDB.tpi`

```python
workbench.pdb.PDB.tpi()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:21](../../../workbench/pdb.py#L21)

## `workbench.pdb.PDB.type_count`

```python
workbench.pdb.PDB.type_count()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:531](../../../workbench/pdb.py#L531)

## `workbench.pdb.PDB.type_find`

```python
workbench.pdb.PDB.type_find(name, include_forward=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:205](../../../workbench/pdb.py#L205)

## `workbench.pdb_builder.PDBBuilder.validate`

```python
workbench.pdb_builder.PDBBuilder.validate()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:59](../../../workbench/pdb_builder.py#L59)

## `ctx.pdb.validate_reference_graph`

```python
ctx.pdb.validate_reference_graph(name, snapshot, *, require_complete=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:512](../../../workbench/context.py#L512)

## `workbench.pdb.PDB.validate_reference_graph`

```python
workbench.pdb.PDB.validate_reference_graph(snapshot, *, require_complete=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:338](../../../workbench/pdb.py#L338)

## `workbench.pdb_builder.PDBBuilder.verify_companion`

```python
workbench.pdb_builder.PDBBuilder.verify_companion(source, companion, *, compiler=None, compiler_cpu=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb_builder.py:83](../../../workbench/pdb_builder.py#L83)
