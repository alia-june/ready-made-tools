import copy, hashlib, json, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
from isolated import IsolatedKernel, provision, WORKER
from durable import DurableKernel
from kernel import Rejected, canonical
from test_kernel import A,P,C,raw,Clock

class IsolatedTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.keys=self.root/'keys'; self.pin=provision(self.keys)
        self.path=self.root/'state.db'; self.clock=Clock()
        self.kw=dict(manifest_path=self.keys/'manifest.json',manifest_pin=self.pin,key_directory=self.keys,clock=self.clock)
        self.k=IsolatedKernel.create(self.path,P,C,10,principal='operator',**self.kw)
    def prepared(self):
        self.k.recover(); self.k.approve(A); t=self.k.begin(raw()); return t,self.k.evaluate(t)
    def committed(self):
        t,r=self.prepared(); d,c=self.k.commit(t,r); self.assertTrue(d.eligible); return t,c
    def test_gate_before_recovery(self):
        with self.assertRaises(Rejected): self.k.approve(A)
        with self.assertRaises(Rejected): self.k.begin(raw())
        self.assertEqual(self.k.snapshot()['budget'],10)
    def test_legacy_adapter_blocked(self):
        k=DurableKernel(self.path,clock=self.clock)
        with self.assertRaises(Rejected): k.approve(A)
        self.k.recover()
        with self.assertRaises(Rejected): k.recover()
        self.assertEqual(k.snapshot()['budget'],10)
    def test_signed_lifecycle(self):
        t,r=self.prepared(); self.assertEqual(len(r),4); self.assertTrue(self.k.decide(t,r).eligible)
        d,c=self.k.commit(t,r); self.assertTrue(d.eligible); self.assertTrue(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.reconcile(t),'EXECUTED_UNVERIFIED')
        self.assertFalse(self.k.commit(t,r)[0].eligible); self.assertFalse(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.snapshot()['budget'],7)
        self.assertTrue(any(name=='ISOLATED_REPORTS' for name,_ in self.k.snapshot()['audit']))
    def test_signature_mutation(self):
        t,r=self.prepared(); x=copy.deepcopy(r); x[0]['signature']='00'*64; self.assertFalse(self.k.decide(t,x).eligible)
    def test_body_mutation(self):
        t,r=self.prepared()
        for field,value in [('outcome','FAIL'),('challenge','0'),('session','other'),('manifest','other'),('kind','probe')]:
            with self.subTest(field=field):
                x=copy.deepcopy(r); x[0]['body'][field]=value; self.assertFalse(self.k.decide(t,x).eligible)
    def test_coverage(self):
        t,r=self.prepared(); self.assertFalse(self.k.decide(t,r[:-1]).eligible); self.assertFalse(self.k.decide(t,(r[0],r[0],*r[2:])).eligible); self.assertTrue(self.k.decide(t,r[::-1]).eligible)
    def test_cross_attempt(self):
        t,r=self.prepared(); u=self.k.begin(raw()); self.assertFalse(self.k.decide(u,r).eligible)
    def test_manifest_pin(self):
        self.kw['manifest_pin']='0'*64
        with self.assertRaises(Rejected): IsolatedKernel(self.path,**self.kw)
    def test_build_substitution(self):
        t,r=self.prepared(); fake=self.root/'fake.py'; fake.write_text('raise SystemExit(0)')
        with patch('isolated.WORKER',fake): self.assertFalse(self.k.commit(t,r)[0].eligible)
        self.assertEqual(self.k.reconcile(t),'NOT_COMMITTED')
    def test_missing_worker_key(self):
        t,r=self.prepared(); (self.keys/'source.key').unlink(); self.assertFalse(self.k.commit(t,r)[0].eligible); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_wrong_worker_key(self):
        t,r=self.prepared(); (self.keys/'source.key').write_bytes((self.keys/'authority.key').read_bytes()); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_timeout(self):
        t,r=self.prepared()
        with patch('isolated.subprocess.run',side_effect=subprocess.TimeoutExpired('worker',.01)): self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_actual_worker_exit(self):
        t,r=self.prepared(); (self.keys/'source.key').write_bytes(b'bad')
        with self.assertRaises(Rejected): self.k.evaluate(t)
    def test_worker_loss_before_dispatch(self):
        t,c=self.committed(); (self.keys/'source.key').unlink(); self.assertFalse(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.reconcile(t),'COMMITTED'); self.assertEqual(self.k.snapshot()['effects'],()); self.assertEqual(self.k.recover(),(t,)); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_session_takeover(self):
        t,c=self.committed(); other=IsolatedKernel(self.path,**self.kw)
        self.assertFalse(other.dispatch_mock(c.token,raw())); self.assertEqual(other.recover(),(t,)); self.assertFalse(self.k.dispatch_mock(c.token,raw()))
        with self.assertRaises(Rejected): self.k.approve(A)
        self.assertEqual(other.snapshot()['budget'],10)
    def test_recovery_invalidates_reports(self):
        t,r=self.prepared(); other=IsolatedKernel(self.path,**self.kw); other.recover(); other.approve(A); self.assertFalse(other.decide(t,r).eligible)
    def test_policy_independent_denial(self):
        self.k.recover(); self.k.update_policy(replace(P,revision=2,denies=(A.key,))); self.k.approve(A); t=self.k.begin(raw()); r=self.k.evaluate(t)
        self.assertEqual(next(x['body']['outcome'] for x in r if x['body']['predicate']=='authority'),'FAIL'); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_policy_change_after_report(self):
        t,r=self.prepared(); self.k.update_policy(replace(P,revision=2,denies=(A.key,))); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_revocation(self):
        t,r=self.prepared(); self.k.revoke('source'); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_probe_replay(self):
        self.k.recover(); r=self.k._request('source','probe'); env=self.k._exchange(r)
        result=subprocess.CompletedProcess([],0,canonical(env),b'')
        with patch('isolated.subprocess.run',return_value=result),self.assertRaises(Rejected): self.k._exchange(self.k._request('source','probe'))
    def test_recovery_fault(self):
        t,c=self.committed()
        def fault(phase):
            if phase=='before_commit': raise RuntimeError('fault')
        other=IsolatedKernel(self.path,**self.kw,fault=fault)
        with self.assertRaises(RuntimeError): other.recover()
        self.assertTrue(self.k.dispatch_mock(c.token,raw()))
    def test_expired_binding(self):
        t,r=self.prepared(); self.clock.n+=1_000_000_000; self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_worker_response_not_report(self):
        t,r=self.prepared(); probe=self.k._exchange(self.k._request('source','probe')); self.assertFalse(self.k.decide(t,(probe,*r[1:])).eligible)
    def test_faulty_authenticated_pass_cannot_override_policy(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        self.k.recover(); self.k.update_policy(replace(P,revision=2,denies=(A.key,))); self.k.approve(A); t=self.k.begin(raw()); r=self.k.evaluate(t)
        for env in r:
            p=env['body']['predicate']; env['body']['outcome']='PASS'
            key=Ed25519PrivateKey.from_private_bytes((self.keys/(p+'.key')).read_bytes())
            env['signature']=key.sign(b'ac-isolated-report-v1\0'+canonical(env['body'])).hex()
        self.assertFalse(self.k.decide(t,r).eligible)
    def test_real_subprocess_timeout(self):
        self.k.recover(); self.k._timeout=0.000001
        with self.assertRaises(Rejected): self.k._exchange(self.k._request('source','probe'))
