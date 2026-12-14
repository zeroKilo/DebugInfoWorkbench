# Context — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.Context`

```python
workbench.Context(archive, stage, outputs, cache, mode='standard')
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/context.py:1184](../../../workbench/context.py#L1184)

Constructor: explicit.

Implementation: `workbench.context.Context`.

## `workbench.context.Context`

```python
workbench.context.Context(archive, stage, outputs, cache, mode='standard')
```

**Kind:** class · **Scope:** reference-scope · **Source:** [workbench/context.py:1184](../../../workbench/context.py#L1184)

Constructor: explicit.

## `ctx.input`

```python
ctx.input(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1224](../../../workbench/context.py#L1224)

## `ctx.inspect_cooked_blueprint_calls`

```python
ctx.inspect_cooked_blueprint_calls(uasset_name, uexp_name, *, engine_profile='UE4.18.1', target_function_names=(), max_exports=4096, max_script_bytes=8000000, expected_uasset_sha256=None, expected_uexp_sha256=None)
```

**Kind:** method · **Scope:** unavailable · **Source:** [workbench/context.py:1203](../../../workbench/context.py#L1203)

## `ctx.output`

```python
ctx.output(name)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1226](../../../workbench/context.py#L1226)

## `ctx.require_file`

```python
ctx.require_file(name, sha256=None, size=None)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1238](../../../workbench/context.py#L1238)

## `ctx.require_source`

```python
ctx.require_source(**fields)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1228](../../../workbench/context.py#L1228)

## `workbench.runner.run`

```python
workbench.runner.run(input_zip, script, output_zip, workspace=None, cache=None, mode='standard')
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/runner.py:15](../../../workbench/runner.py#L15)

## `ctx.set_mode`

```python
ctx.set_mode(mode)
```

**Kind:** method · **Scope:** reference-scope · **Source:** [workbench/context.py:1210](../../../workbench/context.py#L1210)
