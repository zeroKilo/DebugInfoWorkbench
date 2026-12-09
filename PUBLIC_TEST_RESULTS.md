# Public regression results

Runtime version: 13.246.442. The native PE/PDB and ELF/DWARF implementation, included tests and six compiled fixtures are unchanged by this documentation update.

Local verification: Python 3.13.5 on Linux, `python -m pytest tests -q -p no:cacheprovider`.

- 118 tests passed, with 4 additional passing subtests and no failures.
- README quick-start completed successfully.

The included suite covers selected native debug-information workflows and the unavailable-component guard. The historical 3,887-test result is not a result of this public suite. These results do not constitute fresh full-suite or independent LLVM/GNU qualification, or a new hosted CI run.
