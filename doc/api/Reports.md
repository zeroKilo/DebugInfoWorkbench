# Reports — API reference

[API categories](INDEX.md) · [Runnable examples](../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

## `ctx.report.markdown`

ctx.report.markdownRender task metrics, notes and input identifiers as Markdown. Normally called by runner.

**Signature:** `ctx.report.markdown(status, inputs)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:104](../../workbench/context.py#L104)

**Inputs:** status: string; inputs: mapping of string names to string values.

**Returns:** str with trailing newline.

**Errors and limitations:** Nonstring inputs may fail concatenation; unsortable keys can fail.

**Side effects:** Read-only rendering; does not emit a file.

**Example:**

```python
ctx.report.markdown("success", {"input": "fixture"})
```


## `ctx.report.metric`

ctx.report.metricRecord one compact scalar measurement for the runner report.

**Signature:** `ctx.report.metric(name, value)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:98](../../workbench/context.py#L98)

**Inputs:** name: metric key (prefer str); value: str/int/float/bool/None. Use finite numbers for JSON serialization.

**Returns:** None.

**Errors and limitations:** WorkbenchError for nonscalar values; repeated name replaces prior value.

**Side effects:** Updates report.metrics; no file written immediately.

**Example:**

```python
ctx.report.metric("records", 2)
```


## `ctx.report.note`

ctx.report.noteAdd a human-readable report note.

**Signature:** `ctx.report.note(msg)`

**Kind:** method · **Scope:** `reference-scope` · **Implementation:** [workbench/context.py:102](../../workbench/context.py#L102)

**Inputs:** msg: converted with str().

**Returns:** None.

**Errors and limitations:** Conversion errors propagate; notes are not escaped as Markdown.

**Side effects:** Appends to report.notes.

**Example:**

```python
ctx.report.note("Inspection complete")
```
