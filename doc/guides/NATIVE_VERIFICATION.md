# Independent native readback

The Workbench validates metadata and saves debug information. That is not the same as checking the output with a separate native reader. Use this optional repository utility after extracting a saved candidate from the result ZIP. It is not a new task-runner verb.

Install trusted LLVM command-line tools (`llvm-pdbutil`, `llvm-dwarfdump`) and GNU `readelf` on your machine, or point `--llvm-dir` at the directory containing the LLVM executables. No runtime Python dependency is added. The utility reads the file signature, not just its extension, and never executes the candidate.

```sh
python tools/verify_native.py candidate/image.pdb --logs pdb-readback
python tools/verify_native.py candidate/library.so.debug --logs dwarf-readback
```

You can optionally add `--expected-sha256 HASH` using the `sha256` from the builder's save report, and `--timeout 120` to allow longer checks. The command prints a JSON report. The optional logs directory must be new; full stdout/stderr logs and their hashes are retained there. Without it, temporary logs are discarded.

For MSF7 PDB, the check is `llvm-pdbutil dump --all`. For ELF, the checks are `llvm-dwarfdump --verify` and `readelf -W -h -S -s -n --debug-dump=info`. The utility records the exact input hash, the tool executable hashes, per-tool result and return code, and checks that the candidate did not change across readback. A nonzero exit, stderr diagnostics, missing tools, timeout or missing LLVM DWARF completion marker cannot produce a passing aggregate report. The command exits zero only when all required checks pass and the file is unchanged. The output JSON identifies missing tools as `UNAVAILABLE`, not as a successful check.

A passed report means these specific independent readers accepted the file, not that every source declaration is true, the output matches an intended executable, or a particular debugger imports every record. In particular PDB dump readback is not a formal PDB verifier, and an ELF file without any DWARF may legitimately pass (for example a symbol-only companion). Check actual content and source evidence separately. `seed_promotion_authorized` is always false. Do not use this utility as a sandbox or assume it protects against concurrent mutation; run it on a stable candidate with trusted installed tools.
