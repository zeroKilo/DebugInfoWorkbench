# x86 compiler PDB base

Exact P01 Clang/LLD 17 `medium-x86.pdb` witness, SHA-256 `0eac5660b699b916551637be0363f7b7075d5433431c1e165c098422df83b989`. The P05A2a tests append controlled S_LPROC32/S_GPROC32 records to the existing shared symbol stream. Those appended records are test-only, not compiler-emitted procedure identities. The original C++ source and compiler provenance are preserved in the qualification evidence. No executable execution is required.
