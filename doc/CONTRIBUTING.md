# Contributing to DebugInfo Workbench for AI

Human and AI-assisted contributions are welcome. The project uses the [MIT License](../LICENSE). Read [README.md](../README.md) and [AGENTS.md](../AGENTS.md) before starting.

## Report a problem or request a feature

Use the [WBCR-1 template](WORKBENCH_CHANGE_REQUEST_TEMPLATE.md). Include the exact tested Workbench version and relevant tool versions, the expected and observed behavior, a minimal reproducible example, and the proposed generic behavior. Distinguish observed format evidence from inferred program semantics. Never upload proprietary binaries, private data, credentials, internal paths or files you cannot redistribute.

## Work on a change

Use a new branch or separate working copy. Preserve the three-positional CLI and existing Python contracts unless a deliberate compatibility change is approved. Add focused positive and negative regression tests. Use small original synthetic fixtures or source-backed compiler witnesses; document their provenance and reproduction commands. Keep original input files immutable and write candidate outputs separately. Do not weaken existing validation to make an unsupported record pass.

Create a virtual environment with Python 3.10+ and install pytest as a development dependency:

```sh
python -m venv .venv
# Activate using your platform's shell, then:
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

The runtime has no third-party Python package requirement. Independent native verification uses LLVM or GNU tools, depending on the format. Record the verifier version, commands, actual results and relevant limitations. A passing public test subset does not substitute for broader format qualification or prove actual debugger behavior.

For API or metadata changes, update the shared documentation and include a reproducible example. See [writing documentation](contributing/DOCUMENTATION.md) for the reference entry format.

## Python source spacing

Use exactly one blank line between consecutive function or method definitions, including nested sibling definitions. Keep decorators attached; preserve intentional comment blocks and other statement boundaries. This compact repository convention intentionally differs from PEP 8 top-level spacing. The public suite includes `tests/test_function_spacing.py`. Regenerate the API, schema and returned-record inventories when source lines move; refresh authored implementation links as well.

## Submit a proposed change

Explain the problem, implementation, affected contracts, test results, compatibility impact and unresolved holds. Disclose AI assistance where useful, and review AI-generated code before submitting it. Do not include unverified claims about test results or authorship rights. Submit only material you have the right to contribute under the MIT license. Preserve applicable third-party notices and identify any separately licensed dependencies or fixtures.
