# CodeView — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.module_symbols.association_candidates`

```python
workbench.module_symbols.association_candidates(pdb, identity=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/module_symbols.py:178](../../../workbench/module_symbols.py#L178)

## `workbench.codeview.count_symbols`

```python
workbench.codeview.count_symbols(data, *, max_symbols=1000000, max_publics=1000000)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:144](../../../workbench/codeview.py#L144)

## `workbench.procedures.decode_modifier`

```python
workbench.procedures.decode_modifier(type_index, type_map)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/procedures.py:62](../../../workbench/procedures.py#L62)

## `workbench.procedures.decode_reference`

```python
workbench.procedures.decode_reference(type_index, type_map)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/procedures.py:79](../../../workbench/procedures.py#L79)

## `workbench.codeview.decode_type`

```python
workbench.codeview.decode_type(index, kind, payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:45](../../../workbench/codeview.py#L45)

## `workbench.procedures.decode_type`

```python
workbench.procedures.decode_type(index, type_map, *, verified_unique_forward=False, allow_static_member=False, allow_forward_static_member=False, allow_function_options=False, allow_variadic=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/procedures.py:188](../../../workbench/procedures.py#L188)

## `workbench.procedures.direct_records`

```python
workbench.procedures.direct_records(data)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/procedures.py:287](../../../workbench/procedures.py#L287)

## `workbench.procedures.DirectProcedure`

```python
workbench.procedures.DirectProcedure
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/procedures.py:36](../../../workbench/procedures.py#L36)

Constructor: dataclass fields.

Declared fields: `name: str`, `segment: int`, `offset: int`, `type_index: int`, `record_start: int`, `type_field_offset: int`, `kind: int`.

## `workbench.codeview.Member`

```python
workbench.codeview.Member
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/codeview.py:188](../../../workbench/codeview.py#L188)

Constructor: dataclass fields.

Declared fields: `kind: int`, `name: str | None`, `type_index: int | None`, `offset: int | None`, `attributes: int`, `details: dict | None`.

## `workbench.module_symbols.ModuleInfo`

```python
workbench.module_symbols.ModuleInfo
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/module_symbols.py:17](../../../workbench/module_symbols.py#L17)

Constructor: dataclass fields.

Declared fields: `index: int`, `stream: int`, `symbol_bytes: int`, `name: str`, `object_name: str`.

## `workbench.module_symbols.modules`

```python
workbench.module_symbols.modules(pdb)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/module_symbols.py:65](../../../workbench/module_symbols.py#L65)

## `workbench.codeview.numeric_leaf`

```python
workbench.codeview.numeric_leaf(data, offset)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:34](../../../workbench/codeview.py#L34)

## `workbench.codeview.parse_fieldlist`

```python
workbench.codeview.parse_fieldlist(payload, *, allow_nested=True)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:228](../../../workbench/codeview.py#L228)

## `workbench.codeview.parse_methodlist`

```python
workbench.codeview.parse_methodlist(payload)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:343](../../../workbench/codeview.py#L343)

## `workbench.codeview.parse_symbols`

```python
workbench.codeview.parse_symbols(data)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:169](../../../workbench/codeview.py#L169)

## `workbench.codeview.parse_tpi`

```python
workbench.codeview.parse_tpi(data)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/codeview.py:64](../../../workbench/codeview.py#L64)

## `workbench.module_symbols.ProcedureReference`

```python
workbench.module_symbols.ProcedureReference
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/module_symbols.py:25](../../../workbench/module_symbols.py#L25)

Constructor: dataclass fields.

Declared fields: `name: str`, `module_index: int`, `module_stream: int`, `module_offset: int`, `reference_offset: int`, `section: int`, `offset: int`, `length: int`, `type_index: int`, `type_field_offset: int`, `record_kind: int`, `record_end: int`.

## `workbench.procedures.Prototype`

```python
workbench.procedures.Prototype
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/procedures.py:21](../../../workbench/procedures.py#L21)

Constructor: dataclass fields.

Declared fields: `type_index: int`, `member: bool`, `return_type: int`, `parameters: tuple`, `call: int`, `owner_type: int | None`, `this_type: int | None`, `this_adjust: int`, `receiver_const: bool`, `owner_forward: bool`, `function_options: int`, `variadic: bool`.

## `workbench.codeview.Public`

```python
workbench.codeview.Public
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/codeview.py:20](../../../workbench/codeview.py#L20)

Constructor: dataclass fields.

Declared fields: `kind: int`, `name: str`, `segment: int`, `offset: int`, `flags: int`, `record_offset: int`.

## `workbench.codeview.Record`

```python
workbench.codeview.Record
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/codeview.py:10](../../../workbench/codeview.py#L10)

Constructor: dataclass fields.

Declared fields: `index: int`, `kind: int`, `payload: bytes`, `name: str | None`, `size: int | None`, `forward: bool`, `field_list: int | None`.

## `workbench.module_symbols.references`

```python
workbench.module_symbols.references(pdb, *, require_public=False)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/module_symbols.py:130](../../../workbench/module_symbols.py#L130)

## `workbench.procedures.ReferenceType`

```python
workbench.procedures.ReferenceType
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/procedures.py:54](../../../workbench/procedures.py#L54)

Constructor: dataclass fields.

Declared fields: `type_index: int`, `referent_type: int`, `is_const: bool`, `rvalue: bool`, `is_volatile: bool`.
