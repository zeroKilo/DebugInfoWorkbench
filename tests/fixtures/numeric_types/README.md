# Compiler fixtures for numeric type edits

`make.py` generates a small C++ translation unit for each clean build. `Dense` contains 4,097 eight-byte scalar fields and has size 32,776. On both architectures the full owner is TPI `0x100A`. Its field list `0x1009` ends in `LF_INDEX` with a two-byte reserved field and a link to `0x1008`. The reader needs both fragments. The editor leaves them intact while renaming `Pair.x`, supplying a test layout for the `Pending` forward declaration and adding `AddedPair`. The latter two declarations are controlled editing inputs.

To reproduce the files, copy `build.sh` and `make.py` into a fresh `/tmp/wb-v18-p05b` directory. The working directory and tool invocation can affect debug paths. Use the Linux x86-64 Zig 0.14.1 distribution with its bundled Clang and LLD 19.1.7. From that directory run the following commands, setting `ZIG_ROOT` to the distribution directory first.

```sh
cp "$ZIG_ROOT/zig" ./zig
export ZIG=./zig ZIG_LIB_DIR="$ZIG_ROOT/lib"
sh build.sh
sha256sum dense-*.pdb
```

| File | SHA-256 |
|---|---|
| `dense-x86.pdb` | `477ae88f0d5ae2c968b3a7c69be6af63ef15cb5805225477357d06bf69e9ac09` |
| `dense-x64.pdb` | `08a7ce62e10826d95fdc07fffa2b0bc6cd7e7286512bf8df748a0acc216a16ee` |

The build also creates PE companions for offline inspection. No executable needs to run. The two PDBs under version control are enough to run the regression tests.
