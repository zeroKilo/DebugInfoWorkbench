"""WB-12: independent MSF page-order oracle and bounded read coalescing."""
from pathlib import Path
import hashlib
import struct
import tempfile
import unittest
from workbench import msf
from workbench.errors import PdbError


def make_scrambled(source, target):
    """Reorder physical blocks and patch directory; retain all logical bytes."""
    with msf.MSF(source) as m:
        assert len(m.streams) == 1
        size, original_pages = m.streams[0]
        pages = list(original_pages)
        n = len(pages)
        assert n > 512
        # An alternating two-half permutation is never physically contiguous.
        half = (n + 1) // 2
        permuted = []
        for i in range(half):
            permuted.append(pages[i])
            if i + half < n:
                permuted.append(pages[i + half])
        raw = bytearray(Path(source).read_bytes())
        snapshot = bytes(raw)
        for logical_index, physical_page in enumerate(permuted):
            original_page = pages[logical_index]
            raw[physical_page * m.block_size:(physical_page + 1) * m.block_size] = (
                snapshot[original_page * m.block_size:(original_page + 1) * m.block_size])
        # Directory fits one page by construction; patch physical page indexes.
        directory_page = struct.unpack_from('<I', raw, m.block_map * m.block_size)[0]
        directory_start = directory_page * m.block_size
        assert m.dir_size < m.block_size
        assert struct.unpack_from('<I', raw, directory_start)[0] == 1
        index_start = directory_start + 8  # count + one stream length
        for i, physical in enumerate(permuted):
            struct.pack_into('<I', raw, index_start + 4 * i, physical)
        Path(target).write_bytes(raw)
        return size, n


class MSFCoalescingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='wb12-msf-')
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        # Large enough to cross bounded-read limit; deterministic nonrepeating bytes.
        self.payload = hashlib.shake_256(b'WB12 deterministic stream').digest(4096 * 635 - 19)
        self.normal = self.tmp / 'contiguous.pdb'
        self.fragmented = self.tmp / 'fragmented.pdb'
        msf.rebuild([self.payload], self.normal)
        make_scrambled(self.normal, self.fragmented)

    def _page_oracle(self, m, index):
        size, pages = m.streams[index]
        raw = m.path.read_bytes()
        return b''.join(raw[p * m.block_size:(p + 1) * m.block_size]
                        for p in pages)[:size]

    def test_full_stream_equivalence_both_physical_layouts(self):
        for path in (self.normal, self.fragmented):
            with self.subTest(path=path.name), msf.MSF(path) as m:
                oracle = self._page_oracle(m, 0)
                self.assertEqual(self.payload, oracle)
                self.assertEqual(oracle, m.read_stream(0))
                self.assertEqual(oracle, b''.join(m.iter_stream_chunks(0)))
                self.assertEqual(oracle, m.read_stream_range(0, 0, len(oracle)))
                for chunk in (4096, 4097, 9973, 64 * 1024, 1024 * 1024):
                    self.assertEqual(oracle, b''.join(m.iter_stream_chunks(0, chunk)))

    def test_bounded_ranges_cross_block_and_coalescing_boundaries(self):
        for path in (self.normal, self.fragmented):
            with self.subTest(path=path.name), msf.MSF(path) as m:
                for offset, length in ((0, 0), (0, 1), (4095, 2),
                                       (100, 4096), (4093, 1048576),
                                       (1048575, 1048579), (len(self.payload)-1, 1),
                                       (len(self.payload), 0), (0, len(self.payload))):
                    self.assertEqual(self.payload[offset:offset+length],
                                     m.read_stream_range(0, offset, length))

    def test_physical_coalescing_reduces_read_calls_only_when_contiguous(self):
        totals=[]
        for path in (self.normal, self.fragmented):
            with msf.MSF(path) as m:
                calls=[]
                original=m._read
                def counted(offset, length):
                    calls.append((offset, length))
                    return original(offset,length)
                m._read=counted
                self.assertEqual(m.read_stream(0), self.payload)
                self.assertTrue(all(0 < n <= msf.MAX_READ_RUN_BYTES for _,n in calls))
                totals.append(len(calls))
        self.assertLessEqual(totals[0], 4)
        self.assertGreater(totals[1], 500)

    def test_iter_chunk_boundaries_same_on_fragmented_and_contiguous(self):
        for length in (4096, 4097, 8193, 1<<20):
            with msf.MSF(self.normal) as a, msf.MSF(self.fragmented) as b:
                self.assertEqual(list(a.iter_stream_chunks(0,length)),
                                 list(b.iter_stream_chunks(0,length)))

    def test_malformed_and_budget_refusal(self):
        with msf.MSF(self.normal) as m:
            size, pages=m.streams[0]
            m.streams[0]=(size, (m.block_count,) + pages[1:])
            for call in (lambda:m.read_stream(0),
                         lambda:m.read_stream_range(0,0,100),
                         lambda:list(m.iter_stream_chunks(0))):
                with self.assertRaises(PdbError): call()
        with msf.MSF(self.normal) as m:
            with self.assertRaisesRegex(PdbError,'OUT_OF_BOUNDS'):
                m.read_stream_range(0,len(self.payload),1)
            with self.assertRaisesRegex(PdbError,'INVALID_ARGUMENT'):
                m.read_stream_range(0,False,1)

    def test_original_source_remains_unchanged(self):
        before=hashlib.sha256(self.normal.read_bytes()).hexdigest()
        with msf.MSF(self.normal) as m:
            self.assertEqual(self.payload,m.read_stream(0))
        self.assertEqual(before,hashlib.sha256(self.normal.read_bytes()).hexdigest())

if __name__ == '__main__':
    unittest.main()
