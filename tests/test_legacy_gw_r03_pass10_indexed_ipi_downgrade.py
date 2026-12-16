"""GW Pass10: source-pinned generic plan -> existing independently tested writer."""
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
from workbench.context import PDBService
from workbench.errors import PdbError, WorkbenchError
from workbench.reference_graph import _raw_rows
from workbench.util import file_sha256
from dev.pdb_edit_verification.generic_indexed_ipi_forward import (
    FIXTURE_SOURCE_SHA256, ADAPTER_FAMILY, ALLOWED_INDICES,
    assess, publish_fixture)
from workbench.synthetic_ipi_forward_transaction import publish as legacy_publish
from workbench.synthetic_ipi_forward_differential import PROFILE as LEGACY_PROFILE

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/v5_forward_ipi/eligible.pdb'
EVIDENCE=('Independently inspected compiler-derived synthetic indexed nonempty IPI; '
          'no production or original-game writer authorization')


def plan_for(source=FIXTURE, indices=(0x100d,0x100f), profile=ADAPTER_FAMILY):
    source_sha=file_sha256(source)
    with PDB(source) as p:
        records={i:(k,raw,r) for i,off,k,raw,r in
                 _raw_rows(p.msf.read_stream(2),p.tpi())}
        intents=[]
        for i in indices:
            k,raw,r=records[i]
            intents.append({'intent_id':'downgrade'+str(i),
                'kind':'udt_complete_forward','data':{'target':{
                    'namespace':'TPI','index':i,'kind':k,'name':r.name,
                    'record_sha256':hashlib.sha256(raw).hexdigest()}}})
        return p.plan_edit(expected_source_sha256=source_sha,intents=intents,
            source_evidence=EVIDENCE,
            producer_profile={'family':profile,'source_sha256':source_sha,
                              'operations':['udt_complete_forward']})

def legacy_args(indices=(0x100d,0x100f)):
    with PDB(FIXTURE) as p:
        raw={i:(kind,leaf,rec) for i,_,kind,leaf,rec in
             _raw_rows(p.msf.read_stream(2),p.tpi())}
    targets=[{'type_index':i,'kind':raw[i][0],
              'name':raw[i][2].name,'raw_record_sha256':hashlib.sha256(raw[i][1]).hexdigest()}
             for i in indices]
    profile={'name':LEGACY_PROFILE,'source_sha256':FIXTURE_SOURCE_SHA256,
             'ipi_udt_source_type_indices':[0x1006,0x1009],
             'compiler_fixture_provenance':('Fixture-specific synthetic producer assessment. '
              'Complete-to-forward is restricted to original unreferenced scratch UDTs '
              'in exact indexed nonempty-IPI test PDB, not original application PDBs.')}
    return targets, profile


class GW10SyntheticDowngrade(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='gw10-');self.addCleanup(t.cleanup)
        self.d=Path(t.name);self.source=self.d/'source.pdb'
        self.source.write_bytes(FIXTURE.read_bytes())
        self.output=self.d/'candidate.pdb'
        self.plan=plan_for(self.source)

    def publish(self,plan=None):
        return publish_fixture(self.source,self.output,plan=self.plan if plan is None else plan,
                               expected_source_sha256=FIXTURE_SOURCE_SHA256)

    def test_exact_fixture_and_indexed_nonempty_ipi(self):
        self.assertEqual(file_sha256(self.source),FIXTURE_SOURCE_SHA256)
        with PDB(self.source) as p:
            self.assertEqual(len(p.ipi()['records']),11)
            self.assertEqual(int.from_bytes(p.msf.read_stream(4)[20:22],'little'),14)
            self.assertEqual(int.from_bytes(p.msf.read_stream(2)[20:22],'little'),9)

    def test_read_only_plan_does_not_authorize_writes(self):
        self.assertFalse(self.plan['writer_admission'])
        self.assertFalse(self.plan['candidate_publication_authorized'])
        self.assertTrue(all(not r['write_admitted'] for r in self.plan['operation_gates']))
        report=assess(self.source,plan=self.plan,expected_source_sha256=FIXTURE_SOURCE_SHA256)
        self.assertFalse(report['general_producer_writer_admitted'])
        self.assertEqual(report['selected_type_indices'],list(ALLOWED_INDICES))

    def test_two_same_index_replacements_with_unchanged_ipi(self):
        result=self.publish()
        self.assertEqual(result['converted_type_indices'],list(ALLOWED_INDICES))
        self.assertEqual(result['changed_logical_streams'],[2,9])
        self.assertTrue(result['independent_saved_binary_oracle'])
        self.assertFalse(result['original_producer_admitted'])
        self.assertEqual(result['candidate_sha256'],file_sha256(self.output))
        with PDB(self.output) as p:
            r=p.tpi()['records']
            self.assertTrue(all(r[i-0x1000].forward and r[i-0x1000].size==0
                                for i in ALLOWED_INDICES))
        with msf.MSF(self.source) as old, msf.MSF(self.output) as new:
            self.assertEqual(old.read_stream(4),new.read_stream(4))
            self.assertEqual(old.read_stream(14),new.read_stream(14))
            self.assertEqual(old.read_stream(1),new.read_stream(1))
        self.assertEqual(file_sha256(self.source),FIXTURE_SOURCE_SHA256)

    def test_old_writer_byte_identical_to_generic_plan_bridge(self):
        generic=self.publish()
        targets,profile=legacy_args()
        old=self.d/'legacy.pdb'
        legacy=legacy_publish(self.source,old,expected_source_sha256=FIXTURE_SOURCE_SHA256,
                              producer_profile=profile,targets=targets,evidence=profile['compiler_fixture_provenance'])
        self.assertEqual(self.output.read_bytes(),old.read_bytes())
        self.assertEqual(generic['candidate_sha256'],legacy['candidate_sha256'])

    def test_one_target_preserves_other_complete_structure(self):
        one=plan_for(self.source,indices=(0x100d,))
        result=self.publish(one)
        self.assertEqual(result['converted_type_indices'],[0x100d])
        with PDB(self.output) as p:
            self.assertFalse(p.tpi()['records'][0x100f-0x1000].forward)

    def test_plan_digest_tampering_refused(self):
        modified=json.loads(json.dumps(self.plan));modified['intents'][0]['data']['target']['name']='FORGED'
        with self.assertRaisesRegex(PdbError,'PLAN_DIGEST_MISMATCH'):
            self.publish(modified)
        self.assertFalse(self.output.exists())

    def test_wrong_profile_does_not_grant_admission(self):
        fake=plan_for(self.source,profile='SOURCE039_UNCERTIFIED')
        with self.assertRaisesRegex(PdbError,'PROFILE_MUST_BE_EXACT'):
            self.publish(fake)
        self.assertFalse(self.output.exists())

    def test_unknown_source_sha_is_refused(self):
        with self.assertRaisesRegex(PdbError,'HELD_UNADMITTED_PRODUCER'):
            publish_fixture(self.source,self.output,plan=self.plan,
                            expected_source_sha256='f'*64)
        self.assertFalse(self.output.exists())

    def test_source_changes_after_plan(self):
        self.source.write_bytes(self.source.read_bytes()+b'X')
        with self.assertRaisesRegex(PdbError,'SOURCE_PIN_CHANGED|STALE_SOURCE_PIN'):
            self.publish()
        self.assertFalse(self.output.exists())

    def test_ipi_source_line_target_refused(self):
        target=plan_for(self.source,indices=(0x1009,))
        with self.assertRaisesRegex(PdbError,'IPI_SOURCE_LINE_TARGET_CANNOT_BE_REMOVED'):
            self.publish(target)
        self.assertFalse(self.output.exists())

    def test_non_udt_target_is_rejected_by_generic_intent_parser(self):
        # This is a type record but not a complete class/structure; the
        # generic intent parser must reject it before any writer is called.
        with self.assertRaisesRegex(PdbError,'TARGET_KIND_INVALID'):
            plan_for(self.source,indices=(0x1006,))
        self.assertFalse(self.output.exists())

    def test_no_existing_output_overwritten(self):
        self.output.write_bytes(b'untouched outside data')
        with self.assertRaisesRegex(PdbError,'OUTPUT_MUST_BE_ABSENT'):
            self.publish()
        self.assertEqual(self.output.read_bytes(),b'untouched outside data')

    def test_refuse_failed_independent_oracle_and_no_output(self):
        with patch('workbench.synthetic_ipi_forward_transaction.compare',
                   side_effect=PdbError('INDEPENDENT_ORACLE_REFUSAL')):
            with self.assertRaisesRegex(PdbError,'INDEPENDENT_ORACLE_REFUSAL'):
                self.publish()
        self.assertFalse(self.output.exists())

    def test_refuse_invalid_saved_ipi_index(self):
        self.publish()
        with msf.MSF(self.output) as f:
            broken=bytearray(f.read_stream(14))
        broken[2]^=1
        invalid=self.d/'ipi_bad.pdb'
        msf.clone_with_replacements(self.output,invalid,{14:bytes(broken)})
        targets,prof=legacy_args()
        from workbench.synthetic_ipi_forward_differential import compare
        with self.assertRaises(PdbError):
            compare(self.source,invalid,targets=targets,
                    expected_source_sha256=FIXTURE_SOURCE_SHA256,producer_profile=prof)
