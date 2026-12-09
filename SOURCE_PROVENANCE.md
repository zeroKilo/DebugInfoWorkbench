# Source provenance and redistribution review

This is a technical inventory of the public-source edition derived from Workbench 13.246.442 STABLE, not a legal opinion, a clean-room certification, or proof of ownership.

## Included material

- Project Python source, documentation and tests derive from the frozen private Workbench development baseline and subsequent repository documentation. The known development history is iterative human/AI collaboration; the complete line-by-line authorship and external-source history has not been independently established.
- The runtime uses Python's standard library. The test dependency is pytest, obtained separately; it is not vendored. LLVM/Clang/LLD and GNU tools used for independent verification or fixture compilation are external tools, not bundled distributions.
- Six compiled sample files originate from three small, included synthetic C/C++ source files. The Windows fixture includes compiler commands and a hash manifest; the ARM fixtures retain their historical source pins and metadata. No Windows sample imports ordinary DLLs, and no ARM sample has a DT_NEEDED dependency. This does not by itself establish licensing rights. The sample binary bytes are intentionally preserved, including neutral historical compiler/build paths and producer strings, so that tests and metadata pins remain valid.
- Some historical producer-profile labels and a Clang-compatible DWARF producer string remain for compatibility. Such identifiers do not indicate endorsement or distribution of LLVM itself. Generated debug files may use the compatibility profile; the generation report documents Workbench authorship.
- No separate third-party source license header or explicit copied-code attribution was found in the included Python/C/C++ source scan. Absence of such a notice is not proof of original authorship or permission. No third-party license notices were removed to make this edition.

## Held component

An unrelated experimental engine-package/bytecode reader was developed using supplied engine implementation references. Its redistribution provenance is not established, so its implementation is excluded from this public edition. The context compatibility method raises `PUBLIC_EDITION_OPTIONAL_COMPONENT_NOT_AVAILABLE` without opening inputs. Its private implementation and evidence remain in the immutable baseline; no engine code or assets are added to the public distribution. The hold is precautionary, not a finding of infringement.

## Remaining maintainer obligations

Confirm the right to license and redistribute the included project source, documentation and sample outputs under the MIT license. If additional third-party material is identified, retain its applicable notices and obtain permission or remove it. Confirm the collective copyright attribution. The technical scan covers the exported files, not all historical conversations or possible upstream code similarity. Review the staged repository before switching visibility.

The project has no claimed affiliation with or endorsement by the vendors of referenced formats or tools. ChatGPT authorship credit is not an assertion of OpenAI copyright ownership.
