# Files — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.archive.Archive`

```python
workbench.archive.Archive(path, verify=True, max_files=MAX_FILES, max_uncompressed=MAX_UNCOMPRESSED)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/archive.py:57](../../../workbench/archive.py#L57)

Constructor: explicit.

## `workbench.archive.bundle`

```python
workbench.archive.bundle(output, paths)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/archive.py:156](../../../workbench/archive.py#L156)

## `workbench.archive.Archive.close`

```python
workbench.archive.Archive.close()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:150](../../../workbench/archive.py#L150)

## `ctx.files.exists`

```python
ctx.files.exists(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:17](../../../workbench/context.py#L17)

## `ctx.files.extract`

```python
ctx.files.extract(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:36](../../../workbench/context.py#L36)

## `workbench.archive.Archive.extract_one`

```python
workbench.archive.Archive.extract_one(name, directory)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:96](../../../workbench/archive.py#L96)

## `workbench.archive.Archive.has`

```python
workbench.archive.Archive.has(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:86](../../../workbench/archive.py#L86)

## `ctx.files.json`

```python
ctx.files.json(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:25](../../../workbench/context.py#L25)

## `ctx.files.list`

```python
ctx.files.list()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:15](../../../workbench/context.py#L15)

## `workbench.archive.Archive.names`

```python
workbench.archive.Archive.names()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:84](../../../workbench/archive.py#L84)

## `ctx.files.ndjson`

```python
ctx.files.ndjson(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:27](../../../workbench/context.py#L27)

## `ctx.files.nested`

```python
ctx.files.nested(name, verify=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:38](../../../workbench/context.py#L38)

## `ctx.files.open`

```python
ctx.files.open(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:19](../../../workbench/context.py#L19)

## `workbench.archive.Archive.open`

```python
workbench.archive.Archive.open(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:88](../../../workbench/archive.py#L88)

## `ctx.files.read`

```python
ctx.files.read(name, max_bytes=64 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:21](../../../workbench/context.py#L21)

## `workbench.archive.Archive.read`

```python
workbench.archive.Archive.read(name, max_bytes=64 * 1024 * 1024)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:92](../../../workbench/archive.py#L92)

## `workbench.archive.safe_name`

```python
workbench.archive.safe_name(name)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/archive.py:17](../../../workbench/archive.py#L17)

## `ctx.files.text`

```python
ctx.files.text(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:23](../../../workbench/context.py#L23)

## `ctx.files.tsv`

```python
ctx.files.tsv(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:32](../../../workbench/context.py#L32)

## `workbench.archive.Archive.verify`

```python
workbench.archive.Archive.verify()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/archive.py:106](../../../workbench/archive.py#L106)

## `workbench.archive.write_zip`

```python
workbench.archive.write_zip(path, data)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/archive.py:39](../../../workbench/archive.py#L39)
