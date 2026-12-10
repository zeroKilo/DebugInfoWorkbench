# ABI and calling conventions

An Application Binary Interface (ABI) is the agreement that separately compiled code uses to exchange values and call functions. It covers items such as data representation, alignment, registers, stack conventions and return-value handling. A C++ declaration alone does not specify every binary-level detail.

## Source signature versus machine representation

Consider the source declaration `int GetAge(const Person* person)`. The declaration gives a return type and one explicit parameter. On a given ABI, the compiler chooses how the pointer is passed and how the return value is delivered. A member function can also have an implicit receiver (`this`). A function returning an aggregate may require caller-provided storage depending on its ABI and the type. This does not mean you should add a guessed pointer parameter to the source-level signature.

| Concept | Meaning |
| --- | --- |
| Calling convention | Agreement about argument placement, return values and preserved state |
| Receiver | Object associated with a nonstatic member function |
| Static method | Class-associated function without an implicit object receiver |
| Aggregate return | Return of a structure/class/union, whose transfer can require ABI-specific handling |
| Variadic function | Function with fixed parameters and a variable argument tail |
| Function pointer | A typed pointer to a callable signature, not merely a pointer-sized integer |
| Qualifier | Such as `const` or `volatile`; placement determines what is qualified |

For example, `const void*` and `void* const` are different declarations: one qualifies the pointee, the other qualifies the pointer itself. In a function parameter, top-level qualifiers also have language-specific signature semantics; use actual declaration evidence.

## Why the target matters

The usual Microsoft x64 convention uses register positions for initial arguments and reserves caller-provided stack space. The same C++ signature on ARM32 follows Arm's ABI, including rules for register allocation and aggregate passing. Microsoft x86 supports distinct conventions such as `__cdecl` and `__stdcall`. Do not infer a convention merely from the executable's filename or from pointer width. Floating-point ABI variants and compiler-specific C++ behavior can change the details.

The supported target matrix does not imply the same implementation of every convention on every architecture. Consult the exact profile before authoring metadata.

## How Workbench records signatures

The [CodeView chapter](CODEVIEW.md) separates procedure and member-function type records from symbols that reference them. The [PDB signature guide](../guides/pdb/FUNCTION_SIGNATURES.md) documents the opt-in v17 representation: narrowly admitted aggregate-return and constructor options, qualified void pointers, fixed-arity callable pointer parameters, explicit variadic signatures and opaque enum support. The ellipsis is represented by a trailing `T_NOTYPE` marker in admitted CodeView signatures; it is not another named fixed parameter. Unsupported ABI combinations remain held.

For ARM32 ELF, see the [DWARF generation guide](../guides/elf/DWARF_GENERATION.md) for qualified method and type relationships. The DWARF tree describes source-level parameter types; machine locations are not automatically recovered.

An independent compiler witness can establish how a declaration is encoded for a given ABI. It cannot alone prove that the declaration is the correct one for a different compiled program. See [Evidence and validation](EVIDENCE.md).

References: [Microsoft x64 calling convention](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention), [Microsoft calling and naming conventions](https://learn.microsoft.com/en-us/cpp/cpp/argument-passing-and-naming-conventions), [Arm ABI](https://github.com/ARM-software/abi-aa).
