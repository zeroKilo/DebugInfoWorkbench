# Utilities — API reference

[API categories](INDEX.md) · [Runnable examples](../../examples/api_reference_formats.py)

Entries are alphabetical by qualified API name. Code fragments use the imports and variables in the linked example; run the whole script for a working setup. The script uses bundled neutral fixtures or explicitly labeled synthetic byte records.

These utilities support ordinary Python tasks, but do not validate native binary semantics. See [troubleshooting](../getting-started/TROUBLESHOOTING.md) for interpreting failures.

## `workbench.errors.ArchiveError`

workbench.errors.ArchiveErrorRepresent a archive handling failure.

**Signature:** `workbench.errors.ArchiveError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/errors.py:3](../../workbench/errors.py#L3)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.ArchiveError("example"), WorkbenchError)
```


## `workbench.textscan.collect_index`

workbench.textscan.collect_indexBuild a JSON-compatible index from a capture group to physical source-line locations.

**Signature:** `workbench.textscan.collect_index(path, pattern, key_group=1, cache=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/textscan.py:29](../../workbench/textscan.py#L29)

**Inputs:** path; pattern: regex string with capture; key_group: 1-based group index; cache: optional compatible get_json/put_json cache.

**Returns:** Dict mapping capture value to list of {line,byte_offset}; repeated names retain multiple hits. Use mandatory captures for string keys.

**Errors and limitations:** Invalid group raises ValueError when a hit occurs; I/O/regex/cache errors propagate. Cache key includes pattern, group and file SHA-256; no concurrent-change check. Whole index is retained in memory.

**Side effects:** Reads source; optionally reads/writes cache. Does not modify the source.

**Example:**

```python
assert len(textscan.collect_index(notes, r"item:(\w+)", cache=ctx.cache)["one"]) == 2
```


## `workbench.errors.DwarfMetadataError`

workbench.errors.DwarfMetadataErrorIdentify an expected DWARF metadata loading, admission or generation failure.

**Signature:** `workbench.errors.DwarfMetadataError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/errors.py:7](../../workbench/errors.py#L7)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Normal Exception arguments, typically a diagnostic message.

**Returns:** WorkbenchError subclass instance; the exception text may contain a legacy diagnostic code.

**Errors and limitations:** Catching this exception does not catch all I/O, Python or programming errors. Inspect the error text and traceback; never assume a failed admission produced a usable companion.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
from workbench.errors import DwarfMetadataError
assert isinstance(DwarfMetadataError("example diagnostic"), WorkbenchError)
```


## `workbench.util.file_sha256`

workbench.util.file_sha256Stream a local file into SHA-256 without loading it all at once.

**Signature:** `workbench.util.file_sha256(path, chunk=1 << 20)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/util.py:9](../../workbench/util.py#L9)

**Inputs:** path: local file path; chunk: positive chunk size in bytes (default 1 MiB).

**Returns:** 64-character lowercase digest string.

**Errors and limitations:** I/O errors propagate. Caller must supply a positive chunk size; zero is not rejected by this helper and reads no bytes. No concurrent modification detection.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert util.file_sha256(source) == source_pin
```


## `workbench.textscan.iter_matches`

workbench.textscan.iter_matchesScan a local text file line by line with a regular expression.

**Signature:** `workbench.textscan.iter_matches(path, pattern, flags=0, encoding='utf-8', errors='replace', limit=None)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/textscan.py:12](../../workbench/textscan.py#L12)

**Inputs:** path, pattern (str or compiled regex); flags used only when compiling str; encoding/errors for line decoding; limit optional match count.

**Returns:** Iterator of LineHit, one per regex match, preserving physical line starts.

**Errors and limitations:** I/O, regex and decoding errors can occur during iteration. Use positive limit or None; zero is not a pre-read stop condition. No multiline regex spanning physical lines.

**Side effects:** Reads the file lazily while iterator is consumed; closes when exhausted or closed.

**Example:**

```python
assert len(list(textscan.iter_matches(notes, r"item:(\w+)"))) == 3
```


## `workbench.util.json_bytes`

workbench.util.json_bytesSerialize a JSON-compatible object for deterministic textual output.

**Signature:** `workbench.util.json_bytes(obj)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/util.py:15](../../workbench/util.py#L15)

**Inputs:** obj: JSON-serializable object, keys compatible with sorted order.

**Returns:** UTF-8 bytes with sorted keys, indentation of two, non-ASCII retained and final newline.

**Errors and limitations:** TypeError/ValueError or encoding errors on unsupported values or nonfinite floats. Not a general canonical metadata hash encoding.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert util.json_bytes({"a": 1}) == b'{\n  "a": 1\n}\n'
```


## `workbench.textscan.LineHit`

workbench.textscan.LineHitHold one physical regex match location in a decoded source line.

**Signature:** `workbench.textscan.LineHit (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/textscan.py:6](../../workbench/textscan.py#L6)

**Constructor:** dataclass fields.

**Declared fields:** `line: int`, `byte_offset: int`, `text: str`, `captures: tuple`.

**Constructor:** dataclass fields.

**Declared fields:** `line: int`, `byte_offset: int`, `text: str`, `captures: tuple`.

**Constructor:** dataclass fields.

**Declared fields:** `line: int`, `byte_offset: int`, `text: str`, `captures: tuple`.

**Inputs:** line: one-based line number; byte_offset: original line start byte offset; text: decoded line without trailing CR/LF; captures: tuple of captured groups.

**Returns:** Frozen LineHit record. Multiple matches on one line have the same line/byte_offset.

**Errors and limitations:** byte_offset is not the character or byte offset of the match itself.

**Side effects:** Creates an in-memory record only. Frozen dataclass does not deep-freeze nested dictionaries or lists.

**Example:**

```python
assert isinstance(hits[0], textscan.LineHit)
```


## `workbench.util.load_json`

workbench.util.load_jsonRead a local UTF-8 JSON document with Python’s ordinary JSON parser.

**Signature:** `workbench.util.load_json(path)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/util.py:18](../../workbench/util.py#L18)

**Inputs:** path: local filesystem path.

**Returns:** Decoded Python JSON value, not necessarily a dictionary.

**Errors and limitations:** I/O, Unicode and JSON decoding errors. Does not reject duplicate keys or nonfinite constants like the strict metadata loaders; not source or schema validation.

**Side effects:** Read-only; no source or companion files are changed.

**Example:**

```python
assert util.load_json(fresh_metadata) == fresh_doc
```


## `workbench.errors.PdbError`

workbench.errors.PdbErrorRepresent a PDB/CodeView reading or validation failure.

**Signature:** `workbench.errors.PdbError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/errors.py:4](../../workbench/errors.py#L4)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.PdbError("example"), WorkbenchError)
```


## `workbench.util.sha256`

workbench.util.sha256Compute a SHA-256 hexadecimal digest in memory.

**Signature:** `workbench.util.sha256(data)`

**Kind:** function · **Scope:** `reference-scope` · **Implementation:** [workbench/util.py:5](../../workbench/util.py#L5)

**Inputs:** data: bytes-like object or str (encoded UTF-8).

**Returns:** 64-character lowercase digest string.

**Errors and limitations:** Incorrect input type or encoding can raise. A digest identifies bytes, not provenance or correctness.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert util.sha256("hello") == util.sha256(b"hello")
```


## `workbench.errors.ValidationError`

workbench.errors.ValidationErrorRepresent a explicit validation failure.

**Signature:** `workbench.errors.ValidationError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/errors.py:5](../../workbench/errors.py#L5)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.ValidationError("example"), WorkbenchError)
```


## `workbench.errors.WorkbenchError`

workbench.errors.WorkbenchErrorRepresent a expected Workbench input, archive or validation failure.

**Signature:** `workbench.errors.WorkbenchError (record class)`

**Kind:** class · **Scope:** `reference-scope` · **Implementation:** [workbench/errors.py:1](../../workbench/errors.py#L1)

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Constructor:** inherited or implicit; inspect source.

**Inputs:** Standard Exception arguments; usually diagnostic text.

**Returns:** Exception instance; all three specialized exceptions inherit WorkbenchError.

**Errors and limitations:** Not a universal exception wrapper: Python, I/O and parser errors can propagate separately. Do not ignore a failure merely because the task produced a report.

**Side effects:** In-memory computation only; no file changes.

**Example:**

```python
assert isinstance(errors.WorkbenchError("example"), WorkbenchError)
```
