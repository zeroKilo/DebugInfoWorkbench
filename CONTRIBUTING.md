# Contributing to DebugInfo Workbench for AI

Human and AI-assisted contributions are welcome once the maintainers open the repository for contributions. The project has selected the [MIT License](LICENSE). Read [README.md](README.md) and [AGENTS.md](AGENTS.md) before starting.

## Report a problem or request a feature

Use the [WBCR-1 template](doc/WORKBENCH_CHANGE_REQUEST_TEMPLATE.md). Include the exact tested Workbench version and relevant tool versions, the expected and observed behavior, a minimal reproducible example, and the proposed generic behavior. Distinguish observed format evidence from inferred program semantics. Never upload proprietary binaries, private data, credentials, internal paths or files you cannot redistribute.

## Work on a change

Use a new branch or separate working copy. Preserve the three-positional CLI and existing Python contracts unless a deliberate compatibility change is approved. Add focused positive and negative regression tests. Use small original synthetic fixtures or source-backed compiler witnesses; document their provenance and reproduction commands. Keep original input files immutable and write candidate outputs separately. Do not weaken existing validation to make an unsupported record pass.

Create a virtual environment with Python 3.10+ and install pytest as a development dependency:

```sh
python -m venv .venv
# Activate using your platform's shell, then:
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

The runtime has no third-party Python package requirement. Independent native verification uses LLVM or GNU tools, depending on the format. Record the verifier version, commands, actual results and relevant limitations. A passing public test subset does not substitute for the complete historical development regression or prove actual debugger behavior.

## Submit a proposed change

Explain the problem, implementation, affected contracts, test results, compatibility impact and unresolved holds. Disclose AI assistance where useful, and review AI-generated code before submitting it. Do not include unverified claims about test results or authorship rights. Submit only material you have the right to contribute under the MIT license. Preserve applicable third-party notices and identify any separately licensed dependencies or fixtures. For now, keep contributions private until redistribution review is complete.
