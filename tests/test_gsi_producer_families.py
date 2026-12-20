"""Producer GSI audit accepts local symbol families and compiler reference counts."""
import struct
from pathlib import Path

import pytest

from workbench import gsi_producer_audit as audit
from workbench.errors import PdbError
from workbench.pdb import PDB

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / 'tests/fixtures/module_procedures/multi-x64.pdb'

def test_producer_gsi_local_families_and_reference_counts():
    with PDB(FIX) as db:
        dbi = db.dbi()
        raw = db.msf.read_stream(dbi['symbol_stream'])
        index = db.msf.read_stream(dbi['global_stream'])
    names, families, publics, total = audit._symbol_names(raw, 100000)
    assert families == {'S_LPROCREF': 2, 'S_PROCREF': 5}
    assert len(names) == 7 and total == len(names) + publics
    changed = bytearray(index)
    struct.pack_into('<I', changed, 16 + 4, 7)  # first record: cref 1 -> 7
    count, buckets = audit._inspect_gsi(bytes(changed), names, 100000)
    assert count == 7
    with pytest.raises(PdbError, match='PRODUCER_GSI_'):
        audit._inspect_gsi(bytes(changed), names, 100000, canonical=True)

def test_local_data_and_thread_symbols_share_the_data_layout():
    def sym(kind, body):
        n = len(body) + 4
        body += bytes((-n) % 4)
        return struct.pack('<HH', len(body) + 2, kind) + body
    data = sym(0x110c, struct.pack('<IIH', 0x74, 0x40, 2) + b'local\0')
    tls = sym(0x1113, struct.pack('<IIH', 0x74, 0x50, 3) + b'thread\0')
    names, families, publics, total = audit._symbol_names(data + tls, 100)
    assert families == {'S_GTHREAD32': 1, 'S_LDATA32': 1}
    assert [v[0] for v in names.values()] == [b'local', b'thread']
