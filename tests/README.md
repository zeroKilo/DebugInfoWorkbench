# Public smoke and regression tests

Run `python -m pytest tests -q` from the repository root after installing `requirements-dev.txt` in a virtual environment. The included tests exercise both formats, saved-PDB and detached DWARF generation, ASLR arithmetic, input preservation and the portable runner. Most are unchanged baseline test modules. The ASLR test module is limited to the shipped minimal native fixture and synthetic cases; a new DWARF smoke test uses existing generic metadata. The complete historical 271-module suite and evidence archive are separate, private development materials. Do not confuse these scopes.

## Sample fixture provenance

- `fixtures/minimal_pe_pdb/`: original small dependency-free C++ example, Clang/LLD 17 artifacts and a frozen source/artifact hash manifest. Build commands are included. No program execution is required.
- `fixtures/elf_arm32/`: small generic ARM32 C++ example and stripped ELF compiler output from the baseline.
- `fixtures/elf_arm32_recovered/`: small C source and its matching full/stripped ARM32 outputs, with generic metadata used for recovered symbols and detached debug information. Source and metadata originate from the frozen baseline.

The latter two fixture sets retain their historical source pins; rebuilding with another toolchain can change their hashes. The public snapshot retains these hash-pinned synthetic artifacts without editing their bytes. Some debug records contain neutral historical build-directory and toolchain paths. See [source provenance](../SOURCE_PROVENANCE.md) for the technical review and remaining rights confirmation.
