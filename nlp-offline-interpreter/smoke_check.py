"""New standalone packaging checks; no suite adapters. Root MIT license."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class PackagingSmoke(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'package'
        shutil.copytree(Path(__file__).resolve().parent,self.root)
        self.env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
        self.env['PYTHONPATH']=str(self.root/'src')

    def run_python(self,*args):
        return subprocess.run([sys.executable,'-B','-S',*args],cwd=self.root,env=self.env,capture_output=True,text=True,encoding='utf-8',timeout=10)

    def no_authority(self,result):
        self.assertEqual(result['authority_effect'],'NONE')
        self.assertIs(result['execution_allowed'],False)

    def test_basic_analyzes_only(self):
        sample=self.root/'sample notes.txt';sample.write_bytes(b'unchanged sample')
        before=hashlib.sha256(sample.read_bytes()).hexdigest()
        p=self.run_python('-m','nlp_offline_interpreter','--basic','Open the sample notes.')
        self.assertEqual(p.returncode,0,p.stderr)
        result=json.loads(p.stdout);self.no_authority(result)
        self.assertEqual(result['candidates'][0]['operation'],'text.analyze')
        self.assertEqual(result['source_text'],'Open the sample notes.')
        self.assertEqual(hashlib.sha256(sample.read_bytes()).hexdigest(),before)

    def test_missing_integration_expected(self):
        p=self.run_python('-m','nlp_offline_interpreter','--check-integration')
        self.assertEqual(p.returncode,4,p.stderr)
        result=json.loads(p.stdout);self.no_authority(result)
        self.assertIs(result['available'],False)
        self.assertEqual(set(result['missing_modules']),{'lexicon_core.tasks','omni_cli','wordnet_lexicon'})

    def test_normal_suite_mode_refuses(self):
        p=self.run_python('-m','nlp_offline_interpreter','Open the sample notes.')
        self.assertEqual(p.returncode,4)
        result=json.loads(p.stderr);self.no_authority(result)
        self.assertEqual(result['status'],'unavailable')

    def test_no_interpretation_remains_unparsed(self):
        # Fixed test code, not a request-selected executable or generated program.
        code="from nlp_offline_interpreter.core import Interpreter, canonical_json; print(canonical_json(Interpreter(()).interpret('Open the sample notes.')))"
        p=self.run_python('-c',code)
        self.assertEqual(p.returncode,0,p.stderr)
        result=json.loads(p.stdout);self.no_authority(result)
        self.assertEqual(result['status'],'unparsed')
        self.assertEqual(result['candidates'],[])
        self.assertTrue(result['unresolved'])


if __name__=='__main__':
    unittest.main(verbosity=2)
