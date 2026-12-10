# Returned records and reports

This is a source-backed field reference for all 29 inventoried versioned output labels. Output dictionaries are not interchangeable with writer inputs. The disposable same-size format projection exceptionally reuses its label for a separately validated plan with different fields; DWARF writer reports also reuse their input labels. A successful call can return a hold, a rejected report, or a limited observation. Exceptions are separate from returned states. Fields shown as fixed `False` are explicit non-certification boundaries; absence of a field does not imply approval. The source expressions below describe construction (not JSON examples or a fixed cross-version wire grammar). Integers are numbers in JSON; hashes are SHA-256 hex strings unless stated otherwise. See the [API behavior reference](../api/behavior/INDEX.md) for executable transaction examples.

## Versioned results

### `pe_pdb_workbench.combined_abi_catalog.v1`

Side catalog from the combined ABI builder. Nested typed-address catalog retains its own source and native stream pins; ABI option/property rows are assertions, not certified source facts.

Producer: [`build`](../../workbench/fresh_combined_abi.py#L37). Construction at line 62.

| Field | Source construction / value |
| --- | --- |
| `schema` | `CATALOG_SCHEMA` |
| `profile` | `PROFILE` |
| `combined_input_sha256` | `report['combined_input_sha256']` |
| `abi_metadata_sha256` | `report['abi_metadata_sha256']` |
| `abi_function_options` | `report['abi_function_options']` |
| `abi_udt_properties` | `report['abi_udt_properties']` |
| `typed_address_catalog` | `inner` |
| `evidence_certified` | `False` |

Returned catalog adds `manifest.payload_sha256`, the canonical digest of the body before inserting the manifest.

### `pe_pdb_workbench.complete_to_forward_impact.v1`

Read-only impact census for selected TPI complete types. Observed direct/indirect references and capped physical hits do not prove global closure. No writer profile is selected and no candidate is emitted.

Producer: [`inspect`](../../workbench/complete_to_forward_plan.py#L51). Construction at line 189.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.complete_to_forward_impact.v1'` |
| `status` | `'HELD_READ_ONLY_PLAN'` |
| `source_sha256` | `expected_source_sha256` |
| `target_namespace` | `'TPI'` |
| `targets` | `checked` |
| `target_count` | `len(checked)` |
| `observed_match_count` | `scan['match_count']` |
| `observed_indirect_match_count` | `scan['indirect_match_count']` |
| `physical_hits_returned` | `scan['returned_hits']` |
| `physical_hits_truncated` | `scan['truncated_hits']` |
| `stream_roles` | `scan['stream_roles']` |
| `ipi_hash_profile` | `scan['ipi_hash_profile']` |
| `module_count` | `scan['module_count']` |
| `opaque_line_bytes` | `scan['opaque_line_bytes']` |
| `unparsed_symbol_kinds` | `scan['unsupported_symbol_kinds']` |
| `global_holds` | `sorted(global_holds)` |
| `producer_specific_writer_profile` | `None` |
| `conversion_candidate_emitted` | `False` |
| `complete_dependency_closure_certified` | `False` |
| `native_abi_certified` | `False` |
| `writer_admission` | `False` |
| `seed_promotion_authorized` | `False` |

### `pe_pdb_workbench.disposable_same_size_forward.v1`

Saved disposable format-only projection. Physical offsets are changed byte positions; logical streams are MSF stream numbers. It is not approval for original producer edits or external import.

Producer: [`publish_format_only`](../../workbench/disposable_forward_format.py#L214). Construction at line 262.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'SAVED_FORMAT_ONLY_DISPOSABLE_VERIFIED'` |
| `plan_sha256` | `plan_hash` |
| `source_sha256` | `plan['source_sha256']` |
| `candidate_sha256` | `plan['candidate_sha256']` |
| `type_index` | `plan['target_type_index']` |
| `changed_physical_offsets` | `differences` |
| `changed_streams` | `[2, plan['tpi_hash_stream']]` |
| `ipi_preserved` | `True` |
| `noncanonical_ipi_declaration_preserved` | `True` |
| `original_producer_writer_admitted` | `False` |
| `external_consumer_verified` | `False` |
| `v6_p0_c_accepted` | `False` |
| `hold` | `'EXTERNAL_CONSUMER_AND_PRODUCER_COMPATIBILITY_NOT_CERTIFIED'` |

The same label is accepted for a distinct exact-plan input. Its required fields are schema, source_sha256, source_size, target_type_index, target_name, target_record_sha256, candidate_sha256, ipi_sha256, stream_count, ipi_stream, ipi_declared_hash_stream, tpi_hash_stream and expected_physical_diff_offsets. The plan requires separately supplied expected plan SHA-256 and explicit format-only opt-in; the returned report is not that plan. See [exact plan validator](../../workbench/disposable_forward_format.py#L50).

### `pe_pdb_workbench.fresh_metadata_preflight.v1`

G1 validates metadata against PE identity and normalizes addresses into section/offset pairs. Function lengths and public bindings use metadata IDs; held/forward IDs differ from allocated TPI indices. No writer admission.

Producer: [`preflight`](../../workbench/fresh_metadata.py#L522). Construction at line 1202.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.fresh_metadata_preflight.v1'` |
| `metadata_sha256` | `digest` |
| `pe_sha256` | `actual['sha256']` |
| `rsds` | `actual['rsds']` |
| `counts` | `{'modules': len(modules), 'types': len(document['types']), 'enums': len(document['enums']), 'functions': len(functions), 'publics': len(publics)}` |
| `type_dependency_order` | `order` |
| `held_identities` | `sorted((key for key, v in identities.items() if v['decision'] == 'HOLD'))` |
| `forward_identities` | `sorted((key for key, v in identities.items() if v['decision'] == 'EMIT_TRUE_EMPTY_FORWARD'))` |
| `function_addresses` | `{key: {**functions[key]['address'], 'length': functions[key]['length']} for key in sorted(functions)}` |
| `public_addresses` | `{key: publics[key] for key in sorted(publics)}` |
| `crosswalk_state` | `'NOT_ALLOCATED_G2_REQUIRED'` |
| `authorizes_pdb_writing` | `False` |
| `status` | `'G1_PREFLIGHT_ONLY'` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `callable_types` | `{k: callable_rows[k] for k in sorted(callable_rows)}` |
| `public_inventory_mode` | `'v10_rich_member_declarations' if rich_method_mode else 'v9_native_layouts' if native_layout_mode else 'v8_arrays_enum_forwards' if array_mode else 'v7_recursive_type_expressions' if type_expression_mode else 'v4_large_explicit_flags' if large else 'v3_explicit_flags'` |
| `public_only_count` | `sum((v is None for v in public_links.values()))` |
| `typed_public_count` | `sum((v is not None for v in public_links.values()))` |
| `public_associations` | `{key: public_links[key] for key in sorted(public_links)}` |
| `public_flags` | `{key: public_flags[key] for key in sorted(public_flags)}` |
| `large_metadata_mode` | `True` |
| `metadata_budget_bytes` | `input_budget` |
| `metadata_payload_bytes` | `len(raw_payload)` |
| `total_catalog_rows` | `top_rows` |
| `nested_catalog_rows` | `nested_rows` |
| `member_function_mode` | `'v10_rich_member_declarations' if rich_method_mode else 'v9_native_layouts' if native_layout_mode else 'v8_arrays_enum_forwards' if array_mode else 'v7_recursive_type_expressions' if type_expression_mode else 'v6_forward_receiver_opt_in' if forward_receiver_mode else 'v5_x64_near_c'` |
| `member_functions` | `dict(sorted(member_functions.items()))` |
| `instance_method_count` | `sum((not m['is_static'] for m in member_functions.values()))` |
| `static_method_count` | `sum((m['is_static'] for m in member_functions.values()))` |
| `forward_receiver_method_count` | `sum((m['forward_owner'] for m in member_functions.values()))` |
| `identity_mode` | `'detached_no_rsds'` |
| `pdb_identity` | `dict(identity)` |
| `rsds` | `None` |
| `detached_manual_load_required` | `True` |
| `source_has_embedded_rsds` | `False` |

### `pe_pdb_workbench.fresh_pdb_g3.v1`

G3 assembly describes streams, counts, identity crosswalks and version-dependent native records. Counts of physical type records are not counts of complete source structures. Hash list follows logical stream order. Extension builders can add further fields; no external importer claim.

Producer: [`_assemble`](../../workbench/fresh_pdb_g3.py#L277). Construction at line 373.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'EXPERIMENTAL_G3_SAVED_PDB_PROFILE'` |
| `module_stream_format` | `'cv_modistream_globalrefs_and_ec_names_v11' if strict_modules else 'legacy_v1_v10'` |
| `metadata_sha256` | `admission['metadata_sha256']` |
| `pe_sha256` | `admission['pe_sha256']` |
| `pe_rsds` | `admission['rsds']` |
| `stream_roles` | `{'info': 1, 'tpi': 2, 'dbi': 3, 'ipi': 4, 'gsi': 6, 'psi': 7, 'globals': 8, 'tpi_hash': 9, 'section_headers': 10, 'modules': {row['id']: 11 + i for i, row in enumerate(modules)}, 'names': names_index}` |
| `stream_sha256` | `[hashlib.sha256(s).hexdigest() for s in streams]` |
| `type_count` | `graph.report['tpi_records']` |
| `symbol_count` | `len(publics)` |
| `function_count` | `len(functions)` |
| `crosswalk` | `graph.report['identity_crosswalk']` |
| `compiler_identities` | `identities` |
| `actual_generator` | `'PDB Workbench ' + __import__('workbench').__version__` |
| `independent_external_import_verified` | `False` |
| `release_candidate_approved` | `False` |
| `unsupported_or_unverified` | `['EXTERNAL_DIA_IDA_IMPORT_NOT_TESTED', 'MODULE_C13_SOURCE_LINES_OMITTED', 'PRODUCER_COMPATIBILITY_PENDING', 'FULL_IPI_STREAM_PROFILE_PENDING']` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `large_function_capacity` | `fresh_metadata.MAX_CAPACITY_FUNCTIONS` |
| `callable_types` | `graph.report['callable_types']` |
| `public_inventory_mode` | `'v11_module_streams_rich_members' if strict_modules else 'v10_rich_member_declarations' if document['schema'] == fresh_metadata.SCHEMA_RICH_METHODS else 'v9_native_layouts' if document['schema'] == fresh_metadata.SCHEMA_NATIVE_LAYOUTS else 'v8_arrays_enum_forwards' if document['schema'] == fresh_metadata.SCHEMA_ARRAYS else 'v7_recursive_type_expressions' if document['schema'] == fresh_metadata.SCHEMA_EXPRESSIONS else 'v6_forward_receiver_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_FORWARD_METHODS else 'v5_member_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_METHODS else 'v4_large_explicit_flags' if document['schema'] == fresh_metadata.SCHEMA_LARGE else 'v3_explicit_flags'` |
| `public_record_crosswalk` | `public_crosswalk` |
| `typed_public_count` | `admission['typed_public_count']` |
| `public_only_count` | `admission['public_only_count']` |
| `function_public_associations` | `{key: value['function_id'] for key, value in public_crosswalk.items() if value['function_id'] is not None}` |
| `large_metadata_mode` | `True` |
| `metadata_payload_bytes` | `admission['metadata_payload_bytes']` |
| `metadata_budget_bytes` | `admission['metadata_budget_bytes']` |
| `catalog_rows` | `admission['total_catalog_rows']` |
| `catalog_nested_rows` | `admission['nested_catalog_rows']` |
| `member_function_mode` | `admission['member_function_mode']` |
| `instance_method_count` | `admission['instance_method_count']` |
| `static_method_count` | `admission['static_method_count']` |
| `function_abi_crosswalk` | `{key: value for key, value in sorted(graph.report['signatures'].items()) if 'owner_identity' in value}` |
| `static_ownership_encoded_in_tpi` | `bool(admission['static_method_count']) and all(('declaration' in v for v in admission['member_functions'].values() if v['is_static']))` |
| `class_method_declarations` | `graph.report['class_method_declarations']` |
| `forward_receiver_method_count` | `admission['forward_receiver_method_count']` |
| `parameter_schema` | `'pe_pdb_workbench.fresh_parameter_names.v1'` |
| `parameter_metadata_sha256` | `parameter_plan['metadata_sha256']` |
| `parameter_name_count` | `parameter_plan['parameter_name_count']` |
| `parameter_function_count` | `parameter_plan['function_count']` |
| `parameter_name_crosswalk` | `{fid: [{**item, 'type_index': graph.report['signatures'][fid]['argument_type_indices'][item['index']]} for item in rows] for fid, rows in parameter_plan['qualified_names'].items()}` |
| `parameter_storage_evidence` | `'NONE'` |
| `parameter_location_records_emitted` | `0` |
| `external_parameter_name_import_verified` | `False` |
| `name_only_parameters_require_external_acceptance` | `True` |
| `identity_mode` | `'detached_no_rsds'` |
| `pdb_identity` | `admission['pdb_identity']` |
| `source_has_embedded_rsds` | `False` |
| `manual_symbol_loading_required` | `True` |
| `status` | `'EXPERIMENTAL_V9_LINKED_DIRECT_TPI_IPI'` |
| `ipi_profile` | `ipi_plan.report['status']` |
| `ipi_metadata_sha256` | `ipi_plan.report['metadata_sha256']` |
| `ipi_item_count` | `ipi_plan.report['item_count']` |
| `ipi_record_count` | `ipi_plan.report['record_count']` |
| `ipi_coverage_policy` | `ipi_plan.report['coverage_policy']` |
| `ipi_total_function_count` | `ipi_plan.report['total_function_count']` |
| `ipi_qualified_count` | `ipi_plan.report['qualified_count']` |
| `ipi_held_count` | `ipi_plan.report['held_count']` |
| `ipi_held_crosswalk` | `held_crosswalk` |
| `ipi_held_reason_counts` | `ipi_plan.report['held_reason_counts']` |
| `ipi_crosswalk` | `item_crosswalk` |
| `ipi_scope_indices` | `ipi_plan.report['scope_indices']` |
| `linked_procedure_representation` | `'direct_tpi_compiler_observed'` |
| `stream_sha256` | `[hashlib.sha256(s).hexdigest() for s in streams]` |
| `static_ownership_encoded_in_tpi` | `True` |

### `pe_pdb_workbench.fresh_tpi_plan.v1`

G2 allocates standalone TPI records. End index is exclusive. Crosswalk, signatures and callable types use logical metadata identities; edges reference assigned indices. Missing streams explicitly prevent treating this as a full PDB.

Producer: [`_allocate`](../../workbench/fresh_type_plan.py#L59). Construction at line 509.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'G2_STANDALONE_TPI_ONLY'` |
| `metadata_sha256` | `admission['metadata_sha256']` |
| `pe_sha256` | `admission['pe_sha256']` |
| `pe_rsds` | `admission['rsds']` |
| `tpi_sha256` | `hashlib.sha256(result.tpi_bytes).hexdigest()` |
| `tpi_size` | `len(result.tpi_bytes)` |
| `tpi_records` | `result.record_count` |
| `tpi_first_index` | `parsed['first_index']` |
| `tpi_end_index` | `parsed['end_index']` |
| `identity_crosswalk` | `dict(sorted(crosswalk.items()))` |
| `signatures` | `dict(sorted(signatures.items()))` |
| `callable_types` | `dict(sorted(callable_cache.items()))` |
| `class_method_declarations` | `{k: declarations[k] for k in sorted(declarations)}` |
| `field_reference_edges` | `sorted(reference_edges, key=lambda x: (x['owner'], x['field']))` |
| `base_reference_edges` | `sorted(base_edges, key=lambda x: (x['owner'], x['base']))` |
| `public_bindings` | `{r['id']: {'name': r['name'], 'kind': r.get('kind', 'explicit_flags'), 'flags': r.get('flags', 2 if r.get('kind') == 'function' else 0), 'function_id': r.get('function_id'), 'function_type_index': signatures[r['function_id']]['type_index'] if r.get('function_id') else None, 'address': admission['public_addresses'][r['id']]} for r in sorted(document['publics'], key=lambda x: x['id'])}` |
| `held_identities` | `admission['held_identities']` |
| `native_layout_identities` | `sorted((r['id'] for r in document['types'] if r['decision'] == 'RETAIN_COMPLETE' and (r['kind'] == 'union' or len(r.get('bases', [])) > 1)))` |
| `forward_enum_identities` | `sorted((r['id'] for r in document['enums'] if r['decision'] == 'EMIT_TRUE_EMPTY_FORWARD'))` |
| `authorizes_pdb_writing` | `False` |
| `missing_streams` | `['PDB Info', 'DBI', 'IPI', 'module symbols', 'GSI', 'PSI']` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `data_type_indices` | `data_types` |
| `static_data_declarations` | `static_declarations` |

### `pe_pdb_workbench.generic_candidate_host.v1`

Recheck and rehearsal return distinct shapes under one label. The first is a source/record-pin check; the second is a disposable candidate/oracle check. Neither publishes a candidate.

Producer: [`recheck`](../../workbench/generic_candidate_host.py#L40). Construction at line 67.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'HELD_VERIFIED_PREFLIGHT'` |
| `source_sha256` | `pin['sha256']` |
| `pe_sha256` | `pepin['sha256'] if pepin else None` |
| `plan_sha256` | `self.plan.plan_sha256` |
| `original_target_records_verified` | `len(pins)` |
| `candidate_publication_authorized` | `False` |
| `writer_admission` | `False` |
| `explicit_holds` | `['PHYSICAL_PRODUCER_WRITER_AND_ORACLE_NOT_ADMITTED', 'REHEARSAL_ONLY_NO_PUBLISHED_CANDIDATE']` |

Producer: [`rehearse`](../../workbench/generic_candidate_host.py#L87). Construction at line 125.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'VERIFIED_DISPOSABLE_REHEARSAL'` |
| `candidate_sha256` | `actual` |
| `plan_sha256` | `self.plan.plan_sha256` |
| `changed_logical_streams` | `changed` |
| `source_unchanged` | `True` |
| `independent_oracle_called` | `True` |
| `candidate_publication_authorized` | `False` |
| `candidate_published` | `False` |
| `writer_admission` | `False` |

### `pe_pdb_workbench.generic_catalog_plan.v1`

Normalizes the catalog into bounded intents and computes dependency order. Nested base plan and dependency plan are independently scoped, and catalog admission remains false.

Producer: [`plan_catalog_edits`](../../workbench/generic_catalog_import.py#L142). Construction at line 155.

| Field | Source construction / value |
| --- | --- |
| `schema` | `PLAN_SCHEMA` |
| `status` | `'HELD_READ_ONLY_CATALOG_PLAN'` |
| `source_sha256` | `expected_source_sha256` |
| `catalog_sha256` | `normalized['catalog_sha256']` |
| `intent_count` | `normalized['intent_count']` |
| `kind_counts` | `normalized['kind_counts']` |
| `normalized_intents` | `normalized['intents']` |
| `base_plan` | `base` |
| `dependency_plan` | `dependencies` |
| `execution_order` | `dependencies['intent_execution_order']` |
| `catalog_admission` | `False` |
| `original_producer_admitted` | `False` |
| `candidate_publication_authorized` | `False` |
| `explicit_holds` | `sorted(set(dependencies['explicit_holds']) \| {'CATALOG_METADATA_IS_NOT_NATIVE_ABI_EVIDENCE', 'CATALOG_INTENTS_REQUIRE_SEPARATE_PRODUCER_ADMISSION'})` |
| `native_abi_certified` | `False` |
| `windows_importer_certified` | `False` |

### `pe_pdb_workbench.generic_dependency_impact.v1`

Observed reference graph and bounded producer census with provisional allocations and declared dependency order. Name-only forward aliases are ambiguous, not proven identity. Limits can truncate observed hits; no complete closure.

Producer: [`build_dependency_plan`](../../workbench/generic_dependency_plan.py#L66). Construction at line 223.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'HELD_READ_ONLY_PLAN'` |
| `base_plan_sha256` | `base.plan_sha256` |
| `source_sha256` | `expected_source_sha256` |
| `intent_execution_order` | `order` |
| `declared_intent_dependency_edges` | `declared_edges` |
| `provisional_new_tpi_indices` | `allocation` |
| `referenced_existing_tpi` | `{k: sorted(v, key=lambda e: (e['type_index'], e['relation'])) for k, v in sorted(existing.items())}` |
| `graph` | `{'snapshot_id': snapshot.id, 'tpi_records': report['tpi_records'], 'ipi_records': report['ipi_records'], 'nodes': len(snapshot.nodes), 'edges': len(snapshot.edges), 'observed_held_edges': sum((e.state != 'supported' for e in snapshot.edges)), 'observed_held_nodes': sum((n.state != 'supported' for n in snapshot.nodes)), 'no_unknown_leaf_closure_claim': True}` |
| `targets` | `target_reports` |
| `forward_aliases_name_only` | `ambiguous` |
| `producer_scan` | `{'status': census['status'], 'type_graph_id': census['type_graph_id'], 'match_count': census['match_count'], 'returned_hits': census['returned_hits'], 'truncated_hits': census['truncated_hits'], 'indirect_match_count': census['indirect_match_count'], 'returned_indirect_hits': census['returned_indirect_hits'], 'truncated_indirect_hits': census['truncated_indirect_hits'], 'module_count': census['module_count'], 'stream_roles': census['stream_roles'], 'unsupported_symbol_kinds': census['unsupported_symbol_kinds'], 'whole_pdb_dependency_closure_certified': False}` |
| `limits` | `{'max_intents': max_intents, 'max_source_bytes': max_source_bytes, 'max_graph_nodes': max_graph_nodes, 'max_graph_edges': max_graph_edges, 'max_inbound_hits': max_inbound_hits, 'max_walk_depth': max_walk_depth, 'max_symbol_bytes': max_symbol_bytes, 'max_type_bytes': max_type_bytes, 'max_symbol_records': max_symbol_records}` |
| `explicit_holds` | `sorted(holds)` |
| `writer_admission` | `False` |
| `candidate_publication_authorized` | `False` |
| `complete_dependency_closure_certified` | `False` |
| `native_abi_certified` | `False` |
| `original_source_unchanged` | `True` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `plan_sha256` | `hashlib.sha256(raw).hexdigest()` |

### `pe_pdb_workbench.generic_edit_plan.v1`

Canonical JSON body and plan digest. Original record pins and operation gates describe requested changes and holds, not permission to serialize. Serialized EditPlan adds plan_sha256 (digest of the body excluding itself).

Producer: [`build_plan`](../../workbench/generic_edit_plan.py#L271). Construction at line 358.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'HELD_READ_ONLY_PLAN'` |
| `source` | `{'sha256': expected_source_sha256, 'bytes': source.stat().st_size}` |
| `pe` | `pe_info` |
| `source_evidence` | `source_evidence` |
| `intents` | `[x.to_dict() for x in parsed]` |
| `original_record_pins` | `pinned` |
| `producer_profile` | `registry.to_dict()` |
| `operation_gates` | `[registry.assess(x) for x in parsed]` |
| `limits` | `{'max_intents': max_intents, 'max_source_bytes': max_source_bytes}` |
| `explicit_holds` | `['DEPENDENCY_GRAPH_NOT_CERTIFIED', 'PRODUCER_WRITER_NOT_CERTIFIED', 'PLANNING_ONLY_NO_CANDIDATE']` |
| `writer_admission` | `False` |
| `candidate_publication_authorized` | `False` |
| `original_source_unchanged` | `True` |
| `native_abi_certified` | `False` |
| `windows_importer_certified` | `False` |

`EditPlan.to_dict()` appends `plan_sha256`; editing any body field invalidates the digest.

### `pe_pdb_workbench.generic_producer_profiles.v1`

Reports physical stream observations and candidate operation profiles against a pinned source/plan. Distinguish an observed producer shape from source-specific writer admission.

Producer: [`inspect`](../../workbench/generic_producer_profiles.py#L56). Construction at line 188.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'HELD_READ_ONLY_PHYSICAL_PROFILES'` |
| `source_sha256` | `expected_source_sha256` |
| `source_bytes` | `source.stat().st_size` |
| `plan_sha256` | `plan_digest` |
| `stream_roles` | `roles` |
| `type_streams` | `streams` |
| `raw_stream_sha256` | `{'global_symbols': public_evidence['global_symbols_sha256'], 'gsi': public_evidence['gsi_sha256'], 'psi': public_evidence['psi_sha256']}` |
| `module_observations` | `{'verified': module is not None, 'module_count': module['module_count'] if module else None, 'c11_modules': module['modules_with_c11_lines'] if module else None, 'c13_bytes': module['c13_total_bytes'] if module else None}` |
| `profiles` | `profiles` |
| `operation_gates` | `gates` |
| `explicit_holds` | `sorted(set(['NO_GENERIC_WRITER_ADMISSION', 'ORIGINAL_PRODUCER_STILL_UNCERTIFIED', 'UNMODELED_SECTION_CONTRIBUTIONS_AND_PE_BINDING'] + gsi_hold + psi_hold + module_hold + ipi_probe_holds))` |
| `writer_admission` | `False` |
| `candidate_publication_authorized` | `False` |
| `original_source_unchanged` | `True` |
| `native_abi_certified` | `False` |
| `windows_importer_certified` | `False` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `profile_report_sha256` | `hashlib.sha256(raw).hexdigest()` |

### `pe_pdb_workbench.gw_r03_indexed_ipi_forward.v1`

Bounded indexed-IPI forward transaction: preflight and saved candidate have different status/fields. The candidate oracle verifies the admitted subset, not arbitrary producer compatibility or source ABI.

Producer: [`assess`](../../workbench/generic_indexed_ipi_forward.py#L82). Construction at line 85.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'EXACT_FIXTURE_CANDIDATE_ONLY'` |
| `source_sha256` | `FIXTURE_SOURCE_SHA256` |
| `plan_sha256` | `digest` |
| `selected_type_indices` | `[r['type_index'] for r in targets]` |
| `ipi_nonempty_indexed_profile` | `'REQUIRED_AND_RECHECKED_BY_LEGACY_WRITER'` |
| `general_producer_writer_admitted` | `False` |
| `plan_writer_admission` | `False` |
| `explicit_holds` | `['ORIGINAL_PRODUCER_UNVERIFIED', 'IPI_HASH16_AND_SOURCE_LINE_REPAIR_UNSUPPORTED', 'INBOUND_BYVALUE_AND_ALIAS_REWRITES_UNSUPPORTED', 'WINDOWS_IDA_AND_NATIVE_ABI_NOT_CERTIFIED']` |

Producer: [`publish_fixture`](../../workbench/generic_indexed_ipi_forward.py#L96). Construction at line 115.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `status` | `'VERIFIED_SYNTHETIC_FIXTURE_CANDIDATE'` |
| `plan_sha256` | `digest` |
| `source_sha256` | `FIXTURE_SOURCE_SHA256` |
| `candidate_sha256` | `readback['candidate_sha256']` |
| `converted_type_indices` | `readback['converted_type_indices']` |
| `changed_logical_streams` | `readback['changed_logical_streams']` |
| `original_type_indices_preserved` | `True` |
| `original_ipi_and_indexes_preserved` | `True` |
| `independent_saved_binary_oracle` | `True` |
| `one_candidate_not_chained_edits` | `True` |
| `generic_writer_admitted` | `False` |
| `original_producer_admitted` | `False` |
| `native_abi_certified` | `False` |
| `external_ida_certified` | `False` |

### `pe_pdb_workbench.integrated_capabilities.v1`

Descriptive family registry, optionally filtered to one operation ID. Common guards apply to the reported families; an entry does not prove a specific input is eligible.

Producer: [`integrated_capabilities`](../../workbench/capability_matrix.py#L102). Construction at line 112.

| Field | Source construction / value |
| --- | --- |
| `schema` | `_SCHEMA` |
| `status` | `'DESCRIPTIVE_ONLY_NOT_WRITE_ADMISSION'` |
| `operation_count` | `len(rows)` |
| `integrated_candidate_families` | `rows` |
| `common_guards` | `copy.deepcopy(_COMMON)` |
| `global_holds` | `list(_GLOBAL_HOLDS)` |
| `legacy_editor_scope` | `'SEPARATE: low-level Editor and namespace-replacement APIs are not promoted by this integrated-family matrix'` |
| `producer_profile_grants_write_permission` | `False` |
| `source_specific_eligibility_proven` | `False` |

### `pe_pdb_workbench.partial_producer_v1`

Partial producer readback separates independently verified and held components. A readable component cannot grant write permission or whole-PDB closure.

Producer: [`inspect`](../../workbench/producer_partial.py#L113). Construction at line 164.

| Field | Source construction / value |
| --- | --- |
| `schema` | `_SCHEMA` |
| `status` | `'PARTIAL_READ_ONLY' if held else 'COMPONENTS_READ_ONLY_VERIFIED'` |
| `source_sha256` | `before` |
| `msf_stream_count` | `len(pdb.msf.streams)` |
| `components` | `components` |
| `verified_components` | `[x for x in components if x not in held]` |
| `held_components` | `held` |
| `explicit_holds` | `sorted(set(['PRODUCER_PROFILE_NOT_WRITER_ADMISSION', 'COMPONENT_VALIDATION_NOT_WHOLE_PDB_CLOSURE', 'UNMODELED_PRODUCER_RECORD_FAMILIES_REMAIN_HELD', 'NO_NATIVE_ABI_OR_SEED_PROMOTION'] + ['PRODUCER_' + x + '_HELD' for x in held]))` |
| `write_authorized` | `False` |
| `producer_profile_grants_write_permission` | `False` |
| `whole_pdb_dependency_closure_certified` | `False` |
| `native_abi_certified` | `False` |
| `seed_promotion_authorized` | `False` |

### `pe_pdb_workbench.procedure_identity_reconciliation.v1`

Counts all observed references but caps detailed entries. Exact name/address matches are distinct from unresolved decorated-name identity; no inferred equivalence or source ABI proof.

Producer: [`inspect`](../../workbench/procedure_identity.py#L38). Construction at line 161.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.procedure_identity_reconciliation.v1'` |
| `status` | `'PARTIAL_READ_ONLY' if holds else 'SOURCE_EXACT_MATCHES_READ_ONLY'` |
| `source_sha256` | `original` |
| `global_symbol_stream` | `stream_id` |
| `global_symbol_stream_sha256` | `hashlib.sha256(raw).hexdigest()` |
| `public_count` | `len(publics)` |
| `reference_count` | `old['reference_count']` |
| `exact_source_matches` | `counts.get('EXACT_SOURCE_NAME_AND_ADDRESS', 0)` |
| `held_references` | `holds` |
| `counts` | `dict(sorted(counts.items()))` |
| `entries` | `entries` |
| `entries_returned` | `len(entries)` |
| `entries_omitted_by_report_limit` | `old['reference_count'] - len(entries)` |
| `all_references_counted` | `True` |
| `read_only` | `True` |
| `write_authorized` | `False` |
| `native_cpp_identity_certified` | `False` |
| `decorated_name_equivalence_inferred` | `False` |
| `source_abi_certified` | `False` |
| `whole_pdb_dependency_closure_certified` | `False` |
| `seed_promotion_authorized` | `False` |
| `strict_procedure_reader_and_writer_gates_unchanged` | `True` |
| `explicit_holds` | `['SAME_SECTION_AND_OFFSET_ALONE_DOES_NOT_CERTIFY_FUNCTION_IDENTITY', 'DECORATED_NAMES_ARE_NOT_DEMANGLED_OR_EQUIVALENCE_MAPPED', 'MISSING_OR_UNSUPPORTED_MODULE_BACKING_CANNOT_BE_SYNTHESIZED', 'GSI_PSI_C11_C13_AND_ABI_RECONSTRUCTION_NOT_AUTHORIZED', 'REPORTED_EXACT_NAMES_ARE_SOURCE_RECORD_EQUALITY_NOT_CXX_SEMANTICS']` |

### `pe_pdb_workbench.producer_capabilities.v1`

Read-only producer inspection with source digest conservation. The family list is descriptive; no writer eligibility is tested by this report.

Producer: [`producer_readonly_capabilities`](../../workbench/capability_matrix.py#L120). Construction at line 138.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.producer_capabilities.v1'` |
| `status` | `'PRODUCER_READBACK_ONLY'` |
| `source_sha256` | `before` |
| `producer_readback` | `data` |
| `integrated_families` | `list((x['id'] for x in _ROWS))` |
| `all_family_admissions` | `'NOT_TESTED_BY_PRODUCER_READBACK'` |
| `canonical_rebuild_authorized` | `False` |
| `producer_profile_grants_write_permission` | `False` |
| `full_graph_write_authorized` | `False` |
| `seed_promotion_authorized` | `False` |
| `feedback_012_public_identity_resolved` | `False` |
| `explicit_holds` | `list(_GLOBAL_HOLDS)` |

### `pe_pdb_workbench.public_append_preflight.v1`

Checks requested public records and reports row rejections/holds separately. Lists required producer/index/PE checks; no physical append or source association certification.

Producer: [`inspect`](../../workbench/public_append_preflight.py#L71). Construction at line 220.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.public_append_preflight.v1'` |
| `status` | `'HELD_READ_ONLY_PLAN'` |
| `source_sha256` | `expected_source_sha256` |
| `pe_sha256` | `expected_pe_sha256 if pe else None` |
| `requested_count` | `len(rows)` |
| `rejected_count` | `sum((r['status'] == 'REJECTED' for r in rows))` |
| `held_count` | `sum((r['status'] == 'HELD' for r in rows))` |
| `rows` | `rows` |
| `original_publics` | `len(original)` |
| `original_symbol_count` | `census['total_symbol_records']` |
| `original_publics_by_section` | `census['by_section']` |
| `physical_producer_families` | `families` |
| `source_producer_index_roles` | `pdb.dbi()` |
| `proposed_changed_stream_roles` | `['global_symbol_stream', 'PSI']` |
| `independent_preflight_required_roles` | `['GSI', 'PSI', 'DBI', 'PE_section_binding']` |
| `global_holds` | `sorted(global_holds)` |
| `pdb_pe_binding_certified` | `False` |
| `producer_rebuild_certified` | `False` |
| `native_abi_certified` | `False` |
| `writer_admission` | `False` |
| `candidate_emitted` | `False` |
| `seed_promotion_authorized` | `False` |

### `pe_pdb_workbench.public_symbol_counts.v1`

Allocation-light physical symbol census. Counts S_PUB32 records, not unique names or source functions. Packed versus aligned framing is observed; no GSI/PSI verification.

Producer: [`inspect_public_symbol_counts`](../../workbench/pdb.py#L155). Construction at line 191.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.public_symbol_counts.v1'` |
| `status` | `'read_only_symbol_counts_verified'` |
| `source_sha256` | `source_sha` |
| `symbol_stream` | `sid` |
| `symbol_stream_size` | `len(raw)` |
| `symbol_stream_sha256` | `hashlib.sha256(raw).hexdigest()` |
| `**` | `counts` |
| `public_objects_created` | `0` |
| `full_public_cache_materialized` | `self._publics is not None` |
| `producer_index_verified` | `False` |
| `write_authorized` | `False` |
| `native_abi_certified` | `False` |
| `seed_promotion_authorized` | `False` |

The expanded `counts` mapping contains `public_symbols`, `total_symbol_records`, `by_section`, `unique_sections`, `zero_section_publics`, and `symbol_framing` (`packed`, `aligned4`, or `no_stream` in the lower-level counter). See [`count_symbols`](../../workbench/codeview.py#L144).

### `pe_pdb_workbench.readonly_producer_module_reference_compat.v1`

Compares candidate read-only reference offset conventions; a unique observed convention can still be held for writing. Public link is address-only, not decorated-name identity.

Producer: [`inspect`](../../workbench/module_reference_compat.py#L17). Construction at line 123.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'pe_pdb_workbench.readonly_producer_module_reference_compat.v1'` |
| `status` | `'UNIQUE_READ_ONLY_CONVENTION' if unique else 'HELD_NO_UNIQUE_CONVENTION'` |
| `global_symbol_stream` | `sid` |
| `global_stream_sha256` | `hashlib.sha256(raw).hexdigest()` |
| `global_symbol_framing` | `framing` |
| `module_descriptors` | `len(mods)` |
| `physical_public_address_count` | `len(public_sites)` |
| `physical_public_records` | `sum(public_sites.values())` |
| `public_link_is_address_only_not_decorated_name_identity` | `True` |
| `symbol_kinds` | `dict(sorted(kinds.items()))` |
| `reference_count` | `len(refs)` |
| `profiles` | `profiles` |
| `unique_observed_convention` | `unique` |
| `target_type_counts` | `target_counts` |
| `exact_resolved_nonzero_links` | `profiles[unique]['typed_links'] if unique else None` |
| `scope` | `'READ_ONLY_EVIDENCE_ONLY'` |
| `original_pdb_write_authorized` | `False` |
| `complete_producer_reference_closure_certified` | `False` |
| `strict_writer_module_resolution_unchanged` | `True` |
| `address_join_complete_for_observed_references` | `bool(unique and profiles[unique]['physical_public_address_links'].get('matched', 0) == len(refs))` |
| `explicit_holds` | `['ORIGINAL_PRODUCER_WRITER_NOT_ADMITTED', 'IPI_AND_INDEX_DEPENDENCY_CLOSURE_NOT_CERTIFIED', 'NO_ABI_OR_ORIGINAL_NATIVE_SEMANTICS_PROOF']` |

### `pe_pdb_workbench.type_record_views.v1`

Read-only bounded TPI/IPI record views. First/end are half-open indices; record index memory differs from serialized record area. Raw record views are not a full producer hash or dependency check.

Producer: [`inspect`](../../workbench/type_record_views.py#L104). Construction at line 146.

| Field | Source construction / value |
| --- | --- |
| `schema` | `SCHEMA` |
| `stream` | `self.stream` |
| `stream_id` | `self.stream_id` |
| `source_sha256` | `self.expected_source_sha256` |
| `first_index` | `self.first_index` |
| `end_index` | `self.end_index` |
| `record_count` | `len(self.offsets)` |
| `record_area_length` | `self.record_bytes` |
| `record_index_bytes` | `self.offsets.buffer_info()[1] * self.offsets.itemsize + self.lengths.buffer_info()[1] * self.lengths.itemsize + self.kinds.buffer_info()[1] * self.kinds.itemsize` |
| `records` | `output` |
| `full_stream_materialized` | `False` |
| `raw_payloads_cached` | `False` |
| `records_decoded` | `len(output)` |
| `producer_hash_verified` | `False` |
| `cross_stream_complete` | `False` |
| `write_authorized` | `False` |
| `seed_promotion_authorized` | `False` |

Record rows contain index, record offset and length, kind, raw record digest, decoded name/size/forward/field-list facts; `raw_hex` appears only when requested.

### `pe_pdb_workbench.typed_address_catalog.v1`

Companion storage catalog pins PE, base metadata and native streams. A typed companion record with unresolved original ownership does not imply a native typed data record was emitted.

Producer: [`_catalog`](../../workbench/fresh_typed_address.py#L80). Construction at line 107.

| Field | Source construction / value |
| --- | --- |
| `schema` | `CATALOG_SCHEMA` |
| `profile` | `PROFILE` |
| `pe_sha256` | `plan['pins']['pe_sha256']` |
| `base_metadata_sha256` | `digest(base)` |
| `scope_metadata_sha256` | `plan['digest']` |
| `input_sha256` | `document['manifest']['payload_sha256']` |
| `pdb_stream_sha256` | `report['stream_sha256']` |
| `type_declarations` | `sorted((r for r in base['types'] if r['decision'] != 'HOLD'), key=lambda x: x['id'])` |
| `enum_declarations` | `sorted((r for r in base['enums'] if r['decision'] != 'HOLD'), key=lambda x: x['id'])` |
| `records` | `records` |
| `counts` | `{'companion_typed_storage': len(records), 'native_typed_storage_for_companion': 0, 'native_typed_storage_total': report['data_counts']['typed_storage'], 'native_typed_holds': len(records)}` |
| `evidence_certified` | `False` |

Returned catalog adds `manifest.payload_sha256`, the canonical digest of the body before inserting the manifest.

### `workbench.aslr_address_validation.v1`

Checks section-relative address geometry and projected VAs at specified bases, not runtime loader state. Invalid records and missing expected rows make status invalid; empty resolved sets are held. No promotion.

Producer: [`validate`](../../workbench/aslr.py#L178). Construction at line 265.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.aslr_address_validation.v1'` |
| `status` | `'invalid' if errors or missing else 'resolved' if rows else 'held_no_records'` |
| `source_sha256` | `before` |
| `identity` | `{'guid_bytes': info['guid_bytes'], 'age': info['age'], 'association': association}` |
| `architecture` | `profile.name` |
| `address_width` | `width` |
| `preferred_base` | `pe.image_base` |
| `load_bases` | `bases` |
| `section_count` | `len(pe.sections)` |
| `records` | `rows` |
| `counts` | `{k: counts[k] for k in ('public', 'procedure', 'typed_data')}` |
| `invalid_records` | `errors` |
| `missing_expected_records` | `missing` |
| `scanned_records` | `scanned` |
| `other_record_kinds` | `{str(k): v for k, v in sorted(kinds.items()) if k not in _PROC \| _DATA \| {codeview.S_PUB32}}` |
| `loader_verified` | `False` |
| `promotion_authorized` | `False` |

### `workbench.elf_dwarf.native_catalog.v1`

Projects native type/namespace facts from the physical DWARF graph. Does not merge canonical identities, evaluate expressions, establish source association or project complete function/global semantics.

Producer: [`_project`](../../workbench/elf_dwarf_catalog.py#L38). Construction at line 227.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.elf_dwarf.native_catalog.v1'` |
| `status` | `'PROJECTED_NATIVE_TYPE_FACTS'` |
| `file` | `graph.get('file')` |
| `units` | `[dict(u) for u in graph['units']]` |
| `types` | `records` |
| `namespaces` | `namespaces` |
| `counts` | `dict(sorted(counts.items()))` |
| `held` | `{'source_association': 'NOT_VERIFIED', 'layout_completeness': 'NOT_VERIFIED', 'canonical_type_merging': 'NOT_PERFORMED', 'specification_origin_resolution': 'NOT_PERFORMED', 'function_and_global_catalog': 'NOT_PROJECTED', 'expression_semantics': 'NOT_EVALUATED', 'unknown_tag_codes': list(graph['held']['unknown_tag_codes']), 'unknown_attribute_codes': list(graph['held']['unknown_attribute_codes'])}` |

### `workbench.elf_dwarf.physical_graph.v1`

Physical DWARF units, DIEs and attribute references. Unknown codes and unread sections are explicit holds. Reference validity does not establish semantic layout.

Producer: [`decode_sections`](../../workbench/elf_dwarf_reader.py#L137). Construction at line 185.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.elf_dwarf.physical_graph.v1'` |
| `status` | `'DECODED_PHYSICAL_GRAPH'` |
| `units` | `units` |
| `dies` | `dies` |
| `counts` | `{'units': len(units), 'dies': len(dies), 'references': refs}` |
| `held` | `{'unknown_tag_codes': sorted(unknown_tags), 'unknown_attribute_codes': sorted(unknown_attrs), 'expression_semantics': 'NOT_INTERPRETED', 'source_association': 'NOT_VERIFIED'}` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `file` | `{'sha256': digest, 'size': len(raw), 'sections': {k: {'size': len(v), 'sha256': hashlib.sha256(v).hexdigest()} for k, v in sorted(s.items())}}` |

### `workbench.elf_dwarf.program_catalog.v1`

Extends native catalog with bounded explicit specification/origin identity, function parameters, code intervals and variable locations. Only single DW_OP_addr is interpreted; ranges/location lists and parameter inheritance remain held.

Producer: [`project`](../../workbench/elf_dwarf_program_catalog.py#L13). Construction at line 156.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.elf_dwarf.program_catalog.v1'` |
| `status` | `'PROJECTED_PROGRAM_FACTS'` |
| `functions` | `functions` |
| `variables` | `variables` |
| `local_variables` | `local_variables` |
| `held_variables` | `held_variables` |
| `counts` | `dict(sorted(counts.items()))` |

Additional or conditional fields (including replacements):

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.elf_dwarf.program_catalog.v1'` |
| `status` | `'PROJECTED_PROGRAM_FACTS'` |
| `functions` | `functions` |
| `variables` | `variables` |
| `local_variables` | `local_variables` |
| `held_variables` | `held_variables` |
| `counts` | `dict(sorted(counts.items()))` |

Inherited root fields: `file`, `units`, `types`, `namespaces`, `held`, plus `schema`, `status`, and `counts` from the native catalog. The program projection updates held flags rather than silently dropping them.

### `workbench.layout_audit.v1`

Inventory of encoded CodeView UDT geometry. Alignment is not encoded; forward records and unparsed fields do not certify completeness. Member offsets, bitfields and bases are observations, not native source semantics.

Producer: [`audit`](../../workbench/layout_audit.py#L7). Construction at line 60.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.layout_audit.v1'` |
| `candidate_only` | `True` |
| `type_count` | `len(rows)` |
| `types` | `sorted(rows, key=lambda x: x['index'])` |
| `holds` | `holds` |
| `cannot_certify_from_codeview_alone` | `True` |

### `workbench.reference_transaction_preconditions.v1`

Compares declared maps, rebuilds and draft assignments against observed graph impact. Local declaration coverage can pass while independent proof barriers still block serialization and publication.

Producer: [`inspect_transaction`](../../workbench/reference_preconditions.py#L46). Construction at line 190.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.reference_transaction_preconditions.v1'` |
| `source_sha256` | `impact['source_sha256']` |
| `snapshot_id` | `snapshot.id` |
| `changeset_id` | `changes.id` |
| `graph_integrity` | `impact['graph_integrity']` |
| `valid_for_graph_planning` | `impact['valid_for_graph_planning']` |
| `declarations_cover_observed_impact` | `declarations_complete` |
| `source_graph_holds` | `{'nodes': impact['global_held_node_count'], 'edges': impact['global_held_edge_count']}` |
| `required_type_index_slots` | `{s: sorted(required[s]) for s in _TYPE_SPACES}` |
| `declared_type_index_maps` | `{s: {str(k): v for k, v in sorted(declared[s].items())} for s in _TYPE_SPACES}` |
| `missing_type_index_slots` | `missing` |
| `index_collisions` | `collisions` |
| `required_stream_rebuilds` | `sorted(required_streams)` |
| `declared_stream_rebuilds` | `{str(k): v for k, v in sorted(declared_streams.items())}` |
| `missing_stream_rebuilds` | `missing_streams` |
| `draft_assignments` | `{k: draft_specs[k] for k in sorted(draft_specs)}` |
| `missing_draft_assignments` | `missing_drafts` |
| `observed_streams` | `sorted({n.location.stream for n in snapshot.nodes if n.location.stream is not None})` |
| `reported_affected_streams` | `impact['affected_streams']` |
| `local_declaration_blockers` | `sorted(problems)` |
| `independent_proof_barriers` | `sorted(global_barriers)` |
| `required_followup_validation` | `['complete CodeView edge/hold closure including GSI and PSI', 'source-to-candidate type index maps and changed slot readback', 'old/new per-stream content hashes and sparse index regeneration', 'module symbol and public index consistency after serialization', 'independent readback of candidate MSF/PDB and writer rollback test']` |
| `candidate_bytes_verified` | `False` |
| `complete_dependency_closure_certified` | `False` |
| `preconditions_fully_satisfied` | `False` |
| `serializer_eligible` | `False` |
| `write_authorized` | `False` |
| `atomic_commit_verified` | `False` |
| `rollback_implemented` | `False` |
| `scope` | `'observed map and rebuild declarations only; no binary edit authority'` |

### `workbench.resource_envelope.v1`

Source-size and component budget preflight with optional producer readback. Limits are not a portable time/memory guarantee. Successful inventory does not imply rebuild authority.

Producer: [`inspect_source`](../../workbench/resource_envelope.py#L34). Construction at line 93.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.resource_envelope.v1'` |
| `status` | `'READ_ONLY_SOURCE_ENVELOPE_VERIFIED'` |
| `source_sha256` | `before_hash` |
| `source_file_bytes` | `initial.st_size` |
| `budgets` | `dict(sorted(limits.items()))` |
| `inventory` | `inventory` |
| `full_producer_profile_requested` | `include_producer` |
| `producer_readback_verified` | `producer is not None` |
| `producer_profile_grants_write_permission` | `False` |
| `general_graph_rebuild_authorized` | `False` |
| `native_abi_certified` | `False` |
| `seed_promotion_authorized` | `False` |
| `holds` | `['RESOURCE_PREFLIGHT_IS_NOT_WRITE_AUTHORIZATION', 'TIME_AND_MEMORY_NOT_MACHINE_INDEPENDENT', 'PRODUCER_AND_GRAPH_COMPLETENESS_REQUIRE_SEPARATE_CHECKS']` |

### `workbench.seed_audit.v1`

Candidate-only audit records source/candidate digests, changed streams, parser checks, type counts and evidence/importer observations. Counts include helper/template UDTs; external certification remains blocked and promotion is false.

Producer: [`audit_seed_candidate`](../../workbench/seed_audit.py#L82). Construction at line 154.

| Field | Source construction / value |
| --- | --- |
| `schema` | `'workbench.seed_audit.v1'` |
| `candidate_only` | `True` |
| `promotion_authorized` | `False` |
| `source_sha256` | `_digest(source_pdb)` |
| `candidate_sha256` | `_digest(candidate_pdb)` |
| `changed_streams` | `checks['changed_streams']` |
| `inventory` | `{'complete_udts_including_helpers_and_templates': complete_udts, 'complete_enums': complete_enums, 'typed_procedure_type_records': len(proc_indices), 'all_complete_types': len(types)}` |
| `parser_checks` | `report` |
| `importer_export` | `import_stats` |
| `types` | `types` |
| `holds` | `sorted(holds, key=lambda x: (x['reason'], x.get('index', -1)))` |
| `gate` | `'BLOCKED_EXTERNAL_CERTIFICATION'` |
| `limitations` | `['CodeView stream validity is not source ABI proof', 'GUI text export does not verify all member offsets or enum values', 'No IDA database, raw MSF external reader, or evidence claims are modified']` |

## Unversioned and reused-label reports

These reports have no separate output-only version label. For the input schemas reused by DWARF output, distinguish the status and operation, not just `schema`.

| Report | Fields and interpretation |
| --- | --- |
| [Runner result manifest](../../workbench/runner.py#L72) | `status`, `tool_version`, `api_version`, `mode`, input/script SHA-256, progress snapshots, metrics, source hashes and `files` mapping (size/hash). The manifest does not hash itself. Failed tasks discard declared candidate output and include diagnostics. |
| [Graph snapshot](../../workbench/graph_contract.py#L284) | `schema_version`, sorted sources/evidence/holds/nodes/edges and snapshot identity; see [shared contracts](SHARED.md) and [dataclasses](DATA_STRUCTURES.md). Physical edge identity and evidence provenance remain separate. |
| [Fresh DWARF preflight](../../workbench/elf_dwarf_metadata.py#L858) | Reuses input `schema` and `profile`, source/metadata SHA-256, counts, complete/forward/held IDs, function/public crosswalks, issues and `writer_available`. `REJECTED`, `READY_WITH_HELDS`, `PREFLIGHT_VALID`, `VALID_EMPTY_OR_PARTIAL_CATALOG` distinguish outcomes; preflight alone does not emit a file. |
| [Fresh DWARF build](../../workbench/elf_dwarf_writer.py#L521) | Reuses input schema/profile, version-specific `EXPERIMENTAL_*_WRITTEN`, source/metadata/companion hashes, companion size, counts, symbol/section counts, held and forward type lists, auto-attachment flag, notes and optional producer/generator. Native verification is separate. |
| [Reconstructed DWARF](../../workbench/elf_reconstructed_dwarf.py#L534) | Preflight uses selected schema/profile; rejection carries `issues` and empty `symbols`/`typed_functions`. Build extends admitted report with companion hash/size, physical symbols, mapped sections, DWARF counts and optional producer. `EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN` means generation, not independent verification. |
| [Existing PDB transaction reports](../api/behavior/PDB.md) | Source/candidate pins, changed logical streams and operation-specific slot/record differentials. Do not equate reported write success with full producer or source ABI certification. |

## Verification and limits

`python -m pytest -q tests/test_returned_contracts.py` exercises representative producer reports, exact versioned-label coverage and negative/held boundaries. Some versioned variants are historical/fixture-scoped and documented directly from the producer, rather than newly executed. The source expressions preserve nested mapping construction where inline; delegated and extension-specific mappings are linked to their producer and existing API/metadata references. This is not an exhaustive formal grammar of every dynamic nested dictionary. No native ABI, importer or seed acceptance follows from these reports.
