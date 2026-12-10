# Output — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Output.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

For the ordinary runner workflow, see [first task](../../getting-started/FIRST_TASK.md) and [task interface](../../guides/TASK_INTERFACE.md). A member name is not a host path; use an input ZIP and separate output paths.

## `ctx.emit.add_file`

Include a previously generated file in the task results.

**Signature:** `ctx.emit.add_file(name, source)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L89) · [Declared signature](../inventory/Output.md#ctxemitadd_file)

**Inputs:** name: output member; source: existing filesystem path.

**Returns:** Path in output stage.

**Errors and limitations:** Unsafe/colliding names or IO errors. Same resolved source/destination skips copying.

**Side effects:** Registers and copies file; runner publishes registered file on success.

**Example:**

```python
ctx.emit.add_file("findings/copy.txt", source_text)
```

## `ctx.emit.bytes`

Emit binary bytes as a result file.

**Signature:** `ctx.emit.bytes(name, data)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L52) · [Declared signature](../inventory/Output.md#ctxemitbytes)

**Inputs:** name: portable member; data: bytes-like value accepted by Path.write_bytes.

**Returns:** Output Path.

**Errors and limitations:** Unsafe/colliding name, invalid data or IO errors.

**Side effects:** Registers and writes/overwrites stage file.

**Example:**

```python
ctx.emit.bytes("findings/raw.bin", b"abc")
```

## `ctx.emit.json`

Emit deterministic JSON suitable for machine-readable findings.

**Signature:** `ctx.emit.json(name, value)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L57) · [Declared signature](../inventory/Output.md#ctxemitjson)

**Inputs:** name: output member; value: JSON-serializable object; nonfinite numbers rejected.

**Returns:** Output Path.

**Errors and limitations:** Serialization, unsafe/colliding names or IO errors.

**Side effects:** Serializes, registers and writes UTF-8 JSON with sorted keys and trailing newline.

**Example:**

```python
ctx.emit.json("findings/result.json", {"count": 2})
```

## `ctx.emit.json_stream`

Serialize JSON incrementally to a temporary file before publishing to stage.

**Signature:** `ctx.emit.json_stream(name, value)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L59) · [Declared signature](../inventory/Output.md#ctxemitjson_stream)

**Inputs:** name: output member; value: JSON-serializable object. Same encoding as json; not an arbitrary generator stream.

**Returns:** Output Path.

**Errors and limitations:** Serialization/IO errors, nonfinite numbers or unsafe/colliding name. Temporary file removed on failure.

**Side effects:** Writes temp then replaces output; registers after success.

**Example:**

```python
ctx.emit.json_stream("findings/stream.json", {"count": 2})
```

## `ctx.emit.path`

Reserve output path for a writer that expects a filename.

**Signature:** `ctx.emit.path(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L43) · [Declared signature](../inventory/Output.md#ctxemitpath)

**Inputs:** name: portable member name.

**Returns:** Path; caller creates actual file.

**Errors and limitations:** Unsafe/case-colliding name; runner rejects missing declared file.

**Side effects:** Creates parent directories, registers path.

**Example:**

```python
ctx.emit.path("findings/custom.txt").write_text("ok", encoding="utf-8")
```

## `ctx.emit.text`

Emit a UTF-8 text document.

**Signature:** `ctx.emit.text(name, value)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L55) · [Declared signature](../inventory/Output.md#ctxemittext)

**Inputs:** name: output member; value: str.

**Returns:** Output Path.

**Errors and limitations:** Invalid value or output/IO error.

**Side effects:** Registers and writes text.

**Example:**

```python
ctx.emit.text("findings/notes.txt", "hello")
```

## `ctx.emit.tsv`

Write tabular rows with a header.

**Signature:** `ctx.emit.tsv(name, rows, fieldnames=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L79) · [Declared signature](../inventory/Output.md#ctxemittsv)

**Inputs:** name: output member; rows: iterable of mappings (materialized to list); fieldnames: ordered columns or inferred from first row.

**Returns:** Output Path.

**Errors and limitations:** Empty rows require fieldnames; extra keys raise ValueError; missing keys are blank. Unsafe names and IO errors also possible.

**Side effects:** Builds TSV in memory, then registers/writes UTF-8 file.

**Example:**

```python
ctx.emit.tsv("findings/table.tsv", [{"name": "one", "count": 2}])
```
