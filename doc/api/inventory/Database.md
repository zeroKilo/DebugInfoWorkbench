# Database — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.research.DependencyIndex.add`

```python
workbench.research.DependencyIndex.add(dep)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:78](../../../workbench/research.py#L78)

## `workbench.research.DependencyIndex.affected`

```python
workbench.research.DependencyIndex.affected(changed)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:98](../../../workbench/research.py#L98)

## `workbench.database.Database.assert_schema`

```python
workbench.database.Database.assert_schema(*, required_tables=(), user_version=None, integrity=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:71](../../../workbench/database.py#L71)

## `workbench.research.DependencyIndex.blockers`

```python
workbench.research.DependencyIndex.blockers(owner, complete)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:106](../../../workbench/research.py#L106)

## `workbench.database.Database.cached_query`

```python
workbench.database.Database.cached_query(sql, parameters=(), namespace='sqlite-query')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:80](../../../workbench/database.py#L80)

## `workbench.database.Database.catalog`

```python
workbench.database.Database.catalog(table, key, *, status=None, provenance=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:91](../../../workbench/database.py#L91)

## `workbench.research.Catalog`

```python
workbench.research.Catalog(db, table, key, *, status=None, provenance=None)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/research.py:10](../../../workbench/research.py#L10)

Constructor: explicit.

## `workbench.database.Database.close`

```python
workbench.database.Database.close()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:31](../../../workbench/database.py#L31)

## `workbench.database.Database.columns`

```python
workbench.database.Database.columns(table)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:58](../../../workbench/database.py#L58)

## `workbench.research.Catalog.counts`

```python
workbench.research.Catalog.counts()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:46](../../../workbench/research.py#L46)

## `workbench.database.Database`

```python
workbench.database.Database(path, read_only=True, cache=None, source_hash=None)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/database.py:15](../../../workbench/database.py#L15)

Constructor: explicit.

## `workbench.research.Dependency`

```python
workbench.research.Dependency
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/research.py:61](../../../workbench/research.py#L61)

Constructor: dataclass fields.

Declared fields: `owner: str`, `target: str`, `relationship: str`, `verified: bool`, `source: str`.

## `workbench.database.Database.dependency_graph`

```python
workbench.database.Database.dependency_graph(table, owner_column, dependency_column, where='', parameters=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:103](../../../workbench/database.py#L103)

## `workbench.research.DependencyIndex`

```python
workbench.research.DependencyIndex(dependencies=(), *, require_complete=('by_value', 'base', 'array_element'))
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/research.py:68](../../../workbench/research.py#L68)

Constructor: explicit.

## `workbench.research.DependencyIndex.eligible_by_dependencies`

```python
workbench.research.DependencyIndex.eligible_by_dependencies(complete, *, owners=None, holds=None, include_held=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:115](../../../workbench/research.py#L115)

## `workbench.research.DependencyIndex.from_database`

```python
workbench.research.DependencyIndex.from_database(db, table, owner, target, *, relationship=None, verified=None, source=None, require_complete=('by_value', 'base', 'array_element'))
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:86](../../../workbench/research.py#L86)

## `workbench.research.Catalog.get`

```python
workbench.research.Catalog.get(key)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:28](../../../workbench/research.py#L28)

## `workbench.database.Database.indexes`

```python
workbench.database.Database.indexes(table)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:61](../../../workbench/database.py#L61)

## `workbench.research.Catalog.iter`

```python
workbench.research.Catalog.iter(*, status=None, limit=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:34](../../../workbench/research.py#L34)

## `workbench.database.Database.iter_rows`

```python
workbench.database.Database.iter_rows(sql, parameters=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:37](../../../workbench/database.py#L37)

## `workbench.database.Database.manifest_query`

```python
workbench.database.Database.manifest_query(manifest, query_name, parameters=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:96](../../../workbench/database.py#L96)

## `ctx.db.open`

```python
ctx.db.open(name, read_only=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1218](../../../workbench/context.py#L1218)

## `workbench.database.open`

```python
workbench.database.open(path, read_only=True, cache=None, source_hash=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/database.py:118](../../../workbench/database.py#L118)

## `workbench.database.Database.query`

```python
workbench.database.Database.query(sql, parameters=())
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:45](../../../workbench/database.py#L45)

## `workbench.database.Database.quick_check`

```python
workbench.database.Database.quick_check()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:69](../../../workbench/database.py#L69)

## `workbench.research.DependencyIndex.reevaluate`

```python
workbench.research.DependencyIndex.reevaluate(changed, previous_complete, proposed_complete=(), *, holds=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:136](../../../workbench/research.py#L136)

## `workbench.research.Catalog.related`

```python
workbench.research.Catalog.related(table, foreign_key, key, *, order_by=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/research.py:51](../../../workbench/research.py#L51)

## `workbench.database.Database.scalar`

```python
workbench.database.Database.scalar(sql, parameters=(), default=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:47](../../../workbench/database.py#L47)

## `workbench.database.Database.schema`

```python
workbench.database.Database.schema()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:64](../../../workbench/database.py#L64)

## `workbench.database.Database.tables`

```python
workbench.database.Database.tables(include_internal=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:54](../../../workbench/database.py#L54)

## `workbench.database.Database.user_version`

```python
workbench.database.Database.user_version()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/database.py:67](../../../workbench/database.py#L67)
