"""G3 portable task: new disposable PDB generated only from PE+metadata."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from workbench.archive import Archive, write_zip
from dev.fresh_g3_independent_oracle import check as independently_check

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/minimal_pe_pdb'
TASK=ROOT/'examples/fresh_pdb_g3_task.py'


class FreshG3RunnerTests(unittest.TestCase):
    def perform(self,metadata,valid):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            input_path=root/'input.zip'
            write_zip(input_path,{'image.exe':FIX/'minimal.exe','fresh_metadata.json':metadata})
            orig_hash=hashlib.sha256(input_path.read_bytes()).hexdigest()
            outputs=[]
            for i in range(2):
                dest=root/f'result{i}.zip'
                proc=subprocess.run([sys.executable,str(ROOT/'workbench.py'),
                    str(input_path),str(TASK),str(dest)],cwd=ROOT,
                    capture_output=True,text=True,timeout=90)
                self.assertEqual(proc.returncode,0 if valid else 2,proc.stdout+proc.stderr)
                outputs.append(dest.read_bytes())
                with Archive(dest) as archive:
                    if valid:
                        raw=archive.read('experimental/fresh_candidate_G3.pdb')
                        info=json.loads(archive.read('findings/fresh_g3_manifest.json'))
                        saved=root/f'candidate_{i}.pdb';saved.write_bytes(raw)
                        independent=independently_check(saved,FIX/'minimal.exe')
                        self.assertEqual(independent['type_records'],info['type_count'])
                        self.assertFalse(info['release_candidate_approved'])
                        self.assertFalse(info['independent_external_import_verified'])
                    else:
                        self.assertIn('diagnostics/traceback.txt',archive.names())
                        self.assertFalse(any(n.endswith('.pdb') for n in archive.names()))
            self.assertEqual(outputs[0],outputs[1])
            self.assertEqual(orig_hash,hashlib.sha256(input_path.read_bytes()).hexdigest())

    def test_real_compiler_fixture_twice_identical(self):
        self.perform(FIX/'fresh_metadata_v1.json',True)

    def test_bad_manifest_no_output(self):
        with tempfile.TemporaryDirectory() as td:
            data=json.loads((FIX/'fresh_metadata_v1.json').read_text())
            data['publics'][0]['rva']+=1
            path=Path(td)/'invalid.json';path.write_text(json.dumps(data))
            self.perform(path,False)


if __name__=='__main__':unittest.main()
