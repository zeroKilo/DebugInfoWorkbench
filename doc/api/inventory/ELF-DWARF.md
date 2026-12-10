# ELF-DWARF — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.elf_dwarf_writer.build`

```python
workbench.elf_dwarf_writer.build(document, source_path, *, producer=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_writer.py:521](../../../workbench/elf_dwarf_writer.py#L521)

## `workbench.elf_reconstructed_dwarf.build`

```python
workbench.elf_reconstructed_dwarf.build(document, source_path, *, producer=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_reconstructed_dwarf.py:543](../../../workbench/elf_reconstructed_dwarf.py#L543)

## `ctx.elf.build_fresh_dwarf`

```python
ctx.elf.build_fresh_dwarf(metadata_name, elf_name, *, producer=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:192](../../../workbench/context.py#L192)

## `ctx.elf.build_reconstructed_dwarf`

```python
ctx.elf.build_reconstructed_dwarf(metadata_name, elf_name, *, producer=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:186](../../../workbench/context.py#L186)

## `workbench.elf_dwarf_reader.decode_sections`

```python
workbench.elf_dwarf_reader.decode_sections(info, abbrev, strings=b'', *, max_dies=MAX_DIES)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_reader.py:137](../../../workbench/elf_dwarf_reader.py#L137)

## `workbench.elf_dwarf_metadata.DwarfMetadataError`

```python
workbench.elf_dwarf_metadata.DwarfMetadataError
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_metadata.py:59](../../../workbench/elf_dwarf_metadata.py#L59)

Constructor: inherited or implicit; inspect source.

## `workbench.elf_recovered_symbols.DwarfMetadataError`

```python
workbench.elf_recovered_symbols.DwarfMetadataError
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_metadata.py:59](../../../workbench/elf_dwarf_metadata.py#L59)

Constructor: inherited or implicit; inspect source.

Implementation: `workbench.elf_dwarf_metadata.DwarfMetadataError`.

## `workbench.elf_dwarf_reader.DwarfReadError`

```python
workbench.elf_dwarf_reader.DwarfReadError
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_reader.py:22](../../../workbench/elf_dwarf_reader.py#L22)

Constructor: inherited or implicit; inspect source.

## `workbench.elf.ElfError`

```python
workbench.elf.ElfError
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/elf.py:20](../../../workbench/elf.py#L20)

Constructor: inherited or implicit; inspect source.

## `workbench.elf.ElfInventory`

```python
workbench.elf.ElfInventory
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/elf.py:40](../../../workbench/elf.py#L40)

Constructor: dataclass fields.

Declared fields: `sha256: str`, `file_size: int`, `machine: int`, `abi_flags: int`, `elf_type: int`, `sections: tuple`, `segments: tuple`, `symbols: tuple`, `section_header_sha256: str`, `program_header_sha256: str`.

## `ctx.elf.inspect`

```python
ctx.elf.inspect(name, *, expected_sha256=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:151](../../../workbench/context.py#L151)

## `workbench.elf.inspect`

```python
workbench.elf.inspect(path, *, expected_sha256=None, max_bytes=MAX_SOURCE)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf.py:96](../../../workbench/elf.py#L96)

## `workbench.elf_dwarf_metadata.load_document`

```python
workbench.elf_dwarf_metadata.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_metadata.py:68](../../../workbench/elf_dwarf_metadata.py#L68)

## `workbench.elf_reconstructed_dwarf.load_document`

```python
workbench.elf_reconstructed_dwarf.load_document(path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_reconstructed_dwarf.py:99](../../../workbench/elf_reconstructed_dwarf.py#L99)

## `workbench.elf_recovered_symbols.load_document`

```python
workbench.elf_recovered_symbols.load_document(path, *, reconstructed=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_capacity.py:19](../../../workbench/elf_capacity.py#L19)

Implementation: `workbench.elf_capacity.load`.

## `workbench.elf_dwarf_metadata.preflight`

```python
workbench.elf_dwarf_metadata.preflight(document, source_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_metadata.py:104](../../../workbench/elf_dwarf_metadata.py#L104)

## `workbench.elf_reconstructed_dwarf.preflight`

```python
workbench.elf_reconstructed_dwarf.preflight(document, source_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_reconstructed_dwarf.py:534](../../../workbench/elf_reconstructed_dwarf.py#L534)

## `workbench.elf_recovered_symbols.preflight`

```python
workbench.elf_recovered_symbols.preflight(document, source_path)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_recovered_symbols.py:137](../../../workbench/elf_recovered_symbols.py#L137)

## `ctx.elf.preflight_dwarf_metadata`

```python
ctx.elf.preflight_dwarf_metadata(metadata_name, elf_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:170](../../../workbench/context.py#L170)

## `ctx.elf.preflight_reconstructed_dwarf`

```python
ctx.elf.preflight_reconstructed_dwarf(metadata_name, elf_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:181](../../../workbench/context.py#L181)

## `ctx.elf.preflight_recovered_symbols`

```python
ctx.elf.preflight_recovered_symbols(metadata_name, elf_name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:176](../../../workbench/context.py#L176)

## `workbench.elf_dwarf_catalog.project`

```python
workbench.elf_dwarf_catalog.project(graph)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_catalog.py:30](../../../workbench/elf_dwarf_catalog.py#L30)

## `workbench.elf_dwarf_program_catalog.project`

```python
workbench.elf_dwarf_program_catalog.project(graph)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_program_catalog.py:13](../../../workbench/elf_dwarf_program_catalog.py#L13)

## `workbench.elf_dwarf_reader.read`

```python
workbench.elf_dwarf_reader.read(path, *, expected_sha256=None, max_dies=MAX_DIES)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_reader.py:187](../../../workbench/elf_dwarf_reader.py#L187)

## `workbench.elf_dwarf_catalog.read_catalog`

```python
workbench.elf_dwarf_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_catalog.py:236](../../../workbench/elf_dwarf_catalog.py#L236)

## `workbench.elf_dwarf_program_catalog.read_catalog`

```python
workbench.elf_dwarf_program_catalog.read_catalog(path, *, expected_sha256=None, max_dies=1000000)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_dwarf_program_catalog.py:160](../../../workbench/elf_dwarf_program_catalog.py#L160)

## `ctx.elf.read_dwarf_graph`

```python
ctx.elf.read_dwarf_graph(name, *, expected_sha256=None, max_dies=1000000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:155](../../../workbench/context.py#L155)

## `ctx.elf.read_dwarf_program_catalog`

```python
ctx.elf.read_dwarf_program_catalog(name, *, expected_sha256=None, max_dies=1000000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:165](../../../workbench/context.py#L165)

## `ctx.elf.read_dwarf_type_catalog`

```python
ctx.elf.read_dwarf_type_catalog(name, *, expected_sha256=None, max_dies=1000000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:160](../../../workbench/context.py#L160)

## `workbench.elf_recovered_symbols.source_identity`

```python
workbench.elf_recovered_symbols.source_identity(inv)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/elf_recovered_symbols.py:31](../../../workbench/elf_recovered_symbols.py#L31)

## `workbench.elf.ElfInventory.summary`

```python
workbench.elf.ElfInventory.summary()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/elf.py:52](../../../workbench/elf.py#L52)
