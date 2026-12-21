"""V20 P01a: LLVM/LLD 8-byte COFF short-name strlen quirk in the PSI name hash.

LLVM's GSIStreamBuilder hashes `BulkPublic::Name` via StringRef(const char*)
(strlen). A COFF short name of exactly 8 bytes has no NUL terminator, so the
hash also reads the following COFF symbol fields: the object-relative Value
(little endian, stopped at the first NUL byte). This test derives that Value
from a DBI section contribution and checks the read-only audit accepts only
the computed bucket.
"""
import struct
import pytest
from workbench import gsi_producer_audit as g
from workbench import psi_producer_audit as psi
from workbench.errors import PdbError

_SHORT = b'_abcdef1'
_PLAIN = g._hash_v1(_SHORT) % g._BUCKETS
_VALUE_BUCKET = g._hash_v1(_SHORT + b'\x10') % g._BUCKETS

class _Fake:
    def __init__(self, data):
        self.msf = self
        self._data = data

    def read_stream(self, index):
        return self._data if index == 3 else None

def _dbi(isect=1, base=0, size=0x1000):
    header = bytearray(64)
    struct.pack_into('<ii', header, 24, 0, 4 + 28)
    entry = struct.pack('<H2siiIH2sII', isect, b'\0\0', base, size, 0, 0, b'\0\0', 0, 0)
    return bytes(header) + struct.pack('<I', 0xf12eba2d) + entry

def _index(bucket, offset=1):
    bitmap = [0] * 129
    bitmap[bucket // 32] |= 1 << (bucket % 32)
    record = struct.pack('<II', offset, 1)
    return (struct.pack('<4I', 0xffffffff, 0xf12f091a, 8, 516 + 4) + record
            + struct.pack('<129I', *bitmap) + struct.pack('<I', 0))

def test_short_name_bucket_exception_comes_from_the_section_contribution():
    publics = {0: (_SHORT, 0x110e, 1, 16)}
    got = psi._coff_short_name_buckets(_Fake(_dbi()), publics)
    assert got == {0: {_PLAIN, _VALUE_BUCKET}}
    assert _VALUE_BUCKET != _PLAIN

def test_zero_value_or_other_name_length_has_no_exception():
    assert psi._coff_short_name_buckets(_Fake(_dbi()), {0: (_SHORT, 0x110e, 1, 0)}) == {}
    long_name = b'_abcdefgh'
    assert psi._coff_short_name_buckets(_Fake(_dbi()), {0: (long_name, 0x110e, 1, 16)}) == {}

def test_bucket_exception_only_applies_to_the_given_record():
    index = _index(_VALUE_BUCKET)
    names = {0: (_SHORT, 0x110e)}
    with pytest.raises(PdbError):
        g._inspect_gsi(index, names, 100)
    assert g._inspect_gsi(index, names, 100, bucket_exceptions={0: {_PLAIN, _VALUE_BUCKET}}) == (1, 1)
    with pytest.raises(PdbError):
        g._inspect_gsi(index, names, 100, bucket_exceptions={0: {_PLAIN}})
