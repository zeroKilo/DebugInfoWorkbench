# Tutorials

Run [installation](../getting-started/INSTALLATION.md) and [your first task](../getting-started/FIRST_TASK.md) before these examples if you are new to Python or Workbench.

| Tutorial | Goal | Inputs |
| --- | --- | --- |
| [PE/PDB inspection](PE_PDB_INSPECTION.md) | Read executable properties, named types and public symbols. | Included Windows EXE and PDB |
| [PDB metadata validation](PDB_METADATA_PREFLIGHT.md) | Validate source-pinned facts before generation. | Included PE and metadata |
| [Native PDB generation](PDB_GENERATION.md) | Run one generation task for x64 and x86, then inspect saved records. | Included PE sources and sealed metadata |
| [ELF inspection](ELF_INSPECTION.md) | Read an ARM32 ELF inventory and detect existing debug information. | Included stripped shared library |
| [DWARF companion](ELF_DWARF_COMPANION.md) | Generate a separate debug file using supplied, source-pinned metadata. | Included ELF and typed catalog |

All examples work on the distributed neutral fixtures without executing target programs. The PE and ELF readers operate on different supported formats, not on all arbitrary binaries. Follow the [glossary](../concepts/GLOSSARY.md) for unfamiliar terms.
