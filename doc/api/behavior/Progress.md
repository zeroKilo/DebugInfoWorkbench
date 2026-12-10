# Progress — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Progress.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

## `ctx.progress.advance`

Increase a previously declared phase counter.

**Signature:** `ctx.progress.advance(name, amount=1)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L121) · [Declared signature](../inventory/Progress.md#ctxprogressadvance)

**Inputs:** name: existing phase; amount: numeric increment, default 1. Use nonnegative increments.

**Returns:** None.

**Errors and limitations:** KeyError for unknown phase; WorkbenchError if above total, after mutation. No lower-bound guard here; do not pass negative increments.

**Side effects:** Mutates in-memory count.

**Example:**

```python
ctx.progress.advance("scan")
```

## `ctx.progress.phase`

Create or replace a named progress counter.

**Signature:** `ctx.progress.phase(name, total, completed=0)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L116) · [Declared signature](../inventory/Progress.md#ctxprogressphase)

**Inputs:** name: key; total and completed: comparable nonnegative quantities; completed <= total. Prefer integers.

**Returns:** Progress object (self), allowing chained phase calls.

**Errors and limitations:** WorkbenchError for invalid fraction; incompatible operand types can raise TypeError.

**Side effects:** Updates in-memory phase.

**Example:**

```python
ctx.progress.phase("scan", 2)
```

## `ctx.progress.snapshots`

Copy current phase counts for reports.

**Signature:** `ctx.progress.snapshots()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L125) · [Declared signature](../inventory/Progress.md#ctxprogresssnapshots)

**Inputs:** No arguments.

**Returns:** Sorted dict mapping phase names to {total, completed}; nested dictionaries copied.

**Errors and limitations:** No live progress display or scheduler.

**Side effects:** Read-only snapshot.

**Example:**

```python
ctx.progress.snapshots()
```
