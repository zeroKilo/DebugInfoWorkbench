"""Frozen minimal compiler fixture and real EXE/PDB cross-file identity tests."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from workbench import pdb
from workbench.pe import PE
from workbench.archive import Archive,write_zip

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests'/'fixtures'/'minimal_pe_pdb'


class MinimalPEPDBFixture(unittest.TestCase):
    def test_independent_rsds_link_and_manifest_hashes(self):
        m=json.loads((FIX/'fixture_manifest.json').read_text(encoding='utf-8'))
        for name,digest in m['files_sha256'].items():
            self.assertEqual(hashlib.sha256((FIX/name).read_bytes()).hexdigest(),digest,name)
        exe=(FIX/'minimal.exe').read_bytes()
        peoff=struct.unpack_from('<I',exe,0x3c)[0]
        self.assertEqual(exe[peoff:peoff+4],b'PE\0\0')
        opt=peoff+24
        self.assertEqual(struct.unpack_from('<H',exe,opt)[0],0x20b)
        debug_rva,debug_size=struct.unpack_from('<II',exe,opt+112+6*8)
        self.assertEqual(debug_size,56)
        image=PE(FIX/'minimal.exe')
        row=struct.unpack_from('<IIHHIIII',exe,image.rva_to_offset(debug_rva))
        self.assertEqual(row[4],2)
        cv=exe[row[7]:row[7]+row[5]]
        self.assertTrue(cv.startswith(b'RSDS'))
        self.assertEqual(cv[24:].split(b'\x00',1)[0],b'minimal.pdb')
        with pdb.open(FIX/'minimal.pdb') as symbols:
            self.assertEqual(symbols.info()['guid_bytes'],cv[4:20].hex())
            self.assertEqual(symbols.info()['age'],struct.unpack_from('<I',cv,20)[0])
            expected=m['expected']
            self.assertEqual(image.pe_kind,expected['pe_kind'])
            self.assertEqual(image.machine,expected['machine'])
            self.assertEqual(image.image_base,expected['image_base'])
            self.assertEqual(image.entry_point_rva,expected['entry_point_rva'])
            self.assertEqual(symbols.info()['guid_bytes'],expected['pdb_guid_bytes'])
            records=symbols.tpi()['records']
            for name,size in expected['complete_udts'].items():
                self.assertTrue(any(r.name==name and not r.forward and r.size==size for r in records),name)
            for name in expected['complete_enums']:
                self.assertTrue(any(r.name==name and not r.forward for r in records),name)
            names={x.name for x in symbols.publics()}
            self.assertTrue(set(expected['public_function_names']).issubset(names))

    def test_three_argument_runner_with_both_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            source=tmp/'input.zip'
            write_zip(source,{'minimal.exe':FIX/'minimal.exe','minimal.pdb':FIX/'minimal.pdb'})
            original=hashlib.sha256(source.read_bytes()).hexdigest()
            outputs=[]
            for k in (1,2):
                target=tmp/f'out{k}.zip'
                proc=subprocess.run([sys.executable,str(ROOT/'workbench.py'),str(source),
                    str(ROOT/'examples/minimal_pe_pdb_task.py'),str(target)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,0,proc.stdout+'\n'+proc.stderr)
                outputs.append(target.read_bytes())
                with Archive(target) as archive:
                    report=json.loads(archive.read('findings/minimal_pe_pdb.json'))
                    self.assertEqual(report['pe_kind'],'PE32+')
                    self.assertIn('ExampleRecord',report['complete_type_names'])
                    self.assertEqual(report['pdb_age'],1)
            self.assertEqual(outputs[0],outputs[1])
            self.assertEqual(original,hashlib.sha256(source.read_bytes()).hexdigest())


if __name__=='__main__':unittest.main()
