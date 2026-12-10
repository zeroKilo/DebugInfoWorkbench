# Reading nested CodeView type declarations

`codeview.parse_fieldlist(payload)` retains its `(list[Member], complete)` API. A new `Member.kind == LF_NESTTYPE (0x1510)` row has its original name, exact type index, `offset=None`, `attributes=0` (no encoded access attribute), and `details={'non_instance': True, 'declaration': 'nested_type'}`. It is not an instance field. `TypeIndex.members` checks missing indexed references; the reference graph records `field_nested_type` with the native TypeIndex slot and rejects missing indexed destinations or a zero TypeIndex. Primitive alias operands retain existing graph holds. Layout audits separate `nested_declarations`; existing field-count metrics exclude nested declarations. No ABI, forward-completion, or write authorization is inferred. Writer/transaction admission callers opt out explicitly via `allow_nested=False`, preserving their earlier rejection behavior. No writer encoding change is requested or introduced. `LF_NESTTYPEEX` and field-list continuation remain outside this qualification; the existing graph continuation parser is unchanged.

## Qualification scope

Compiler-generated nested type records and synthetic interleaved records were checked separately. Nested declarations preserve distinct identities and do not count as instance storage. The reader extension does not enable nested-type writing.

## Background reading

See [CodeView declarations](../../concepts/CODEVIEW.md) and [type layout](../../concepts/TYPE_LAYOUT.md).
