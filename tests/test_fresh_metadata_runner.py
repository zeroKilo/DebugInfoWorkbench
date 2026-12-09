"""Three-argument Workbench integration for the read-only fresh G1 preflight."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from workbench.archive import Archive,write_zip

ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'tests/fixtures/minimal_pe_pdb'
TASK=ROOT/'examples/fresh_pdb_preflight_task.py'


class FreshMetadataRunnerTests(unittest.TestCase):
    def run_fixture(self, metadata_file=None):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            input_file=root/'input.zip'
            source=metadata_file or FIX/'fresh_metadata_v1.json'
            write_zip(input_file, {'image.exe':FIX/'minimal.exe',
                                   'fresh_metadata.json':source})
            before=hashlib.sha256(input_file.read_bytes()).digest()
            output=[]
            for i in range(2):
                dest=root/('output%d.zip'%i)
                proc=subprocess.run([sys.executable,str(ROOT/'workbench.py'),
                    str(input_file),str(TASK),str(dest)],
                    capture_output=True,text=True,timeout=90)
                self.assertEqual(proc.returncode,0 if source == FIX/'fresh_metadata_v1.json' else 2,
                                 proc.stdout+'\n'+proc.stderr)
                output.append(dest.read_bytes())
                with Archive(dest) as z:
                    self.assertFalse(any(n.lower().endswith('.pdb') for n in z.names()))
                    if source == FIX/'fresh_metadata_v1.json':
                        report=json.loads(z.read('findings/fresh_metadata_preflight.json'))
                        self.assertEqual(report['status'],'G1_PREFLIGHT_ONLY')
                        self.assertFalse(report['authorizes_pdb_writing'])
                        self.assertEqual(report['counts']['types'],1)
                    else:
                        self.assertIn('diagnostics/traceback.txt',z.names())
                        self.assertNotIn('findings/fresh_metadata_preflight.json',z.names())
            self.assertEqual(output[0],output[1])
            self.assertEqual(before,hashlib.sha256(input_file.read_bytes()).digest())

    def test_fresh_metadata_runner_reproducible(self):
        self.run_fixture()

    def test_corrupt_manifest_fails_without_output(self):
        with tempfile.TemporaryDirectory() as d:
            src=json.loads((FIX/'fresh_metadata_v1.json').read_text())
            src['types'][0]['size']=99
            target=Path(d)/'corrupt.json'
            target.write_text(json.dumps(src))
            self.run_fixture(target)

if __name__=='__main__':
    unittest.main()
