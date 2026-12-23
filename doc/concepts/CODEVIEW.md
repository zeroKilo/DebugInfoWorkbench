# CodeView: types, identities and symbols

CodeView is a native debug-record representation. A record begins with framing that lets a reader identify its kind and extent. The meaning of the remaining bytes depends on that kind. CodeView records occur in native object files and PDB streams; their surrounding containers and permitted contexts differ.

## Reading a type graph

A TypeIndex refers to a type, not a memory address. Simple types use reserved encodings; indexed records in conventional TPI begin at `0x1000`. Record indices belong to a particular type namespace. A graph may contain one record referring to another, and a field list can contain multiple declarations.

| Example record | Purpose |
| --- | --- |
| `LF_STRUCTURE`, `LF_CLASS`, `LF_UNION` | Aggregate type declaration or definition |
| `LF_ENUM` | Enum identity and underlying representation |
| `LF_FIELDLIST` | Collection of field/declaration records |
| `LF_MEMBER` | Instance field, with type and offset |
| `LF_NESTTYPE` | Nested type declaration; not an instance field |
| `LF_POINTER`, `LF_MODIFIER`, `LF_ARRAY` | Derived type expressions |
| `LF_ARGLIST` | Ordered argument type references |
| `LF_PROCEDURE`, `LF_MFUNCTION` | Free or member function type |
| `LF_FUNC_ID`, `LF_MFUNC_ID` | Function item identities, in appropriate item contexts |

A type index used in an IPI context is not automatically interchangeable with the same number in TPI. Record kind and reference field determine the appropriate namespace.

```text
Illustrative relationship (not literal type indices)
  aggregate definition --> field list --> member --> member type
  procedure type -------> argument list --> argument types
       ^
       │
  procedure symbol (or item identity referring to its type)
```

## A real forward declaration and complete definition

The compiler fixture has two `ExampleRecord` entries. Use the supported type reader rather than deduplicating solely by spelling:

```python
from workbench.pdb import PDB
from workbench.types import TypeIndex

with PDB('tests/fixtures/minimal_pe_pdb/minimal.pdb') as pdb:
    types = TypeIndex.from_pdb(pdb)
    rows = types.find('ExampleRecord')
    assert [(r.index, r.forward) for r in rows] == [(0x1000, True), (0x1009, False)]
    complete = types.find('ExampleRecord', include_forward=False)[0]
    fields, decoded = types.members(complete)
    assert decoded and complete.size == 8
    assert [(f.name, f.offset) for f in fields] == [('value', 0), ('state', 4), ('reserved', 5)]
    print(hex(complete.index), complete.size)
```

Expected output: `0x1009 8`. `decoded` means this field-list reader decoded the supported declaration sequence; it is not proof of ABI completeness for an arbitrary target. Other records may use unsupported forms. Type identity and layout need their own evidence.

## Symbols describe program entities

| Example symbol kind | Meaning |
| --- | --- |
| `S_PUB32` | A public name and section-relative location, without a type-index field |
| `S_LPROC32`, `S_GPROC32` | Procedure records with type references and encoded extents |
| `S_LPROC32_ID`, `S_GPROC32_ID` | Procedure variants with item identity references |
| `S_LDATA32`, `S_GDATA32` | Typed data records with distinct local/global semantics |
| `S_PROCREF` and related references | References to other symbol records, not additional independent functions |

Do not infer original module ownership, linkage or a complete signature from a public record alone. A name without a type may be useful; inventing a linkage just to attach a type is not justified. See [Scoped data](../guides/pdb/SCOPED_DATA.md) for the Workbench's bounded native and companion cases, [Nested types](../guides/pdb/NESTED_TYPES.md) for non-instance declarations, and [Function signatures](../guides/pdb/FUNCTION_SIGNATURES.md) for opt-in signature features.

These record descriptions are general orientation, not a list of all supported writer forms. Consult the profile-specific guides. The [CodeView reader](../../workbench/codeview.py) and [type lookup](../../workbench/types.py) implement the corresponding Workbench operations.

## Module-procedure member `this` locals

A module procedure's LF_MFUNCTION type alone did not make IDA 7.7 apply an implicit `this`: its PDB plugin looks for a `this` data child inside the procedure scope. `Editor.associate_verified_procedure(..., this_register=..., this_offset=...)` inserts an `S_REGREL32` `this` record before the procedure's `S_END` for a newly authored non-static member LF_MFUNCTION and uses the caller-verified local location (MSVC x64 zero-argument control: register 0x14f = RSP, offset 8); the record's type is the LF_MFUNCTION this-pointer type. The insertion grows the module stream, so following scope pParent/pEnd/pNext references, the same module's S_PROCREF/S_LPROCREF module offsets and that module's DBI cbSyms shift together. The lower-level steps are public as `module_symbols.insert_this_local`, `adjust_procref_module_offsets` (pass `module_index` for multi-module symbol streams) and `adjust_dbi_module_cbuf_syms`. The hook only patches an existing untyped module procedure slot; already-typed procedures cannot be re-typed. Register, offset and this type remain caller-supplied evidence and no S_FRAMEPROC is written.

References: [LLVM type records](https://llvm.org/docs/PDB/CodeViewTypes.html), [LLVM symbol records](https://llvm.org/docs/PDB/CodeViewSymbols.html), [TPI and IPI](https://llvm.org/docs/PDB/TpiStream.html).
