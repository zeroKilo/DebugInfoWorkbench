# Validation — signature inventory

[All categories](../INDEX.md) · [API overview](../../API_REFERENCE.md)

Entries sorted by callable name, then qualified name. These are source-derived signatures, not complete usage contracts.

## `workbench.seed_audit.audit_seed_candidate`

```python
workbench.seed_audit.audit_seed_candidate(source_pdb, candidate_pdb, evidence_manifest=None, ida_types_export=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/seed_audit.py:82](../../../workbench/seed_audit.py#L82)

## `workbench.validation.certified_type_regression`

```python
workbench.validation.certified_type_regression(source, candidate, type_names, *, expected_publics=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:274](../../../workbench/validation.py#L274)

## `workbench.validation.check_pdb`

```python
workbench.validation.check_pdb(path, expected_sha256=None, expected_publics=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:5](../../../workbench/validation.py#L5)

## `workbench.validation.compare_pdb`

```python
workbench.validation.compare_pdb(left, right)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:37](../../../workbench/validation.py#L37)

## `workbench.capability_matrix.integrated_capabilities`

```python
workbench.capability_matrix.integrated_capabilities(operation=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/capability_matrix.py:102](../../../workbench/capability_matrix.py#L102)

## `workbench.capability_matrix.producer_readonly_capabilities`

```python
workbench.capability_matrix.producer_readonly_capabilities(pdb, **limits)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/capability_matrix.py:120](../../../workbench/capability_matrix.py#L120)

## `workbench.validation.require_metrics`

```python
workbench.validation.require_metrics(actual, expected)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:263](../../../workbench/validation.py#L263)

## `workbench.validation.validate_procedure_candidate`

```python
workbench.validation.validate_procedure_candidate(source, candidate, *, allow_changed_indices=(), direct_links=(), module_links=(), allowed_repairs=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:302](../../../workbench/validation.py#L302)

## `workbench.validation.validate_public_procedure_batch_candidate`

```python
workbench.validation.validate_public_procedure_batch_candidate(source, candidate, links, *, allowed_repairs=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:402](../../../workbench/validation.py#L402)

## `workbench.validation.validate_public_procedure_candidate`

```python
workbench.validation.validate_public_procedure_candidate(source, candidate, link)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:312](../../../workbench/validation.py#L312)

## `workbench.validation.validate_type_candidate`

```python
workbench.validation.validate_type_candidate(source, candidate, allow_changed_indices=(), allowed_symbol_patches=(), allowed_module_patches=(), allowed_repairs=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/validation.py:50](../../../workbench/validation.py#L50)

## `workbench.seed_audit.write_audit`

```python
workbench.seed_audit.write_audit(report, json_path, markdown_path=None)
```

**Kind:** function · **Scope:** reference-scope · **Source:** [workbench/seed_audit.py:166](../../../workbench/seed_audit.py#L166)
