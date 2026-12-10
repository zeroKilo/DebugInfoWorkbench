# Utilities — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Utilities.md) · [Runnable examples](../../../examples/api_reference_formats.py)

Entries are alphabetical by qualified API name. Code fragments use the imports and variables in the linked example; run the whole script for a working setup. The script uses bundled neutral fixtures or explicitly labeled synthetic byte records.

These utilities support ordinary Python tasks, but do not validate native binary semantics. See [troubleshooting](../../getting-started/TROUBLESHOOTING.md) for interpreting failures.

## `workbench.errors.ArchiveError`

Represent a archive handling failure.

**Signature:** `workbench.errors.ArchiveError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/errors.py#L3) · [Declared signature](../inventory/Utilities.md#workbencherrorsarchiveerror)

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.ArchiveError("example"), WorkbenchError)
```

## `workbench.errors.PdbError`

Represent a PDB/CodeView reading or validation failure.

**Signature:** `workbench.errors.PdbError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/errors.py#L4) · [Declared signature](../inventory/Utilities.md#workbencherrorspdberror)

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.PdbError("example"), WorkbenchError)
```

## `workbench.errors.ValidationError`

Represent a explicit validation failure.

**Signature:** `workbench.errors.ValidationError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/errors.py#L5) · [Declared signature](../inventory/Utilities.md#workbencherrorsvalidationerror)

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.ValidationError("example"), WorkbenchError)
```

## `workbench.errors.WorkbenchError`

Represent a expected Workbench input, archive or validation failure.

**Signature:** `workbench.errors.WorkbenchError (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/errors.py#L1) · [Declared signature](../inventory/Utilities.md#workbencherrorsworkbencherror)

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.WorkbenchError("example"), WorkbenchError)
```

## `workbench.textscan.collect_index`

Build a JSON-compatible index from a capture group to physical source-line locations.

**Signature:** `workbench.textscan.collect_index(path, pattern, key_group=1, cache=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/textscan.py#L29) · [Declared signature](../inventory/Utilities.md#workbenchtextscancollect_index)

**Inputs:** path; pattern: regex string with capture; key_group: 1-based group index; cache: optional compatible get_json/put_json cache.

**Returns:** Dict mapping capture value to list of {line,byte_offset}; repeated names retain multiple hits. Use mandatory captures for string keys.

**Errors and limitations:** Invalid group raises ValueError when a hit occurs; I/O/regex/cache errors propagate. Cache key includes pattern, group and file SHA-256; no concurrent-change check. Whole index is retained in memory.

**Side effects:** Reads source; optionally reads/writes cache. Does not modify the source.

**Example:**

```python
assert len(textscan.collect_index(notes, r"item:(\w+)", cache=ctx.cache)["one"]) == 2
```

## `workbench.textscan.iter_matches`

Scan a local text file line by line with a regular expression.

**Signature:** `workbench.textscan.iter_matches(path, pattern, flags=0, encoding='utf-8', errors='replace', limit=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/textscan.py#L12) · [Declared signature](../inventory/Utilities.md#workbenchtextscaniter_matches)

**Inputs:** path, pattern (str or compiled regex); flags used only when compiling str; encoding/errors for line decoding; limit optional match count.

**Returns:** Iterator of LineHit, one per regex match, preserving physical line starts.

**Errors and limitations:** I/O, regex and decoding errors can occur during iteration. Use positive limit or None; zero is not a pre-read stop condition. No multiline regex spanning physical lines.

**Side effects:** Reads the file lazily while iterator is consumed; closes when exhausted or closed.

**Example:**

```python
assert len(list(textscan.iter_matches(notes, r"item:(\w+)"))) == 3
```

## `workbench.textscan.LineHit`

Hold one physical regex match location in a decoded source line.

**Signature:** `workbench.textscan.LineHit (record class)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/textscan.py#L6) · [Declared signature](../inventory/Utilities.md#workbenchtextscanlinehit)

**Inputs:** line: one-based line number; byte_offset: original line start byte offset; text: decoded line without trailing CR/LF; captures: tuple of captured groups.

**Returns:** Frozen LineHit record. Multiple matches on one line have the same line/byte_offset.

**Errors and limitations:** byte_offset is not the character or byte offset of the match itself.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(hits[0], textscan.LineHit)
```

## `workbench.util.file_sha256`

Stream a local file into SHA-256 without loading it all at once.

**Signature:** `workbench.util.file_sha256(path, chunk=1 << 20)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/util.py#L9) · [Declared signature](../inventory/Utilities.md#workbenchutilfile_sha256)

**Inputs:** path: local file path; chunk: positive chunk size in bytes (default 1 MiB).

**Returns:** 64-character lowercase digest string.

**Errors and limitations:** I/O errors propagate. Caller must supply a positive chunk size; zero is not rejected by this helper and reads no bytes. No concurrent modification detection.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert util.file_sha256(source) == source_pin
```

## `workbench.util.json_bytes`

Serialize a JSON-compatible object for deterministic textual output.

**Signature:** `workbench.util.json_bytes(obj)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/util.py#L15) · [Declared signature](../inventory/Utilities.md#workbenchutiljson_bytes)

**Inputs:** obj: JSON-serializable object, keys compatible with sorted order.

**Returns:** UTF-8 bytes with sorted keys, indentation of two, non-ASCII retained and final newline.

**Errors and limitations:** TypeError/ValueError or encoding errors on unsupported values or nonfinite floats. Not a general canonical metadata hash encoding.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert util.json_bytes({"a": 1}) == b'{\n  "a": 1\n}\n'
```

## `workbench.util.load_json`

Read a local UTF-8 JSON document with Python’s ordinary JSON parser.

**Signature:** `workbench.util.load_json(path)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/util.py#L18) · [Declared signature](../inventory/Utilities.md#workbenchutilload_json)

**Inputs:** path: local filesystem path.

**Returns:** Decoded Python JSON value, not necessarily a dictionary.

**Errors and limitations:** I/O, Unicode and JSON decoding errors. Does not reject duplicate keys or nonfinite constants like the strict metadata loaders; not source or schema validation.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert util.load_json(fresh_metadata) == fresh_doc
```

## `workbench.util.sha256`

Compute a SHA-256 hexadecimal digest in memory.

**Signature:** `workbench.util.sha256(data)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/util.py#L5) · [Declared signature](../inventory/Utilities.md#workbenchutilsha256)

**Inputs:** data: bytes-like object or str (encoded UTF-8).

**Returns:** 64-character lowercase digest string.

**Errors and limitations:** Incorrect input type or encoding can raise. A digest identifies bytes, not provenance or correctness.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert util.sha256("hello") == util.sha256(b"hello")
```
