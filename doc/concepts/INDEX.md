# Understand the formats and concepts

You do not need to memorize a binary format to use Workbench. Start with the problem you are trying to solve, then read the relevant chapter. Each chapter explains the general concept first and separates it from the particular operations supported by Workbench.

## Learning path

| Chapter | Question it answers |
| --- | --- |
| [Debug information](DEBUG_INFORMATION.md) | What was lost when my program was compiled or stripped? |
| [Addresses and ASLR](ADDRESSES.md) | Why do my file, disassembler and debugger show different addresses? |
| [PE](PE.md) | How is a Windows executable organized? |
| [PDB and MSF](PDB.md) | How are types and symbols stored in a native Windows PDB? |
| [CodeView](CODEVIEW.md) | What does a type index or symbol record actually mean? |
| [ELF](ELF.md) | What are sections, segments and symbol tables in an ELF file? |
| [DWARF](DWARF.md) | How does an ELF debug companion describe a function or type? |
| [Types and memory layout](TYPE_LAYOUT.md) | How do fields, alignment, padding and forward declarations fit together? |
| [ABI and calling conventions](ABI.md) | Why must a function signature match its target platform? |
| [Evidence and validation](EVIDENCE.md) | How can I tell whether reconstructed information is justified? |

Use the [glossary](GLOSSARY.md) to look up unfamiliar terms, the [tutorials](../tutorials/INDEX.md) for executable examples, and the [API reference](../API_REFERENCE.md) to find implementation entry points. The [external references](../references/INDEX.md) lead to specifications and tools for more detail.

The diagrams are simplified teaching diagrams, not complete on-disk layouts. The examples marked as runnable can be executed from the repository root with Python using the included neutral fixtures. No target programs need to be executed. The descriptions of general formats are not claims of comprehensive reader or writer support.
