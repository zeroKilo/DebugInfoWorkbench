"""GW12: 50 catalog intents, 20 one-shot edits, independent saved-byte checks."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase,main
from unittest.mock import patch
import zipfile

from workbench.errors import PdbError
from workbench.pdb import PDB
from workbench.context import PDBService
from workbench.generic_catalog_import import normalize,decode_json_file,SCHEMA
from dev.pdb_edit_verification.generic_catalog_fixture import (fixture_catalog,create_plan,publish_fixture,
        SOURCE_SHA256,PROFILE)
from dev.pdb_edit_verification.generic_catalog_oracle import verify_saved_catalog
from workbench import msf
from workbench.util import file_sha256

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'tests/fixtures/minimal_pe_pdb/minimal.pdb'
CATALOG=ROOT/'tests/fixtures/gw12_catalog/catalog.json'


def large_catalog():
    catalog=fixture_catalog()
    for i in range(12,34):
        catalog['types'].append({'id':'u%02d'%i,'name':'GW12ScaleType%02d'%i,
            'udt_kind':'structure','size':4,
            'fields':[{'name':'payload','offset':0,
                'type':('int32' if i==12 else {'catalog_id':'u%02d'%(i-1)})}]})
    for i in range(4,10):
        catalog['enums'].append({'id':'e%02d'%i,'name':'GW12ScaleEnum%02d'%i,
             'underlying':'uint16','enumerators':[{'name':'Option','value':i}]})
    catalog['publics'].append({'id':'p04','name':'GW12ScalePublic04',
                               'segment':1,'offset':0x300,'flags':2})
    catalog['methods'].append({'id':'m00',
       'public':{'name':'main','segment':1,'offset':32,'flags':2},
       'module_index':0,'receiver':{'catalog_id':'u00'},
       'return_type':'uint32','arguments':['int32']})
    return catalog


class CatalogImport(TestCase):
    def setUp(self):
        self.catalog=fixture_catalog()

    def test_20_intents_three_kinds_deterministic_readonly(self):
        with PDB(FIXTURE) as p:
            plan=p.plan_catalog_edits(catalog=self.catalog,expected_source_sha256=SOURCE_SHA256)
        self.assertEqual(plan['intent_count'],20)
        self.assertEqual(plan['kind_counts'],{'udt_add':12,'enum_add':4,
                          'public_append':4,'method_associate':0})
        self.assertFalse(plan['candidate_publication_authorized'])
        self.assertFalse(plan['original_producer_admitted'])
        self.assertTrue(all(not x['write_admitted'] for x in plan['base_plan']['operation_gates']))
        self.assertEqual(plan['dependency_plan']['source_sha256'],SOURCE_SHA256)
        self.assertIn('u00',plan['execution_order'])
        self.assertTrue(plan['dependency_plan']['declared_intent_dependency_edges'])

    def test_50_intents_four_kinds_and_order_independent(self):
        entries=large_catalog()
        with PDB(FIXTURE) as p:
            plan=p.plan_catalog_edits(catalog=entries,expected_source_sha256=SOURCE_SHA256,
                                      max_intents=50)
            scrambled=copy.deepcopy(entries)
            for key in ('types','enums','publics','methods'):
                scrambled[key].reverse()
            again=p.plan_catalog_edits(catalog=scrambled,expected_source_sha256=SOURCE_SHA256,
                                       max_intents=50)
        self.assertEqual(plan,again)
        self.assertEqual(plan['intent_count'],50)
        self.assertEqual(plan['kind_counts'],{'udt_add':34,'enum_add':10,
                         'public_append':5,'method_associate':1})
        self.assertEqual(len(plan['execution_order']),50)
        self.assertLess(plan['execution_order'].index('u00'),plan['execution_order'].index('m00'))
        self.assertLess(plan['execution_order'].index('u12'),plan['execution_order'].index('u33'))
        self.assertFalse(plan['catalog_admission'])
        self.assertFalse(plan['dependency_plan']['complete_dependency_closure_certified'])
        self.assertIn('CATALOG_METADATA_IS_NOT_NATIVE_ABI_EVIDENCE',plan['explicit_holds'])

    def test_50_intent_budget_checked_before_source_planning(self):
        entries=large_catalog()
        with PDB(FIXTURE) as p:
            with self.assertRaisesRegex(PdbError,'TOTAL_INTENT_BUDGET'):
                p.plan_catalog_edits(catalog=entries,expected_source_sha256=SOURCE_SHA256,
                                     max_intents=49)
            with self.assertRaisesRegex(PdbError,'INVALID_LIMIT'):
                p.plan_catalog_edits(catalog=entries,expected_source_sha256=SOURCE_SHA256,
                                     max_intents=0)
            with self.assertRaisesRegex(PdbError,'CATALOG_BYTE_BUDGET'):
                p.plan_catalog_edits(catalog=entries,expected_source_sha256=SOURCE_SHA256,
                                     max_catalog_bytes=512)

    def test_cycle_and_unknown_references_fail(self):
        wrong=copy.deepcopy(self.catalog)
        wrong['types'][0]['fields'][0]['type']={'catalog_id':'u01'}
        wrong['types'][1]['fields'][0]['type']={'catalog_id':'u00'}
        with PDB(FIXTURE) as p:
            with self.assertRaisesRegex(PdbError,'DEPENDENCY_INTENT_CYCLE'):
                p.plan_catalog_edits(catalog=wrong,expected_source_sha256=SOURCE_SHA256)
            wrong['types'][1]['fields'][0]['type']={'catalog_id':'absent'}
            with self.assertRaisesRegex(PdbError,'INTENT_UNRESOLVED_NEW_TYPE_REF'):
                p.plan_catalog_edits(catalog=wrong,expected_source_sha256=SOURCE_SHA256)

    def test_invalid_data_rejections(self):
        for label,mutator,error in [
            ('source',lambda x:x.update(source_sha256='f'*64),'SOURCE_PIN_MISMATCH'),
            ('duplicate',lambda x:x['enums'].append(copy.deepcopy(x['enums'][0])),'DUPLICATE_ID'),
            ('enum range',lambda x:x['enums'][1]['enumerators'][0].update(value=-1),None),
            ('source ref',lambda x:x['types'][0]['fields'][0].update(type={'namespace':'IPI','index':0x1000}),'CROSS_NAMESPACE_REF'),
            ('unknown field',lambda x:x['types'][0]['fields'][0].update(garbage=1),'INVALID_SCHEMA'),
            ('float',lambda x:x['types'][0].update(size=4.0),'JSON_UNSUPPORTED_TYPE'),
            ('method bad',lambda x:x['methods'].append({'id':'m','public':{'name':'main','segment':1,'offset':32,'flags':2},
              'module_index':0,'receiver':{'catalog_id':'u00'},'return_type':'unknown','arguments':[]}), 'PRIMITIVE_UNKNOWN'),
        ]:
            changed=copy.deepcopy(self.catalog);mutator(changed)
            with self.subTest(label=label),self.assertRaises(PdbError) as cm:
                normalize(changed,expected_source_sha256=SOURCE_SHA256)
            if error:self.assertIn(error,str(cm.exception))

    def test_json_duplicate_key_and_invalid_unicode(self):
        with tempfile.TemporaryDirectory() as folder:
            f=Path(folder)/'catalog.json'
            f.write_text('{"schema":"a","schema":"b"}')
            with self.assertRaisesRegex(PdbError,'JSON_DUPLICATE_KEY'):decode_json_file(f)
            f.write_bytes(b'\xff')
            with self.assertRaisesRegex(PdbError,'INVALID_JSON'):decode_json_file(f)

    def test_catalog_file_matches_fixture(self):
        self.assertEqual(decode_json_file(CATALOG),self.catalog)
        self.assertEqual(file_sha256(FIXTURE),SOURCE_SHA256)
        self.assertTrue(callable(getattr(PDB,'plan_catalog_edits')))
        self.assertTrue(callable(getattr(PDBService,'plan_catalog_edits')))


class Exact20Saved(TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='gw12-');self.addCleanup(t.cleanup)
        self.dir=Path(t.name);self.source=self.dir/'source.pdb'
        self.source.write_bytes(FIXTURE.read_bytes());self.dest=self.dir/'candidate.pdb'
        self.catalog=fixture_catalog()
        with PDB(self.source) as p:self.plan=create_plan(p)

    def run_writer(self,**kwargs):
        args={'plan':self.plan,'catalog':self.catalog,'expected_source_sha256':SOURCE_SHA256}
        args.update(kwargs)
        return publish_fixture(self.source,self.dest,**args)

    def test_one_candidate_20_changes_and_independent_oracle(self):
        result=self.run_writer()
        self.assertEqual(result['intent_count'],20)
        self.assertEqual((result['added_structures'],result['added_enums'],result['added_publics']),
                         (12,4,4))
        self.assertTrue(result['original_records_preserved'])
        self.assertFalse(result['general_catalog_writer'])
        self.assertEqual(result['candidate_sha256'],file_sha256(self.dest))
        self.assertEqual(verify_saved_catalog(self.source,self.dest,
                expected_source_sha256=SOURCE_SHA256,catalog=self.catalog)['candidate_sha256'],
                result['candidate_sha256'])
        self.assertEqual(file_sha256(self.source),SOURCE_SHA256)

    def test_candidate_repeated_identically(self):
        one=self.run_writer();original=self.dest.read_bytes();self.dest.unlink()
        two=self.run_writer()
        self.assertEqual(one['candidate_sha256'],two['candidate_sha256'])
        self.assertEqual(original,self.dest.read_bytes())

    def test_wrong_source_and_mutated_catalog_not_admitted(self):
        self.source.write_bytes(self.source.read_bytes()+b'tamper')
        with self.assertRaisesRegex(PdbError,'UNADMITTED_SOURCE'):self.run_writer()
        self.assertFalse(self.dest.exists())
        self.source.write_bytes(FIXTURE.read_bytes())
        other=copy.deepcopy(self.catalog);other['publics'][0]['offset']+=1
        with self.assertRaisesRegex(PdbError,'UNADMITTED_CATALOG'):
            self.run_writer(catalog=other)
        self.assertFalse(self.dest.exists())

    def test_mutated_immutable_plan_refused(self):
        changed=copy.deepcopy(self.plan)
        changed['base_plan']['intents'][0]['data']['enumerators'][0]['value']=999
        with self.assertRaisesRegex(PdbError,'PLAN_DIGEST_MISMATCH'):
            self.run_writer(plan=changed)
        self.assertFalse(self.dest.exists())
        changed=copy.deepcopy(self.plan);changed['dependency_plan']['writer_admission']=True
        with self.assertRaisesRegex(PdbError,'PLAN_SOURCE_OR_DIGEST_MISMATCH'):
            self.run_writer(plan=changed)
        self.assertFalse(self.dest.exists())

    def test_no_overwrite_or_research_write(self):
        self.dest.write_bytes(b'existing data')
        with self.assertRaisesRegex(PdbError,'OUTPUT_MUST_BE_ABSENT'):self.run_writer()
        self.assertEqual(self.dest.read_bytes(),b'existing data')

    def test_tampering_type_and_public_index_independently_rejected(self):
        self.run_writer()
        with PDB(self.dest) as p:
            tpi=p.msf.read_stream(2);psi=p.msf.read_stream(7)
        for label,stream,data in [('type',2,tpi[:100]+bytes([tpi[100]^1])+tpi[101:]),
                  ('psi',7,psi[:40]+bytes([psi[40]^1])+psi[41:])]:
            dest=self.dir/(label+'_bad.pdb')
            msf.clone_with_replacements(self.dest,dest,{stream:data})
            with self.subTest(label=label),self.assertRaises(PdbError):
                verify_saved_catalog(self.source,dest,
                      expected_source_sha256=SOURCE_SHA256,catalog=self.catalog)

    def test_failed_oracle_and_destination_race_leave_no_bad_output(self):
        with patch('dev.pdb_edit_verification.generic_catalog_oracle.verify_saved_catalog',
                   side_effect=PdbError('INDEPENDENT_CHECK_FAILED')):
            with self.assertRaisesRegex(PdbError,'INDEPENDENT_CHECK_FAILED'):
                self.run_writer()
        self.assertFalse(self.dest.exists())
        checker=verify_saved_catalog
        def race(*a,**kw):
            proof=checker(*a,**kw)
            self.dest.write_bytes(b'third party file')
            return proof
        with patch('dev.pdb_edit_verification.generic_catalog_oracle.verify_saved_catalog',side_effect=race):
            with self.assertRaises(FileExistsError):self.run_writer()
        self.assertEqual(self.dest.read_bytes(),b'third party file')

    def test_source_change_after_oracle_not_published(self):
        def changed(*a,**kw):
            proof=verify_saved_catalog(*a,**kw)
            self.source.write_bytes(self.source.read_bytes()+b'changed')
            return proof
        with patch('dev.pdb_edit_verification.generic_catalog_oracle.verify_saved_catalog',side_effect=changed):
            with self.assertRaisesRegex(PdbError,'SOURCE_CHANGED_AFTER_ORACLE'):
                self.run_writer()
        self.assertFalse(self.dest.exists())
