# Journal API behavior

The [journal and validation example](../../examples/api_reference_journal_validation.py) sets up disposable output journals and synthetic candidate PDBs. Internal record checks are distinct from independent native-format acceptance; no API in this chapter authorizes seed promotion.

## `workbench.journal.Journal.close`

workbench.journal.Journal.closeFinish or discard the current journal transaction and close its connection.

**Signature:** `workbench.journal.Journal.close(commit=True)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:90](../../workbench/journal.py#L90)

**Inputs:** commit: true flushes then commits; false clears buffers and rolls back.

**Returns:** None; repeated close is a no-op.

**Errors and limitations:** SQLite errors can propagate; previously committed schema/data are not undone. A failed VACUUM after commit does not undo that commit.

**Side effects:** Closes connection even on failure; optional VACUUM on commit.

**Example:**

```python
j = Journal(root / "rollback.sqlite", source_sha256=pin, vacuum=False)
j.record("type", "A", "PROPOSED")
j.flush()
j.close(commit=False)
j.close()
assert count_rows(root / "rollback.sqlite", "entities") == 0
```

## `workbench.journal.Journal.counts`

workbench.journal.Journal.countsFlush buffered rows and count stored entities grouped by status.

**Signature:** `workbench.journal.Journal.counts()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:86](../../workbench/journal.py#L86)

**Inputs:** No arguments.

**Returns:** Dictionary of status to row count across all source identities in this database.

**Errors and limitations:** Closed journal rejects; counts are not the examined/saved call counters, and do not certify evidence.

**Side effects:** Flushes pending rows into current transaction without committing.

**Example:**

```python
with Journal(root / "counts.sqlite", source_sha256=pin, vacuum=False) as j:
    j.record("type", "A", "PROPOSED")
    j.record("type", "A", "HELD")
    assert j.counts() == {"HELD": 1}
    assert j.examined == j.saved == 2
```

## `workbench.journal.Journal.dependency`

workbench.journal.Journal.dependencyRecord an owner-to-dependency relationship for a source identity.

**Signature:** `workbench.journal.Journal.dependency(kind, identifier, dependency_kind, dependency_id, requirement='complete')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:80](../../workbench/journal.py#L80)

**Inputs:** kind, identifier, dependency_kind, dependency_id: converted to strings; requirement defaults to complete.

**Returns:** True when queued; false in sparse mode if owner has not been tracked in this session.

**Errors and limitations:** Does not check target existence, requirement vocabulary or graph completion. No foreign-key relationship is declared between the tables.

**Side effects:** Queues or flushes an upsert; latest requirement replaces the matching key.

**Example:**

```python
with Journal(root / "deps.sqlite", source_sha256=pin, mode="sparse", vacuum=False) as j:
    assert not j.dependency("type", "A", "type", "B")
    j.record("type", "A", "REVIEW_READY")
    assert j.dependency("type", "A", "type", "B")
assert count_rows(root / "deps.sqlite", "dependencies") == 1
```

## `workbench.journal.Journal.evidence`

workbench.journal.Journal.evidenceAttach a caller-described evidence reference and optional JSON details.

**Signature:** `workbench.journal.Journal.evidence(kind, identifier, evidence_kind, evidence_ref, details=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:74](../../workbench/journal.py#L74)

**Inputs:** kind, identifier, evidence_kind, evidence_ref: identity fields; details: JSON-serializable object, defaults to empty mapping.

**Returns:** True when queued; false for untracked owner in sparse mode.

**Errors and limitations:** Does not open, authenticate or validate evidence references. Repeated key updates details.

**Side effects:** Buffers evidence row, optionally flushes; commit is separate.

**Example:**

```python
with Journal(root / "evidence.sqlite", source_sha256=pin, mode="sparse", vacuum=False) as j:
    assert not j.evidence("type", "A", "fixture", "local")
    j.record("type", "A", "REVIEW_READY")
    assert j.evidence("type", "A", "fixture", "local", {"size": 4})
assert count_rows(root / "evidence.sqlite", "evidence") == 1
```

## `workbench.journal.Journal.flush`

workbench.journal.Journal.flushExecute buffered entity, evidence and dependency writes.

**Signature:** `workbench.journal.Journal.flush()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:54](../../workbench/journal.py#L54)

**Inputs:** No arguments.

**Returns:** None.

**Errors and limitations:** Closed journal rejects; SQL errors propagate. Not an atomic commit or external validation.

**Side effects:** Executes pending batches in table order, clearing successful buffers; changes remain in the current transaction.

**Example:**

```python
with Journal(root / "flush.sqlite", source_sha256=pin, vacuum=False) as j:
    j.record("type", "A", "PROPOSED")
    assert j.flush() is None
    assert j.connection.execute("SELECT COUNT(*) FROM entities").fetchone()[0] == 1
    assert count_rows(j.path, "entities") == 0
assert count_rows(j.path, "entities") == 1
reject(j.flush)
```

## `workbench.journal.Journal`

workbench.journal.JournalOpen a buffered output-only SQLite research journal.

**Signature:** `workbench.journal.Journal(path, *, source_sha256, read_only=False, mode='full', include_statuses=('REVIEW_READY', 'VERIFIED_STATIC'), batch_size=2000, vacuum=True)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:21](../../workbench/journal.py#L21)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** path: output SQLite path; source_sha256: caller-supplied identity; mode: full or sparse; include_statuses: sparse admission set; batch_size: positive int; vacuum: compact on commit.

**Returns:** Journal context manager; counters examined and saved track record calls, not distinct stored entities.

**Errors and limitations:** Rejects read-only mode, invalid mode, status set or batch size. Existing output may be opened and updated; source hash is not independently checked. No automatic certification.

**Side effects:** Creates directories, database and schema; commits schema creation. Context exit commits on success and rolls back pending transaction on exception.

**Example:**

```python
with Journal(root / "constructor.sqlite", source_sha256=pin, mode="sparse", vacuum=False) as j:
    assert j.record("type", "A", "VERIFIED_STATIC")
    assert not j.record("type", "B", "HELD")
reject(lambda: Journal(root / "bad.sqlite", source_sha256=pin, read_only=True))
```

## `ctx.journal.open`

ctx.journal.openOpen an output journal in the task output directory.

**Signature:** `ctx.journal.open(name='research/journal.sqlite', **kwargs)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1086](../../workbench/context.py#L1086)

**Inputs:** name: relative output path; kwargs forwarded to Journal except source_sha256, which is supplied by the context archive identity.

**Returns:** Journal bound to the input archive identity, not to one member hash.

**Errors and limitations:** Same constraints as Journal; avoid duplicate source_sha256 keyword. Not a reader for an input database.

**Side effects:** Creates/updates output journal; close it or use a context manager before packaging.

**Example:**

```python
with ctx.journal.open("research/task.sqlite", vacuum=False) as j:
    assert j.source_sha256 == ctx._archive_hash()
    assert j.record("type", "A", "REVIEW_READY")
```

## `workbench.journal.Journal.record`

workbench.journal.Journal.recordQueue an entity status and its supporting reason/signature data.

**Signature:** `workbench.journal.Journal.record(kind, identifier, status, *, reasons=(), signature=None, force=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/journal.py:62](../../workbench/journal.py#L62)

**Inputs:** kind, identifier; status from declared status set except CERTIFIED; reasons iterable of sortable hashable values; signature JSON-serializable; force bypasses sparse filter only.

**Returns:** True when saved to buffer; false when filtered. Upserts by kind, identifier and source_sha256.

**Errors and limitations:** Unknown status and CERTIFIED reject even with force. Sparse filtered updates do not erase an older tracked row; tracked keys are session-local. No evidence assessment is performed.

**Side effects:** Updates call counters, tracked set and buffers; may flush at batch limit.

**Example:**

```python
with Journal(root / "record.sqlite", source_sha256=pin, mode="sparse", batch_size=1, vacuum=False) as j:
    assert not j.record("type", "A", "PROPOSED")
    assert j.record("type", "A", "HELD", force=True, reasons=["layout", "layout"])
    reject(lambda: j.record("type", "A", "CERTIFIED", force=True))
    assert j.counts() == {"HELD": 1}
```
