# Identical code folding (ICF) public alias fixture

Original source and static compiler output generated with Clang/LLD 17. No executable execution is required. The two functions `folded_a` and `folded_b` have different public names but identical section/offset after `/opt:icf`. The fixture is a test of retaining existing aliases, not permission to add an alias at an occupied address.

```sh
clang-cl /nologo /c /Z7 /O2 /Gy /GS- /GR- /EHsc /Foaliases.obj aliases.cpp
lld-link /debug:full /pdb:aliases.pdb /out:aliases.exe /entry:entry /subsystem:console /nodefaultlib /opt:noref /opt:icf /Brepro aliases.obj
```

Compiler paths and timestamps can affect regenerated PDB identities; the distributed fixture is the pinned regression input.

The x86 witness uses the same source, with `--target=i686-pc-windows-msvc` and `/Foaliases-x86.obj` on compilation and `/machine:x86 /safeseh:no /pdb:aliases-x86.pdb /out:aliases-x86.exe` replacing the corresponding link arguments. Both are from the same compiler family, not evidence for a distinct producer.
