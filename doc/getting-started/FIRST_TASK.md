# Your first Python task

This tutorial uses only Python and files included in the repository. No compiled program is executed. Start in the repository root, and use unused input and output filenames.

## 1. Prepare an input ZIP

Workbench tasks receive an archive of input files. Create one using Python's built-in ZIP command:

```sh
python -m zipfile -c first-input.zip tests/fixtures/minimal_pe_pdb/minimal.exe tests/fixtures/minimal_pe_pdb/minimal.pdb
python -m zipfile -l first-input.zip
```

The archive contains `minimal.exe` and `minimal.pdb` at its root. A task requests these **archive member names**, not their original filesystem paths. You can also use your operating system's ZIP tool, provided the names match. The input archive is read and hashed before the task runs.

## 2. Write a task

Open a text editor, create `first_task.py` in the repository root, and save the following:

```python
def main(ctx):
    ctx.set_mode("research")
    names = ctx.files.list()
    ctx.emit.json("findings/files.json", {"files": names})
    ctx.report.metric("input_files", len(names))
    ctx.report.note("Listed the archive without executing the program.")
```

This task uses Python's normal function syntax. `main(ctx)` is the entry point called by Workbench. `ctx` is the context object providing services; `ctx.files` lists and reads inputs, `ctx.emit` declares output files, and `ctx.report` builds a human-readable report. The optional research mode adds workflow guards; it is **not** a security sandbox.

## 3. Run it

```sh
python workbench.py first-input.zip first_task.py first-output.zip
```

You should see `PASS: first-output.zip`. Open the output ZIP (or list it with `python -m zipfile -l first-output.zip`). It contains:

| Member | What it means |
| --- | --- |
| `findings/files.json` | Your task's own JSON result, listing two input members. |
| `results/report.md` | Human-readable status, input hashes, metrics and notes. |
| `results/manifest.json` | Machine-readable status, input hashes, metrics and output file inventory with sizes and hashes. |

The JSON result contains `files` with `minimal.exe` and `minimal.pdb`; the report metric `input_files` is `2`. File order is stable. Hashes depend on the input archive and script bytes; they need not match another user's archive.

## 4. Read some actual debug information

Run the included [PE/PDB inspection tutorial](../tutorials/PE_PDB_INSPECTION.md) against the same pair. It shows how to open a parsed executable and PDB, obtain named types and public symbols, and write selected values to JSON. You can also start with [ELF inspection](../tutorials/ELF_INSPECTION.md).

## Why a task script instead of many commands?

A script can combine operations, apply its own logic, choose report fields and explicitly control candidate generation. Workbench keeps the same command line regardless of the domain. Most readers and generators also have direct Python APIs; see the [API reference](../API_REFERENCE.md).

Only run trusted Python tasks. Review any AI-generated script first. Do not use valuable originals as output paths; keep backups. A task is arbitrary Python and can bypass the runner's workflow guards. See [troubleshooting](TROUBLESHOOTING.md) to understand failures.
