# Cache — API behavior reference

[API categories](../INDEX.md) · [Signature inventory](../inventory/Cache.md) · [Runnable examples](../../../examples/api_reference_basics.py)

Entries are alphabetical by callable name, then qualified name. These examples use the bundled fixture and shared variables in the linked runnable script. They are short fragments, not standalone programs. The unavailable compatibility interface is an intentional failure.

## `ctx.cache.get_json`

Reuse previously computed JSON for the same input archive, tool version and task parameters.

**Signature:** `ctx.cache.get_json(namespace, parameters=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L135) · [Declared signature](../inventory/Cache.md#ctxcacheget_json)

**Inputs:** namespace: portable relative name; parameters: JSON-serializable cache-key data (default None).

**Returns:** Decoded JSON value, or None if no file exists. Cached JSON null is indistinguishable from a miss.

**Errors and limitations:** Unsafe namespace, nonserializable parameters or invalid cache JSON can raise. A hit is not independent validation.

**Side effects:** Reads cache only.

**Example:**

```python
ctx.cache.get_json("sample", {"revision": 1})
```

## `ctx.cache.put_json`

Store a reusable intermediate result, not a result-archive member.

**Signature:** `ctx.cache.put_json(namespace, value, parameters=None)`

**Scope:** `reference-scope` · [Implementation](../../../workbench/context.py#L139) · [Declared signature](../inventory/Cache.md#ctxcacheput_json)

**Inputs:** namespace and parameters use the same key as get_json; value must be JSON serializable.

**Returns:** Path of the cached JSON file.

**Errors and limitations:** Unsafe namespace, serialization and filesystem errors. No locking guarantee for concurrent writers.

**Side effects:** Creates cache directory; writes temporary JSON and replaces key file.

**Example:**

```python
ctx.cache.put_json("sample", {"count": 2}, {"revision": 1})
```
