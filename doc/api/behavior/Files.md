# Files — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Files.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

For the ordinary runner workflow, see [first task](../../getting-started/FIRST_TASK.md) and [task interface](../../guides/TASK_INTERFACE.md). A member name is not a host path; use an input ZIP and separate output paths.

## `ctx.files.exists`

Test for an exact member name.

**Signature:** `ctx.files.exists(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L17) · [Declared signature](../inventory/Files.md#ctxfilesexists)

**Inputs:** name: string, case-sensitive.

**Returns:** bool.

**Errors and limitations:** Does not validate path syntax or file contents.

**Side effects:** Read-only.

**Example:**

```python
ctx.files.exists("minimal.exe")
```

## `ctx.files.extract`

Stage an archive member for an API expecting a filesystem path.

**Signature:** `ctx.files.extract(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L36) · [Declared signature](../inventory/Files.md#ctxfilesextract)

**Inputs:** name: exact portable member path.

**Returns:** Path under stage directory.

**Errors and limitations:** Unsafe path, missing member or IO failure. Reuses an existing file without re-verifying it; use a clean stage.

**Side effects:** Writes extracted member on first use and requests read-only file permissions.

**Example:**

```python
ctx.files.extract("minimal.pdb")
```

## `ctx.files.json`

Parse one JSON document.

**Signature:** `ctx.files.json(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L25) · [Declared signature](../inventory/Files.md#ctxfilesjson)

**Inputs:** name: UTF-8 JSON member; 64 MiB read cap.

**Returns:** Decoded Python JSON value, not necessarily a dict.

**Errors and limitations:** Read/decoding errors and json.JSONDecodeError; no schema validation.

**Side effects:** Read-only.

**Example:**

```python
ctx.files.json("sample.json")
```

## `ctx.files.list`

List input member names.

**Signature:** `ctx.files.list()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L15) · [Declared signature](../inventory/Files.md#ctxfileslist)

**Inputs:** No arguments.

**Returns:** Sorted list[str]; directory entries excluded.

**Errors and limitations:** Archive must be usable.

**Side effects:** Read-only.

**Example:**

```python
ctx.files.list()
```

## `ctx.files.ndjson`

Stream one JSON value per nonblank line.

**Signature:** `ctx.files.ndjson(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L27) · [Declared signature](../inventory/Files.md#ctxfilesndjson)

**Inputs:** name: member containing newline-delimited JSON.

**Returns:** Iterator of decoded JSON values; blank lines skipped.

**Errors and limitations:** Missing member and malformed JSON raise during iteration; no per-line size cap here.

**Side effects:** Read-only; close iterator if stopping early.

**Example:**

```python
list(ctx.files.ndjson("rows.ndjson"))
```

## `ctx.files.nested`

Open a ZIP stored as a member of another ZIP.

**Signature:** `ctx.files.nested(name, verify=True)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L38) · [Declared signature](../inventory/Files.md#ctxfilesnested)

**Inputs:** name: nested ZIP member; verify=True hashes and verifies the nested archive.

**Returns:** Archive instance; close it or use with.

**Errors and limitations:** Invalid archive, unsafe members, limits, corrupt content/manifest (if verified). verify=False does not bypass structural checks but leaves hashes unpopulated.

**Side effects:** Stages nested ZIP; opens read-only.

**Example:**

```python
with ctx.files.nested("nested.zip") as child: assert child.names() == ["a.txt"]
```

## `ctx.files.open`

Stream a member instead of loading the whole file.

**Signature:** `ctx.files.open(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L19) · [Declared signature](../inventory/Files.md#ctxfilesopen)

**Inputs:** name: exact archive member.

**Returns:** Binary ZipExtFile; use with to close it.

**Errors and limitations:** ArchiveError for absent member; read/CRC errors may occur while streaming.

**Side effects:** Read-only.

**Example:**

```python
with ctx.files.open("minimal.exe") as f: assert f.read(2) == b"MZ"
```

## `ctx.files.read`

Read bounded binary data into memory.

**Signature:** `ctx.files.read(name, max_bytes=64 * 1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L21) · [Declared signature](../inventory/Files.md#ctxfilesread)

**Inputs:** name: member; max_bytes: upper byte-size limit (default 64 MiB).

**Returns:** bytes.

**Errors and limitations:** KeyError for absent member; ArchiveError if size exceeds limit; ZIP read failures propagate.

**Side effects:** Read-only; allocates file bytes.

**Example:**

```python
ctx.files.read("minimal.exe", max_bytes=4096)
```

## `ctx.files.text`

Decode a small UTF-8 text member, stripping a leading BOM.

**Signature:** `ctx.files.text(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L23) · [Declared signature](../inventory/Files.md#ctxfilestext)

**Inputs:** name: member; inherited 64 MiB read cap.

**Returns:** str.

**Errors and limitations:** KeyError, ArchiveError or UnicodeDecodeError.

**Side effects:** Read-only.

**Example:**

```python
ctx.files.text("notes.txt")
```

## `ctx.files.tsv`

Read tab-separated rows with the first row as field names.

**Signature:** `ctx.files.tsv(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L32) · [Declared signature](../inventory/Files.md#ctxfilestsv)

**Inputs:** name: UTF-8 TSV (BOM accepted).

**Returns:** Iterator of dictionaries from csv.DictReader; values ordinarily strings; missing cells may be None, surplus cells under None.

**Errors and limitations:** Missing file, decode or CSV parse failures during iteration; no numeric conversion or schema enforcement.

**Side effects:** Read-only; consumes member lazily.

**Example:**

```python
list(ctx.files.tsv("rows.tsv"))
```

## `workbench.archive.Archive`

Open a bounded ZIP reader. Use with for resource management.

**Signature:** `workbench.archive.Archive(path, verify=True, max_files=MAX_FILES, max_uncompressed=MAX_UNCOMPRESSED)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L57) · [Declared signature](../inventory/Files.md#workbencharchivearchive)

**Inputs:** path: filesystem path; verify=True: stream CRC/SHA-256 and manifest checks; max_files defaults 50,000; max_uncompressed defaults 8 GiB; individual members at most 4 GiB.

**Returns:** Archive; path, entries (name to ZipInfo), hashes (name to digest after verify), manifest and manifest_path (or None).

**Errors and limitations:** ArchiveError for unsafe, duplicate/case-colliding, encrypted, nonregular, oversized or corrupt members and invalid manifests. verify=False still checks structural admission.

**Side effects:** Opens ZIP read-only; verification streams contents.

**Example:**

```python
with Archive(input_zip) as archive: assert archive.has("minimal.exe")
```

## `workbench.archive.Archive.close`

Release the open ZIP handle.

**Signature:** `workbench.archive.Archive.close()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L150) · [Declared signature](../inventory/Files.md#workbencharchivearchiveclose)

**Inputs:** No arguments.

**Returns:** None.

**Errors and limitations:** Do not use the reader after closing; close streams first.

**Side effects:** Closes archive.

**Example:**

```python
child.close()
```

## `workbench.archive.Archive.extract_one`

Extract one member to a chosen staging directory.

**Signature:** `workbench.archive.Archive.extract_one(name, directory)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L96) · [Declared signature](../inventory/Files.md#workbencharchivearchiveextract_one)

**Inputs:** name: safe archive member; directory: trusted staging root.

**Returns:** Path to staged file.

**Errors and limitations:** Unsafe/missing member or IO failures; existing path is reused without hash comparison. Use fresh staging directory.

**Side effects:** Writes new staged file and sets mode 0444 where supported.

**Example:**

```python
archive.extract_one("minimal.exe", root / "extracted")
```

## `workbench.archive.Archive.has`

Check membership by exact name.

**Signature:** `workbench.archive.Archive.has(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L86) · [Declared signature](../inventory/Files.md#workbencharchivearchivehas)

**Inputs:** name: string.

**Returns:** bool.

**Errors and limitations:** No path validation performed by this method.

**Side effects:** Read-only.

**Example:**

```python
archive.has("minimal.exe")
```

## `workbench.archive.Archive.names`

List admitted regular member names.

**Signature:** `workbench.archive.Archive.names()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L84) · [Declared signature](../inventory/Files.md#workbencharchivearchivenames)

**Inputs:** No arguments.

**Returns:** Sorted list[str].

**Errors and limitations:** Does not re-read ZIP contents.

**Side effects:** Read-only.

**Example:**

```python
archive.names()
```

## `workbench.archive.Archive.open`

Obtain a streaming member reader.

**Signature:** `workbench.archive.Archive.open(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L88) · [Declared signature](../inventory/Files.md#workbencharchivearchiveopen)

**Inputs:** name: exact member.

**Returns:** Binary ZipExtFile; use with.

**Errors and limitations:** ArchiveError for missing entry; reading may raise ZIP/IO errors.

**Side effects:** Read-only.

**Example:**

```python
with archive.open("minimal.exe") as f: assert f.read(2) == b"MZ"
```

## `workbench.archive.Archive.read`

Return one bounded member as bytes.

**Signature:** `workbench.archive.Archive.read(name, max_bytes=64 * 1024 * 1024)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L92) · [Declared signature](../inventory/Files.md#workbencharchivearchiveread)

**Inputs:** name: member; max_bytes: cap, default 64 MiB.

**Returns:** bytes.

**Errors and limitations:** KeyError if absent; ArchiveError if above cap; stream read errors.

**Side effects:** Read-only; memory proportional to member.

**Example:**

```python
archive.read("minimal.exe", max_bytes=4096)
```

## `workbench.archive.Archive.verify`

Recompute member hashes and check any recognized manifest.

**Signature:** `workbench.archive.Archive.verify()`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L106) · [Declared signature](../inventory/Files.md#workbencharchivearchiveverify)

**Inputs:** No arguments.

**Returns:** dict[str,str] of SHA-256 digests, including manifest itself if present; updates hashes, manifest and manifest_path.

**Errors and limitations:** ArchiveError for corruption, ambiguous manifest paths, missing entries, wrong hashes or required sizes. Root/results manifests and Workbench input manifests must be exhaustive. Other metadata manifests may be partial.

**Side effects:** Streams all members; updates object metadata, not ZIP.

**Example:**

```python
archive.verify()
```

## `workbench.archive.bundle`

Create a Workbench input ZIP from ordinary local files with hashes and sizes.

**Signature:** `workbench.archive.bundle(output, paths)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L156) · [Declared signature](../inventory/Files.md#workbencharchivebundle)

**Inputs:** output: destination path; paths: iterable of source paths. Files use their basenames; nested ZIPs remain opaque members.

**Returns:** Path to output ZIP containing metadata/manifest.json.

**Errors and limitations:** Missing sources, duplicate/case-colliding basenames, unsafe names or IO errors. Choose distinct destination; not a source-overwrite guard.

**Side effects:** Writes ZIP; reads input files.

**Example:**

```python
bundle(root / "bundled.zip", [exe])
```

## `workbench.archive.safe_name`

Validate canonical portable archive-member spelling.

**Signature:** `workbench.archive.safe_name(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L17) · [Declared signature](../inventory/Files.md#workbencharchivesafe_name)

**Inputs:** name: nonempty NFC-normalized string, slash-separated relative path; no dot/dotdot, backslashes, controls, reserved Windows names, trailing dot/space or forbidden punctuation.

**Returns:** Original string unchanged.

**Errors and limitations:** ArchiveError for unsafe/noncanonical names. Does not resolve filesystem symlinks.

**Side effects:** Pure validation.

**Example:**

```python
safe_name("findings/report.json")
```

## `workbench.archive.write_zip`

Write a sorted, fixed-metadata ZIP from explicit members.

**Signature:** `workbench.archive.write_zip(path, data)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/archive.py#L39) · [Declared signature](../inventory/Files.md#workbencharchivewrite_zip)

**Inputs:** path: destination; data: mapping of portable member names to bytes/bytearray or readable file paths.

**Returns:** Path to ZIP.

**Errors and limitations:** ArchiveError for unsafe or case-colliding names; IO errors. Does not automatically add a manifest or guarantee atomic write.

**Side effects:** Creates/replaces destination ZIP; does not execute contents.

**Example:**

```python
write_zip(root / "small.zip", {"a.txt": b"hello"})
```
