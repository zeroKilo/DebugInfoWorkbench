# Schema and record inventory

Source-pinned inventory for runtime 14.248.444. This is a navigation map, not a JSON Schema implementation or an admission guarantee. The source validators remain authoritative. Profiles below are exact case-sensitive values. A dash means no top-level profile is declared in this input contract; output labels are not input profiles.

[Machine-readable inventory](inventory.json) · [Data contract roadmap](CONTRACT_COVERAGE.md)

## Input schemas

| Schema | Accepted profile identifier(s) | Admission / dispatch | Source |
| --- | --- | --- | --- |
| `pe_pdb_workbench.generic_catalog.v1` | — | `generic_catalog_import.normalize` → `read-only plan; exact fixture adapter separately bounded` | [source](../../workbench/generic_catalog_import.py#L13) |
| `workbench.elf_dwarf.fresh_metadata.v1` | `elf32_arm_eabi5_dwarf4_detached` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L17) |
| `workbench.elf_dwarf.fresh_metadata.v2` | `elf32_arm_eabi5_dwarf4_detached_access_bases` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L19) |
| `workbench.elf_dwarf.fresh_metadata.v3` | `elf32_arm_eabi5_dwarf4_detached_access_bases_bitfields` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L21) |
| `workbench.elf_dwarf.fresh_metadata.v4` | `elf32_arm_eabi5_dwarf4_detached_cxx_methods` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L23) |
| `workbench.elf_dwarf.fresh_metadata.v5` | `elf32_arm_eabi5_dwarf4_detached_cxx_virtual_slots` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L25) |
| `workbench.elf_dwarf.fresh_metadata.v6` | `elf32_arm_eabi5_dwarf4_detached_exact_enum_identity` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L27) |
| `workbench.elf_dwarf.fresh_metadata.v7` | `elf32_arm_eabi5_dwarf4_detached_verified_forward_kinds` | `elf_dwarf_metadata.preflight` → `elf_dwarf_writer.build` | [source](../../workbench/elf_dwarf_metadata.py#L29) |
| `workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v1` | `elf32_arm_eabi5_dwarf4_detached_typed_entry_experimental` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_dwarf_scopes.py#L94) |
| `workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v2` | `elf32_arm_eabi5_dwarf4_detached_typed_entry_anonymous_experimental` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_dwarf_scopes.py#L94) |
| `workbench.elf_dwarf.reconstructed_metadata.experimental_typed_entry_v3` | `elf32_arm_eabi5_dwarf4_detached_typed_entry_templates_experimental` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_dwarf_scopes.py#L24) |
| `workbench.elf_dwarf.reconstructed_metadata.v1` | `elf32_arm_eabi5_dwarf4_detached_recovered` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L21) |
| `workbench.elf_dwarf.reconstructed_metadata.v10` | `elf32_arm_eabi5_dwarf4_detached_recovered_packed_bitfields` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L39) |
| `workbench.elf_dwarf.reconstructed_metadata.v11` | `elf32_arm_eabi5_dwarf4_detached_recovered_union_bitfields` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L41) |
| `workbench.elf_dwarf.reconstructed_metadata.v12` | `elf32_arm_eabi5_dwarf4_detached_recovered_base_overlaps` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L43) |
| `workbench.elf_dwarf.reconstructed_metadata.v13` | `elf32_arm_eabi5_dwarf4_detached_recovered_typed_vptrs` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L45) |
| `workbench.elf_dwarf.reconstructed_metadata.v14` | `elf32_arm_eabi5_dwarf4_detached_recovered_full_vtables` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L47) |
| `workbench.elf_dwarf.reconstructed_metadata.v15` | `elf32_arm_eabi5_dwarf4_detached_recovered_entry_identities` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L49) |
| `workbench.elf_dwarf.reconstructed_metadata.v2` | `elf32_arm_eabi5_dwarf4_detached_recovered_alias_extents` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L23) |
| `workbench.elf_dwarf.reconstructed_metadata.v3` | `elf32_arm_eabi5_dwarf4_detached_recovered_alias_extents_build_id` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L25) |
| `workbench.elf_dwarf.reconstructed_metadata.v4` | `elf32_arm_eabi5_dwarf4_detached_recovered_callables` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L27) |
| `workbench.elf_dwarf.reconstructed_metadata.v5` | `elf32_arm_eabi5_dwarf4_detached_recovered_extended_types` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L29) |
| `workbench.elf_dwarf.reconstructed_metadata.v6` | `elf32_arm_eabi5_dwarf4_detached_recovered_scoped_types` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L31) |
| `workbench.elf_dwarf.reconstructed_metadata.v7` | `elf32_arm_eabi5_dwarf4_detached_recovered_function_contracts` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L33) |
| `workbench.elf_dwarf.reconstructed_metadata.v8` | `elf32_arm_eabi5_dwarf4_detached_recovered_methods` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L35) |
| `workbench.elf_dwarf.reconstructed_metadata.v9` | `elf32_arm_eabi5_dwarf4_detached_recovered_globals` | `elf_reconstructed_dwarf.preflight` → `elf_reconstructed_dwarf.build` | [source](../../workbench/elf_reconstructed_dwarf.py#L37) |
| `workbench.elf_recovered_symbols.v1` | `elf32_arm_eabi5_link_time_symbols` | `elf_recovered_symbols.preflight` → `nested in elf_reconstructed_dwarf.build; no standalone writer` | [source](../../workbench/elf_recovered_symbols.py#L19) |
| `workbench.elf_recovered_symbols.v2` | `elf32_arm_eabi5_link_time_symbols_large` | `elf_recovered_symbols.preflight` → `nested in elf_reconstructed_dwarf.build; no standalone writer` | [source](../../workbench/elf_capacity.py#L10) |
| `workbench.pdb.metadata.v1` | — | `PDBBuilder.add_metadata / validate` → `PDBBuilder.save` | [source](../../workbench/_pdb_model/model.py#L18) |

The reconstructed DWARF registry accumulates capability flags and allowed extension-field names. Its field list is not the complete required document shape. Experimental typed-entry, anonymous aggregate and template schemas are opt-in; a later numeric version or an unknown profile cannot be inferred. Unified PDB metadata has one architecture-aware input schema and no profile ladder.

## Returned schema labels

These identify reports, plans, catalogs or transaction results. Do not feed them into fresh-generation validators. A returned report can itself have requirements for later operations; those are documented separately.

| Label | Definition or occurrence |
| --- | --- |
| `pe_pdb_workbench.complete_to_forward_impact.v1` | [source](../../workbench/complete_to_forward_plan.py#L189) |
| `pe_pdb_workbench.disposable_same_size_forward.v1` | [source](../../workbench/disposable_forward_format.py#L20) |
| `pe_pdb_workbench.generic_candidate_host.v1` | [source](../../workbench/generic_candidate_host.py#L17) |
| `pe_pdb_workbench.generic_catalog_plan.v1` | [source](../../workbench/generic_catalog_import.py#L14) |
| `pe_pdb_workbench.generic_dependency_impact.v1` | [source](../../workbench/generic_dependency_plan.py#L16) |
| `pe_pdb_workbench.generic_edit_plan.v1` | [source](../../workbench/generic_edit_plan.py#L16) |
| `pe_pdb_workbench.generic_producer_profiles.v1` | [source](../../workbench/generic_producer_profiles.py#L17) |
| `pe_pdb_workbench.gw_r03_indexed_ipi_forward.v1` | [source](../../workbench/generic_indexed_ipi_forward.py#L18) |
| `pe_pdb_workbench.integrated_capabilities.v1` | [source](../../workbench/capability_matrix.py#L14) |
| `pe_pdb_workbench.partial_producer_v1` | [source](../../workbench/producer_partial.py#L14) |
| `pe_pdb_workbench.procedure_identity_reconciliation.v1` | [source](../../workbench/procedure_identity.py#L162) |
| `pe_pdb_workbench.producer_capabilities.v1` | [source](../../workbench/capability_matrix.py#L138) |
| `pe_pdb_workbench.public_append_preflight.v1` | [source](../../workbench/public_append_preflight.py#L221) |
| `pe_pdb_workbench.public_symbol_counts.v1` | [source](../../workbench/pdb.py#L191) |
| `pe_pdb_workbench.readonly_producer_module_reference_compat.v1` | [source](../../workbench/module_reference_compat.py#L124) |
| `pe_pdb_workbench.type_record_views.v1` | [source](../../workbench/type_record_views.py#L15) |
| `workbench.aslr_address_validation.v1` | [source](../../workbench/aslr.py#L266) |
| `workbench.elf_dwarf.native_catalog.v1` | [source](../../workbench/elf_dwarf_catalog.py#L227) |
| `workbench.elf_dwarf.physical_graph.v1` | [source](../../workbench/elf_dwarf_reader.py#L185) |
| `workbench.elf_dwarf.program_catalog.v1` | [source](../../workbench/elf_dwarf_program_catalog.py#L156) |
| `workbench.layout_audit.v1` | [source](../../workbench/layout_audit.py#L60) |
| `workbench.pdb.companion.v1` | [source](../../workbench/_pdb_model/companion.py#L7) |
| `workbench.reference_transaction_preconditions.v1` | [source](../../workbench/reference_preconditions.py#L191) |
| `workbench.resource_envelope.v1` | [source](../../workbench/resource_envelope.py#L94) |
| `workbench.seed_audit.v1` | [source](../../workbench/seed_audit.py#L154) |

## Annotated dataclass records

These are Python record definitions, not necessarily public APIs or serializable inputs. Constructor annotations and defaults are in the JSON inventory. Validators, computed properties and nested contracts require separate review.

| Record | Annotated fields | Source |
| --- | ---: | --- |
| `codeview.Record` | 7 | [source](../../workbench/codeview.py#L10) |
| `codeview.Public` | 6 | [source](../../workbench/codeview.py#L20) |
| `codeview.Member` | 6 | [source](../../workbench/codeview.py#L188) |
| `editing.Field` | 5 | [source](../../workbench/editing.py#L47) |
| `editing.BitField` | 6 | [source](../../workbench/editing.py#L55) |
| `editing.Reference` | 3 | [source](../../workbench/editing.py#L65) |
| `editing.Base` | 4 | [source](../../workbench/editing.py#L76) |
| `elf.ElfInventory` | 10 | [source](../../workbench/elf.py#L40) |
| `elf_dwarf_schema._Schema` | 4 | [source](../../workbench/elf_dwarf_schema.py#L11) |
| `generic_edit_plan.EditIntent` | 3 | [source](../../workbench/generic_edit_plan.py#L190) |
| `generic_edit_plan.EditPlan` | 2 | [source](../../workbench/generic_edit_plan.py#L212) |
| `generic_edit_plan.ProducerRegistry` | 1 | [source](../../workbench/generic_edit_plan.py#L236) |
| `graph_contract.Source` | 4 | [source](../../workbench/graph_contract.py#L46) |
| `graph_contract.Location` | 9 | [source](../../workbench/graph_contract.py#L62) |
| `graph_contract.Evidence` | 7 | [source](../../workbench/graph_contract.py#L121) |
| `graph_contract.Hold` | 5 | [source](../../workbench/graph_contract.py#L146) |
| `graph_contract.Node` | 7 | [source](../../workbench/graph_contract.py#L163) |
| `graph_contract.Edge` | 12 | [source](../../workbench/graph_contract.py#L188) |
| `graph_contract.Snapshot` | 5 | [source](../../workbench/graph_contract.py#L234) |
| `graph_contract.EditIntent` | 5 | [source](../../workbench/graph_contract.py#L301) |
| `graph_contract.ChangeSet` | 3 | [source](../../workbench/graph_contract.py#L323) |
| `graph_contract.Preflight` | 9 | [source](../../workbench/graph_contract.py#L338) |
| `layout.Span` | 3 | [source](../../workbench/layout.py#L5) |
| `module_symbols.ModuleInfo` | 5 | [source](../../workbench/module_symbols.py#L17) |
| `module_symbols.ProcedureReference` | 12 | [source](../../workbench/module_symbols.py#L25) |
| `pe_target_profile.PETargetProfile` | 7 | [source](../../workbench/pe_target_profile.py#L13) |
| `procedures.Prototype` | 12 | [source](../../workbench/procedures.py#L21) |
| `procedures.DirectProcedure` | 7 | [source](../../workbench/procedures.py#L36) |
| `procedures.ReferenceType` | 5 | [source](../../workbench/procedures.py#L54) |
| `research.Dependency` | 5 | [source](../../workbench/research.py#L61) |
| `signatures.Signature` | 13 | [source](../../workbench/signatures.py#L17) |
| `textscan.LineHit` | 4 | [source](../../workbench/textscan.py#L6) |
