# Database and research persistence API behavior

Read-only SQLite access and in-memory evidence-aware dependency indexing. The [database example](../../examples/api_reference_database.py) creates a disposable synthetic catalog using Python sqlite3 (database creation is not a Workbench API), then opens it read-only and tests every fragment. Query strings and evidence declarations are trusted caller inputs. Neither cache reuse nor dependency eligibility establishes original ABI or native-format certification.

## `workbench.research.DependencyIndex.add`

workbench.research.DependencyIndex.addInsert a dependency record into the mutable index.

**Signature:** `workbench.research.DependencyIndex.add(dep)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:78](../../workbench/research.py#L78)

**Inputs:** dep: Dependency instance.

**Returns:** None.

**Errors and limitations:** Wrong record type rejects; duplicate records are not removed from forward lists. Caller-supplied evidence is not checked.

**Side effects:** Mutates forward and reverse indexes.

**Example:**

```python
r = DependencyIndex()
assert r.add(Dependency("A", "B")) is None
assert r.affected({"B"}) == {"A", "B"}
reject(lambda: r.add({}))
```

## `workbench.research.DependencyIndex.affected`

workbench.research.DependencyIndex.affectedCompute changed IDs plus all transitively dependent owners.

**Signature:** `workbench.research.DependencyIndex.affected(changed)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:98](../../workbench/research.py#L98)

**Inputs:** changed: iterable of target IDs.

**Returns:** Set of changed and reverse-reachable IDs, cycle-safe; includes unknown seeds.

**Errors and limitations:** Uses all relationship types and verification states for impact, not just blocking edges.

**Side effects:** Read-only in-memory traversal.

**Example:**

```python
assert index.affected({"Leaf"}) == {"Leaf", "Mid", "Root", "Held"}
assert index.affected({"Ptr"}) == {"Ptr", "Root"}
```

## `workbench.database.Database.assert_schema`

workbench.database.Database.assert_schemaCheck required table presence, optional schema version and quick integrity result.

**Signature:** `workbench.database.Database.assert_schema(*, required_tables=(), user_version=None, integrity=True)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:71](../../workbench/database.py#L71)

**Inputs:** required_tables: iterable of names; user_version: expected int or None; integrity: whether to require quick_check()=="ok".

**Returns:** True when checks pass.

**Errors and limitations:** WorkbenchError on failed quick check, wrong version or missing table. Does not verify columns, constraints, content, application schema or full integrity.

**Side effects:** Read-only.

**Example:**

```python
assert db.assert_schema(required_tables=("types", "deps"), user_version=3)
reject(lambda: db.assert_schema(user_version=4))
```

## `workbench.research.DependencyIndex.blockers`

workbench.research.DependencyIndex.blockersFind direct required dependencies that are unverified or incomplete.

**Signature:** `workbench.research.DependencyIndex.blockers(owner, complete)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:106](../../workbench/research.py#L106)

**Inputs:** owner: ID; complete: iterable/set of complete IDs.

**Returns:** Sorted list of dictionaries with target, reason, relationship and source. Unverified takes precedence over incomplete.

**Errors and limitations:** Nonrequired relations ignored, unknown owner yields no blockers. Direct only, not transitive closure or semantic approval.

**Side effects:** Read-only.

**Example:**

```python
assert index.blockers("Held", {"Leaf"})[0]["reason"] == "UNVERIFIED_DEPENDENCY"
assert index.blockers("Root", {"Leaf"})[0]["target"] == "Mid"
```

## `workbench.database.Database.cached_query`

workbench.database.Database.cached_queryCache a small deterministic query result in the configured JSON cache.

**Signature:** `workbench.database.Database.cached_query(sql, parameters=(), namespace='sqlite-query')`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:80](../../workbench/database.py#L80)

**Inputs:** sql and parameters as query; namespace: cache namespace. Requires cache and nonempty source_hash to cache. Key includes supplied source hash, SQL and parameters.

**Returns:** List of row dicts on miss; decoded cached result on hit. Falls back to query when cache/pin absent.

**Errors and limitations:** SQL/cache errors propagate; values must be JSON serializable for cache. Source hash is caller-supplied (or archive-pinned via ctx.db); no freshness or determinism audit. Do not cache nondeterministic queries or large/BLOB results.

**Side effects:** May write cache JSON, not SQLite.

**Example:**

```python
assert cached.cached_query("SELECT id FROM types WHERE status=? ORDER BY id", ("complete",)) == [{"id": "Leaf"}]
assert cached.cached_query("SELECT id FROM types WHERE status=? ORDER BY id", ("complete",)) == [{"id": "Leaf"}]
```

## `workbench.database.Database.catalog`

workbench.database.Database.catalogConstruct a schema-configured read-only research catalog.

**Signature:** `workbench.database.Database.catalog(table, key, *, status=None, provenance=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:91](../../workbench/database.py#L91)

**Inputs:** table: existing table; key: key column; optional status and provenance column names.

**Returns:** Catalog with validated configured column names.

**Errors and limitations:** Rejects missing table or columns. No uniqueness check until get; provenance field is only configured, not semantically verified.

**Side effects:** Reads schema only.

**Example:**

```python
r = db.catalog("types", "id", status="status", provenance="source")
assert r.get("Leaf")["status"] == "complete"
```

## `workbench.research.Catalog`

workbench.research.CatalogConfigure key/status/provenance column mapping over one arbitrary research table.

**Signature:** `workbench.research.Catalog(db, table, key, *, status=None, provenance=None)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:10](../../workbench/research.py#L10)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** db: open Database; table, key; optional status and provenance column names.

**Returns:** Catalog object exposing schema fields, get, iter, counts, related.

**Errors and limitations:** Rejects missing table/configured fields; does not assert key uniqueness globally or validate provenance content.

**Side effects:** Reads table metadata; no ownership of db handle.

**Example:**

```python
r = Catalog(db, "types", "id", status="status", provenance="source")
assert r.fields == {"id", "status", "source"}
```

## `workbench.database.Database.close`

workbench.database.Database.closeClose the SQLite connection.

**Signature:** `workbench.database.Database.close()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:31](../../workbench/database.py#L31)

**Inputs:** No arguments.

**Returns:** None.

**Errors and limitations:** Subsequent SQL queries fail; does not commit writes (read-only connection).

**Side effects:** Releases connection.

**Example:**

```python
r = Database(source)
assert r.close() is None
reject(lambda: r.query("SELECT 1"))
```

## `workbench.database.Database.columns`

workbench.database.Database.columnsRead SQLite PRAGMA table_info for a table.

**Signature:** `workbench.database.Database.columns(table)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:58](../../workbench/database.py#L58)

**Inputs:** table: restricted SQL identifier (letters/underscore then letters/digits/underscore).

**Returns:** List of dicts including cid, name, type, notnull, dflt_value, pk.

**Errors and limitations:** Invalid identifier rejects. Unknown table can return empty list; does not list all hidden/generated columns.

**Side effects:** Read-only.

**Example:**

```python
assert [r["name"] for r in db.columns("types")] == ["id", "status", "source"]
reject(lambda: db.columns("types; DROP TABLE types"))
```

## `workbench.research.Catalog.counts`

workbench.research.Catalog.countsCount rows by configured status, or count all rows if no status column configured.

**Signature:** `workbench.research.Catalog.counts()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:46](../../workbench/research.py#L46)

**Inputs:** No arguments.

**Returns:** Dict mapping stringified status values to counts, or {total: count}.

**Errors and limitations:** Stringification can collapse distinct SQLite values with identical string forms; counts are not certification metrics.

**Side effects:** Read-only.

**Example:**

```python
assert catalog.counts() == {"complete": 1, "pending": 4}
assert Catalog(db, "types", "id").counts() == {"total": 5}
```

## `workbench.database.Database`

workbench.database.DatabaseRead-only SQLite connection wrapper, including schema inspection, row streaming and optional JSON caching.

**Signature:** `workbench.database.Database(path, read_only=True, cache=None, source_hash=None)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:15](../../workbench/database.py#L15)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** path: existing SQLite file; read_only=True; cache: optional compatible get_json/put_json service; source_hash: trusted source identity string.

**Returns:** Database with sqlite3 connection, query_only enabled and dict-row helpers; supports context manager.

**Errors and limitations:** Rejects read_only=False, absent file or invalid SQLite; supplied source_hash is not independently recomputed. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Opens read-only handle; use with or close. Cache only changes on explicit cached query.

**Example:**

```python
with Database(source) as r:
    assert r.scalar("SELECT COUNT(*) FROM types") == 5
reject(lambda: Database(source, read_only=False))
```

## `workbench.research.Dependency`

workbench.research.DependencyFrozen record describing one directed owner-to-target dependency.

**Signature:** `workbench.research.Dependency (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:61](../../workbench/research.py#L61)

**Constructor:** dataclass fields.

**Declared fields:** `owner: str`, `target: str`, `relationship: str`, `verified: bool`, `source: str`.

**Constructor:** dataclass fields.

**Declared fields:** `owner: str`, `target: str`, `relationship: str`, `verified: bool`, `source: str`.

**Constructor:** dataclass fields.

**Declared fields:** `owner: str`, `target: str`, `relationship: str`, `verified: bool`, `source: str`.

**Inputs:** owner: str; target: str; relationship defaults to by_value; verified defaults True; source defaults empty string.

**Returns:** Frozen dataclass.

**Errors and limitations:** Annotations are not enforced at construction; caller must supply correct evidence and explicit verification state. Default True is not evidence verification.

**Side effects:** No IO.

**Example:**

```python
r = Dependency("Root", "Mid", "by_value", True, "synthetic")
assert r.owner == "Root" and r.target == "Mid" and r.verified
```

## `workbench.database.Database.dependency_graph`

workbench.database.Database.dependency_graphProject owner-to-target edges from explicitly named SQLite columns.

**Signature:** `workbench.database.Database.dependency_graph(table, owner_column, dependency_column, where='', parameters=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:103](../../workbench/database.py#L103)

**Inputs:** table, owner_column, dependency_column; where: optional trusted SQL WHERE clause (must begin with WHERE plus space), parameters: bound values.

**Returns:** Graph with string node IDs; NULL endpoint rows skipped; duplicate edges collapse.

**Errors and limitations:** Rejects missing columns, invalid identifiers or non-WHERE clause. No relationship/verification/provenance semantics; use DependencyIndex for evidence-aware review. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Read-only.

**Example:**

```python
r = db.dependency_graph("deps", "owner", "target", "WHERE verified=?", (1,))
assert r.dependencies("Root") == {"Mid", "Leaf", "Ptr"}
```

## `workbench.research.DependencyIndex`

workbench.research.DependencyIndexBuild an in-memory forward/reverse index of declared dependency records.

**Signature:** `workbench.research.DependencyIndex(dependencies=(), *, require_complete=('by_value', 'base', 'array_element'))`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:68](../../workbench/research.py#L68)

**Constructor:** explicit.

**Constructor:** explicit.

**Constructor:** explicit.

**Inputs:** dependencies: iterable of Dependency; require_complete: relationship labels which block completion (by_value, base, array_element by default).

**Returns:** DependencyIndex with forward lists, reverse sets and require_complete set.

**Errors and limitations:** Only accepts Dependency instances via add; no semantic verification or graph closure beyond declared edges. Pointer edges still affect reachability, but do not block by default.

**Side effects:** Allocates in-memory index; no persistence.

**Example:**

```python
r = DependencyIndex([Dependency("A", "B")])
assert r.affected({"B"}) == {"A", "B"}
```

## `workbench.research.DependencyIndex.eligible_by_dependencies`

workbench.research.DependencyIndex.eligible_by_dependenciesFind not-yet-complete owners with all required direct dependencies satisfied.

**Signature:** `workbench.research.DependencyIndex.eligible_by_dependencies(complete, *, owners=None, holds=None, include_held=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:115](../../workbench/research.py#L115)

**Inputs:** complete: IDs; owners: optional subset; holds: owner-to-iterable reason mapping; include_held=False.

**Returns:** Sorted list of rows with id, required_dependencies and status DEPENDENCIES_SATISFIED_ONLY or HELD_OTHER_GATES (with hold_reasons when included).

**Errors and limitations:** Owners without required edges excluded. No recursive auto-promotion, proof of ABI or evidence certification; use independent holds.

**Side effects:** Read-only.

**Example:**

```python
assert [r["id"] for r in index.eligible_by_dependencies({"Leaf"})] == ["Mid"]
assert index.eligible_by_dependencies({"Leaf"}, holds={"Mid": ["layout"]}) == []
assert index.eligible_by_dependencies({"Leaf"}, holds={"Mid": ["layout"]}, include_held=True)[0]["status"] == "HELD_OTHER_GATES"
```

## `workbench.research.DependencyIndex.from_database`

workbench.research.DependencyIndex.from_databaseLoad declared owner/target relations and optional evidence fields from SQLite.

**Signature:** `workbench.research.DependencyIndex.from_database(db, table, owner, target, *, relationship=None, verified=None, source=None, require_complete=('by_value', 'base', 'array_element'))`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:86](../../workbench/research.py#L86)

**Inputs:** db, table, owner, target column names; optional relationship, verified, source column names; require_complete policy.

**Returns:** DependencyIndex, rows ordered by owner/target; NULL endpoints skipped, endpoints stringified. Omitted relationship/verified/source default to by_value/True/empty.

**Errors and limitations:** Missing columns reject. verified uses Python bool(value), so supply actual integer 0/1 rather than text "0"; omitted verification assumes True. No semantic evidence checks.

**Side effects:** Reads database and builds in-memory index.

**Example:**

```python
r = DependencyIndex.from_database(db, "deps", "owner", "target", relationship="kind", verified="verified", source="source")
assert r.blockers("Held", {"Leaf"})[0]["source"] == "synthetic"
```

## `workbench.research.Catalog.get`

workbench.research.Catalog.getLook up a single catalog key.

**Signature:** `workbench.research.Catalog.get(key)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:28](../../workbench/research.py#L28)

**Inputs:** key: bound SQLite value.

**Returns:** Row dict, or None if absent.

**Errors and limitations:** Rejects if more than one matching row; SQL NULL does not match via =.

**Side effects:** Read-only.

**Example:**

```python
assert catalog.get("Mid")["source"] == "synthetic"
assert catalog.get("absent") is None
reject(lambda: Catalog(db, "duplicate_keys", "id").get("dup"))
```

## `workbench.database.Database.indexes`

workbench.database.Database.indexesRead SQLite PRAGMA index_list for a table.

**Signature:** `workbench.database.Database.indexes(table)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:61](../../workbench/database.py#L61)

**Inputs:** table: restricted identifier.

**Returns:** List of SQLite index-list dictionaries, including name and unique.

**Errors and limitations:** Invalid identifier rejects; missing table can yield empty list. Does not return index columns.

**Side effects:** Read-only.

**Example:**

```python
assert "types_status" in {r["name"] for r in db.indexes("types")}
```

## `workbench.research.Catalog.iter`

workbench.research.Catalog.iterStream catalog rows sorted by key, with optional status and limit.

**Signature:** `workbench.research.Catalog.iter(*, status=None, limit=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:34](../../workbench/research.py#L34)

**Inputs:** status: optional bound value, requires configured status column; limit: nonnegative integer (not bool) or None.

**Returns:** Generator of dictionaries ordered by key.

**Errors and limitations:** Invalid limit or unconfigured status rejected when iterated. Sorting ties are not guaranteed stable; caller must use unique key for deterministic order.

**Side effects:** Read-only.

**Example:**

```python
assert [r["id"] for r in catalog.iter(status="pending", limit=2)] == ["Held", "Mid"]
reject(lambda: list(catalog.iter(limit=-1)))
```

## `workbench.database.Database.iter_rows`

workbench.database.Database.iter_rowsStream dictionary rows from a trusted SQL statement.

**Signature:** `workbench.database.Database.iter_rows(sql, parameters=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:37](../../workbench/database.py#L37)

**Inputs:** sql: trusted read-only SQL; parameters: DB-API positional sequence or named mapping.

**Returns:** Generator yielding fresh dicts; work begins on iteration.

**Errors and limitations:** SQLite errors converted to WorkbenchError on iteration. Keep handle open while consuming; duplicate column labels are ambiguous, alias them. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Read-only; no cache.

**Example:**

```python
assert list(db.iter_rows("SELECT id FROM types WHERE status=? ORDER BY id", ("complete",))) == [{"id": "Leaf"}]
```

## `workbench.database.Database.manifest_query`

workbench.database.Database.manifest_queryResolve a named query from a caller-authenticated source manifest and run it.

**Signature:** `workbench.database.Database.manifest_query(manifest, query_name, parameters=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:96](../../workbench/database.py#L96)

**Inputs:** manifest: mapping with queries mapping query_name to nonblank SQL string; parameters: bound values.

**Returns:** List of result dictionaries.

**Errors and limitations:** Missing/blank query rejects. Manifest authentication is caller responsibility; function performs no signature verification. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Read-only.

**Example:**

```python
assert db.manifest_query(manifest, "by_status", ("complete",)) == [{"id": "Leaf"}]
reject(lambda: db.manifest_query(manifest, "unknown"))
```

## `ctx.db.open`

ctx.db.openOpen an archived research SQLite database read-only, with task cache integration.

**Signature:** `ctx.db.open(name, read_only=True)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:1078](../../workbench/context.py#L1078)

**Inputs:** name: archive member; read_only must be true.

**Returns:** Database context manager with source_hash set to the input archive member hash and cache linked to ctx.cache.

**Errors and limitations:** WorkbenchError for attempted writes, missing/invalid database or archive path. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Stages archive input; optional cached_query writes cache, not database. Close the returned handle.

**Example:**

```python
with ctx.db.open("research.sqlite") as r:
    assert r.source_hash == pin and r.user_version() == 3
reject(lambda: ctx.db.open("research.sqlite", read_only=False))
```

## `workbench.database.open`

workbench.database.openConvenience constructor for a read-only Database.

**Signature:** `workbench.database.open(path, read_only=True, cache=None, source_hash=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:118](../../workbench/database.py#L118)

**Inputs:** path, read_only=True, optional cache and source_hash as Database.

**Returns:** Database context manager.

**Errors and limitations:** Same constraints as Database; write mode not implemented.

**Side effects:** Opens connection; caller closes.

**Example:**

```python
with database_open(source, source_hash=pin) as r:
    assert r.source_hash == pin and r.quick_check() == "ok"
```

## `workbench.database.Database.query`

workbench.database.Database.queryMaterialize all result rows into a list.

**Signature:** `workbench.database.Database.query(sql, parameters=())`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:45](../../workbench/database.py#L45)

**Inputs:** sql: trusted read-only SQL; parameters: positional or named bindings.

**Returns:** List of dicts, empty when no matches.

**Errors and limitations:** SQLite errors converted to WorkbenchError; unbounded result may consume substantial RAM, prefer iter_rows for large data. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Read-only.

**Example:**

```python
assert db.query("SELECT id FROM types WHERE id=:key", {"key": "Mid"}) == [{"id": "Mid"}]
```

## `workbench.database.Database.quick_check`

workbench.database.Database.quick_checkRead the first result of SQLite PRAGMA quick_check.

**Signature:** `workbench.database.Database.quick_check()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:69](../../workbench/database.py#L69)

**Inputs:** No arguments.

**Returns:** String, normally ok for a healthy database.

**Errors and limitations:** SQLite errors propagate as WorkbenchError. Not application-specific semantic validation or a full integrity check.

**Side effects:** Read-only.

**Example:**

```python
assert db.quick_check() == "ok"
```

## `workbench.research.DependencyIndex.reevaluate`

workbench.research.DependencyIndex.reevaluateReport affected owners after combining prior and proposed complete IDs.

**Signature:** `workbench.research.DependencyIndex.reevaluate(changed, previous_complete, proposed_complete=(), *, holds=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:136](../../workbench/research.py#L136)

**Inputs:** changed: IDs; previous_complete: IDs; proposed_complete: IDs to add (not replace); holds: optional independent reasons mapping.

**Returns:** Sorted rows with id, was_complete, proposed_complete, blockers, hold_reasons, and HELD_DEPENDENCY / HELD_OTHER_GATES / ELIGIBLE_REVIEW.

**Errors and limitations:** No automatic promotion or iterative closure. Proposed completeness is the caller-supplied union, not the result of eligibility. Unknown changed IDs may appear; dependency blocks override semantic holds.

**Side effects:** Read-only.

**Example:**

```python
r = {row["id"]: row for row in index.reevaluate({"Leaf"}, {"Leaf"}, {"Mid"}, holds={"Root": ["layout"]})}
assert r["Root"]["status"] == "HELD_OTHER_GATES" and r["Mid"]["proposed_complete"]
assert r["Held"]["status"] == "HELD_DEPENDENCY"
```

## `workbench.research.Catalog.related`

workbench.research.Catalog.relatedQuery a related table using a bound relationship field and optional ordering column.

**Signature:** `workbench.research.Catalog.related(table, foreign_key, key, *, order_by=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/research.py:51](../../workbench/research.py#L51)

**Inputs:** table: existing related table; foreign_key: column; key: bound value; order_by: optional column identifier.

**Returns:** List of matching row dictionaries.

**Errors and limitations:** Missing relationship or invalid order column rejects. No join or foreign-key integrity check; without order_by result order is unspecified.

**Side effects:** Read-only.

**Example:**

```python
assert [r["target"] for r in catalog.related("deps", "owner", "Root", order_by="target")] == ["Mid", "Ptr"]
```

## `workbench.database.Database.scalar`

workbench.database.Database.scalarReturn the first column of the first matching row.

**Signature:** `workbench.database.Database.scalar(sql, parameters=(), default=None)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:47](../../workbench/database.py#L47)

**Inputs:** sql, parameters; default: fallback only if no row exists.

**Returns:** Value from row[0], or default if no row; SQL NULL remains None.

**Errors and limitations:** SQLite errors converted to WorkbenchError. Additional rows/columns are ignored. Use trusted read-only SQL with DB-API bound values; query-only SQLite is not a sandbox for arbitrary SQL.

**Side effects:** Read-only.

**Example:**

```python
assert db.scalar("SELECT id FROM types WHERE id=?", ("absent",), default="missing") == "missing"
assert db.scalar("SELECT NULL", default="missing") is None
```

## `workbench.database.Database.schema`

workbench.database.Database.schemaInspect noninternal SQLite schema records.

**Signature:** `workbench.database.Database.schema()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:64](../../workbench/database.py#L64)

**Inputs:** No arguments.

**Returns:** List of dicts with type, name, tbl_name, sql ordered by type and name.

**Errors and limitations:** Does not validate SQL definitions or return application schema identity. SQL filtering uses NOT LIKE sqlite_% as implemented.

**Side effects:** Read-only.

**Example:**

```python
assert any(r["name"] == "types" and r["type"] == "table" for r in db.schema())
```

## `workbench.database.Database.tables`

workbench.database.Database.tablesList SQLite table names.

**Signature:** `workbench.database.Database.tables(include_internal=False)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:54](../../workbench/database.py#L54)

**Inputs:** include_internal: whether to retain names beginning sqlite_.

**Returns:** Alphabetically ordered list of names. Views are not tables.

**Errors and limitations:** SQLite query errors propagate. Does not check table content or schema version.

**Side effects:** Read-only.

**Example:**

```python
assert db.tables() == ["deps", "duplicate_keys", "types"]
assert set(db.tables()) <= set(db.tables(include_internal=True))
```

## `workbench.database.Database.user_version`

workbench.database.Database.user_versionRead the application-managed SQLite user_version integer.

**Signature:** `workbench.database.Database.user_version()`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/database.py:67](../../workbench/database.py#L67)

**Inputs:** No arguments.

**Returns:** Integer.

**Errors and limitations:** Value is metadata, not proof of actual schema compatibility.

**Side effects:** Read-only.

**Example:**

```python
assert db.user_version() == 3
```
