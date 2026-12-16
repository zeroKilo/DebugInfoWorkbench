"""GW11: exact fixture enum and nonstatic near64 member type, independent oracle."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase, main
from unittest.mock import patch
import zipfile

from workbench import msf
from workbench.pdb import PDB
from workbench.context import PDBService
from workbench.errors import PdbError
from workbench.util import file_sha256
from workbench.generic_family_codec import (enum_definition,argument_list,
    near64_member_function,near64_procedure)
from workbench.generic_family_fixture import (SOURCE_SHA256,PROFILE,create_plan,
    fixture_intents,assess,publish_fixture)
from workbench.generic_family_oracle import verify_fixture

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/gw11_families/source.pdb'


def oracle(src,dst):
    return verify_fixture(src,dst,source_sha256=SOURCE_SHA256,
        enum_name='GW11Mode',enum_underlying=0x72,
        enumerators=[('Idle',-3),('Ready',4)],owner_index=0x1001,
        method_name='SampleSymbol',method_section=1,method_offset=0x123,
        method_return=0x75,method_arguments=[0x74])


class Pass11Fixture(TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='gw11-');self.addCleanup(t.cleanup)
        self.root=Path(t.name);self.source=self.root/'source.pdb'
        self.source.write_bytes(FIXTURE.read_bytes())
        self.out=self.root/'candidate.pdb'
        with PDB(self.source) as p:self.plan=create_plan(p)

    def write(self,**kwargs):
        opts={'plan':self.plan,'expected_source_sha256':SOURCE_SHA256};opts.update(kwargs)
        return publish_fixture(self.source,self.out,**opts)

    def test_exact_fixture_pin_and_plan_read_only(self):
        self.assertEqual(file_sha256(self.source),SOURCE_SHA256)
        self.assertFalse(self.plan['writer_admission'])
        self.assertFalse(self.plan['candidate_publication_authorized'])
        result=assess(self.source,plan=self.plan,expected_source_sha256=SOURCE_SHA256)
        self.assertFalse(result['original_producer_admitted'])
        self.assertEqual(result['intent_families'],['enum_add','method_associate'])

    def test_one_saved_candidate_enum_and_method_and_immutable_source(self):
        result=self.write()
        self.assertEqual(result['status'],'VERIFIED_SAVED_FIXTURE_ENUM_AND_METHOD')
        self.assertEqual(result['appended_types'],5)
        self.assertEqual(result['changed_logical_streams'],[2,3,5,6,8])
        self.assertEqual(result['candidate_sha256'],file_sha256(self.out))
        self.assertEqual(oracle(self.source,self.out)['candidate_sha256'],result['candidate_sha256'])
        self.assertEqual(file_sha256(self.source),SOURCE_SHA256)
        self.assertFalse(result['original_producer_admitted'])

    def test_repeated_candidates_identical(self):
        a=self.write();data=self.out.read_bytes();self.out.unlink()
        b=self.write();self.assertEqual(a['candidate_sha256'],b['candidate_sha256'])
        self.assertEqual(data,self.out.read_bytes())

    def test_existing_output_never_overwritten(self):
        self.out.write_bytes(b'original outside result')
        with self.assertRaisesRegex(PdbError,'OUTPUT_MUST_BE_ABSENT'):self.write()
        self.assertEqual(self.out.read_bytes(),b'original outside result')

    def test_plan_digest_and_authentication_tamper_refused(self):
        for operation in ('change enum','method argument','force write','wrong profile','public identity'):
            bad=copy.deepcopy(self.plan)
            if operation=='change enum':bad['intents'][0]['data']['enumerators'][0]['value']=-4
            if operation=='method argument':bad['intents'][1]['data']['arguments']=['float']
            if operation=='force write':bad['writer_admission']=True
            if operation=='wrong profile':bad['producer_profile']['family']='SOURCE039'
            if operation=='public identity':bad['intents'][1]['data']['public']['offset']=0x124
            with self.subTest(operation=operation),self.assertRaisesRegex(PdbError,'PLAN_DIGEST_MISMATCH'):
                self.write(plan=bad)
            self.assertFalse(self.out.exists())

    def test_signed_width_and_underlying_wrong_are_rejected(self):
        for typ,vals in [('int8',[('TooBig',128)]),('uint8',[('Negative',-1)]),
                         ('int16',[('TooBig',32768)]),('uint64',[('TooBig',2**64)])]:
            with self.subTest(typ=typ),self.assertRaisesRegex(PdbError,'EXCEEDS_UNDERLYING_WIDTH'):
                enum_definition('Bad',typ,vals,0x1002)
        with self.assertRaises(PdbError):enum_definition('Bad','float32',[('Zero',0)],0x1002)
        with self.assertRaises(PdbError):enum_definition('Bad','int8',[('A',0),('a',1)],0x1002)
        with self.assertRaises(PdbError):enum_definition('Bad','int8',[('Bool',True)],0x1002)

    def test_member_signature_shape_rejections(self):
        with self.assertRaises(PdbError):argument_list([None])
        with self.assertRaises(PdbError):argument_list([0x74]*33)
        with self.assertRaises(PdbError):near64_member_function(0x75,0x74,0x1005,0x1004,1)
        with self.assertRaises(PdbError):near64_member_function(0x75,0x1001,0x1005,0x1004,-1)
        with self.assertRaises(PdbError):near64_procedure(0x75,0x1004,33)
        self.assertEqual(argument_list([0x74])[:4],b'\n\0\x01\x12')
        self.assertEqual(near64_member_function(0x75,0x1001,0x1005,0x1004,1)[2:4],b'\x09\x10')

    def test_plan_source_modified_is_not_admitted(self):
        self.source.write_bytes(self.source.read_bytes()+b'changed')
        with self.assertRaisesRegex(PdbError,'SOURCE_PIN_CHANGED'):self.write()
        self.assertFalse(self.out.exists())

    def test_unadmitted_source_pin_refused(self):
        with self.assertRaisesRegex(PdbError,'UNADMITTED_SOURCE'):
            self.write(expected_source_sha256='f'*64)
        self.assertFalse(self.out.exists())

    def test_modified_enum_definition_or_signature_fails_independent_oracle(self):
        self.write()
        with PDB(self.out) as p:original=p.msf.read_stream(2)
        for label,needle,replace in [('enum underlying',b'\x72\x00\x00\x00',b'\x73\x00\x00\x00'),
                                     ('enum name',b'GW11Mode\0',b'GW11Mxde\0')]:
            self.assertIn(needle,original)
            bad=original.replace(needle,replace,1)
            new=self.root/(label.replace(' ','_')+'.pdb')
            msf.clone_with_replacements(self.out,new,{2:bad})
            with self.subTest(label=label),self.assertRaises(PdbError):oracle(self.source,new)
        changed=bytearray(original);changed[-11]^=1
        bad=self.root/'bad_signature.pdb';msf.clone_with_replacements(self.out,bad,{2:bytes(changed)})
        with self.assertRaises(PdbError):oracle(self.source,bad)

    def test_original_public_bytes_change_fails(self):
        self.write()
        with PDB(self.out) as p:g=p.msf.read_stream(5)
        changed=bytearray(g);changed[16]^=1
        bad=self.root/'bad_public.pdb';msf.clone_with_replacements(self.out,bad,{5:bytes(changed)})
        with self.assertRaises(PdbError):oracle(self.source,bad)

    def test_failed_independent_oracle_leaves_no_output(self):
        with patch('workbench.generic_family_fixture.verify_fixture',side_effect=PdbError('ORA_FAIL')):
            with self.assertRaisesRegex(PdbError,'ORA_FAIL'):self.write()
        self.assertFalse(self.out.exists())

    def test_pdb_api_and_full_raw_parity(self):
        self.assertTrue(callable(getattr(PDB,'integrate_fixture_enum_method')))
        self.assertTrue(callable(getattr(PDBService,'integrate_fixture_enum_method')))
        with PDB(self.source) as p:
            self.assertFalse(p.assess_fixture_enum_method(plan=self.plan,
                expected_source_sha256=SOURCE_SHA256)['general_writer_admitted'])
            p.integrate_fixture_enum_method(self.out,plan=self.plan,expected_source_sha256=SOURCE_SHA256)
        from workbench.reference_graph import _raw_rows
        from workbench.generic_family_codec import enum_definition,argument_list,near64_member_function
        with PDB(self.out) as p:
            rows={idx:raw for idx,_,kind,raw,r in _raw_rows(p.msf.read_stream(2),p.tpi())}
        fl,en=enum_definition('GW11Mode','int16',[('Idle',-3),('Ready',4)],0x1002)
        self.assertEqual(rows[0x1002],fl);self.assertEqual(rows[0x1003],en)
        self.assertEqual(rows[0x1004],argument_list([0x74]))
        self.assertEqual(rows[0x1006],near64_member_function(0x75,0x1001,0x1005,0x1004,1))
