# Context — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Context.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

For the ordinary runner workflow, see [first task](../../getting-started/FIRST_TASK.md) and [task interface](../../guides/TASK_INTERFACE.md). A member name is not a host path; use an input ZIP and separate output paths.

## `ctx.input`

Get a filesystem path for a member of the input archive.

**Signature:** `ctx.input(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1270) · [Declared signature](../inventory/Context.md#ctxinput)

**Inputs:** name: exact portable ZIP member name, not an external path.

**Returns:** pathlib.Path in the staged input directory.

**Errors and limitations:** Missing/unsafe names and extraction errors; does not execute binaries.

**Side effects:** Extracts on first use; reuses existing staged file. Runner checks source hashes at end.

**Example:**

```python
ctx.input("minimal.exe")
```

## `ctx.inspect_cooked_blueprint_calls`

Reserved compatibility interface; not implemented in the public edition.

**Signature:** `ctx.inspect_cooked_blueprint_calls(uasset_name, uexp_name, *, engine_profile='UE4.18.1', target_function_names=(), max_exports=4096, max_script_bytes=8000000, expected_uasset_sha256=None, expected_uexp_sha256=None)`

**Scope:** `unavailable` · [Implementation](../../../workbench/context.py#L1249) · [Declared signature](../inventory/Context.md#ctxinspect_cooked_blueprint_calls)

**Inputs:** All listed arguments are retained solely for call compatibility.

**Returns:** Never returns a report.

**Errors and limitations:** Always raises WorkbenchError with PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE.

**Side effects:** No reader or output is invoked.

**Example:**

```python
ctx.inspect_cooked_blueprint_calls("sample.uasset", "sample.uexp")  # intentionally raises
```

## `ctx.output`

Reserve a named path for a new task output.

**Signature:** `ctx.output(name)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1272) · [Declared signature](../inventory/Context.md#ctxoutput)

**Inputs:** name: relative portable result-archive member name.

**Returns:** pathlib.Path; the caller must create the file before returning.

**Errors and limitations:** Unsafe name or case collision; runner rejects absent files and reserved result paths.

**Side effects:** Creates parent directories and registers output. Does not write content.

**Example:**

```python
ctx.output("findings/manual.txt").write_text("hello", encoding="utf-8")
```

## `ctx.require_file`

Assert input member identity before using evidence.

**Signature:** `ctx.require_file(name, sha256=None, size=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1284) · [Declared signature](../inventory/Context.md#ctxrequire_file)

**Inputs:** name: exact member name; sha256: optional expected digest (case-insensitive comparison); size: optional byte length.

**Returns:** True if all supplied checks pass.

**Errors and limitations:** WorkbenchError for missing member, hash mismatch or size mismatch. Requires a verified archive for hash checks.

**Side effects:** Reads archive metadata; does not extract.

**Example:**

```python
ctx.require_file("minimal.exe", sha256=pin, size=exe.stat().st_size)
```

## `ctx.require_source`

Check caller-supplied top-level manifest fields against a validated input manifest.

**Signature:** `ctx.require_source(**fields)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1274) · [Declared signature](../inventory/Context.md#ctxrequire_source)

**Inputs:** Keyword names and exact expected values; comparison uses Python equality, not recursive subset matching.

**Returns:** True when all requested fields match.

**Errors and limitations:** WorkbenchError if manifest missing or a value differs. Missing keys are read as None.

**Side effects:** Read-only; does not establish producer provenance on its own.

**Example:**

```python
ctx.require_source(format="pdb-workbench-input")
```

## `ctx.set_mode`

Choose the task integrity guard before emitting files.

**Signature:** `ctx.set_mode(mode)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1256) · [Declared signature](../inventory/Context.md#ctxset_mode)

**Inputs:** mode: standard, research or integrate.

**Returns:** None.

**Errors and limitations:** WorkbenchError for unknown mode. Research mode forbids emitting candidate .pdb files at runner publication; not a sandbox.

**Side effects:** Changes context mode only.

**Example:**

```python
ctx.set_mode("research")
```

## `workbench.Context`

Construct the task services manually. Most users should let the runner create ctx. Both import paths name the same class.

**Signature:** `workbench.Context(archive, stage, outputs, cache, mode='standard')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1230) · [Declared signature](../inventory/Context.md#workbenchcontext)

**Inputs:** archive: verified Archive; stage, outputs, cache: separate filesystem directories; mode: standard, research or integrate. Keep the Archive open while using the context.

**Returns:** Context with files/data alias, emit, report, progress, cache, pe, pdb, elf, db, journal, source_manifest and source_manifest_path.

**Errors and limitations:** Invalid mode raises WorkbenchError; archive path must be readable for hashing. Manual construction does not enforce the runner's final source/output checks.

**Side effects:** Initializes in-memory services and hashes archive; later service calls may stage inputs and write outputs.

**Example:**

```python
Context(archive, root / "stage", root / "outputs", root / "cache")
```

## `workbench.context.Context`

Construct the task services manually. Most users should let the runner create ctx. Both import paths name the same class.

**Signature:** `workbench.context.Context(archive, stage, outputs, cache, mode='standard')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L1230) · [Declared signature](../inventory/Context.md#workbenchcontextcontext)

**Inputs:** archive: verified Archive; stage, outputs, cache: separate filesystem directories; mode: standard, research or integrate. Keep the Archive open while using the context.

**Returns:** Context with files/data alias, emit, report, progress, cache, pe, pdb, elf, db, journal, source_manifest and source_manifest_path.

**Errors and limitations:** Invalid mode raises WorkbenchError; archive path must be readable for hashing. Manual construction does not enforce the runner's final source/output checks.

**Side effects:** Initializes in-memory services and hashes archive; later service calls may stage inputs and write outputs.

**Example:**

```python
Context(archive, root / "stage", root / "outputs", root / "cache")
```

## `workbench.runner.run`

Run a trusted Python task and produce a result ZIP; this is the Python equivalent of the three-argument CLI.

**Signature:** `workbench.runner.run(input_zip, script, output_zip, workspace=None, cache=None, mode='standard')`

**Scope:** `reference-scope` · [Implementation](../../../workbench/runner.py#L15) · [Declared signature](../inventory/Context.md#workbenchrunnerrun)

**Inputs:** input_zip, script, output_zip: filesystem paths; workspace: optional separate empty directory; cache: optional directory (default .workbench_cache beside input); mode: initial task mode. Script must define main(ctx).

**Returns:** bool: True for successful task, False for a caught task exception or changed source bytes. Result ZIP includes results/manifest.json and results/report.md; failed task discards candidate outputs and includes diagnostics/traceback.txt.

**Errors and limitations:** Invalid archive, missing script, output overwriting input/script, invalid workspace or publication errors can raise instead of returning False. Only run trusted code; not a security sandbox.

**Side effects:** Runs script; stages files; writes/replaces output ZIP and optional cache. Automatic workspace cleaned up; caller workspace retained.

**Example:**

```python
run(input_zip, script, root / "result.zip")
```
