#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# Requires clang-cl and lld-link (LLVM 17 or compatible) in PATH.
clang-cl /nologo /Brepro /c /Z7 /Od /GS- /EHsc /Fo:minimal.obj minimal.cpp
lld-link /nologo /machine:x64 /subsystem:console /entry:main /nodefaultlib /debug:full /Brepro /pdbaltpath:minimal.pdb /out:minimal.exe /pdb:minimal.pdb minimal.obj
