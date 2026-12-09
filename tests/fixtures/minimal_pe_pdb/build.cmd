@echo off
setlocal
cd /d "%~dp0"
rem Requires clang-cl and lld-link (LLVM 17 or compatible) in PATH.
clang-cl /nologo /Brepro /c /Z7 /Od /GS- /EHsc /Fo:minimal.obj minimal.cpp || exit /b 1
lld-link /nologo /machine:x64 /subsystem:console /entry:main /nodefaultlib /debug:full /Brepro /pdbaltpath:minimal.pdb /out:minimal.exe /pdb:minimal.pdb minimal.obj || exit /b 1
echo Built minimal.exe and minimal.pdb
