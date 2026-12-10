# Types, memory layout and dependencies

A type says how to interpret a value. A layout says how a particular ABI and compiler arrange an object in memory. Knowing that a field is called `value` does not tell you its width, signedness, offset or alignment.

## A small real structure

The repository's [minimal.cpp](../../tests/fixtures/minimal_pe_pdb/minimal.cpp) declares an `ExampleRecord` with a four-byte unsigned integer, a one-byte enum and three reserved bytes. The source checks that its total size is eight bytes; the matching PDB describes the following layout:

```text
Byte offset     0   1   2   3   4   5   6   7
              +---------------+---+-----------+
ExampleRecord |     value     | s | reserved  |
              +---------------+---+-----------+
                uint32        enum   uint8[3]
```

`reserved` is an explicit array, not inferred padding. The field starts at offset 5, and its three elements end at the end of the object. The PDB's offsets can be inspected with the runnable [CodeView example](CODEVIEW.md#a-real-forward-declaration-and-complete-definition).

In contrast, an illustrative structure with `uint8 tag` at offset zero and a four-byte integer at offset four may have three padding bytes between them. The object can also contain tail padding so consecutive array elements meet their alignment requirements. Use actual ABI/compiler evidence, not a rule that all gaps are padding. Packed layouts may differ.

## The important distinctions

| Type construct | What must be established |
| --- | --- |
| Integer / floating value | Width, encoding and signedness where applicable |
| Pointer / reference | Target ABI, width, referent and qualifiers |
| Array | Element type, count and total extent |
| Struct / class | Identity, total size, member offsets and relevant base/layout properties |
| Union | Overlapping alternatives, total size and relevant alignment |
| Enum | Integral representation, identity and enumerators if known |
| Function type | Return type, parameters, calling convention and owner/receiver where applicable |
| Bitfield | Storage container, bit position and bit width; compiler-specific details |

An enum with an established underlying width but unknown enumerators need not be fabricated as a complete enum. The supported opaque-enum profiles describe precisely which signature positions can use such evidence.

## Forward declarations and dependency graphs

A forward declaration establishes an identity without a full layout. For example, a linked-list node can contain a pointer to another node. The pointer has a known width before the referent is complete. An inline by-value `Node` member in `Node` would instead create an impossible infinitely recursive storage layout.

```text
  Container ── by-value ──> Record ── by-value ──> enum
                               │
                               └── pointer ──> Node (may be forward)
                                                  │
                                                  └── pointer to Node
```

Resolve by-value dependencies before qualifying complete containing objects. Pointer cycles can be valid if the referenced identities and pointer representation are established. Typedefs and qualifiers also need correct references. Two types sharing a short name are not necessarily the same type; namespace, scope, unique identity and build all matter.

## Workbench scope

The [fresh type graph guide](../guides/pdb/FRESH_TYPE_GRAPH_GUIDE.md) shows how a reserved identity can be completed in a standalone TPI candidate. For ELF use [metadata preflight](../guides/elf/DWARF_METADATA_PREFLIGHT.md) and [DWARF generation](../guides/elf/DWARF_GENERATION.md). These profiles admit particular layouts and reject other cases. A complete field-list decode does not guarantee that all original members were recovered. An unsupported or unproven field stays unresolved.

The [metadata reference](../schemas/INDEX.md) is the entry point for exact input contracts. Refer to the platform ABI for alignment and layout rules; see [ABI and calling conventions](ABI.md) and [external references](../references/INDEX.md).
