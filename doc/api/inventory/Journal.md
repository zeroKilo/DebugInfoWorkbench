# Journal — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.journal.Journal.close`

```python
workbench.journal.Journal.close(commit=True)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:90](../../../workbench/journal.py#L90)

## `workbench.journal.Journal.counts`

```python
workbench.journal.Journal.counts()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:86](../../../workbench/journal.py#L86)

## `workbench.journal.Journal.dependency`

```python
workbench.journal.Journal.dependency(kind, identifier, dependency_kind, dependency_id, requirement='complete')
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:80](../../../workbench/journal.py#L80)

## `workbench.journal.Journal.evidence`

```python
workbench.journal.Journal.evidence(kind, identifier, evidence_kind, evidence_ref, details=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:74](../../../workbench/journal.py#L74)

## `workbench.journal.Journal.flush`

```python
workbench.journal.Journal.flush()
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:54](../../../workbench/journal.py#L54)

## `workbench.journal.Journal`

```python
workbench.journal.Journal(path, *, source_sha256, read_only=False, mode='full', include_statuses=('REVIEW_READY', 'VERIFIED_STATIC'), batch_size=2000, vacuum=True)
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/journal.py:21](../../../workbench/journal.py#L21)

Constructor: explicit.

## `ctx.journal.open`

```python
ctx.journal.open(name='research/journal.sqlite', **kwargs)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1226](../../../workbench/context.py#L1226)

## `workbench.journal.Journal.record`

```python
workbench.journal.Journal.record(kind, identifier, status, *, reasons=(), signature=None, force=False)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/journal.py:62](../../../workbench/journal.py#L62)
