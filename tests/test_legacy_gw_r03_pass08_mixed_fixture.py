"""GW Pass08 independent complete saved-PDB fixture mixed edit acceptance."""
import hashlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from workbench.pdb import PDB
from workbench import msf
from workbench.errors import PdbError
from dev.pdb_edit_verification.generic_mixed_candidate import publish_fixture, _FIXTURES
from dev.pdb_edit_verification.generic_mixed_oracle import verify_saved_candidate,verify_compiler_witness
from workbench.util import file_sha256

ROOT=Path(__file__).resolve().parent
MINIMAL=ROOT/'fixtures/minimal_pe_pdb/minimal.pdb'
NATIVE=ROOT/'fixtures/native_inheritance_compiler.pdb'
WITNESS=ROOT/'fixtures/gw08_compiler/gw08.pdb'
WITNESS_SHA='1610b532b0b073d2843a00ed7bf813e6dbca7fe8837e99ccc52bd79c6e25e98b'
PROFILE_A='SYNTHETIC_CANONICAL_2_PUBLICS_INDEXED_V80'
PROFILE_B='COMPILER_NATIVE_7_PUBLICS_INDEXED_V80'


class Pass08MixedFixture(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='gw08-test-');self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.source=self.folder/'original.pdb'
        self.source.write_bytes(MINIMAL.read_bytes())
        self.destination=self.folder/'candidate.pdb'
        self.original=file_sha256(self.source)

    def _run(self,*,source=None,profile=PROFILE_A,source_pin=None):
        path=source or self.source
        return publish_fixture(path,self.destination,
            expected_source_sha256=source_pin or file_sha256(path),profile=profile)

    def test_compiler_witness_has_exact_three_inherited_layouts(self):
        report=verify_compiler_witness(WITNESS,expected_sha256=WITNESS_SHA)
        self.assertEqual([x['size'] for x in report['structures'].values()],[4,8,12])
        self.assertFalse(report['method_signatures_reconstructed'])
        with self.assertRaisesRegex(PdbError,'COMPILER_WITNESS_SHA'):
            verify_compiler_witness(WITNESS,expected_sha256='0'*64)

    def test_two_distinct_pinned_compiler_source_geometries(self):
        for source,profile,pubs in [(MINIMAL,PROFILE_A,3),(NATIVE,PROFILE_B,8)]:
            with self.subTest(profile=profile):
                self.destination.unlink(missing_ok=True)
                if source==NATIVE:
                    self.source.write_bytes(NATIVE.read_bytes())
                result=self._run(profile=profile)
                self.assertEqual(result['changed_logical_streams'],[2,7,8,9])
                self.assertEqual(result['new_type_records'],6)
                self.assertEqual(result['new_public_symbols'],1)
                self.assertTrue(result['atomic_single_clone'])
                self.assertFalse(result['original_producer_admitted'])
                self.assertEqual(result['candidate_sha256'],file_sha256(self.destination))
                self.assertEqual(file_sha256(self.source),file_sha256(source))
                with PDB(self.destination) as p:
                    self.assertEqual(len(p.publics()),pubs)
                    self.assertIn('GW08Final',[x.name for x in p.tpi()['records']])

    def test_fixture_hash_gate_rejects_arbitrary_pdb(self):
        self.source.write_bytes(self.source.read_bytes()+b'X')
        with self.assertRaisesRegex(PdbError,'UNADMITTED_ORIGINAL_SOURCE'):
            self._run()
        self.assertFalse(self.destination.exists())

    def test_stale_source_rejected_no_candidate(self):
        with self.assertRaisesRegex(PdbError,'STALE_SOURCE_PIN'):
            self._run(source_pin=file_sha256(NATIVE))
        self.assertFalse(self.destination.exists())

    def test_wrong_profile_rejected(self):
        with self.assertRaisesRegex(PdbError,'PROFILE_MISMATCH'):
            self._run(profile=PROFILE_B)
        self.assertFalse(self.destination.exists())

    def test_output_collision_is_never_overwritten(self):
        self.destination.write_bytes(b'already here')
        with self.assertRaisesRegex(PdbError,'OUTPUT_MUST_BE_ABSENT'):
            self._run()
        self.assertEqual(self.destination.read_bytes(),b'already here')

    def test_repeat_is_deterministic_and_original_unchanged(self):
        one=self._run();data=self.destination.read_bytes()
        self.destination.unlink()
        two=self._run()
        self.assertEqual(one['candidate_sha256'],two['candidate_sha256'])
        self.assertEqual(data,self.destination.read_bytes())
        self.assertEqual(self.original,file_sha256(self.source))

    def test_oracle_rejects_public_index_and_type_attribute_tamper(self):
        report=self._run()
        with PDB(self.destination) as p:
            psi=p.msf.read_stream(7);tpi=p.msf.read_stream(2)
        for stream,data in ((7,psi[:40]+bytes([psi[40]^1])+psi[41:]),
                             (2,tpi[:-28]+bytes([tpi[-28]^1])+tpi[-27:])):
            with self.subTest(stream=stream):
                tampered=self.folder/f'tamper{stream}.pdb'
                msf.clone_with_replacements(self.destination,tampered,{stream:data})
                with self.assertRaises(PdbError):
                    verify_saved_candidate(self.source,tampered,
                      expected_source_sha256=self.original,
                      symbol={'name':'GW08MixedSymbol','segment':1,'offset':64,'flags':2},
                      type_names=['GW08Root','GW08Middle','GW08Final'])

    def test_failed_independent_verification_cleans_stage(self):
        with patch('dev.pdb_edit_verification.generic_mixed_oracle.verify_saved_candidate',
                   side_effect=PdbError('INDEPENDENT_ORACLE_REJECTED')):
            with self.assertRaisesRegex(PdbError,'INDEPENDENT_ORACLE_REJECTED'):
                self._run()
        self.assertFalse(self.destination.exists())
        self.assertFalse(list(self.folder.glob('.gw08-mixed-*')))

    def test_publication_race_keeps_other_file(self):
        from dev.pdb_edit_verification.generic_mixed_oracle import verify_saved_candidate as checker
        def concurrent(*a,**kw):
            result=checker(*a,**kw)
            self.destination.write_bytes(b'concurrent publisher')
            return result
        with patch('dev.pdb_edit_verification.generic_mixed_oracle.verify_saved_candidate',side_effect=concurrent):
            with self.assertRaises(FileExistsError):self._run()
        self.assertEqual(self.destination.read_bytes(),b'concurrent publisher')
        self.assertFalse(list(self.folder.glob('.gw08-mixed-*')))

    def test_source_changed_during_oracle_disables_publication(self):
        from dev.pdb_edit_verification.generic_mixed_oracle import verify_saved_candidate as checker
        def changed(*a,**kw):
            result=checker(*a,**kw)
            self.source.write_bytes(self.source.read_bytes()+b'X')
            return result
        with patch('dev.pdb_edit_verification.generic_mixed_oracle.verify_saved_candidate',side_effect=changed):
            with self.assertRaisesRegex(PdbError,'SOURCE_CHANGED_AFTER_ORACLE'):
                self._run()
        self.assertFalse(self.destination.exists())

    def test_admission_list_has_only_exact_two_test_fixture_hashes(self):
        self.assertEqual(set(_FIXTURES),{file_sha256(MINIMAL),file_sha256(NATIVE)})
        self.assertEqual(len(_FIXTURES),2)
