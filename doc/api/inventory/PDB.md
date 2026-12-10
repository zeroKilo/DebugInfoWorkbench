# PDB — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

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

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:288](../../../workbench/context.py#L288)

## `workbench.pdb.PDB.assess_fixture_catalog`

```python
workbench.pdb.PDB.assess_fixture_catalog(*, plan, catalog, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:95](../../../workbench/pdb.py#L95)

## `ctx.pdb.assess_fixture_enum_method`

```python
ctx.pdb.assess_fixture_enum_method(source_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:497](../../../workbench/context.py#L497)

## `workbench.pdb.PDB.assess_fixture_enum_method`

```python
workbench.pdb.PDB.assess_fixture_enum_method(*, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:79](../../../workbench/pdb.py#L79)

## `ctx.pdb.assess_fixture_indexed_ipi_forward`

```python
ctx.pdb.assess_fixture_indexed_ipi_forward(name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:473](../../../workbench/context.py#L473)

## `workbench.pdb.PDB.assess_fixture_indexed_ipi_forward`

```python
workbench.pdb.PDB.assess_fixture_indexed_ipi_forward(*, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:67](../../../workbench/pdb.py#L67)

## `ctx.pdb.assess_namespace_replacement`

```python
ctx.pdb.assess_namespace_replacement(source_name, graph_name, mapping, *, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:849](../../../workbench/context.py#L849)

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

## `workbench.fresh_abi_metadata.build`

```python
workbench.fresh_abi_metadata.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_abi_metadata.py:132](../../../workbench/fresh_abi_metadata.py#L132)

## `workbench.fresh_combined_abi.build`

```python
workbench.fresh_combined_abi.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_combined_abi.py:37](../../../workbench/fresh_combined_abi.py#L37)

## `workbench.fresh_ipi_plan.build`

```python
workbench.fresh_ipi_plan.build(document, pe_path, *, hash_stream_index, static_members=False, _data_plan=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_ipi_plan.py:33](../../../workbench/fresh_ipi_plan.py#L33)

## `workbench.fresh_pdb_data.build`

```python
workbench.fresh_pdb_data.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_data.py:12](../../../workbench/fresh_pdb_data.py#L12)

## `workbench.fresh_pdb_g3.build`

```python
workbench.fresh_pdb_g3.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** experimental · **Source:** [workbench/fresh_pdb_g3.py:271](../../../workbench/fresh_pdb_g3.py#L271)

## `workbench.fresh_pdb_ipi.build`

```python
workbench.fresh_pdb_ipi.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_ipi.py:11](../../../workbench/fresh_pdb_ipi.py#L11)

## `workbench.fresh_pdb_parameters.build`

```python
workbench.fresh_pdb_parameters.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_parameters.py:12](../../../workbench/fresh_pdb_parameters.py#L12)

## `workbench.fresh_type_plan.build`

```python
workbench.fresh_type_plan.build(document, pe_path, *, _static_member=False, _forward_static_member=False, _data_plan=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_type_plan.py:27](../../../workbench/fresh_type_plan.py#L27)

## `workbench.fresh_typed_address.build`

```python
workbench.fresh_typed_address.build(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_typed_address.py:117](../../../workbench/fresh_typed_address.py#L117)

## `workbench.fresh_x86_pdb.build`

```python
workbench.fresh_x86_pdb.build(pe_path, graph, symbol_plan, *, ipi_plan=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_x86_pdb.py:22](../../../workbench/fresh_x86_pdb.py#L22)

## `ctx.pdb.build_fresh_pdb_g3`

```python
ctx.pdb.build_fresh_pdb_g3(metadata_name, pe_name, *, compiler=None)
```

**Kind:** method · **Scope:** experimental · **Source:** [workbench/context.py:248](../../../workbench/context.py#L248)

## `ctx.pdb.build_fresh_pdb_ipi`

```python
ctx.pdb.build_fresh_pdb_ipi(metadata_name, pe_name, *, compiler=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:224](../../../workbench/context.py#L224)

## `ctx.pdb.build_fresh_pdb_parameters`

```python
ctx.pdb.build_fresh_pdb_parameters(metadata_name, pe_name, *, compiler=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:231](../../../workbench/context.py#L231)

## `ctx.pdb.build_fresh_type_plan`

```python
ctx.pdb.build_fresh_type_plan(metadata_name, pe_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:238](../../../workbench/context.py#L238)

## `workbench.fresh_pdb_data.build_scope_v2`

```python
workbench.fresh_pdb_data.build_scope_v2(document, pe_path, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_data.py:15](../../../workbench/fresh_pdb_data.py#L15)

## `workbench.fresh_pdb_g3.Candidate`

```python
workbench.fresh_pdb_g3.Candidate
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_g3.py:246](../../../workbench/fresh_pdb_g3.py#L246)

Constructor: dataclass fields.

Declared fields: `report: dict`, `streams: tuple`.

## `workbench.fresh_metadata.canonical_bytes`

```python
workbench.fresh_metadata.canonical_bytes(value)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:143](../../../workbench/fresh_metadata.py#L143)

## `ctx.pdb.check_reference_transaction`

```python
ctx.pdb.check_reference_transaction(name, snapshot, changes, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:568](../../../workbench/context.py#L568)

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

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1170](../../../workbench/context.py#L1170)

## `workbench.pdb.PDB.compare_candidate_dependency_batch`

```python
workbench.pdb.PDB.compare_candidate_dependency_batch(candidate, *, structures, expected_indices, expected_pointers, enums=(), expected_enums=None, expected_source_udts=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:803](../../../workbench/pdb.py#L803)

## `ctx.pdb.compare_candidate_direct_procedure_type_patch`

```python
ctx.pdb.compare_candidate_direct_procedure_type_patch(source_name, candidate_name, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:688](../../../workbench/context.py#L688)

## `workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch`

```python
workbench.pdb.PDB.compare_candidate_direct_procedure_type_patch(candidate, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:413](../../../workbench/pdb.py#L413)

## `ctx.pdb.compare_candidate_enum_forward_completion`

```python
ctx.pdb.compare_candidate_enum_forward_completion(source_name, candidate_name, *, type_index, enumerators, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:660](../../../workbench/context.py#L660)

## `workbench.pdb.PDB.compare_candidate_enum_forward_completion`

```python
workbench.pdb.PDB.compare_candidate_enum_forward_completion(candidate, *, type_index, enumerators, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:397](../../../workbench/pdb.py#L397)

## `ctx.pdb.compare_candidate_forward_completion`

```python
ctx.pdb.compare_candidate_forward_completion(source_name, candidate_name, *, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:645](../../../workbench/context.py#L645)

## `workbench.pdb.PDB.compare_candidate_forward_completion`

```python
workbench.pdb.PDB.compare_candidate_forward_completion(candidate, *, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:385](../../../workbench/pdb.py#L385)

## `ctx.pdb.compare_candidate_heterogeneous_member_batch`

```python
ctx.pdb.compare_candidate_heterogeneous_member_batch(source_name, candidate_name, *, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:731](../../../workbench/context.py#L731)

## `workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch`

```python
workbench.pdb.PDB.compare_candidate_heterogeneous_member_batch(candidate, *, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:437](../../../workbench/pdb.py#L437)

## `ctx.pdb.compare_candidate_member_type_retarget`

```python
ctx.pdb.compare_candidate_member_type_retarget(source_name, candidate_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:880](../../../workbench/context.py#L880)

## `workbench.pdb.PDB.compare_candidate_member_type_retarget`

```python
workbench.pdb.PDB.compare_candidate_member_type_retarget(candidate, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:549](../../../workbench/pdb.py#L549)

## `ctx.pdb.compare_candidate_pointer_referent_retarget`

```python
ctx.pdb.compare_candidate_pointer_referent_retarget(source_name, candidate_name, *, pointer_index, old_target_index, new_target_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:819](../../../workbench/context.py#L819)

## `workbench.pdb.PDB.compare_candidate_pointer_referent_retarget`

```python
workbench.pdb.PDB.compare_candidate_pointer_referent_retarget(candidate, *, pointer_index, old_target_index, new_target_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:492](../../../workbench/pdb.py#L492)

## `ctx.pdb.compare_candidate_procedure_association`

```python
ctx.pdb.compare_candidate_procedure_association(source_name, candidate_name, *, name, section, offset, module_index, type_index, length, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:651](../../../workbench/context.py#L651)

## `workbench.pdb.PDB.compare_candidate_procedure_association`

```python
workbench.pdb.PDB.compare_candidate_procedure_association(candidate, *, name, section, offset, module_index, type_index, length, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:390](../../../workbench/pdb.py#L390)

## `ctx.pdb.compare_candidate_procedure_batch_association`

```python
ctx.pdb.compare_candidate_procedure_batch_association(source_name, candidate_name, *, associations, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:740](../../../workbench/context.py#L740)

## `workbench.pdb.PDB.compare_candidate_procedure_batch_association`

```python
workbench.pdb.PDB.compare_candidate_procedure_batch_association(candidate, *, associations, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:442](../../../workbench/pdb.py#L442)

## `ctx.pdb.compare_candidate_producer_module_slot_batch`

```python
ctx.pdb.compare_candidate_producer_module_slot_batch(source_name, candidate_name, *, associations, type_index, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:765](../../../workbench/context.py#L765)

## `workbench.pdb.PDB.compare_candidate_producer_module_slot_batch`

```python
workbench.pdb.PDB.compare_candidate_producer_module_slot_batch(candidate, *, associations, type_index, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:457](../../../workbench/pdb.py#L457)

## `ctx.pdb.compare_candidate_producer_module_type_slot`

```python
ctx.pdb.compare_candidate_producer_module_type_slot(source_name, candidate_name, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:791](../../../workbench/context.py#L791)

## `workbench.pdb.PDB.compare_candidate_producer_module_type_slot`

```python
workbench.pdb.PDB.compare_candidate_producer_module_type_slot(candidate, *, name, section, offset, type_index, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:474](../../../workbench/pdb.py#L474)

## `ctx.pdb.compare_candidate_public_symbol_append`

```python
ctx.pdb.compare_candidate_public_symbol_append(source_name, candidate_name, *, symbols, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:429](../../../workbench/context.py#L429)

## `workbench.pdb.PDB.compare_candidate_public_symbol_append`

```python
workbench.pdb.PDB.compare_candidate_public_symbol_append(candidate, *, symbols, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:290](../../../workbench/pdb.py#L290)

## `ctx.pdb.compare_candidate_synthetic_ipi_forward_batch`

```python
ctx.pdb.compare_candidate_synthetic_ipi_forward_batch(source_name, candidate_name, *, targets, producer_profile, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:461](../../../workbench/context.py#L461)

## `workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch`

```python
workbench.pdb.PDB.compare_candidate_synthetic_ipi_forward_batch(candidate, *, expected_source_sha256, targets, producer_profile)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:310](../../../workbench/pdb.py#L310)

## `ctx.pdb.compare_candidate_tpi_append`

```python
ctx.pdb.compare_candidate_tpi_append(source_name, candidate_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:639](../../../workbench/context.py#L639)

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

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1028](../../../workbench/context.py#L1028)

## `workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate`

```python
workbench.pdb.PDB.coordinate_udt_dependency_dag_candidate(output, *, expected_source_sha256, profile, child_index, child_name, parents, new_field, evidence, chain_parent_index=None, grandparent_index=None, grandparent_name=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:685](../../../workbench/pdb.py#L685)

## `workbench.pdb.PDB.dbi`

```python
workbench.pdb.PDB.dbi()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:140](../../../workbench/pdb.py#L140)

## `ctx.pdb.edit`

```python
ctx.pdb.edit(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:843](../../../workbench/context.py#L843)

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

## `workbench.symbols.SymbolIndex.find`

```python
workbench.symbols.SymbolIndex.find(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/symbols.py:11](../../../workbench/symbols.py#L11)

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

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:584](../../../workbench/context.py#L584)

## `workbench.pdb.PDB.inspect_candidate_producer`

```python
workbench.pdb.PDB.inspect_candidate_producer(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:511](../../../workbench/pdb.py#L511)

## `ctx.pdb.inspect_candidate_producer_partial`

```python
ctx.pdb.inspect_candidate_producer_partial(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:828](../../../workbench/context.py#L828)

## `workbench.pdb.PDB.inspect_candidate_producer_partial`

```python
workbench.pdb.PDB.inspect_candidate_producer_partial(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:516](../../../workbench/pdb.py#L516)

## `ctx.pdb.inspect_complete_to_forward_plan`

```python
ctx.pdb.inspect_complete_to_forward_plan(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:538](../../../workbench/context.py#L538)

## `workbench.pdb.PDB.inspect_complete_to_forward_plan`

```python
workbench.pdb.PDB.inspect_complete_to_forward_plan(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:318](../../../workbench/pdb.py#L318)

## `ctx.pdb.inspect_cross_stream_dependency_witness`

```python
ctx.pdb.inspect_cross_stream_dependency_witness(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:553](../../../workbench/context.py#L553)

## `workbench.pdb.PDB.inspect_cross_stream_dependency_witness`

```python
workbench.pdb.PDB.inspect_cross_stream_dependency_witness(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:333](../../../workbench/pdb.py#L333)

## `ctx.pdb.inspect_cross_stream_type_dependencies`

```python
ctx.pdb.inspect_cross_stream_type_dependencies(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:543](../../../workbench/context.py#L543)

## `workbench.pdb.PDB.inspect_cross_stream_type_dependencies`

```python
workbench.pdb.PDB.inspect_cross_stream_type_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:323](../../../workbench/pdb.py#L323)

## `ctx.pdb.inspect_generic_candidate_preflight`

```python
ctx.pdb.inspect_generic_candidate_preflight(source_name, *, plan, pe_name=None, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:315](../../../workbench/context.py#L315)

## `workbench.pdb.PDB.inspect_generic_candidate_preflight`

```python
workbench.pdb.PDB.inspect_generic_candidate_preflight(*, plan, pe_path=None, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:43](../../../workbench/pdb.py#L43)

## `ctx.pdb.inspect_generic_producer_profiles`

```python
ctx.pdb.inspect_generic_producer_profiles(source_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:310](../../../workbench/context.py#L310)

## `workbench.pdb.PDB.inspect_generic_producer_profiles`

```python
workbench.pdb.PDB.inspect_generic_producer_profiles(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:220](../../../workbench/pdb.py#L220)

## `ctx.pdb.inspect_procedure_identity_reconciliation`

```python
ctx.pdb.inspect_procedure_identity_reconciliation(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:374](../../../workbench/context.py#L374)

## `workbench.pdb.PDB.inspect_procedure_identity_reconciliation`

```python
workbench.pdb.PDB.inspect_procedure_identity_reconciliation(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:245](../../../workbench/pdb.py#L245)

## `ctx.pdb.inspect_producer_compatibility`

```python
ctx.pdb.inspect_producer_compatibility(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:838](../../../workbench/context.py#L838)

## `workbench.pdb.PDB.inspect_producer_compatibility`

```python
workbench.pdb.PDB.inspect_producer_compatibility(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:526](../../../workbench/pdb.py#L526)

## `ctx.pdb.inspect_producer_geometry`

```python
ctx.pdb.inspect_producer_geometry(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:353](../../../workbench/context.py#L353)

## `workbench.pdb.PDB.inspect_producer_geometry`

```python
workbench.pdb.PDB.inspect_producer_geometry(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:225](../../../workbench/pdb.py#L225)

## `ctx.pdb.inspect_producer_global_index`

```python
ctx.pdb.inspect_producer_global_index(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:833](../../../workbench/context.py#L833)

## `workbench.pdb.PDB.inspect_producer_global_index`

```python
workbench.pdb.PDB.inspect_producer_global_index(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:521](../../../workbench/pdb.py#L521)

## `ctx.pdb.inspect_producer_module_reference_compat`

```python
ctx.pdb.inspect_producer_module_reference_compat(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:363](../../../workbench/context.py#L363)

## `ctx.pdb.inspect_producer_public_index`

```python
ctx.pdb.inspect_producer_public_index(name, **budgets)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:438](../../../workbench/context.py#L438)

## `workbench.pdb.PDB.inspect_producer_public_index`

```python
workbench.pdb.PDB.inspect_producer_public_index(**budgets)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:297](../../../workbench/pdb.py#L297)

## `ctx.pdb.inspect_public_symbol_append_plan`

```python
ctx.pdb.inspect_public_symbol_append_plan(name, *, pe_name=None, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:404](../../../workbench/context.py#L404)

## `workbench.pdb.PDB.inspect_public_symbol_append_plan`

```python
workbench.pdb.PDB.inspect_public_symbol_append_plan(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:277](../../../workbench/pdb.py#L277)

## `ctx.pdb.inspect_public_symbol_counts`

```python
ctx.pdb.inspect_public_symbol_counts(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:399](../../../workbench/context.py#L399)

## `workbench.pdb.PDB.inspect_public_symbol_counts`

```python
workbench.pdb.PDB.inspect_public_symbol_counts(*, expected_source_sha256=None, max_source_bytes=256 * 1024 * 1024, max_symbol_bytes=128 * 1024 * 1024, max_symbols=1000000, max_publics=1000000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:155](../../../workbench/pdb.py#L155)

## `ctx.pdb.inspect_resource_envelope`

```python
ctx.pdb.inspect_resource_envelope(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:573](../../../workbench/context.py#L573)

## `workbench.pdb.PDB.inspect_resource_envelope`

```python
workbench.pdb.PDB.inspect_resource_envelope(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:501](../../../workbench/pdb.py#L501)

## `ctx.pdb.inspect_scoped_cross_stream_dependencies`

```python
ctx.pdb.inspect_scoped_cross_stream_dependencies(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:548](../../../workbench/context.py#L548)

## `workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies`

```python
workbench.pdb.PDB.inspect_scoped_cross_stream_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:328](../../../workbench/pdb.py#L328)

## `ctx.pdb.inspect_source_udt_closure`

```python
ctx.pdb.inspect_source_udt_closure(source_name, index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1162](../../../workbench/context.py#L1162)

## `workbench.pdb.PDB.inspect_source_udt_closure`

```python
workbench.pdb.PDB.inspect_source_udt_closure(index, *, forward_mappings=None, layout_witnesses=None, allow_tail_padding=False, max_depth=8, max_nodes=64)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:796](../../../workbench/pdb.py#L796)

## `ctx.pdb.inspect_tpi_sparse_offsets`

```python
ctx.pdb.inspect_tpi_sparse_offsets(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:358](../../../workbench/context.py#L358)

## `workbench.pdb.PDB.inspect_tpi_sparse_offsets`

```python
workbench.pdb.PDB.inspect_tpi_sparse_offsets(**limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:230](../../../workbench/pdb.py#L230)

## `ctx.pdb.inspect_type_record_views`

```python
ctx.pdb.inspect_type_record_views(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:394](../../../workbench/context.py#L394)

## `workbench.pdb.PDB.inspect_type_record_views`

```python
workbench.pdb.PDB.inspect_type_record_views(*, stream='TPI', indices=(), expected_source_sha256, include_raw=False, max_source_bytes=256 * 1024 * 1024, max_stream_bytes=128 * 1024 * 1024, max_records=200000, window_bytes=64 * 1024, max_selected=32, max_output_bytes=1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:107](../../../workbench/pdb.py#L107)

## `ctx.pdb.inspect_udt_byvalue_branch_chain`

```python
ctx.pdb.inspect_udt_byvalue_branch_chain(source_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1049](../../../workbench/context.py#L1049)

## `workbench.pdb.PDB.inspect_udt_byvalue_branch_chain`

```python
workbench.pdb.PDB.inspect_udt_byvalue_branch_chain(*, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:697](../../../workbench/pdb.py#L697)

## `ctx.pdb.inspect_udt_byvalue_chain`

```python
ctx.pdb.inspect_udt_byvalue_chain(source_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:986](../../../workbench/context.py#L986)

## `workbench.pdb.PDB.inspect_udt_byvalue_chain`

```python
workbench.pdb.PDB.inspect_udt_byvalue_chain(*, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:645](../../../workbench/pdb.py#L645)

## `ctx.pdb.inspect_udt_byvalue_fanout`

```python
ctx.pdb.inspect_udt_byvalue_fanout(source_name, *, child_index, child_name, parents)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:963](../../../workbench/context.py#L963)

## `workbench.pdb.PDB.inspect_udt_byvalue_fanout`

```python
workbench.pdb.PDB.inspect_udt_byvalue_fanout(*, child_index, child_name, parents)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:623](../../../workbench/pdb.py#L623)

## `ctx.pdb.inspect_udt_dependency_dag`

```python
ctx.pdb.inspect_udt_dependency_dag(source_name, *, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1013](../../../workbench/context.py#L1013)

## `workbench.pdb.PDB.inspect_udt_dependency_dag`

```python
workbench.pdb.PDB.inspect_udt_dependency_dag(*, expected_source_sha256, profile, child_index, child_name, parents, new_field, chain_parent_index=None, grandparent_index=None, grandparent_name=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:673](../../../workbench/pdb.py#L673)

## `ctx.pdb.inspect_udt_forward_mapping`

```python
ctx.pdb.inspect_udt_forward_mapping(source_name, *, forward_index, complete_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:935](../../../workbench/context.py#L935)

## `workbench.pdb.PDB.inspect_udt_forward_mapping`

```python
workbench.pdb.PDB.inspect_udt_forward_mapping(*, forward_index, complete_index)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:595](../../../workbench/pdb.py#L595)

## `ctx.pdb.inspect_udt_resize_dependency_paths`

```python
ctx.pdb.inspect_udt_resize_dependency_paths(source_name, *, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:928](../../../workbench/context.py#L928)

## `workbench.pdb.PDB.inspect_udt_resize_dependency_paths`

```python
workbench.pdb.PDB.inspect_udt_resize_dependency_paths(*, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:589](../../../workbench/pdb.py#L589)

## `ctx.pdb.inspect_udt_resize_impact`

```python
ctx.pdb.inspect_udt_resize_impact(source_name, *, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:921](../../../workbench/context.py#L921)

## `workbench.pdb.PDB.inspect_udt_resize_impact`

```python
workbench.pdb.PDB.inspect_udt_resize_impact(*, type_index, name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:584](../../../workbench/pdb.py#L584)

## `ctx.pdb.integrate_complete_udt_correction`

```python
ctx.pdb.integrate_complete_udt_correction(source_name, output_name, *, type_index, name, corrections, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:887](../../../workbench/context.py#L887)

## `workbench.pdb.PDB.integrate_complete_udt_correction`

```python
workbench.pdb.PDB.integrate_complete_udt_correction(output, *, expected_source_sha256, type_index, name, corrections, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:557](../../../workbench/pdb.py#L557)

## `ctx.pdb.integrate_dependency_batch`

```python
ctx.pdb.integrate_dependency_batch(source_name, output_name, *, structures, enums=(), expected_source_sha256=None, allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1142](../../../workbench/context.py#L1142)

## `workbench.pdb.PDB.integrate_dependency_batch`

```python
workbench.pdb.PDB.integrate_dependency_batch(output, *, expected_source_sha256, structures, enums=(), allow_transitive_source_udts=False, source_forward_mappings=None, source_layout_witnesses=None, allow_source_tail_padding=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:784](../../../workbench/pdb.py#L784)

## `ctx.pdb.integrate_direct_procedure_type_patch`

```python
ctx.pdb.integrate_direct_procedure_type_patch(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:668](../../../workbench/context.py#L668)

## `workbench.pdb.PDB.integrate_direct_procedure_type_patch`

```python
workbench.pdb.PDB.integrate_direct_procedure_type_patch(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:403](../../../workbench/pdb.py#L403)

## `ctx.pdb.integrate_disposable_forward_format`

```python
ctx.pdb.integrate_disposable_forward_format(source_name, output_name, *, plan, expected_plan_sha256, explicit_format_only_opt_in=False)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:520](../../../workbench/context.py#L520)

## `ctx.pdb.integrate_enum_forward_completion`

```python
ctx.pdb.integrate_enum_forward_completion(source_name, output_name, *, name, type_index, enumerators, underlying, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:621](../../../workbench/context.py#L621)

## `workbench.pdb.PDB.integrate_enum_forward_completion`

```python
workbench.pdb.PDB.integrate_enum_forward_completion(output, *, expected_source_sha256, name, type_index, enumerators, underlying, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:371](../../../workbench/pdb.py#L371)

## `ctx.pdb.integrate_fixture_catalog`

```python
ctx.pdb.integrate_fixture_catalog(source_name, catalog_name, output_name, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:296](../../../workbench/context.py#L296)

## `workbench.pdb.PDB.integrate_fixture_catalog`

```python
workbench.pdb.PDB.integrate_fixture_catalog(output, *, plan, catalog, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:101](../../../workbench/pdb.py#L101)

## `ctx.pdb.integrate_fixture_enum_method`

```python
ctx.pdb.integrate_fixture_enum_method(source_name, output_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:505](../../../workbench/context.py#L505)

## `workbench.pdb.PDB.integrate_fixture_enum_method`

```python
workbench.pdb.PDB.integrate_fixture_enum_method(output, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:84](../../../workbench/pdb.py#L84)

## `ctx.pdb.integrate_fixture_forward_completion`

```python
ctx.pdb.integrate_fixture_forward_completion(source_name, output_name, *, profile, expected_target_record_sha256, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:337](../../../workbench/context.py#L337)

## `workbench.pdb.PDB.integrate_fixture_forward_completion`

```python
workbench.pdb.PDB.integrate_fixture_forward_completion(output, *, expected_source_sha256, profile, expected_target_record_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:59](../../../workbench/pdb.py#L59)

## `ctx.pdb.integrate_fixture_indexed_ipi_forward`

```python
ctx.pdb.integrate_fixture_indexed_ipi_forward(source_name, output_name, *, plan, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:482](../../../workbench/context.py#L482)

## `workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward`

```python
workbench.pdb.PDB.integrate_fixture_indexed_ipi_forward(output, *, plan, expected_source_sha256)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:72](../../../workbench/pdb.py#L72)

## `ctx.pdb.integrate_fixture_mixed_candidate`

```python
ctx.pdb.integrate_fixture_mixed_candidate(source_name, output_name, *, profile, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:323](../../../workbench/context.py#L323)

## `workbench.pdb.PDB.integrate_fixture_mixed_candidate`

```python
workbench.pdb.PDB.integrate_fixture_mixed_candidate(output, *, expected_source_sha256, profile)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:50](../../../workbench/pdb.py#L50)

## `ctx.pdb.integrate_forward_completion`

```python
ctx.pdb.integrate_forward_completion(source_name, output_name, *, name, type_index, size, fields, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:605](../../../workbench/context.py#L605)

## `workbench.pdb.PDB.integrate_forward_completion`

```python
workbench.pdb.PDB.integrate_forward_completion(output, *, expected_source_sha256, name, type_index, size, fields)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:363](../../../workbench/pdb.py#L363)

## `ctx.pdb.integrate_heterogeneous_member_batch`

```python
ctx.pdb.integrate_heterogeneous_member_batch(source_name, output_name, *, associations, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:715](../../../workbench/context.py#L715)

## `workbench.pdb.PDB.integrate_heterogeneous_member_batch`

```python
workbench.pdb.PDB.integrate_heterogeneous_member_batch(output, *, expected_source_sha256, associations)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:430](../../../workbench/pdb.py#L430)

## `ctx.pdb.integrate_member_type_retarget`

```python
ctx.pdb.integrate_member_type_retarget(source_name, output_name, *, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:862](../../../workbench/context.py#L862)

## `workbench.pdb.PDB.integrate_member_type_retarget`

```python
workbench.pdb.PDB.integrate_member_type_retarget(output, *, expected_source_sha256, fieldlist_index, member_type_byte_offset, old_type_index, new_type_index, evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:539](../../../workbench/pdb.py#L539)

## `ctx.pdb.integrate_pointer_referent_retarget`

```python
ctx.pdb.integrate_pointer_referent_retarget(source_name, output_name, *, pointer_index, old_target_index, new_target_index, evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:800](../../../workbench/context.py#L800)

## `workbench.pdb.PDB.integrate_pointer_referent_retarget`

```python
workbench.pdb.PDB.integrate_pointer_referent_retarget(output, *, expected_source_sha256, pointer_index, old_target_index, new_target_index, evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:482](../../../workbench/pdb.py#L482)

## `ctx.pdb.integrate_procedure_batch_association`

```python
ctx.pdb.integrate_procedure_batch_association(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:696](../../../workbench/context.py#L696)

## `workbench.pdb.PDB.integrate_procedure_batch_association`

```python
workbench.pdb.PDB.integrate_procedure_batch_association(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:420](../../../workbench/pdb.py#L420)

## `ctx.pdb.integrate_producer_module_slot_batch`

```python
ctx.pdb.integrate_producer_module_slot_batch(source_name, output_name, *, associations, return_type, parameters=(), signature_evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:747](../../../workbench/context.py#L747)

## `workbench.pdb.PDB.integrate_producer_module_slot_batch`

```python
workbench.pdb.PDB.integrate_producer_module_slot_batch(output, *, expected_source_sha256, associations, return_type, parameters=(), signature_evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:448](../../../workbench/pdb.py#L448)

## `ctx.pdb.integrate_producer_module_type_slot`

```python
ctx.pdb.integrate_producer_module_type_slot(source_name, output_name, *, name, section, offset, return_type, parameters=(), evidence=(), expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:772](../../../workbench/context.py#L772)

## `workbench.pdb.PDB.integrate_producer_module_type_slot`

```python
workbench.pdb.PDB.integrate_producer_module_type_slot(output, *, expected_source_sha256, name, section, offset, return_type, parameters=(), evidence=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:464](../../../workbench/pdb.py#L464)

## `ctx.pdb.integrate_public_symbol_append`

```python
ctx.pdb.integrate_public_symbol_append(source_name, output_name, *, symbols, producer_profile, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:411](../../../workbench/context.py#L411)

## `workbench.pdb.PDB.integrate_public_symbol_append`

```python
workbench.pdb.PDB.integrate_public_symbol_append(output, *, expected_source_sha256, symbols, producer_profile, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:282](../../../workbench/pdb.py#L282)

## `ctx.pdb.integrate_synthetic_ipi_forward_batch`

```python
ctx.pdb.integrate_synthetic_ipi_forward_batch(source_name, output_name, *, producer_profile, targets, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/context.py:443](../../../workbench/context.py#L443)

## `workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch`

```python
workbench.pdb.PDB.integrate_synthetic_ipi_forward_batch(output, *, expected_source_sha256, producer_profile, targets, evidence)
```

**Kind:** method · **Scope:** fixture-limited · **Source:** [workbench/pdb.py:302](../../../workbench/pdb.py#L302)

## `ctx.pdb.integrate_tpi_append`

```python
ctx.pdb.integrate_tpi_append(source_name, output_name, *, name, size, fields, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:589](../../../workbench/context.py#L589)

## `workbench.pdb.PDB.integrate_tpi_append`

```python
workbench.pdb.PDB.integrate_tpi_append(output, *, expected_source_sha256, name, size, fields)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:357](../../../workbench/pdb.py#L357)

## `ctx.pdb.integrate_tpi_typed_append`

```python
ctx.pdb.integrate_tpi_typed_append(source_name, output_name, *, name, size, fields, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1126](../../../workbench/context.py#L1126)

## `workbench.pdb.PDB.integrate_tpi_typed_append`

```python
workbench.pdb.PDB.integrate_tpi_typed_append(output, *, expected_source_sha256, name, size, fields, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:769](../../../workbench/pdb.py#L769)

## `ctx.pdb.integrate_typed_vmt_batch`

```python
ctx.pdb.integrate_typed_vmt_batch(source_name, output_name, *, tables, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1111](../../../workbench/context.py#L1111)

## `workbench.pdb.PDB.integrate_typed_vmt_batch`

```python
workbench.pdb.PDB.integrate_typed_vmt_batch(output, *, expected_source_sha256, tables)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:757](../../../workbench/pdb.py#L757)

## `ctx.pdb.integrate_udt_byvalue_branch_chain`

```python
ctx.pdb.integrate_udt_byvalue_branch_chain(source_name, output_name, *, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1057](../../../workbench/context.py#L1057)

## `workbench.pdb.PDB.integrate_udt_byvalue_branch_chain`

```python
workbench.pdb.PDB.integrate_udt_byvalue_branch_chain(output, *, expected_source_sha256, child_index, child_name, parents, chain_parent_index, grandparent_index, grandparent_name, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:705](../../../workbench/pdb.py#L705)

## `ctx.pdb.integrate_udt_byvalue_chain`

```python
ctx.pdb.integrate_udt_byvalue_chain(source_name, output_name, *, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:994](../../../workbench/context.py#L994)

## `workbench.pdb.PDB.integrate_udt_byvalue_chain`

```python
workbench.pdb.PDB.integrate_udt_byvalue_chain(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, grandparent_index, grandparent_name, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:653](../../../workbench/pdb.py#L653)

## `ctx.pdb.integrate_udt_byvalue_fanout`

```python
ctx.pdb.integrate_udt_byvalue_fanout(source_name, output_name, *, child_index, child_name, parents, new_field, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:969](../../../workbench/context.py#L969)

## `workbench.pdb.PDB.integrate_udt_byvalue_fanout`

```python
workbench.pdb.PDB.integrate_udt_byvalue_fanout(output, *, expected_source_sha256, child_index, child_name, parents, new_field, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:629](../../../workbench/pdb.py#L629)

## `ctx.pdb.integrate_udt_byvalue_growth`

```python
ctx.pdb.integrate_udt_byvalue_growth(source_name, output_name, *, child_index, child_name, parent_index, parent_name, new_field, evidence, expected_source_sha256=None, child_forward_index=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:942](../../../workbench/context.py#L942)

## `workbench.pdb.PDB.integrate_udt_byvalue_growth`

```python
workbench.pdb.PDB.integrate_udt_byvalue_growth(output, *, expected_source_sha256, child_index, child_name, parent_index, parent_name, new_field, evidence, child_forward_index=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:601](../../../workbench/pdb.py#L601)

## `ctx.pdb.integrate_udt_member_rename`

```python
ctx.pdb.integrate_udt_member_rename(source_name, output_name, *, type_index, name, renames, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:904](../../../workbench/context.py#L904)

## `workbench.pdb.PDB.integrate_udt_member_rename`

```python
workbench.pdb.PDB.integrate_udt_member_rename(output, *, expected_source_sha256, type_index, name, renames, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:571](../../../workbench/pdb.py#L571)

## `ctx.pdb.integrate_udt_member_split`

```python
ctx.pdb.integrate_udt_member_split(source_name, output_name, *, type_index, name, split, evidence, expected_source_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1094](../../../workbench/context.py#L1094)

## `workbench.pdb.PDB.integrate_udt_member_split`

```python
workbench.pdb.PDB.integrate_udt_member_split(output, *, expected_source_sha256, type_index, name, split, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:743](../../../workbench/pdb.py#L743)

## `ctx.pdb.integrate_udt_tail_growth`

```python
ctx.pdb.integrate_udt_tail_growth(source_name, output_name, *, type_index, name, new_field, evidence, expected_source_sha256=None, allow_observed_pointer_only=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1076](../../../workbench/context.py#L1076)

## `workbench.pdb.PDB.integrate_udt_tail_growth`

```python
workbench.pdb.PDB.integrate_udt_tail_growth(output, *, expected_source_sha256, type_index, name, new_field, evidence, allow_observed_pointer_only=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:726](../../../workbench/pdb.py#L726)

## `ctx.pdb.integrated_candidate_capabilities`

```python
ctx.pdb.integrated_candidate_capabilities(operation=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:579](../../../workbench/context.py#L579)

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

## `workbench.fresh_ipi_plan.IpiPlan`

```python
workbench.fresh_ipi_plan.IpiPlan
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh_ipi_plan.py:17](../../../workbench/fresh_ipi_plan.py#L17)

Constructor: dataclass fields.

Declared fields: `ipi_bytes: bytes`, `hash_bytes: bytes`, `tpi_bytes: bytes`, `report: dict`, `graph: object`.

## `workbench.msf.MSF.iter_stream_chunks`

```python
workbench.msf.MSF.iter_stream_chunks(index, chunk_size=1 << 20)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/msf.py:151](../../../workbench/msf.py#L151)

## `workbench.fresh_abi_metadata.load_document`

```python
workbench.fresh_abi_metadata.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_abi_metadata.py:25](../../../workbench/fresh_abi_metadata.py#L25)

## `workbench.fresh_combined_abi.load_document`

```python
workbench.fresh_combined_abi.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_combined_abi.py:23](../../../workbench/fresh_combined_abi.py#L23)

## `workbench.fresh_ipi_metadata.load_document`

```python
workbench.fresh_ipi_metadata.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_ipi_metadata.py:45](../../../workbench/fresh_ipi_metadata.py#L45)

## `workbench.fresh_metadata.load_document`

```python
workbench.fresh_metadata.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:1248](../../../workbench/fresh_metadata.py#L1248)

## `workbench.fresh_parameter_names.load_document`

```python
workbench.fresh_parameter_names.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_parameter_names.py:35](../../../workbench/fresh_parameter_names.py#L35)

## `workbench.fresh_typed_address.load_document`

```python
workbench.fresh_typed_address.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_typed_address.py:27](../../../workbench/fresh_typed_address.py#L27)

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

## `workbench.fresh_metadata.pe_identity`

```python
workbench.fresh_metadata.pe_identity(path, *, allow_no_rsds=False, allow_x86=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:209](../../../workbench/fresh_metadata.py#L209)

## `ctx.pdb.plan_catalog_edits`

```python
ctx.pdb.plan_catalog_edits(source_name, catalog_name, *, expected_source_sha256, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:279](../../../workbench/context.py#L279)

## `workbench.pdb.PDB.plan_catalog_edits`

```python
workbench.pdb.PDB.plan_catalog_edits(*, catalog, expected_source_sha256, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:89](../../../workbench/pdb.py#L89)

## `ctx.pdb.plan_edit`

```python
ctx.pdb.plan_edit(source_name, *, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_name=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:259](../../../workbench/context.py#L259)

## `workbench.pdb.PDB.plan_edit`

```python
workbench.pdb.PDB.plan_edit(*, expected_source_sha256, intents, source_evidence, producer_profile=None, pe_path=None, expected_pe_sha256=None, max_intents=64, max_source_bytes=256 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:27](../../../workbench/pdb.py#L27)

## `ctx.pdb.plan_edit_dependencies`

```python
ctx.pdb.plan_edit_dependencies(source_name, *, pe_name=None, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:272](../../../workbench/context.py#L272)

## `workbench.pdb.PDB.plan_edit_dependencies`

```python
workbench.pdb.PDB.plan_edit_dependencies(**options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:38](../../../workbench/pdb.py#L38)

## `ctx.pdb.plan_reference_change`

```python
ctx.pdb.plan_reference_change(name, snapshot, changes, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:563](../../../workbench/context.py#L563)

## `workbench.pdb.PDB.plan_reference_change`

```python
workbench.pdb.PDB.plan_reference_change(snapshot, changes, *, max_nodes=50000, max_edges=200000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:343](../../../workbench/pdb.py#L343)

## `workbench.fresh_data_metadata.preflight`

```python
workbench.fresh_data_metadata.preflight(document, pe_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_data_metadata.py:92](../../../workbench/fresh_data_metadata.py#L92)

## `workbench.fresh_ipi_metadata.preflight`

```python
workbench.fresh_ipi_metadata.preflight(document, pe_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_ipi_metadata.py:62](../../../workbench/fresh_ipi_metadata.py#L62)

## `workbench.fresh_metadata.preflight`

```python
workbench.fresh_metadata.preflight(document, pe_path, *, _forward_static_member=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:522](../../../workbench/fresh_metadata.py#L522)

## `workbench.fresh_parameter_names.preflight`

```python
workbench.fresh_parameter_names.preflight(document, pe_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_parameter_names.py:108](../../../workbench/fresh_parameter_names.py#L108)

## `ctx.pdb.preflight_fresh_ipi`

```python
ctx.pdb.preflight_fresh_ipi(metadata_name, pe_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:218](../../../workbench/context.py#L218)

## `ctx.pdb.preflight_fresh_metadata`

```python
ctx.pdb.preflight_fresh_metadata(metadata_name, pe_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:208](../../../workbench/context.py#L208)

## `workbench.fresh_data_metadata.preflight_scope_v2`

```python
workbench.fresh_data_metadata.preflight_scope_v2(document, pe_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_data_metadata.py:95](../../../workbench/fresh_data_metadata.py#L95)

## `ctx.pdb.procedure_reference_inventory`

```python
ctx.pdb.procedure_reference_inventory(name, **limits)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:369](../../../workbench/context.py#L369)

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

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:389](../../../workbench/context.py#L389)

## `workbench.pdb.PDB.reference_graph_symbols`

```python
workbench.pdb.PDB.reference_graph_symbols(*, producer='unknown', provenance='workbench PDB input', require_public=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:270](../../../workbench/pdb.py#L270)

## `ctx.pdb.reference_graph_tpi`

```python
ctx.pdb.reference_graph_tpi(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:379](../../../workbench/context.py#L379)

## `workbench.pdb.PDB.reference_graph_tpi`

```python
workbench.pdb.PDB.reference_graph_tpi(*, producer='unknown', provenance='workbench PDB input')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:260](../../../workbench/pdb.py#L260)

## `ctx.pdb.reference_graph_types`

```python
ctx.pdb.reference_graph_types(name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:384](../../../workbench/context.py#L384)

## `workbench.pdb.PDB.reference_graph_types`

```python
workbench.pdb.PDB.reference_graph_types(*, producer='unknown', provenance='workbench PDB input')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:265](../../../workbench/pdb.py#L265)

## `ctx.pdb.replace_type_namespace`

```python
ctx.pdb.replace_type_namespace(source_name, graph_name, mapping, output_name, *, evidence)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:854](../../../workbench/context.py#L854)

## `workbench.pdb.replace_type_namespace`

```python
workbench.pdb.replace_type_namespace(source, graph_tpi, mapping, candidate, *, evidence)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pdb.py:841](../../../workbench/pdb.py#L841)

## `workbench.fresh_type_plan.resolve_lookup`

```python
workbench.fresh_type_plan.resolve_lookup(ref, pointer_cache, crosswalk, array_cache=None, expression_cache=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_type_plan.py:540](../../../workbench/fresh_type_plan.py#L540)

## `workbench.fresh_metadata.schemas_since`

```python
workbench.fresh_metadata.schemas_since(schema)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:96](../../../workbench/fresh_metadata.py#L96)

## `workbench.fresh_abi_metadata.stamp`

```python
workbench.fresh_abi_metadata.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_abi_metadata.py:35](../../../workbench/fresh_abi_metadata.py#L35)

## `workbench.fresh_combined_abi.stamp`

```python
workbench.fresh_combined_abi.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_combined_abi.py:33](../../../workbench/fresh_combined_abi.py#L33)

## `workbench.fresh_data_metadata.stamp`

```python
workbench.fresh_data_metadata.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_data_metadata.py:21](../../../workbench/fresh_data_metadata.py#L21)

## `workbench.fresh_ipi_metadata.stamp`

```python
workbench.fresh_ipi_metadata.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_ipi_metadata.py:33](../../../workbench/fresh_ipi_metadata.py#L33)

## `workbench.fresh_metadata.stamp`

```python
workbench.fresh_metadata.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_metadata.py:149](../../../workbench/fresh_metadata.py#L149)

## `workbench.fresh_parameter_names.stamp`

```python
workbench.fresh_parameter_names.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_parameter_names.py:30](../../../workbench/fresh_parameter_names.py#L30)

## `workbench.fresh_typed_address.stamp`

```python
workbench.fresh_typed_address.stamp(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_typed_address.py:37](../../../workbench/fresh_typed_address.py#L37)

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

## `workbench.fresh_type_plan.TypePlan`

```python
workbench.fresh_type_plan.TypePlan
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/fresh_type_plan.py:22](../../../workbench/fresh_type_plan.py#L22)

Constructor: dataclass fields.

Declared fields: `report: dict`, `tpi_bytes: bytes`.

## `ctx.pdb.validate_reference_graph`

```python
ctx.pdb.validate_reference_graph(name, snapshot, *, require_complete=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:558](../../../workbench/context.py#L558)

## `workbench.pdb.PDB.validate_reference_graph`

```python
workbench.pdb.PDB.validate_reference_graph(snapshot, *, require_complete=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pdb.py:338](../../../workbench/pdb.py#L338)

## `workbench.fresh_pdb_data.verify`

```python
workbench.fresh_pdb_data.verify(streams, report)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_data.py:107](../../../workbench/fresh_pdb_data.py#L107)

## `workbench.fresh_combined_abi.verify_saved`

```python
workbench.fresh_combined_abi.verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_combined_abi.py:67](../../../workbench/fresh_combined_abi.py#L67)

## `workbench.fresh_pdb_data.verify_saved`

```python
workbench.fresh_pdb_data.verify_saved(path, report, pe_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_data.py:208](../../../workbench/fresh_pdb_data.py#L208)

## `workbench.fresh_typed_address.verify_saved`

```python
workbench.fresh_typed_address.verify_saved(document, pe_path, pdb_path, catalog, *, compiler=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/fresh_typed_address.py:124](../../../workbench/fresh_typed_address.py#L124)

## `workbench.fresh_pdb_g3.Candidate.write`

```python
workbench.fresh_pdb_g3.Candidate.write(output)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/fresh_pdb_g3.py:250](../../../workbench/fresh_pdb_g3.py#L250)
