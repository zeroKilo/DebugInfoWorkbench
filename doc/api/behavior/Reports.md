# Reports — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Reports.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

## `ctx.report.markdown`

Render task metrics, notes and input identifiers as Markdown. Normally called by runner.

**Signature:** `ctx.report.markdown(status, inputs)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L104) · [Declared signature](../inventory/Reports.md#ctxreportmarkdown)

**Inputs:** status: string; inputs: mapping of string names to string values.

**Returns:** str with trailing newline.

**Errors and limitations:** Nonstring inputs may fail concatenation; unsortable keys can fail.

**Side effects:** Read-only rendering; does not emit a file.

**Example:**

```python
ctx.report.markdown("success", {"input": "fixture"})
```

## `ctx.report.metric`

Record one compact scalar measurement for the runner report.

**Signature:** `ctx.report.metric(name, value)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L98) · [Declared signature](../inventory/Reports.md#ctxreportmetric)

**Inputs:** name: metric key (prefer str); value: str/int/float/bool/None. Use finite numbers for JSON serialization.

**Returns:** None.

**Errors and limitations:** WorkbenchError for nonscalar values; repeated name replaces prior value.

**Side effects:** Updates report.metrics; no file written immediately.

**Example:**

```python
ctx.report.metric("records", 2)
```

## `ctx.report.note`

Add a human-readable report note.

**Signature:** `ctx.report.note(msg)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L102) · [Declared signature](../inventory/Reports.md#ctxreportnote)

**Inputs:** msg: converted with str().

**Returns:** None.

**Errors and limitations:** Conversion errors propagate; notes are not escaped as Markdown.

**Side effects:** Appends to report.notes.

**Example:**

```python
ctx.report.note("Inspection complete")
```
