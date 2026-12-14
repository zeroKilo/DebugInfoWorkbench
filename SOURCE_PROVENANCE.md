# Source and fixture provenance

DebugInfo Workbench for AI was developed through iterative human–AI collaboration. Project source is distributed under the [MIT license](LICENSE); see the README for authorship credits. This inventory describes the known provenance of the distributed materials, not a legal certification or a complete line-by-line authorship audit.

- The runtime uses Python's standard library. Development tests use pytest, installed separately. LLVM, Clang, LLD and GNU tools used for compilation or independent validation are external dependencies, not bundled distributions.
- The ten compiled sample files are synthetic native fixtures; the detached x64 executable reuses the minimal object fixture. The ARM32 virtual-table fixture has its accompanying source and source pin. See [test fixtures](tests/README.md) for details. Original compiler paths, producer strings and hash-pinned bytes are retained for reproducibility.
- Historical producer-profile labels and compatibility strings do not imply vendor endorsement or distribution of vendor code.
- An optional engine-package reader developed using engine implementation references is excluded because its redistribution provenance was not established. Its compatibility entry point reports `PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE` without opening inputs. No finding of infringement is asserted.

Contribute only material you have the right to redistribute and preserve applicable third-party notices. The project does not claim affiliation with or endorsement by the vendors of referenced formats or tools. ChatGPT authorship credit is not an assertion of OpenAI copyright ownership.
