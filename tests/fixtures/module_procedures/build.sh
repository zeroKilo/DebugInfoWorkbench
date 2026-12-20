#!/bin/sh
# Use Zig 0.14.1 (Clang and LLD 19.1.7) and a fresh working directory.
set -eu
zig_tool=${ZIG:-zig}
for machine in x64 x86; do
    case "$machine" in
        x64) target=x86_64-pc-windows-msvc ;;
        x86) target=i686-pc-windows-msvc ;;
    esac
    for unit in alpha beta; do
        "$zig_tool" -cc1 -triple "$target" -debug-info-kind=standalone -gcodeview \
            -emit-obj -O0 -x c++ -fms-extensions -o "$unit.obj" "$unit.cpp"
    done
    "$zig_tool" lld-link /machine:"$machine" /debug:full /pdb:"multi-$machine.pdb" \
        /out:"multi-$machine.exe" /entry:entry /subsystem:console /nodefaultlib \
        /opt:noref /opt:noicf /Brepro /pdbaltpath:"multi-$machine.pdb" alpha.obj beta.obj
done
