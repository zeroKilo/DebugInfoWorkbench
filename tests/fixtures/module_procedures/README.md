# Two object files with global and local procedures

These two small, original programs are for static inspection. Each build links the same two C++ translation units. Each object defines a file-local `helper`. Two overloads of `scale` reside in the second object, and `alpha` contains a lexical block with its own `S_END`. Both objects use the same stream-relative starting offset for their first procedure. A name or an offset alone cannot identify the record.

The fixtures were built for x64 and x86 with the Clang 19.1.7 front end and LLD 19.1.7 provided by Zig 0.14.1. No fixture executable was run. The two PDBs are pinned in `tests/test_module_procedure_audit.py`. Only PDBs and source are needed for regression tests.

To rebuild, copy the two C++ files and `build.sh` to a fresh directory, point `ZIG` at the Zig executable and run `sh build.sh`. The pinned invocation used `/tmp/wb-v18-p05a2c` and a local `./zig` executable with `ZIG_LIB_DIR` set to the installation's lib directory. PDBs contain build paths. A different toolchain or directory can change the hashes. Never replace the pinned copies during a test.

| Record | x64 | x86 |
|---|---:|---:|
| Global references | 5 | 5 |
| Local references | 2 | 2 |
| Code modules | 2 | 2 |
| Line ranges | 7 | 7 |

The third DBI descriptor is the linker module. Run the developer audit described in [the editing limits guide](../../../doc/guides/pdb/EDIT_LIMITATIONS.md#v18-p05a2c-module-procedure-inspection) to inspect the records.
