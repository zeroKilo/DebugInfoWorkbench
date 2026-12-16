"""GW r0.3 Pass09 exact-fixture same-index forward completion acceptance."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from workbench import msf
from workbench.pdb import PDB
from workbench.errors import PdbError
from dev.pdb_edit_verification.generic_forward_complete_fixture import (
    publish_fixture,SOURCE_SHA256,PROFILE,TARGET_TI,POINTER_TI)
from dev.pdb_edit_verification.generic_forward_complete_oracle import (
    verify_saved_candidate,verify_compiler_witness)
from workbench.util import file_sha256

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'tests/fixtures/gw09_forward/source.pdb'
WITNESS=ROOT/'tests/fixtures/gw09_forward/witness.pdb'
WITNESS_SHA='d9bf8257fc8d161e1061361f37b14ef52cd8fec75e368462f6a1cc0797b90f5f'
RECORD_SHA='345b88e1007f9b06d1d0d9dcebf3d26265b74bfc2ac1fba5b7c466c1c6d496b3'


class GW09FixtureOnly(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='gw09-');self.addCleanup(t.cleanup)
        self.path=Path(t.name);self.source=self.path/'source.pdb';self.destination=self.path/'candidate.pdb'
        self.source.write_bytes(SRC.read_bytes())

    def run_candidate(self,**replacements):
        args=dict(expected_source_sha256=SOURCE_SHA256,profile=PROFILE,
                  expected_target_record_sha256=RECORD_SHA)
        args.update(replacements)
        return publish_fixture(self.source,self.destination,**args)

    def test_pinned_fixture_and_pointer_consumer(self):
        self.assertEqual(file_sha256(SRC),SOURCE_SHA256)
        with PDB(SRC) as p:
            r=p.tpi()['records'];self.assertEqual((r[12].name,r[12].forward),('GW09Payload',True))
            self.assertEqual(r[13].kind,0x1002)
            self.assertEqual(int.from_bytes(r[13].payload[:4],'little'),TARGET_TI)

    def test_real_compiler_witness_confirms_size_and_byvalue_layout(self):
        report=verify_compiler_witness(WITNESS,expected_sha256=WITNESS_SHA)
        self.assertTrue(report['forward_pointer_observed'])
        self.assertEqual([r['size'] for r in report['structures'].values()],[4,8])
        self.assertFalse(report['same_index_original_producer_certified'])
        with self.assertRaisesRegex(PdbError,'COMPILER_SOURCE_PIN'):
            verify_compiler_witness(WITNESS,expected_sha256='0'*64)

    def test_one_saved_candidate_old_pointer_and_indices_preserved(self):
        result=self.run_candidate()
        self.assertEqual(result['changed_logical_streams'],[2,9])
        self.assertEqual(result['original_type_index_preserved'],TARGET_TI)
        self.assertEqual(result['original_pointer_index_preserved'],POINTER_TI)
        self.assertEqual(result['appended_records'],3)
        self.assertFalse(result['original_producer_admitted'])
        self.assertEqual(result['candidate_sha256'],file_sha256(self.destination))
        self.assertEqual(file_sha256(self.source),SOURCE_SHA256)
        with PDB(self.destination) as p:
            r=p.tpi()['records']
            self.assertFalse(r[12].forward)
            self.assertEqual(r[12].field_list,0x100e)
            self.assertEqual((r[16].name,r[16].size),('GW09Holder',8))

    def test_repeat_byte_identical(self):
        a=self.run_candidate();content=self.destination.read_bytes()
        self.destination.unlink();b=self.run_candidate()
        self.assertEqual(a['candidate_sha256'],b['candidate_sha256'])
        self.assertEqual(content,self.destination.read_bytes())

    def test_wrong_profile_pin_and_replacement_digest_refused(self):
        for kw,token in [({'profile':'FORGED'},'UNADMITTED_FIXTURE_PROFILE'),
                         ({'expected_source_sha256':'f'*64},'UNADMITTED_FIXTURE_PROFILE'),
                         ({'expected_target_record_sha256':'f'*64},'TARGET_RECORD_CHANGED')]:
            with self.subTest(kw=kw),self.assertRaisesRegex(PdbError,token):
                self.run_candidate(**kw)
            self.assertFalse(self.destination.exists())

    def test_source_bytes_changed_refused(self):
        self.source.write_bytes(self.source.read_bytes()+b'X')
        with self.assertRaisesRegex(PdbError,'STALE_SOURCE_PIN'):
            self.run_candidate()
        self.assertFalse(self.destination.exists())

    def test_existing_output_not_overwritten(self):
        self.destination.write_bytes(b'outside data')
        with self.assertRaisesRegex(PdbError,'OUTPUT_MUST_BE_ABSENT'):
            self.run_candidate()
        self.assertEqual(self.destination.read_bytes(),b'outside data')

    def test_oracle_rejects_changed_pointer_and_type_hash(self):
        self.run_candidate()
        with PDB(self.destination) as p:
            type_bytes=p.msf.read_stream(2);hash_bytes=p.msf.read_stream(9)
        # Tamper the target hash but leave the original source and PDB intact.
        broken=bytearray(hash_bytes);broken[12*4]^=1
        altered=self.path/'bad_hash.pdb'
        msf.clone_with_replacements(self.destination,altered,{9:bytes(broken)})
        with self.assertRaises(PdbError):
            verify_saved_candidate(self.source,altered,
                    expected_source_sha256=SOURCE_SHA256,
                    expected_target_record_sha256=RECORD_SHA)
        # Change the pointer's referenced TypeIndex without changing the target.
        # Locate the pointer record with the exact 10-byte framing and 0x100c ref.
        marker=b'\x0a\x00\x02\x10\x0c\x10\x00\x00'
        self.assertEqual(type_bytes.count(marker),1)
        idx=type_bytes.index(marker)
        tampered=bytearray(type_bytes);tampered[idx+4]=0x0b
        altered2=self.path/'bad_pointer.pdb'
        msf.clone_with_replacements(self.destination,altered2,{2:bytes(tampered)})
        with self.assertRaises(PdbError):
            verify_saved_candidate(self.source,altered2,
                    expected_source_sha256=SOURCE_SHA256,
                    expected_target_record_sha256=RECORD_SHA)

    def test_bad_oracle_keeps_destination_absent(self):
        with patch('dev.pdb_edit_verification.generic_forward_complete_oracle.verify_saved_candidate',
                   side_effect=PdbError('FORCED_ORACLE_FAILURE')):
            with self.assertRaisesRegex(PdbError,'FORCED_ORACLE_FAILURE'):
                self.run_candidate()
        self.assertFalse(self.destination.exists())
        self.assertFalse(list(self.path.glob('.gw09-*')))

    def test_publication_race_preserves_other_writer(self):
        from dev.pdb_edit_verification.generic_forward_complete_oracle import verify_saved_candidate as checker
        def concurrent(*args,**kw):
            result=checker(*args,**kw)
            self.destination.write_bytes(b'someone else')
            return result
        with patch('dev.pdb_edit_verification.generic_forward_complete_oracle.verify_saved_candidate',
                   side_effect=concurrent):
            with self.assertRaises(FileExistsError):self.run_candidate()
        self.assertEqual(self.destination.read_bytes(),b'someone else')
        self.assertFalse(list(self.path.glob('.gw09-*')))

    def test_source_changed_during_verification_not_published(self):
        from dev.pdb_edit_verification.generic_forward_complete_oracle import verify_saved_candidate as checker
        def change(*args,**kw):
            result=checker(*args,**kw)
            self.source.write_bytes(self.source.read_bytes()+b'X')
            return result
        with patch('dev.pdb_edit_verification.generic_forward_complete_oracle.verify_saved_candidate',side_effect=change):
            with self.assertRaisesRegex(PdbError,'SOURCE_CHANGED_AFTER_ORACLE'):
                self.run_candidate()
        self.assertFalse(self.destination.exists())
