# PE — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `ctx.pe.audit_allowed_changes`

```python
ctx.pe.audit_allowed_changes(original_name, candidate_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1203](../../../workbench/context.py#L1203)

## `workbench.pe.audit_allowed_changes`

```python
workbench.pe.audit_allowed_changes(original, candidate, **options)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pe.py:258](../../../workbench/pe.py#L258)

## `workbench.pe.PE.audit_exception_directory`

```python
workbench.pe.PE.audit_exception_directory(*, limit=1000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:189](../../../workbench/pe.py#L189)

## `ctx.pe.audit_reserved_ranges`

```python
ctx.pe.audit_reserved_ranges(source_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1209](../../../workbench/context.py#L1209)

## `workbench.pe.audit_reserved_ranges`

```python
workbench.pe.audit_reserved_ranges(source, **options)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pe.py:263](../../../workbench/pe.py#L263)

## `ctx.pe.compare_images`

```python
ctx.pe.compare_images(left_name, right_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1198](../../../workbench/context.py#L1198)

## `workbench.pe.compare_images`

```python
workbench.pe.compare_images(left, right, *, start_rva=0, size=None, view='mapped', normalize_relocations=False, max_regions=1000, chunk_size=65536, max_relocation_blocks=100000, max_relocation_entries=250000)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:269](../../../workbench/pe_image.py#L269)

Implementation: `workbench.pe_image.compare_images`.

## `workbench.pe.PE.directory_inventory`

```python
workbench.pe.PE.directory_inventory()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:150](../../../workbench/pe_image.py#L150)

Implementation: `workbench.pe_image.PEImageMixin.directory_inventory`.

## `workbench.pe.PE.exception_table_location`

```python
workbench.pe.PE.exception_table_location()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:122](../../../workbench/pe.py#L122)

## `workbench.pe_target_profile.for_pe`

```python
workbench.pe_target_profile.for_pe(pe, *, allow_x86=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/pe_target_profile.py:43](../../../workbench/pe_target_profile.py#L43)

## `workbench.pe.PE.iter_base_relocations`

```python
workbench.pe.PE.iter_base_relocations(*, max_blocks=100000, max_entries=250000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:178](../../../workbench/pe_image.py#L178)

Implementation: `workbench.pe_image.PEImageMixin.iter_base_relocations`.

## `workbench.pe.PE.iter_exception_records`

```python
workbench.pe.PE.iter_exception_records()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:154](../../../workbench/pe.py#L154)

## `workbench.pe.PE.iter_imports`

```python
workbench.pe.PE.iter_imports(*, max_descriptors=4096, max_thunks=200000)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:230](../../../workbench/pe_image.py#L230)

Implementation: `workbench.pe_image.PEImageMixin.iter_imports`.

## `workbench.pe.PE.iter_rva_runs`

```python
workbench.pe.PE.iter_rva_runs(rva, size, *, view='mapped')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:93](../../../workbench/pe_image.py#L93)

Implementation: `workbench.pe_image.PEImageMixin.iter_rva_runs`.

## `ctx.pe.open`

```python
ctx.pe.open(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1189](../../../workbench/context.py#L1189)

## `workbench.pe.PE`

```python
workbench.pe.PE(path)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/pe.py:7](../../../workbench/pe.py#L7)

Constructor: explicit.

## `workbench.pe_target_profile.PETargetProfile`

```python
workbench.pe_target_profile.PETargetProfile
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/pe_target_profile.py:13](../../../workbench/pe_target_profile.py#L13)

Constructor: dataclass fields.

Declared fields: `name: str`, `machine: int`, `pe_kind: str`, `pointer_size: int`, `cv_near_pointer_kind: int`, `cv_compiler_cpu: int`, `cv_calling_conventions: tuple[int, ...]`.

## `workbench.pe.PE.read_rva`

```python
workbench.pe.PE.read_rva(rva, size, *, view='mapped', max_read=16 << 20)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe_image.py:109](../../../workbench/pe_image.py#L109)

Implementation: `workbench.pe_image.PEImageMixin.read_rva`.

## `workbench.pe.PE.runtime_function_at`

```python
workbench.pe.PE.runtime_function_at(rva, *, exact_start=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:211](../../../workbench/pe.py#L211)

## `workbench.pe.PE.runtime_functions`

```python
workbench.pe.PE.runtime_functions()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:77](../../../workbench/pe.py#L77)

## `workbench.pe.PE.rva_to_offset`

```python
workbench.pe.PE.rva_to_offset(rva)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:67](../../../workbench/pe.py#L67)

## `workbench.pe.PE.sections_by_name`

```python
workbench.pe.PE.sections_by_name(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:75](../../../workbench/pe.py#L75)

## `workbench.pe.PE.unwind_chain`

```python
workbench.pe.PE.unwind_chain(begin_rva, *, max_depth=16)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:222](../../../workbench/pe.py#L222)

## `workbench.pe.PE.va_to_rva`

```python
workbench.pe.PE.va_to_rva(va)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/pe.py:73](../../../workbench/pe.py#L73)

## `workbench.aslr.validate`

```python
workbench.aslr.validate(pe_path, pdb_path, *, load_bases, expected_rvas=None, max_records=1000000, max_symbol_bytes=128 * 1024 * 1024, expected_pe_sha256=None, expected_pdb_sha256=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/aslr.py:178](../../../workbench/aslr.py#L178)

## `ctx.pe.validate_aslr_addresses`

```python
ctx.pe.validate_aslr_addresses(pe_name, pdb_name, **options)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1193](../../../workbench/context.py#L1193)
