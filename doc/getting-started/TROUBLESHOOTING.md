# Troubleshooting and debugging tasks

## Start with the actual error

Check the terminal and output ZIP before trying to change your task. The CLI has three outcomes:

| Exit code | Typical message | Meaning |
| --- | --- | --- |
| 0 | `PASS: output.zip` | Task completed; inspect its actual report and any held records. |
| 2 | `TASK FAILED: output.zip` | Task raised an exception or an input-preservation check failed. The runner writes failure diagnostics instead of declared candidate files. |
| 1 | `ERROR: ...` | Runner, archive or output setup/finalization failed; a new output archive is not guaranteed. |

The argument parser may also exit with code 2 for incorrect command-line arguments without producing a result ZIP. Always check that an output archive belongs to this run (use a fresh name). Unhandled exceptions outside the normal error handlers may produce a terminal traceback instead.

## Read a Python traceback

You can reproduce a task failure with the input from [your first task](FIRST_TASK.md). Save this intentionally failing teaching example as `missing_file_task.py`:

```python
def main(ctx):
    ctx.emit.json("findings/before.json", {"started": True})
    ctx.require_file("missing.exe")
```

Run:

```sh
python workbench.py first-input.zip missing_file_task.py failed-output.zip
```

The expected exit code is 2. Open `diagnostics/traceback.txt` inside `failed-output.zip`. The final line contains `Required input file is missing: missing.exe`. The traceback above it shows the call in the task and the Workbench function that raised the error. `findings/before.json` is not published; the failure archive contains the diagnostics, report and manifest. Replace `missing.exe` with `minimal.exe` to fix the intentionally incorrect input name, then run with a fresh output filename.

## Common problems

| Symptom | What to check |
| --- | --- |
| Python or `workbench.py` not found | Python installation and your terminal's current directory. |
| `Missing entry` / `Required input file is missing` | Inspect the ZIP member list (`python -m zipfile -l first-input.zip`); check spelling, case and folders. |
| Archive rejected | Use ordinary file entries, portable names, no duplicate/case-colliding paths, and no encrypted members; verify any included manifest. |
| Source identity mismatch | You may have supplied a different build or stale metadata. Check the actual SHA-256, architecture and section geometry; do not simply repin unrelated bytes. |
| Unsupported schema/profile/type | Compare the metadata against the exact supported profile and existing validator. A reader accepting a record does not imply writer support. |
| `TypeError` or `AttributeError` | Check the actual API signature and returned object. AI-generated code may call an invented method or confuse dictionaries and attributes. |
| Successful run but missing types or symbols | Read counts, record coverage and hold reasons in the output report. A successful run only means the task completed. |
| Debugger displays unexpected addresses | Check source identity, address coordinate system and loaded image base. The [ASLR guide](../guides/pe/ASLR_ADDRESS_VALIDATION.md) covers bounded offline checks, not live attachment. |

## Debugging in an editor

Open the repository as a Python project in your preferred editor. Set the script/program to `workbench.py`, the working directory to the repository root and the three arguments to your input ZIP, task script and new output ZIP. Set a breakpoint inside `main(ctx)` in your task, then start the editor's Python debugger. Inspect the values returned by each call, and step into the library when necessary. Avoid changing input files while stopped.

For quick diagnosis, add `ctx.report.note(...)` or `ctx.report.metric(...)` before a suspect operation. If a task fails, those notes are retained in the report, but ordinary declared outputs are discarded. Use `print(...)` to see live diagnostics in the terminal. Report metrics accept only scalar values; put structured data in `ctx.emit.json(...)`.

Review AI-generated tasks for unsupported API names, incorrect filenames, stale pins, unsafe output paths, unsupported architectures and guessed layouts. Prefer a small read-only task first; use known fixture metadata to learn generation. The [API reference](../API_REFERENCE.md) and [metadata reference](../schemas/INDEX.md) identify available contracts.

If a reproducible tooling defect remains, see [contribution guidelines](../../CONTRIBUTING.md) and submit a minimal neutral reproduction, not confidential program files.
