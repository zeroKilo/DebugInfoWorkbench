# Installation and setup

## What you need

- A computer with Python 3.10 or later. This is the **host** Python; it does not have to match the architecture of the binaries being inspected.
- A downloaded copy of this repository, extracted to a directory. On GitHub choose **Code > Download ZIP**, then extract it. Alternatively use Git to clone the repository.
- A terminal (PowerShell or Command Prompt on Windows; a terminal on Linux or macOS).

Workbench's core uses the Python standard library. There is no package installation step for normal usage. The tutorials do not require a debugger, a target compiler, or an AI account.

## Check Python

Open your terminal in the extracted repository directory (the directory containing `workbench.py`). Run:

```sh
python --version
python workbench.py --help
```

If `python` is not recognized, try `py -3` on Windows or `python3` on Linux/macOS, and use that command consistently for the tutorials. Install Python from [python.org](https://www.python.org/downloads/) or your platform's package manager if it is missing. Ensure the reported version is at least 3.10. On Windows, if using the Python launcher, `py -3 workbench.py --help` is equivalent.

The help lists three required positional arguments: input ZIP, trusted Python task and output ZIP. There are no separate PE/PDB/ELF CLI verbs.

## Optional development and verification tools

For running the repository tests, create a virtual environment:

```sh
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell, `.venv\Scripts\activate.bat` in Command Prompt or `source .venv/bin/activate` in a POSIX shell. If activation is unavailable, you can invoke the environment's Python directly (`.venv\Scripts\python.exe` on Windows or `.venv/bin/python` elsewhere).

```sh
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

For independent verification of generated files, install LLVM tools such as `llvm-pdbutil` and `llvm-dwarfdump`, or GNU binutils including `readelf`. Installation depends on your platform. These are optional for the first task, and separate from the core runtime. A successful Workbench run is not proof of independent format acceptance.

Next: [your first task](FIRST_TASK.md).
