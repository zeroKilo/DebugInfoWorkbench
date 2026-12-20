# ELF-DWARF — API reference

[API categories](INDEX.md) · [Runnable examples](../../examples/api_reference_formats.py)

Entries are alphabetical by qualified API name. Code fragments use the imports and variables in the linked example; run the whole script for a working setup. The script uses bundled neutral fixtures or explicitly labeled synthetic byte records.

Read [ELF concepts](../concepts/ELF.md), [DWARF concepts](../concepts/DWARF.md), [unified creation](../guides/elf/UNIFIED_CREATION.md). The reader and projection outputs are not writer inputs. A detached companion is not a replacement executable.

## `workbench.dwarf_builder.DWARFBuilder.add_metadata`

workbench.dwarf_builder.DWARFBuilder.add_metadataAtomically accumulate sealed canonical metadata.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.add_metadata(metadata)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:28](../../workbench/dwarf_builder.py#L28)

**Inputs:** metadata: sealed dictionary, exact archive JSON member or absolute local JSON path.

**Returns:** Number of newly inserted rows; identical replay adds zero.

**Errors and limitations:** Rejects conflicting identities, source/policy mismatch, bad digests, malformed JSON and budgets. Historical documents require offline migration.

**Side effects:** Updates staged metadata only; no native generation.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
assert builder.add_metadata(canonical_dwarf_doc) > 0
```

## `ctx.elf.create`

ctx.elf.createCreate one empty canonical DWARF model bound to an exact source ELF.

**Signature:** `ctx.elf.create(source, *, language='c++', capacity='standard')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:170](../../workbench/context.py#L170)

**Inputs:** source: exact archive member or absolute local path; language: c++ (default) or c11; capacity: standard or large. No historical feature selection.

**Returns:** A DWARFBuilder; no native bytes are allocated.

**Errors and limitations:** Source must be a supported little-endian ARM32 EABI5 ET_DYN ELF. Archive hash, source identity and policy settings are pinned.

**Side effects:** Extracts the archive input if necessary; does not write an output.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
```

## `workbench.elf_dwarf_reader.decode_sections`

workbench.elf_dwarf_reader.decode_sectionsDecode explicitly supplied DWARF section bytes rather than an ELF container.

**Signature:** `workbench.elf_dwarf_reader.decode_sections(info, abbrev, strings=b'', *, max_dies=MAX_DIES)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_reader.py:137](../../workbench/elf_dwarf_reader.py#L137)

**Inputs:** info: .debug_info bytes; abbrev: .debug_abbrev bytes; strings: .debug_str bytes (optional); max_dies as for read().

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses. No file field or file-level association is added.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Empty info is rejected; unknown tags/attributes are retained numerically, not automatically understood.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert dr.decode_sections(info, abbrev)["counts"]["dies"] == 1
```

## `workbench.dwarf_builder.DWARFBuilder`

workbench.dwarf_builder.DWARFBuilderTask-facing canonical DWARF creation object; prefer ctx.elf.create.

**Signature:** `workbench.dwarf_builder.DWARFBuilder(ctx, source, *, language='c++', capacity='standard')`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:16](../../workbench/dwarf_builder.py#L16)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** ctx: trusted task Context; source, language and capacity as for ctx.elf.create.

**Returns:** Empty source-pinned DWARFBuilder.

**Errors and limitations:** Same source and resource constraints as ctx.elf.create.

**Side effects:** Pins source; no native output.

**Example:**

```python
from workbench.dwarf_builder import DWARFBuilder
builder = DWARFBuilder(ctx, 'witness.stripped.so', language='c11')
```

## `workbench.elf_dwarf_reader.DwarfReadError`

workbench.elf_dwarf_reader.DwarfReadErrorIdentify an expected physical DWARF decoding, target or resource-limit failure.

**Signature:** `workbench.elf_dwarf_reader.DwarfReadError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_reader.py:22](../../workbench/elf_dwarf_reader.py#L22)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(dr.DwarfReadError("example diagnostic"), WorkbenchError)
```

## `workbench.elf.ElfError`

workbench.elf.ElfErrorIdentify an expected ELF inventory or identity failure.

**Signature:** `workbench.elf.ElfError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/elf.py:20](../../workbench/elf.py#L20)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(elf.ElfError("example diagnostic"), WorkbenchError)
```

## `workbench.elf.ElfInventory`

workbench.elf.ElfInventoryHold the parsed ELF inventory and its source identity.

**Signature:** `workbench.elf.ElfInventory (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/elf.py:40](../../workbench/elf.py#L40)

**Constructor:** dataclass fields.

**Declared fields:** `sha256: str`, `file_size: int`, `machine: int`, `abi_flags: int`, `elf_type: int`, `sections: tuple`, `segments: tuple`, `symbols: tuple`, `section_header_sha256: str`, `program_header_sha256: str`.

**Constructor:** dataclass fields.

**Declared fields:** `sha256: str`, `file_size: int`, `machine: int`, `abi_flags: int`, `elf_type: int`, `sections: tuple`, `segments: tuple`, `symbols: tuple`, `section_header_sha256: str`, `program_header_sha256: str`.

**Constructor:** dataclass fields.

**Declared fields:** `sha256: str`, `file_size: int`, `machine: int`, `abi_flags: int`, `elf_type: int`, `sections: tuple`, `segments: tuple`, `symbols: tuple`, `section_header_sha256: str`, `program_header_sha256: str`.

**Inputs:** Fields: sha256, file_size, machine (ELF e_machine), abi_flags, elf_type, sections, segments, symbols (tuples of dictionaries), section_header_sha256, program_header_sha256.

**Returns:** Frozen ElfInventory dataclass; section rows contain index/name/type/flags/address/offset/size/link/alignment/entry_size; segment rows contain index/type/offset/vaddr/file_size/mem_size/flags.

**Errors and limitations:** Constructing the record manually does not validate any bytes; obtain a real instance with inspect().

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(inv, elf.ElfInventory)
```

## `workbench.dwarf_builder.DWARFBuilder.fragment`

workbench.dwarf_builder.DWARFBuilder.fragmentSeal locally authored metadata collections for the current model.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.fragment(**collections)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:24](../../workbench/dwarf_builder.py#L24)

**Inputs:** Keyword collection names and lists of canonical rows. See the [unified creation guide](../guides/elf/UNIFIED_CREATION.md).

**Returns:** Detached dictionary with source, policy and content digest; does not add rows.

**Errors and limitations:** Identity, JSON and resource constraints apply; semantic references may remain unresolved until validate. Never reseal mismatched evidence.

**Side effects:** No model mutation or output.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
fragment = builder.fragment(types=canonical_dwarf_doc['types'])
```

## `ctx.elf.inspect`

ctx.elf.inspectInspect an ELF archive member using the same read-only inventory.

**Signature:** `ctx.elf.inspect(name, *, expected_sha256=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:151](../../workbench/context.py#L151)

**Inputs:** name: archive member; expected_sha256: optional digest.

**Returns:** ElfInventory containing physical section, segment and symbol rows plus SHA-256 identities. Symbol rows distinguish raw_value from code_address (Thumb bit cleared only for defined Thumb functions), table_section_index, symbol_index, name, size, kind, binding, visibility, raw_other, section_index, section_name and defined. No type or function-boundary inference.

**Errors and limitations:** ElfError for unsupported target, bad identity, malformed geometry or resource limits; filesystem errors may propagate. Only little-endian ELF32 ARM EABI5 ET_DYN with a dynamic symbol table is qualified.

**Side effects:** Stages the archive member; no source write.

**Example:**

```python
ctx.elf.inspect("fixture.stripped.so", expected_sha256=source_pin)
```

## `workbench.elf.inspect`

workbench.elf.inspectInspect the actual ELF file and retain physical symbol identities.

**Signature:** `workbench.elf.inspect(path, *, expected_sha256=None, max_bytes=MAX_SOURCE)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf.py:96](../../workbench/elf.py#L96)

**Inputs:** path: local ELF path; expected_sha256: optional case-insensitive digest; max_bytes: upper bound capped at 512 MiB.

**Returns:** ElfInventory containing physical section, segment and symbol rows plus SHA-256 identities. Symbol rows distinguish raw_value from code_address (Thumb bit cleared only for defined Thumb functions), table_section_index, symbol_index, name, size, kind, binding, visibility, raw_other, section_index, section_name and defined. No type or function-boundary inference.

**Errors and limitations:** ElfError for unsupported target, bad identity, malformed geometry or resource limits; filesystem errors may propagate. Only little-endian ELF32 ARM EABI5 ET_DYN with a dynamic symbol table is qualified.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
elf.inspect(source, expected_sha256=source_pin)
```

## `workbench.elf_dwarf_catalog.project`

workbench.elf_dwarf_catalog.projectProject type and namespace facts from a decoded physical graph.

**Signature:** `workbench.elf_dwarf_catalog.project(graph)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_catalog.py:30](../../workbench/elf_dwarf_catalog.py#L30)

**Inputs:** graph: dictionary returned by the physical DWARF reader.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
dc.project(graph)
```

## `workbench.elf_dwarf_program_catalog.project`

workbench.elf_dwarf_program_catalog.projectProject type, function and variable facts from a decoded physical graph.

**Signature:** `workbench.elf_dwarf_program_catalog.project(graph)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_program_catalog.py:13](../../workbench/elf_dwarf_program_catalog.py#L13)

**Inputs:** graph: dictionary returned by the physical DWARF reader.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
pc.project(graph)
```

## `workbench.elf_dwarf_reader.read`

workbench.elf_dwarf_reader.readDecode the physical DIE graph from an ELF containing supported DWARF sections.

**Signature:** `workbench.elf_dwarf_reader.read(path, *, expected_sha256=None, max_dies=MAX_DIES)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_reader.py:187](../../workbench/elf_dwarf_reader.py#L187)

**Inputs:** path: source or detached ELF path. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dr.read(companion, expected_sha256=file_sha256(companion))
```

## `workbench.elf_dwarf_catalog.read_catalog`

workbench.elf_dwarf_catalog.read_catalogRead DWARF and project type and namespace facts in one call.

**Signature:** `workbench.elf_dwarf_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_catalog.py:236](../../workbench/elf_dwarf_catalog.py#L236)

**Inputs:** path: local ELF or companion. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
dc.read_catalog(companion)
```

## `workbench.elf_dwarf_program_catalog.read_catalog`

workbench.elf_dwarf_program_catalog.read_catalogRead DWARF and project type, function and variable facts in one call.

**Signature:** `workbench.elf_dwarf_program_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_dwarf_program_catalog.py:160](../../workbench/elf_dwarf_program_catalog.py#L160)

**Inputs:** path: local ELF or companion. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
pc.read_catalog(companion)
```

## `ctx.elf.read_dwarf_graph`

ctx.elf.read_dwarf_graphDecode physical DWARF records from an input archive member.

**Signature:** `ctx.elf.read_dwarf_graph(name, *, expected_sha256=None, max_dies=1000000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:155](../../workbench/context.py#L155)

**Inputs:** name: archive member containing debug sections. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary physical_graph.v1 with units, dies, counts, held and (file-based reads) file identity and decoded-section hashes. A unit has offset/end_offset/root_offset/version/address_size/abbrev_offset. Each DIE has offset/unit_offset/parent_offset/tag_code/tag/attributes/record_end_offset. Attributes preserve code/name/form/kind/value/value_offset/end_offset and applicable raw_reference/string_offset. Offsets are in .debug_info, not runtime addresses.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_graph("companion.debug")
```

## `ctx.elf.read_dwarf_program_catalog`

ctx.elf.read_dwarf_program_catalogRead and project type, function and variable facts from an archive member.

**Signature:** `ctx.elf.read_dwarf_program_catalog(name, *, expected_sha256=None, max_dies=1000000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:165](../../workbench/context.py#L165)

**Inputs:** name: archive member containing supported DWARF. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary program_catalog.v1 extending the type projection with functions, variables, local_variables, held_variables and counts. Function rows include physical identity, identity_chain/state, fact_sources, type_ref/state, owner_type_ref, parameters/order/marker offsets, code_range/state and issues. Location projection recognizes only a single DW_OP_addr; other expressions/range lists and inherited parameters remain held.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_program_catalog("companion.debug")
```

## `ctx.elf.read_dwarf_type_catalog`

ctx.elf.read_dwarf_type_catalogRead and project type and namespace facts from an archive member.

**Signature:** `ctx.elf.read_dwarf_type_catalog(name, *, expected_sha256=None, max_dies=1000000)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:160](../../workbench/context.py#L160)

**Inputs:** name: archive member containing supported DWARF. expected_sha256: optional exact lowercase digest; max_dies: integer 1–1,000,000. Reader requires supported uncompressed ELF32 ARM EABI5 and DWARF32 v4 units with 4-byte addresses.

**Returns:** Dictionary native_catalog.v1 with status PROJECTED_NATIVE_TYPE_FACTS, file, units, types, namespaces, counts, held. Records retain physical DIE identity, projected type attributes, child rows and unprojected attributes/children. No writer catalog, merging or verified layout completeness.

**Errors and limitations:** DwarfReadError for unsupported target/version/forms, missing sections, invalid references, malformed trees or resource limits; I/O errors can propagate. No expression interpretation, compressed/split debug data or automatic source association. Assumes a valid reader-produced graph; malformed dictionaries can raise ordinary Python errors or contain invalid relationships. It is not a general graph validator. Neither projection independently verifies source association or semantic ABI facts.

**Side effects:** Stages input; read-only.

**Example:**

```python
ctx.elf.read_dwarf_type_catalog("companion.debug")
```

## `workbench.dwarf_builder.DWARFBuilder.refine`

workbench.dwarf_builder.DWARFBuilder.refineRefine held or forward declarations under exact revision and row pins.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.refine(*, expected_revision, changes)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:45](../../workbench/dwarf_builder.py#L45)

**Inputs:** expected_revision: current snapshot digest; changes: list of family, id, expected_sha256 and row (full replacement) dictionaries.

**Returns:** Number of replaced rows.

**Errors and limitations:** Only monotonic type/function refinement and append-only evidence enrichment; existing fields preserved. No arbitrary edits or deletion.

**Side effects:** Atomic metadata-only update.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
builder.add_metadata(canonical_dwarf_doc)
old = builder.snapshot()
r = old['types'][0]
replacement = dict(r, evidence=r['evidence'] + ['Example additional observation'])
change = dict(family='types', id=r['id'], expected_sha256=builder.row_digest('types', r['id']), row=replacement)
assert builder.refine(expected_revision=old['manifest']['payload_sha256'], changes=[change]) == 1
```

## `workbench.dwarf_builder.DWARFBuilder.row_digest`

workbench.dwarf_builder.DWARFBuilder.row_digestGet the exact current content digest for a staged row.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.row_digest(family, ident)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:41](../../workbench/dwarf_builder.py#L41)

**Inputs:** family: collection name; ident: row identity.

**Returns:** SHA-256 hexadecimal string.

**Errors and limitations:** Unknown row, invalid domain or source drift rejects.

**Side effects:** Read-only.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
builder.add_metadata(canonical_dwarf_doc)
row_hash = builder.row_digest('types', 'int')
```

## `workbench.dwarf_builder.DWARFBuilder.save`

workbench.dwarf_builder.DWARFBuilder.saveGenerate and atomically publish one new detached native companion.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.save(output, *, producer=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:75](../../workbench/dwarf_builder.py#L75)

**Inputs:** output: new canonical relative task output name ending in .debug; producer: optional validated producer string.

**Returns:** Report with SHA-256, size, source and revision, physical symbol count, mapped section count, identity-bearing DIE count, Build-ID status and explicit non-acceptance flags.

**Errors and limitations:** Disabled in research mode. Re-admits current model; rejects stale source/revision, existing outputs and out-of-root paths. Atomic hard-link publication must be supported. Staged byte hash is checked; LLVM/GNU verification remains separate.

**Side effects:** Writes a new output and registers it only after successful publication. No source modification.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
builder.add_metadata(canonical_dwarf_doc)
report = builder.save('api-example.debug')
```

## `workbench.dwarf_builder.DWARFBuilder.snapshot`

workbench.dwarf_builder.DWARFBuilder.snapshotReturn a deterministic detached canonical metadata checkpoint.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.snapshot()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:37](../../workbench/dwarf_builder.py#L37)

**Inputs:** No arguments.

**Returns:** Sealed dictionary sorted by collection identity; manifest.payload_sha256 is its revision.

**Errors and limitations:** Source must still match. Resume with the same source, language and capacity.

**Side effects:** No native output; returned dictionary is detached.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
builder.add_metadata(canonical_dwarf_doc)
assert builder.snapshot() == canonical_dwarf_doc
```

## `workbench.elf_symbol_facts.source_identity`

workbench.elf_symbol_facts.source_identityExtract the source identity used to pin ELF metadata.

**Signature:** `workbench.elf_symbol_facts.source_identity(inv)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/elf_symbol_facts.py:21](../../workbench/elf_symbol_facts.py#L21)

**Inputs:** inv: ElfInventory from a verified inspection.

**Returns:** Dict containing sha256,file_size,elf_class,endianness,elf_type,machine,abi_flags,section_header_sha256,program_header_sha256.

**Errors and limitations:** A manually constructed inventory is not evidence; this function copies fields and does not re-read the source.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
from workbench.elf_symbol_facts import source_identity
assert source_identity(witness_inv)["sha256"] == witness_pin
```

## `workbench.elf.ElfInventory.summary`

workbench.elf.ElfInventory.summarySummarize a parsed ELF inventory without serializing every row.

**Signature:** `workbench.elf.ElfInventory.summary()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/elf.py:52](../../workbench/elf.py#L52)

**Inputs:** No additional arguments.

**Returns:** Dictionary with status, sha256, file_size, elf_class, endianness, elf_type, machine, abi_flags, section_count, segment_count, section_header_sha256, program_header_sha256, dynamic_symbol_count, defined_function_count, defined_object_count, thumb_marked_function_count, has_debug_info, has_gnu_debuglink, has_gnu_build_id. Counts are based on .dynsym, not all symbol tables.

**Errors and limitations:** Presence flags do not validate or associate the indicated debug information. Not a complete symbol census.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert inv.summary()["elf_class"] == 32
```

## `workbench.dwarf_builder.DWARFBuilder.validate`

workbench.dwarf_builder.DWARFBuilder.validatePerform complete supported semantic admission without native serialization.

**Signature:** `workbench.dwarf_builder.DWARFBuilder.validate()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/dwarf_builder.py:49](../../workbench/dwarf_builder.py#L49)

**Inputs:** No arguments.

**Returns:** Report with revision, source hash, counts, held type/function/entry identities, exact metadata resource usage and independent_verification=False.

**Errors and limitations:** Unresolved references and invalid physical or semantic claims reject. Held unreferenced declarations may remain omitted. A successful report is not native verification.

**Side effects:** Read-only; no candidate allocation or output.

**Example:**

```python
builder = ctx.elf.create('witness.stripped.so', language='c11')
builder.add_metadata(canonical_dwarf_doc)
assert builder.validate()['counts']['functions'] == 3
```
