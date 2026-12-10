# ELF-DWARF — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/ELF-DWARF.md) · [Runnable examples](../../../examples/api_reference_formats.py)

Entries are alphabetical by qualified API name. Code fragments use the imports and variables in the linked example; run the whole script for a working setup. The script uses bundled neutral fixtures or explicitly labeled synthetic byte records.

Read [ELF concepts](../../concepts/ELF.md), [DWARF concepts](../../concepts/DWARF.md), [metadata preflight](../../guides/elf/DWARF_METADATA_PREFLIGHT.md) and [generation](../../guides/elf/DWARF_GENERATION.md). The reader and projection outputs are not writer inputs. A detached companion is not a replacement executable.

## `ctx.elf.build_fresh_dwarf`

Generate detached debug companion bytes from archive members.

**Signature:** `ctx.elf.build_fresh_dwarf(metadata_name, elf_name, *, producer=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L192) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfbuild_fresh_dwarf)

**Inputs:** metadata_name, elf_name: exact archive members; producer: optional validated producer string. document: fresh metadata dict with exact schema/profile, source identity, units, types, functions, publics. See the metadata preflight guide. Source must be the same supported ELF used for evidence.

**Returns:** Tuple (bytes, report). Report includes schema/profile/status, source_sha256, metadata_sha256, companion_sha256, companion_bytes, counts, physical_symbols_written, original_alloc_sections_mapped, held_types_not_emitted, forward_types_emitted, auto_attachment_available=False, notes; optional dwarf_producer and actual_generator.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. DwarfMetadataError if admission fails or unsupported metadata is encountered; source/IO errors can propagate. Detached ELF32 ARM/DWARF v4 only in supported profiles. Requires explicit association; no automatic build-id/debuglink or live-loader guarantee. Generation is not independent acceptance.

**Side effects:** Stages inputs; returns bytes and report without publishing. Use ctx.emit.bytes and ctx.emit.json if desired.

**Example:**

```python
blob, report = ctx.elf.build_fresh_dwarf("elf_dwarf_metadata.json", "fixture.stripped.so")
```

## `ctx.elf.build_reconstructed_dwarf`

Generate detached debug companion bytes from archive members.

**Signature:** `ctx.elf.build_reconstructed_dwarf(metadata_name, elf_name, *, producer=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L186) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfbuild_reconstructed_dwarf)

**Inputs:** metadata_name, elf_name: exact archive members; producer: optional validated producer string. document: reconstructed-companion envelope combining selected original/recovered symbol identities, type/function evidence and an exact supported profile.

**Returns:** Tuple (bytes, report), with the successful reconstructed preflight fields plus status EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN, companion_sha256/companion_bytes, physical_symbols_written, original_alloc_sections_mapped, dwarf_counts and optional producer fields.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. DwarfMetadataError if admission fails or unsupported metadata is encountered; source/IO errors can propagate. Detached ELF32 ARM/DWARF v4 only in supported profiles. Requires explicit association; no automatic build-id/debuglink or live-loader guarantee. Generation is not independent acceptance.

**Side effects:** Stages inputs; returns bytes and report without publishing. Use ctx.emit.bytes and ctx.emit.json if desired.

**Example:**

```python
blob, report = ctx.elf.build_reconstructed_dwarf("reconstructed_typed.json", "witness.stripped.so")
```

## `ctx.elf.inspect`

Inspect an ELF archive member using the same read-only inventory.

**Signature:** `ctx.elf.inspect(name, *, expected_sha256=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L151) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfinspect)

**Inputs:** name: archive member; expected_sha256: optional digest.

**Returns:** ElfInventory containing physical section, segment and symbol rows plus SHA-256 identities. Symbol rows distinguish raw_value from code_address (Thumb bit cleared only for defined Thumb functions), table_section_index, symbol_index, name, size, kind, binding, visibility, raw_other, section_index, section_name and defined. No type or function-boundary inference.

**Errors and limitations:** ElfError for unsupported target, bad identity, malformed geometry or resource limits; filesystem errors may propagate. Only little-endian ELF32 ARM EABI5 ET_DYN with a dynamic symbol table is qualified.

**Side effects:** Stages the archive member; no source write.

**Example:**

```python
ctx.elf.inspect("fixture.stripped.so", expected_sha256=source_pin)
```

## `ctx.elf.preflight_dwarf_metadata`

Validate archive-supplied metadata and source ELF with the corresponding preflight.

**Signature:** `ctx.elf.preflight_dwarf_metadata(metadata_name, elf_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L170) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfpreflight_dwarf_metadata)

**Inputs:** metadata_name, elf_name: exact input archive members. document: fresh metadata dict with exact schema/profile, source identity, units, types, functions, publics. See the metadata preflight guide. Source must be the same supported ELF used for evidence.

**Returns:** Report with status REJECTED, READY_WITH_HELDS, PREFLIGHT_VALID or VALID_EMPTY_OR_PARTIAL_CATALOG; schema/profile, metadata_sha256/source_sha256, counts, complete_type_ids, forward_type_ids, held_type_ids, function_crosswalk, public_crosswalk, issues, writer_available=False (preflight report only).

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. Unsupported fields, identity mismatches and invalid metadata are reported as issues; non-object document raises DwarfMetadataError. Invalid ELF/I/O and nonserializable caller objects may raise. Holds are not complete types.

**Side effects:** Stages inputs; no result file written.

**Example:**

```python
ctx.elf.preflight_dwarf_metadata("elf_dwarf_metadata.json", "fixture.stripped.so")
```

## `ctx.elf.preflight_reconstructed_dwarf`

Validate archive-supplied metadata and source ELF with the corresponding preflight.

**Signature:** `ctx.elf.preflight_reconstructed_dwarf(metadata_name, elf_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L181) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfpreflight_reconstructed_dwarf)

**Inputs:** metadata_name, elf_name: exact input archive members. document: reconstructed-companion envelope combining selected original/recovered symbol identities, type/function evidence and an exact supported profile.

**Returns:** Report with READY_FOR_RECONSTRUCTED_EMISSION, source, metadata_sha256, counts, original_inventory, symbols, typed_functions, held_function_ids, held_type_ids, language, limitations and auto_attachment_available=False. A caught DwarfMetadataError returns REJECTED with issues and empty symbols/typed_functions.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. DwarfMetadataError during planning becomes REJECTED; source/IO errors can still raise. This report does not certify external evidence or a debugger import. Preflight can internally construct a companion in memory to validate packing; it writes no files.

**Side effects:** Stages inputs; no result file written.

**Example:**

```python
ctx.elf.preflight_reconstructed_dwarf("reconstructed_typed.json", "witness.stripped.so")
```

## `ctx.elf.preflight_recovered_symbols`

Validate archive-supplied metadata and source ELF with the corresponding preflight.

**Signature:** `ctx.elf.preflight_recovered_symbols(metadata_name, elf_name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L176) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfpreflight_recovered_symbols)

**Inputs:** metadata_name, elf_name: exact input archive members. document: recovered-symbol schema/profile, address_space, source pins and evidenced recovered rows; original symbols are inventoried from the source rather than provided by the caller. Addresses are ELF link-time VAs, not runtime addresses.

**Returns:** Report with schema/profile/status/source/issues/originals/recovered/counts/limitations. READY_FOR_R02_SYMBOL_EMISSION means rows passed this admission gate; REJECTED returns no admitted recovered rows. Each recovered row carries physical section/segment and range evidence, extent_known, range_end and file_offset (None for NOBITS).

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. Invalid mapping, ranges, overlaps, unsupported profiles, missing evidence and source identity disagreement are held/rejected. Underlying ELF and input parsing can raise. Admission does not discover names, validate the truth of evidence or establish runtime mapping.

**Side effects:** Stages inputs; no result file written.

**Example:**

```python
ctx.elf.preflight_recovered_symbols("recovered.json", "witness.stripped.so")
```

## `ctx.elf.read_dwarf_graph`

Decode physical DWARF records from an input archive member.

**Signature:** `ctx.elf.read_dwarf_graph(name, *, expected_sha256=None, max_dies=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L155) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfread_dwarf_graph)

**Inputs:** name: archive member containing debug sections. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_graph("companion.debug")
```

## `ctx.elf.read_dwarf_program_catalog`

Read and project type, function and variable facts from an archive member.

**Signature:** `ctx.elf.read_dwarf_program_catalog(name, *, expected_sha256=None, max_dies=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L165) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfread_dwarf_program_catalog)

**Inputs:** name: archive member containing supported DWARF. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_program_catalog("companion.debug")
```

## `ctx.elf.read_dwarf_type_catalog`

Read and project type and namespace facts from an archive member.

**Signature:** `ctx.elf.read_dwarf_type_catalog(name, *, expected_sha256=None, max_dies=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L160) · [Declared signature](../inventory/ELF-DWARF.md#ctxelfread_dwarf_type_catalog)

**Inputs:** name: archive member containing supported DWARF. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_type_catalog("companion.debug")
```

## `workbench.elf.ElfError`

Identify an expected ELF inventory or identity failure.

**Signature:** `workbench.elf.ElfError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf.py#L20) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelfelferror)

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(elf.ElfError("example diagnostic"), WorkbenchError)
```

## `workbench.elf.ElfInventory`

Hold the parsed ELF inventory and its source identity.

**Signature:** `workbench.elf.ElfInventory (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf.py#L40) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelfelfinventory)

**Inputs:** Fields: sha256, file_size, machine (ELF e_machine), abi_flags, elf_type, sections, segments, symbols (tuples of dictionaries), section_header_sha256, program_header_sha256.

**Returns:** Frozen ElfInventory dataclass; section rows contain index/name/type/flags/address/offset/size/link/alignment/entry_size; segment rows contain index/type/offset/vaddr/file_size/mem_size/flags.

**Errors and limitations:** Constructing the record manually does not validate any bytes; obtain a real instance with inspect().

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(inv, elf.ElfInventory)
```

## `workbench.elf.ElfInventory.summary`

Summarize a parsed ELF inventory without serializing every row.

**Signature:** `workbench.elf.ElfInventory.summary()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf.py#L52) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelfelfinventorysummary)

**Inputs:** No additional arguments.

**Returns:** Dictionary with status, sha256, file_size, elf_class, endianness, elf_type, machine, abi_flags, section_count, segment_count, section_header_sha256, program_header_sha256, dynamic_symbol_count, defined_function_count, defined_object_count, thumb_marked_function_count, has_debug_info, has_gnu_debuglink, has_gnu_build_id. Counts are based on .dynsym, not all symbol tables.

**Errors and limitations:** Presence flags do not validate or associate the indicated debug information. Not a complete symbol census.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert inv.summary()["elf_class"] == 32
```

## `workbench.elf.inspect`

Inspect the actual ELF file and retain physical symbol identities.

**Signature:** `workbench.elf.inspect(path, *, expected_sha256=None, max_bytes=MAX_SOURCE)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf.py#L96) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelfinspect)

**Inputs:** path: local ELF path; expected_sha256: optional case-insensitive digest; max_bytes: upper bound capped at 512 MiB.

**Returns:** ElfInventory containing physical section, segment and symbol rows plus SHA-256 identities. Symbol rows distinguish raw_value from code_address (Thumb bit cleared only for defined Thumb functions), table_section_index, symbol_index, name, size, kind, binding, visibility, raw_other, section_index, section_name and defined. No type or function-boundary inference.

**Errors and limitations:** ElfError for unsupported target, bad identity, malformed geometry or resource limits; filesystem errors may propagate. Only little-endian ELF32 ARM EABI5 ET_DYN with a dynamic symbol table is qualified.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
elf.inspect(source, expected_sha256=source_pin)
```

## `workbench.elf_dwarf_catalog.project`

Project type and namespace facts from a decoded physical graph.

**Signature:** `workbench.elf_dwarf_catalog.project(graph)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_catalog.py#L30) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_catalogproject)

**Inputs:** graph: dictionary returned by the physical DWARF reader.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
dc.project(graph)
```

## `workbench.elf_dwarf_catalog.read_catalog`

Read DWARF and project type and namespace facts in one call.

**Signature:** `workbench.elf_dwarf_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_catalog.py#L236) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_catalogread_catalog)

**Inputs:** path: local ELF or companion. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dc.read_catalog(companion)
```

## `workbench.elf_dwarf_metadata.DwarfMetadataError`

Identify an expected DWARF metadata loading, admission or generation failure.

**Signature:** `workbench.elf_dwarf_metadata.DwarfMetadataError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_metadata.py#L59) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_metadatadwarfmetadataerror)

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(dm.DwarfMetadataError("example diagnostic"), WorkbenchError)
```

## `workbench.elf_dwarf_metadata.load_document`

Load the fresh DWARF metadata catalog with strict duplicate-key checks.

**Signature:** `workbench.elf_dwarf_metadata.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_metadata.py#L68) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_metadataload_document)

**Inputs:** path: UTF-8 JSON file, at most 32 MiB.

**Returns:** Parsed JSON value (normally a metadata dictionary); reading JSON alone does not establish profile or source validity.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dm.load_document(fresh_metadata)
```

## `workbench.elf_dwarf_metadata.preflight`

Validate supplied fresh type/function metadata before generation.

**Signature:** `workbench.elf_dwarf_metadata.preflight(document, source_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_metadata.py#L104) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_metadatapreflight)

**Inputs:** document: fresh metadata dict with exact schema/profile, source identity, units, types, functions, publics. See the metadata preflight guide. Source must be the same supported ELF used for evidence. source_path: local source ELF.

**Returns:** Report with status REJECTED, READY_WITH_HELDS, PREFLIGHT_VALID or VALID_EMPTY_OR_PARTIAL_CATALOG; schema/profile, metadata_sha256/source_sha256, counts, complete_type_ids, forward_type_ids, held_type_ids, function_crosswalk, public_crosswalk, issues, writer_available=False (preflight report only).

**Errors and limitations:** Unsupported fields, identity mismatches and invalid metadata are reported as issues; non-object document raises DwarfMetadataError. Invalid ELF/I/O and nonserializable caller objects may raise. Holds are not complete types.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dm.preflight(fresh_doc, source)
```

## `workbench.elf_dwarf_program_catalog.project`

Project type, function and variable facts from a decoded physical graph.

**Signature:** `workbench.elf_dwarf_program_catalog.project(graph)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_program_catalog.py#L13) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_program_catalogproject)

**Inputs:** graph: dictionary returned by the physical DWARF reader.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
pc.project(graph)
```

## `workbench.elf_dwarf_program_catalog.read_catalog`

Read DWARF and project type, function and variable facts in one call.

**Signature:** `workbench.elf_dwarf_program_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_program_catalog.py#L160) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_program_catalogread_catalog)

**Inputs:** path: local ELF or companion. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
pc.read_catalog(companion)
```

## `workbench.elf_dwarf_reader.decode_sections`

Decode explicitly supplied DWARF section bytes rather than an ELF container.

**Signature:** `workbench.elf_dwarf_reader.decode_sections(info, abbrev, strings=b'', *, max_dies=MAX_DIES)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_reader.py#L137) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_readerdecode_sections)

**Inputs:** info: .debug_info bytes; abbrev: .debug_abbrev bytes; strings: .debug_str bytes (optional); max_dies as for read().

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses. No file field or file-level association is added.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Empty info is rejected; unknown tags/attributes are retained numerically, not automatically understood.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert dr.decode_sections(info, abbrev)["counts"]["dies"] == 1
```

## `workbench.elf_dwarf_reader.DwarfReadError`

Identify an expected physical DWARF decoding, target or resource-limit failure.

**Signature:** `workbench.elf_dwarf_reader.DwarfReadError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_reader.py#L22) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_readerdwarfreaderror)

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(dr.DwarfReadError("example diagnostic"), WorkbenchError)
```

## `workbench.elf_dwarf_reader.read`

Decode the physical DIE graph from an ELF containing supported DWARF sections.

**Signature:** `workbench.elf_dwarf_reader.read(path, *, expected_sha256=None, max_dies=MAX_DIES)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_reader.py#L187) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_readerread)

**Inputs:** path: source or detached ELF path. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dr.read(companion, expected_sha256=file_sha256(companion))
```

## `workbench.elf_dwarf_writer.build`

Generate a fresh detached debug companion from explicitly admitted metadata.

**Signature:** `workbench.elf_dwarf_writer.build(document, source_path, *, producer=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_writer.py#L521) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_dwarf_writerbuild)

**Inputs:** document: fresh metadata dict with exact schema/profile, source identity, units, types, functions, publics. See the metadata preflight guide. Source must be the same supported ELF used for evidence. source_path: local ELF. producer: optional validated producer string.

**Returns:** Tuple (bytes, report). Report includes schema/profile/status, source_sha256, metadata_sha256, companion_sha256, companion_bytes, counts, physical_symbols_written, original_alloc_sections_mapped, held_types_not_emitted, forward_types_emitted, auto_attachment_available=False, notes; optional dwarf_producer and actual_generator.

**Errors and limitations:** DwarfMetadataError if admission fails or unsupported metadata is encountered; source/IO errors can propagate. Detached ELF32 ARM/DWARF v4 only in supported profiles. Requires explicit association; no automatic build-id/debuglink or live-loader guarantee. Generation is not independent acceptance.

**Side effects:** Creates companion bytes in memory; does not write or alter files. Caller chooses an output path.

**Example:**

```python
blob, report = dw.build(fresh_doc, source)
```

## `workbench.elf_reconstructed_dwarf.build`

Generate a fresh detached debug companion from explicitly admitted metadata.

**Signature:** `workbench.elf_reconstructed_dwarf.build(document, source_path, *, producer=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_reconstructed_dwarf.py#L543) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_reconstructed_dwarfbuild)

**Inputs:** document: reconstructed-companion envelope combining selected original/recovered symbol identities, type/function evidence and an exact supported profile. source_path: local ELF. producer: optional validated producer string.

**Returns:** Tuple (bytes, report), with the successful reconstructed preflight fields plus status EXPERIMENTAL_RECONSTRUCTED_DWARF_WRITTEN, companion_sha256/companion_bytes, physical_symbols_written, original_alloc_sections_mapped, dwarf_counts and optional producer fields.

**Errors and limitations:** DwarfMetadataError if admission fails or unsupported metadata is encountered; source/IO errors can propagate. Detached ELF32 ARM/DWARF v4 only in supported profiles. Requires explicit association; no automatic build-id/debuglink or live-loader guarantee. Generation is not independent acceptance.

**Side effects:** Creates companion bytes in memory; does not write or alter files. Caller chooses an output path.

**Example:**

```python
blob, report = rd.build(reconstructed_doc, witness)
```

## `workbench.elf_reconstructed_dwarf.load_document`

Load reconstructed-companion metadata with the correct nested-symbol size policy.

**Signature:** `workbench.elf_reconstructed_dwarf.load_document(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_reconstructed_dwarf.py#L99) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_reconstructed_dwarfload_document)

**Inputs:** path: UTF-8 JSON file; uses the recovered loader with reconstructed=True.

**Returns:** Parsed JSON value (normally a metadata dictionary); reading JSON alone does not establish profile or source validity.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. Large files require the exact large recovered-symbol profile nested in symbols.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
rd.load_document(reconstructed_metadata)
```

## `workbench.elf_reconstructed_dwarf.preflight`

Validate supplied reconstructed companion metadata before generation.

**Signature:** `workbench.elf_reconstructed_dwarf.preflight(document, source_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_reconstructed_dwarf.py#L534) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_reconstructed_dwarfpreflight)

**Inputs:** document: reconstructed-companion envelope combining selected original/recovered symbol identities, type/function evidence and an exact supported profile. source_path: local source ELF.

**Returns:** Report with READY_FOR_RECONSTRUCTED_EMISSION, source, metadata_sha256, counts, original_inventory, symbols, typed_functions, held_function_ids, held_type_ids, language, limitations and auto_attachment_available=False. A caught DwarfMetadataError returns REJECTED with issues and empty symbols/typed_functions.

**Errors and limitations:** DwarfMetadataError during planning becomes REJECTED; source/IO errors can still raise. This report does not certify external evidence or a debugger import. Preflight can internally construct a companion in memory to validate packing; it writes no files.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
rd.preflight(reconstructed_doc, witness)
```

## `workbench.elf_recovered_symbols.DwarfMetadataError`

Identify an expected re-export of the same DWARF metadata exception, not a separate exception class.

**Signature:** `workbench.elf_recovered_symbols.DwarfMetadataError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_dwarf_metadata.py#L59) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_recovered_symbolsdwarfmetadataerror)

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(rs.DwarfMetadataError("example diagnostic"), WorkbenchError)
```

## `workbench.elf_recovered_symbols.load_document`

Load recovered-symbol metadata, with a larger explicit profile available.

**Signature:** `workbench.elf_recovered_symbols.load_document(path, *, reconstructed=False)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_capacity.py#L19) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_recovered_symbolsload_document)

**Inputs:** path: UTF-8 JSON; reconstructed: if True, check the nested symbols profile for large-catalog eligibility. 32 MiB normally; 256 MiB maximum only for the explicit large recovered-symbol profile.

**Returns:** Parsed JSON value (normally a metadata dictionary); reading JSON alone does not establish profile or source validity.

**Errors and limitations:** DwarfMetadataError for duplicate keys, nonfinite constants, invalid UTF-8/JSON or size limit; filesystem errors may propagate. Does not admit the data merely because the larger file was readable.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
rs.load_document(recovered_metadata)
```

## `workbench.elf_recovered_symbols.preflight`

Validate supplied symbol identities before generation.

**Signature:** `workbench.elf_recovered_symbols.preflight(document, source_path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_recovered_symbols.py#L137) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_recovered_symbolspreflight)

**Inputs:** document: recovered-symbol schema/profile, address_space, source pins and evidenced recovered rows; original symbols are inventoried from the source rather than provided by the caller. Addresses are ELF link-time VAs, not runtime addresses. source_path: local source ELF.

**Returns:** Report with schema/profile/status/source/issues/originals/recovered/counts/limitations. READY_FOR_R02_SYMBOL_EMISSION means rows passed this admission gate; REJECTED returns no admitted recovered rows. Each recovered row carries physical section/segment and range evidence, extent_known, range_end and file_offset (None for NOBITS).

**Errors and limitations:** Invalid mapping, ranges, overlaps, unsupported profiles, missing evidence and source identity disagreement are held/rejected. Underlying ELF and input parsing can raise. Admission does not discover names, validate the truth of evidence or establish runtime mapping.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
rs.preflight(recovered_doc, witness)
```

## `workbench.elf_recovered_symbols.source_identity`

Extract the source identity required by recovered-symbol metadata.

**Signature:** `workbench.elf_recovered_symbols.source_identity(inv)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/elf_recovered_symbols.py#L31) · [Declared signature](../inventory/ELF-DWARF.md#workbenchelf_recovered_symbolssource_identity)

**Inputs:** inv: ElfInventory from a verified inspection.

**Returns:** Dict containing sha256,file_size,elf_class,endianness,elf_type,machine,abi_flags,section_header_sha256,program_header_sha256.

**Errors and limitations:** A manually constructed inventory is not evidence; this function copies fields and does not re-read the source.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert rs.source_identity(witness_inv)["sha256"] == witness_pin
```
