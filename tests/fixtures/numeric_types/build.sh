set -eu
python3 make.py
for a in x86 x64; do
    case $a in
    x86) triple=i686-pc-windows-msvc ;;
    x64) triple=x86_64-pc-windows-msvc ;;
    esac
    "$ZIG" -cc1 -triple "$triple" -debug-info-kind=standalone -gcodeview -emit-obj -O0 -x c++ -fms-extensions -o dense.obj dense.cpp
    "$ZIG" lld-link /machine:$a /debug:full /pdb:dense-$a.pdb /out:dense-$a.exe /entry:entry /subsystem:console /nodefaultlib /opt:noref /opt:noicf /Brepro /pdbaltpath:dense-$a.pdb dense.obj
done
