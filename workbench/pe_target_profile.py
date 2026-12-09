"""Explicit, fail-closed Windows PE/CodeView target profiles.

V12 R002 foundation. This module describes *validated target geometry*;
it does not authorize x86 PDB generation by existing x64-only writers.
Compiler-produced 32-bit Clang/LLD evidence is recorded separately.
"""
from dataclasses import dataclass

from .errors import PdbError


@dataclass(frozen=True)
class PETargetProfile:
    name: str
    machine: int
    pe_kind: str
    pointer_size: int
    cv_near_pointer_kind: int
    cv_compiler_cpu: int
    cv_calling_conventions: tuple[int, ...]


WINDOWS_X64 = PETargetProfile(
    name='windows_x64', machine=0x8664, pe_kind='PE32+',
    pointer_size=8, cv_near_pointer_kind=0x0c,
    cv_compiler_cpu=0x00d0, cv_calling_conventions=(0x00,),
)

# x86 witness: clang-cl i686 + lld-link, PDB DBI machine 0x014c;
# near32 LF_POINTER kind 0x0a, size 4; LF_PROCEDURE call values
# 0x00 (cdecl), 0x07 (stdcall), 0x04 (fastcall), LF_MFUNCTION 0x0b
# (thiscall). Clang emits S_COMPILE3 CPU 0x07 for the compilation unit;
# LLD emits 0x03 for its linker module. We choose the conservative
# CV_CFL_80386/0x03 baseline for *new* output, not compiler provenance.
WINDOWS_X86 = PETargetProfile(
    name='windows_x86', machine=0x014c, pe_kind='PE32',
    pointer_size=4, cv_near_pointer_kind=0x0a,
    cv_compiler_cpu=0x0003,
    cv_calling_conventions=(0x00, 0x04, 0x07, 0x0b),
)


def for_pe(pe, *, allow_x86=False):
    """Select from a parsed PE; x86 opt-in is mandatory during V12 work.

    Reject architecture mismatches and unknown targets rather than treating
    arbitrary PE32 images as qualified x86 PDB-generation candidates.
    """
    for profile in (WINDOWS_X64, WINDOWS_X86):
        if pe.machine == profile.machine:
            if pe.pe_kind != profile.pe_kind:
                raise PdbError('PE_TARGET_MACHINE_KIND_MISMATCH')
            if profile is WINDOWS_X86 and not allow_x86:
                raise PdbError('PE_TARGET_X86_NOT_YET_ENABLED')
            return profile
    raise PdbError('PE_TARGET_UNSUPPORTED_MACHINE')
