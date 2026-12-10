# Python data structure reference

All 38 inventoried annotated dataclasses, including private implementation records. Required means no dataclass constructor default; it does not mean a writer accepts a raw instance. Use the documented builders and validators. `None` in the default column is a literal default, whereas Required denotes absence of a default. Tuple/dict fields may contain nested records; their complete returned mapping shapes are handled in the separate report reference.

Source links refer to the current repository snapshot; the accepted stable archive is retained separately. See [shared contracts](SHARED.md) for admission, graph identity and evidence rules.

## codeview.Record

Decoded type record; optional name/geometry are not inferred for unknown leaves.

[Definition](../../workbench/codeview.py#L10).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `index` | `int` | Required | Type index |
| `kind` | `int` | Required | Numeric CodeView leaf kind |
| `payload` | `bytes` | Required | Record payload bytes |
| `name` | `str \| None` | `None` | Decoded name when available |
| `size` | `int \| None` | `None` | Decoded native size in bytes |
| `forward` | `bool` | `False` | Forward declaration marker |
| `field_list` | `int \| None` | `None` | Referenced field-list TypeIndex |

## codeview.Public

Decoded public symbol identity.

[Definition](../../workbench/codeview.py#L20).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `kind` | `int` | Required | Symbol record kind |
| `name` | `str` | Required | Public name |
| `segment` | `int` | Required | One-based section/segment |
| `offset` | `int` | Required | Section-relative offset |
| `flags` | `int` | Required | CodeView public flags |
| `record_offset` | `int` | Required | Record offset in symbol stream |

## codeview.Member

Decoded field-list entry; fields depend on leaf kind.

[Definition](../../workbench/codeview.py#L188).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `kind` | `int` | Required | Field-list member leaf kind |
| `name` | `str \| None` | Required | Member name when applicable |
| `type_index` | `int \| None` | Required | Referenced TypeIndex when applicable |
| `offset` | `int \| None` | Required | Byte offset when applicable |
| `attributes` | `int` | Required | Native attribute bits |
| `details` | `dict \| None` | `None` | Additional leaf-specific decoded fields |

## editing.Field

Direct type declaration; encoder validates geometry.

[Definition](../../workbench/editing.py#L47).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Field name |
| `type` | `int \| str` | Required | Type index or supported type spelling |
| `offset` | `int` | Required | Byte offset |
| `size` | `int \| None` | `None` | Optional explicit storage size |
| `access` | `str` | `'public'` | Native access spelling |

## editing.BitField

Native bitfield storage declaration; bit position is relative to the storage unit.

[Definition](../../workbench/editing.py#L55).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Field name |
| `underlying_type` | `int \| str` | Required | Underlying integral type |
| `storage_offset` | `int` | Required | Byte offset of storage unit |
| `bit_length` | `int` | Required | Bit width |
| `bit_position` | `int` | Required | Bit position in storage |
| `access` | `str` | `'public'` | Native access spelling |

## editing.Reference

Procedure argument/return type request.

[Definition](../../workbench/editing.py#L65).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `target` | `int \| str` | Required | Referenced type |
| `const` | `bool` | `False` | Const qualifier on referent |
| `rvalue` | `bool` | `False` | Rvalue instead of lvalue reference |

## editing.Base

Direct nonvirtual base declaration.

[Definition](../../workbench/editing.py#L76).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `type` | `int \| str` | Required | Base type |
| `offset` | `int` | `0` | Byte offset |
| `size` | `int \| None` | `None` | Optional explicit size |
| `access` | `str` | `'public'` | Native access spelling |

## elf.ElfInventory

Parsed ELF identity and geometry snapshot.

[Definition](../../workbench/elf.py#L40).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `sha256` | `str` | Required | Source digest |
| `file_size` | `int` | Required | Byte length |
| `machine` | `int` | Required | ELF machine value |
| `abi_flags` | `int` | Required | ELF header flags |
| `elf_type` | `int` | Required | ELF object type |
| `sections` | `tuple` | Required | Section records |
| `segments` | `tuple` | Required | Program segment records |
| `symbols` | `tuple` | Required | Symbol records |
| `section_header_sha256` | `str` | Required | Section-header digest |
| `program_header_sha256` | `str` | Required | Program-header digest |

## elf_dwarf_schema._Schema

Internal immutable schema registry descriptor, not a document.

[Definition](../../workbench/elf_dwarf_schema.py#L11) · Internal record.

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `schema` | `str` | Required | Schema literal |
| `profile` | `str` | Required | Profile literal |
| `capabilities` | `frozenset` | Required | Enabled capability set |
| `fields` | `frozenset` | Required | Permitted field set |

## fresh.GraphResult

Standalone type graph result, not a published PDB.

[Definition](../../workbench/fresh.py#L15).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `tpi_bytes` | `bytes` | Required | Serialized TPI bytes |
| `indices` | `dict` | Required | Name-to-index map |
| `forward_only` | `tuple` | Required | Names still forward-only |
| `record_count` | `int` | Required | Record count |
| `candidate_only` | `bool` | `True` | Candidate-only marker |

## fresh_ipi_plan.IpiPlan

Intermediate indexed-ID planning result.

[Definition](../../workbench/fresh_ipi_plan.py#L17).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `ipi_bytes` | `bytes` | Required | IPI stream bytes |
| `hash_bytes` | `bytes` | Required | IPI hash stream bytes |
| `tpi_bytes` | `bytes` | Required | Related TPI bytes |
| `report` | `dict` | Required | Admission/record report |
| `graph` | `object` | `None` | Associated type graph |

## fresh_pdb_g3.Candidate

Intermediate native PDB candidate assembly.

[Definition](../../workbench/fresh_pdb_g3.py#L246).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `report` | `dict` | Required | Generation report |
| `streams` | `tuple` | Required | Ordered stream payloads |

## fresh_type_plan.TypePlan

Intermediate type plan.

[Definition](../../workbench/fresh_type_plan.py#L22).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `report` | `dict` | Required | Planning report |
| `tpi_bytes` | `bytes` | Required | Serialized TPI bytes |

## fresh_x86_ipi.X86IpiPlan

Intermediate x86 indexed-ID plan.

[Definition](../../workbench/fresh_x86_ipi.py#L31).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `ipi_stream` | `bytes` | Required | IPI bytes |
| `hash_stream` | `bytes` | Required | IPI hash bytes |
| `report` | `dict` | Required | Plan report |

## fresh_x86_symbols.X86Symbols

Intermediate x86 symbol streams, not a complete PDB.

[Definition](../../workbench/fresh_x86_symbols.py#L24).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `report` | `dict` | Required | Symbol plan report |
| `module_stream` | `bytes` | Required | Module symbol bytes |
| `global_stream` | `bytes` | Required | Global symbol bytes |
| `public_positions` | `tuple` | Required | Public record positions |

## generic_edit_plan.EditIntent

Use from_mapping to validate and freeze requested edit data.

[Definition](../../workbench/generic_edit_plan.py#L190).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `intent_id` | `str` | Required | Unique intent identifier |
| `kind` | `str` | Required | Requested operation kind |
| `_data` | `bytes` | Required | Canonical JSON data bytes |

## generic_edit_plan.EditPlan

Use from_dict to check digest and held status. No writing permission.

[Definition](../../workbench/generic_edit_plan.py#L212).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `_body` | `bytes` | Required | Canonical held-plan body |
| `plan_sha256` | `str` | Required | SHA-256 of body |

## generic_edit_plan.ProducerRegistry

Declared operations only, not a producer certification.

[Definition](../../workbench/generic_edit_plan.py#L236).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `_profile_json` | `bytes` | Required | Canonical producer-profile JSON bytes |

## graph_contract.Source

Pinned source identity.

[Definition](../../workbench/graph_contract.py#L46).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `pdb_sha256` | `str` | Required | PDB SHA-256 |
| `producer` | `str` | Required | Producer label |
| `provenance` | `str` | Required | Provenance label |
| `pe_sha256` | `str \| None` | `None` | Optional PE SHA-256 |

## graph_contract.Location

Record identity coordinates, conditional on space; see shared reference.

[Definition](../../workbench/graph_contract.py#L62).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `source_id` | `str` | Required | Source identity |
| `space` | `str` | Required | Coordinate namespace |
| `stream` | `int \| None` | `None` | Stream number |
| `type_index` | `int \| None` | `None` | Type index |
| `record_offset` | `int \| None` | `None` | Record-relative locator offset |
| `module` | `int \| None` | `None` | Module index |
| `ordinal` | `int \| None` | `None` | Index ordinal or draft ordinal |
| `segment` | `int \| None` | `None` | Address segment label |
| `section_offset` | `int \| None` | `None` | Address section offset |

## graph_contract.Evidence

Claim and source-pinned coordinate span; no automatic evidence verification.

[Definition](../../workbench/graph_contract.py#L121).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `source_id` | `str` | Required | Source identity |
| `claim` | `str` | Required | Claim text |
| `record_sha256` | `str` | Required | Record digest |
| `record_byte_start` | `int` | Required | Span start |
| `record_byte_width` | `int` | Required | Positive span width |
| `byte_origin` | `str` | `'raw_record'` | Coordinate origin |
| `record_locator` | `str \| None` | `None` | Optional physical node locator |

## graph_contract.Hold

Unresolved record/edge condition.

[Definition](../../workbench/graph_contract.py#L146).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `source_id` | `str` | Required | Source identity |
| `kind` | `str` | Required | Enumerated hold kind |
| `subject_id` | `str` | Required | Affected subject ID |
| `reason` | `str` | Required | Explanation |
| `evidence_ids` | `tuple[str, ...]` | `()` | Supporting evidence IDs |

## graph_contract.Node

Record identity and revision; state must agree with hold.

[Definition](../../workbench/graph_contract.py#L163).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `location` | `Location` | Required | Physical or draft location |
| `record_kind` | `str` | Required | Record kind label |
| `state` | `str` | Required | Supported/partial/held |
| `raw_sha256` | `str` | Required | Raw record digest |
| `raw_size` | `int` | Required | Positive raw byte size |
| `evidence_ids` | `tuple[str, ...]` | Required | Distinct evidence IDs |
| `hold_id` | `str \| None` | `None` | Matching hold ID if not supported |

## graph_contract.Edge

Relation occurrence with separate target and state; see shared reference.

[Definition](../../workbench/graph_contract.py#L188).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `source_node` | `str` | Required | Source node ID |
| `relation` | `str` | Required | Relation label |
| `target_space` | `str` | Required | Target namespace |
| `target_node` | `str \| None` | Required | Target node ID if resolved |
| `state` | `str` | Required | Supported/partial/held |
| `evidence_ids` | `tuple[str, ...]` | Required | Distinct evidence IDs |
| `field_offset` | `int \| None` | `None` | Encoded field offset |
| `field_width` | `int \| None` | `None` | Encoded field width |
| `byte_origin` | `str \| None` | `None` | Coordinate origin |
| `semantic_only` | `bool` | `False` | Semantic-only marker |
| `hold_id` | `str \| None` | `None` | Matching hold ID if not supported |
| `occurrence` | `int` | `0` | Nonnegative occurrence discriminator |

## graph_contract.Snapshot

Canonical sorted collections with unique IDs and validated reference closure.

[Definition](../../workbench/graph_contract.py#L234).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `sources` | `tuple[Source, ...]` | Required | Pinned sources |
| `evidence` | `tuple[Evidence, ...]` | Required | Evidence records |
| `holds` | `tuple[Hold, ...]` | Required | Holds |
| `nodes` | `tuple[Node, ...]` | Required | Nodes |
| `edges` | `tuple[Edge, ...]` | Required | Edges |

## graph_contract.EditIntent

Graph intent, distinct from generic_edit_plan.EditIntent. Preflight detects payload mutation.

[Definition](../../workbench/graph_contract.py#L301).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `operation` | `str` | Required | Graph operation |
| `subject_id` | `str \| None` | Required | Existing subject or null for adds |
| `expected_revision` | `str \| None` | Required | Revision pin or null for adds |
| `evidence_ids` | `tuple[str, ...]` | Required | Distinct evidence IDs |
| `payload` | `dict` | Required | Operation-specific dictionary |

## graph_contract.ChangeSet

Graph-only edits pinned to a single snapshot.

[Definition](../../workbench/graph_contract.py#L323).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `snapshot_id` | `str` | Required | Base snapshot ID |
| `intents` | `tuple[EditIntent, ...]` | Required | Nonconflicting intents |
| `reason` | `str` | Required | Explanation |

## graph_contract.Preflight

Graph planning result; does not emit bytes.

[Definition](../../workbench/graph_contract.py#L338).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `changeset_id` | `str` | Required | Change-set identity |
| `base_snapshot_id` | `str` | Required | Base snapshot identity |
| `valid_for_graph_planning` | `bool` | Required | Graph planning validity |
| `emission_authorized` | `bool` | Required | Emission permission (false) |
| `reasons` | `tuple[str, ...]` | Required | Diagnostic reasons |
| `affected_streams` | `tuple[int, ...]` | Required | Affected stream numbers |
| `invalidation_domains` | `tuple[str, ...]` | Required | Pending invalidation domains |
| `draft_node_ids` | `tuple[str, ...]` | Required | Draft node IDs |
| `rollback_required` | `bool` | `True` | Rollback required marker |

## layout.Span

Byte interval for layout checking.

[Definition](../../workbench/layout.py#L5).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Label |
| `offset` | `int` | Required | Start byte offset |
| `size` | `int` | Required | Byte length |

## module_symbols.ModuleInfo

Decoded DBI module identity.

[Definition](../../workbench/module_symbols.py#L17).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `index` | `int` | Required | Module index |
| `stream` | `int` | Required | Module stream number |
| `symbol_bytes` | `int` | Required | Symbol substream byte length |
| `name` | `str` | Required | Module name |
| `object_name` | `str` | Required | Object filename |

## module_symbols.ProcedureReference

Resolved module procedure reference with source offsets; not a new function declaration.

[Definition](../../workbench/module_symbols.py#L25).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Name |
| `module_index` | `int` | Required | Module index |
| `module_stream` | `int` | Required | Module stream |
| `module_offset` | `int` | Required | Procedure record offset in module |
| `reference_offset` | `int` | Required | Reference record offset |
| `section` | `int` | Required | Section |
| `offset` | `int` | Required | Section-relative code offset |
| `length` | `int` | Required | Code length |
| `type_index` | `int` | Required | Procedure TypeIndex |
| `type_field_offset` | `int` | Required | Encoded type field offset |
| `record_kind` | `int` | Required | Record kind |
| `record_end` | `int` | Required | Record end offset |

## pe_target_profile.PETargetProfile

Validated target geometry descriptor; see shared reference.

[Definition](../../workbench/pe_target_profile.py#L13).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Profile name |
| `machine` | `int` | Required | PE machine |
| `pe_kind` | `str` | Required | PE32 or PE32+ |
| `pointer_size` | `int` | Required | Native pointer width |
| `cv_near_pointer_kind` | `int` | Required | Near-pointer kind |
| `cv_compiler_cpu` | `int` | Required | Compiler CPU value |
| `cv_calling_conventions` | `tuple[int, ...]` | Required | Accepted CodeView calling conventions |

## procedures.Prototype

Decoded procedure or member function type record.

[Definition](../../workbench/procedures.py#L21).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `type_index` | `int` | Required | Signature TypeIndex |
| `member` | `bool` | Required | Member signature flag |
| `return_type` | `int` | Required | Return TypeIndex |
| `parameters` | `tuple` | Required | Parameter indices |
| `call` | `int` | Required | Calling convention |
| `owner_type` | `int \| None` | Required | Owner TypeIndex |
| `this_type` | `int \| None` | Required | Receiver TypeIndex |
| `this_adjust` | `int` | Required | This adjustment |
| `receiver_const` | `bool` | `False` | Const receiver marker |
| `owner_forward` | `bool` | `False` | Forward owner marker |
| `function_options` | `int` | `0` | Native function option bits |
| `variadic` | `bool` | `False` | Variadic marker |

## procedures.DirectProcedure

Direct symbol record locator.

[Definition](../../workbench/procedures.py#L36).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `name` | `str` | Required | Name |
| `segment` | `int` | Required | Section |
| `offset` | `int` | Required | Code offset |
| `type_index` | `int` | Required | TypeIndex |
| `record_start` | `int` | Required | Record start offset |
| `type_field_offset` | `int` | Required | Type field offset |
| `kind` | `int` | Required | Symbol kind |

## procedures.ReferenceType

Decoded native reference type.

[Definition](../../workbench/procedures.py#L54).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `type_index` | `int` | Required | Reference TypeIndex |
| `referent_type` | `int` | Required | Referent TypeIndex |
| `is_const` | `bool` | Required | Const referent |
| `rvalue` | `bool` | Required | Rvalue marker |
| `is_volatile` | `bool` | `False` | Volatile referent |

## research.Dependency

Research relation, owner requires target by default only for configured relation kinds.

[Definition](../../workbench/research.py#L61).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `owner` | `str` | Required | Owner identity |
| `target` | `str` | Required | Target identity |
| `relationship` | `str` | `'by_value'` | Relationship label |
| `verified` | `bool` | `True` | Caller supplied verification flag |
| `source` | `str` | `''` | Provenance string |

## signatures.Signature

Decoded bounded signature and ABI classification; not automatic original ABI proof.

[Definition](../../workbench/signatures.py#L17).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `decorated` | `str` | Required | Decorated identity |
| `name` | `str` | Required | Function name |
| `owner` | `str` | Required | Owner name |
| `return_type` | `str` | Required | Return spelling |
| `parameters` | `tuple` | Required | Parameter spellings |
| `receiver_const` | `bool` | Required | Const receiver marker |
| `access` | `str` | Required | Access label |
| `method_type` | `str` | Required | Method category |
| `prototype` | `str` | Required | Rendered prototype |
| `abi` | `str` | `'windows_x64_member_this_rcx'` | ABI profile |
| `argument_locations` | `tuple` | `()` | Argument location descriptions |
| `return_location` | `str` | `''` | Return location description |
| `indirect_types` | `tuple` | `()` | Indirect type descriptions |

## textscan.LineHit

Streaming text match.

[Definition](../../workbench/textscan.py#L6).

| Field | Annotation | Default | Meaning |
| --- | --- | --- | --- |
| `line` | `int` | Required | Line number |
| `byte_offset` | `int` | Required | Byte offset |
| `text` | `str` | Required | Matched line text |
| `captures` | `tuple` | Required | Capture group values |

