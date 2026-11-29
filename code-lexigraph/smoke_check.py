"""New packaging checks; never executes generated Python. Root MIT license."""
import ast
import copy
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
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'package'
        shutil.copytree(Path(__file__).resolve().parent, self.root)
        self.bundle = json.loads((self.root/'examples/minimal.bundle.json').read_text())

    def run_cli(self, *args):
        env = {k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')}
        return subprocess.run([sys.executable,'-B','-S','-m','code_lexigraph',*args],cwd=self.root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=10)

    def test_inspect_trace_and_syntax(self):
        p=self.run_cli('examples/minimal.bundle.json')
        self.assertEqual(p.returncode,0,p.stderr)
        result=json.loads(p.stdout);ast.parse(result['python'])
        self.assertEqual(set(result),{'python','human','trace','inverse','spans'})
        self.assertFalse((self.root/'example.py').exists())
        nodes={n['id'] for n in self.bundle['graph']['nodes']}
        self.assertEqual(len(result['trace']),1)
        for record in result['trace']:
            self.assertIn(record['code'],nodes)
            self.assertTrue(set(record['meanings'])<=nodes)
            self.assertEqual(record['generated'],result['spans'][record['blueprint']])
            self.assertLessEqual(record['generated']['end'],len(result['python'].splitlines()))
        self.assertEqual(set(result['spans']),{'I01','F01','A01','T01'})
        for node,blueprints in result['inverse'].items():
            self.assertIn(node,nodes)
            self.assertTrue(set(blueprints)<=set(result['spans']))

    def test_write_outputs_without_execution(self):
        p=self.run_cli('examples/minimal.bundle.json','--out','new-output')
        self.assertEqual(p.returncode,0,p.stderr)
        out=self.root/'new-output'
        self.assertEqual({x.name for x in out.iterdir()},{'example.py','CONTRACT.md','TRACE.json'})
        ast.parse((out/'example.py').read_text())
        self.assertIn('profile L01',(out/'CONTRACT.md').read_text())
        self.assertIn('trace',json.loads((out/'TRACE.json').read_text()))

    def test_malformed_input_refuses(self):
        (self.root/'bad.json').write_text('{')
        p=self.run_cli('bad.json','--out','refused')
        self.assertEqual(p.returncode,2)
        self.assertFalse((self.root/'refused').exists())

    def test_unresolved_binding_refuses(self):
        bad=copy.deepcopy(self.bundle);bad['bindings']['survivor']['status']='unresolved'
        (self.root/'bad.json').write_text(json.dumps(bad))
        p=self.run_cli('bad.json','--out','refused')
        self.assertEqual(p.returncode,2)
        self.assertIn('unresolved binding',p.stderr)
        self.assertFalse((self.root/'refused').exists())

    def test_existing_outputs_preserved(self):
        out=self.root/'existing';out.mkdir()
        before={n:('sentinel '+n).encode() for n in ('example.py','CONTRACT.md','TRACE.json')}
        for n,data in before.items():(out/n).write_bytes(data)
        p=self.run_cli('examples/minimal.bundle.json','--out','existing')
        self.assertEqual(p.returncode,2)
        self.assertIn('refusing to overwrite',p.stderr)
        self.assertEqual({x.name:x.read_bytes() for x in out.iterdir()},before)


if __name__=='__main__':
    unittest.main(verbosity=2)
