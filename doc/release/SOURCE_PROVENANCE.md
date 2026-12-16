# Source and fixture provenance

DebugInfo Workbench for AI was developed through iterative human–AI collaboration. Project source is distributed under the [MIT license](../../LICENSE); see the README for authorship credits. This inventory describes the known provenance of the distributed materials, not a legal certification or a complete line-by-line authorship audit.

- The runtime uses Python's standard library. Development tests use pytest, installed separately. LLVM, Clang, LLD and GNU tools used for compilation or independent validation are external dependencies, not bundled distributions.
- The compiled sample files are synthetic native fixtures (including the existing E06A2 compiler-produced ARM32 Build-ID witness added in P04B and the compiler-produced PE32 function-public witness added in P07); the detached x64 executable reuses the minimal object fixture. The ARM32 virtual-table fixture has its accompanying source and source pin. See [test fixtures](../../tests/README.md) for details. Original compiler paths, producer strings and hash-pinned bytes are retained for reproducibility.
- V17 restores exact synthetic GW08–GW12 regression inputs from the hash-verified V6.146.271 archive. These are native-format test witnesses only; GW11 remains native-unqualified because LLVM rejects its historical source and candidate. See the [limitations register](../guides/pdb/EDIT_LIMITATIONS.md).
- Historical producer-profile labels and compatibility strings do not imply vendor endorsement or distribution of vendor code.
- An optional engine-package reader developed using engine implementation references is excluded because its redistribution provenance was not established. The excluded reader has no public entry point in the current release candidate. No finding of infringement is asserted.

Contribute only material you have the right to redistribute and preserve applicable third-party notices. The project does not claim affiliation with or endorsement by the vendors of referenced formats or tools. ChatGPT authorship credit is not an assertion of OpenAI copyright ownership.
