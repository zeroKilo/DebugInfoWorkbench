# Public snapshot verification

Runtime baseline: 13.246.442 STABLE. Of the 167 baseline runtime files, 165 are byte-identical, one optional engine-specific module is omitted and `workbench/context.py` is changed only to make that optional component unavailable. All six compiled sample files are byte-identical to the private baseline.

Local environment: Python 3.13.5, Linux. Command: `PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q -p no:cacheprovider`.

Result: 118 passed, 4 subtests passed, zero failures. The new test exercises the explicit unavailable-component guard without opening inputs. The included Python sources (188 files) also parse using Python 3.10 grammar; this is not a Python 3.10 runtime test. The README quick-start and repository links are checked during packaging.

The original complete 3,887-test qualification remains a historical baseline result, not a result of this smaller public suite. No fresh full-suite replay, GitHub-hosted CI run, new independent LLVM verification, or legal redistribution clearance is claimed here.
