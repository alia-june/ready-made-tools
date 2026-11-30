from contextlib import closing
import os, sqlite3, subprocess, sys, tempfile, unittest, threading, random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from durable import DurableKernel
from kernel import Rejected
from test_kernel import A,P,C,raw,Clock

class DurableTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'state.db'; self.clock=Clock()
        self.k=DurableKernel.create(self.path,P,C,10,principal='operator',clock=self.clock)
        self.k.approve(A)
    def other(self,**kw): return DurableKernel(self.path,clock=self.clock,**kw)
    def prepared(self):
        t=self.k.begin(raw()); return t,self.k.evaluate(t)
    def committed(self):
        t,r=self.prepared(); d,c=self.k.commit(t,r); self.assertTrue(d.eligible); return t,c
    def fail(self,phase):
        def hook(p):
            if p==phase: raise RuntimeError('injected fault')
        return self.other(fault=hook)
    def test_reopen_attempt_reports(self):
        t,r=self.prepared(); self.assertTrue(self.other().commit(t,r)[0].eligible)
        self.assertFalse(self.other().commit(t,r)[0].eligible)
    def test_reopen_dispatch_replay(self):
        t,c=self.committed(); self.assertTrue(self.other().dispatch_mock(c.token,raw()))
        self.assertFalse(self.other().dispatch_mock(c.token,raw())); self.assertEqual(self.other().reconcile(t),'EXECUTED_UNVERIFIED')
        self.assertEqual(self.other().snapshot()['budget'],7)
    def test_cancel_once(self):
        t,c=self.committed(); self.assertTrue(self.other().cancel(c.token)); self.assertFalse(self.k.cancel(c.token))
        self.assertFalse(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.reconcile(t),'CANCELLED'); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_stop_refund_once(self):
        t,c=self.committed(); self.k.revoke('source'); self.assertFalse(self.other().dispatch_mock(c.token,raw()))
        self.assertFalse(self.other().dispatch_mock(c.token,raw())); self.assertFalse(self.k.cancel(c.token)); self.assertEqual(self.k.snapshot()['budget'],10); self.assertEqual(self.k.reconcile(t),'STOPPED')
    def test_wrong_target_no_refund(self):
        t,c=self.committed(); self.assertFalse(self.k.dispatch_mock(c.token,raw(replace(A,resource='other')))); self.assertEqual(self.k.snapshot()['budget'],7); self.assertTrue(self.k.dispatch_mock(c.token,raw()))
    def test_expiry_refund(self):
        t,c=self.committed(); self.clock.n+=1_000_000_000; self.assertFalse(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_policy_durable(self):
        t,r=self.prepared(); self.other().update_policy(replace(P,revision=2,denies=(A.key,))); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_recover_preserves_effects_and_invalidates_pending(self):
        t,c=self.committed(); self.assertTrue(self.k.dispatch_mock(c.token,raw())); u,d=self.committed(); v,r=self.prepared()
        self.assertEqual(self.other().recover(),(u,)); self.assertEqual(self.k.reconcile(t),'EXECUTED_UNVERIFIED'); self.assertEqual(self.k.reconcile(u),'CANCELLED'); self.assertFalse(self.k.commit(v,r)[0].eligible); self.assertEqual(self.k.snapshot()['budget'],7); self.assertEqual(self.k.recover(),())
        x,y=self.prepared(); self.assertFalse(self.k.commit(x,y)[0].eligible)
    def test_rollback_clock(self):
        t,r=self.prepared(); self.clock.n+=10; self.k.decide(t,r); self.clock.n-=1
        with self.assertRaises(Rejected): self.other().commit(t,r)
        self.assertEqual(self.k.reconcile(t),'NOT_COMMITTED'); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_clock_failure_reconciliation(self):
        t,c=self.committed(); self.clock.n=None
        with self.assertRaises(Rejected): self.k.dispatch_mock(c.token,raw())
        self.assertEqual(self.k.reconcile(t),'COMMITTED')
    def test_exception_before_commit(self):
        t,r=self.prepared(); before=self.k.snapshot()
        for p in ('after_operation','before_commit'):
            with self.subTest(p=p),self.assertRaises(RuntimeError): self.fail(p).commit(t,r)
            self.assertEqual(self.k.snapshot(),before)
        self.assertTrue(self.k.commit(t,r)[0].eligible)
    def test_exception_after_commit(self):
        t,r=self.prepared()
        with self.assertRaises(RuntimeError): self.fail('after_commit').commit(t,r)
        self.assertEqual(self.k.reconcile(t),'COMMITTED'); self.assertFalse(self.k.commit(t,r)[0].eligible); self.assertEqual(self.k.snapshot()['budget'],7)
    def test_dispatch_failure_before_commit(self):
        t,c=self.committed(); before=self.k.snapshot()
        with self.assertRaises(RuntimeError): self.fail('before_commit').dispatch_mock(c.token,raw())
        self.assertEqual(self.k.snapshot(),before); self.assertTrue(self.k.dispatch_mock(c.token,raw()))
    def test_dispatch_ack_loss(self):
        t,c=self.committed()
        with self.assertRaises(RuntimeError): self.fail('after_commit').dispatch_mock(c.token,raw())
        self.assertEqual(self.k.reconcile(t),'EXECUTED_UNVERIFIED'); self.assertFalse(self.k.dispatch_mock(c.token,raw())); self.assertEqual(len(self.k.snapshot()['effects']),1)
    def test_concurrent_handles_commit(self):
        t,r=self.prepared(); barrier=threading.Barrier(8)
        def f(i): barrier.wait(); return self.other().commit(t,r)[0].eligible
        with ThreadPoolExecutor(8) as pool: results=list(pool.map(f,range(8)))
        self.assertEqual(sum(results),1); self.assertEqual(self.k.snapshot()['budget'],7)
    def test_concurrent_dispatch_cancel(self):
        t,c=self.committed(); barrier=threading.Barrier(2)
        def f(i):
            barrier.wait(); k=self.other(); return k.cancel(c.token) if i else k.dispatch_mock(c.token,raw())
        with ThreadPoolExecutor(2) as pool: results=list(pool.map(f,range(2)))
        self.assertEqual(sum(results),1); s=self.k.snapshot(); self.assertEqual(s['budget'],7 if results[0] else 10); self.assertEqual(len(s['effects']),int(results[0]))
    def test_no_implicit_create_or_overwrite(self):
        with self.assertRaises(FileExistsError): DurableKernel.create(self.path,P,C,100,principal='operator',clock=self.clock)
        missing=self.path.parent/'missing.db'
        with self.assertRaises(sqlite3.OperationalError): DurableKernel(missing).snapshot()
        self.assertFalse(missing.exists()); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_checksum_corruption_blocks(self):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute("UPDATE state SET checksum='invalid'")
        with self.assertRaises(Rejected): self.k.snapshot()
    def test_version_mismatch_blocks(self):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute('UPDATE state SET version=99')
        with self.assertRaises(Rejected): self.k.snapshot()
    def crash_dispatch(self,phase,token):
        code='''import os,sys
from durable import DurableKernel
from kernel import canonical
phase, path, token = sys.argv[1:]
def fault(p):
    if p==phase: os._exit(71)
k=DurableKernel(path,clock=lambda:100,fault=fault)
k.dispatch_mock(token,canonical(dict(principal='operator',effect='write',resource='sample',cost=3)))
'''
        r=subprocess.run([sys.executable,'-c',code,phase,str(self.path),token],cwd=Path(__file__).resolve().parents[1],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,71,r.stderr.decode())
    def test_process_death_before_commit(self):
        t,c=self.committed(); self.crash_dispatch('before_commit',c.token); self.assertEqual(self.k.reconcile(t),'COMMITTED'); self.assertEqual(self.k.snapshot()['effects'],()); self.assertEqual(self.k.recover(),(t,)); self.assertEqual(self.k.snapshot()['budget'],10)
    def test_process_death_after_commit(self):
        t,c=self.committed(); self.crash_dispatch('after_commit',c.token); self.assertEqual(self.k.reconcile(t),'EXECUTED_UNVERIFIED'); self.assertEqual(self.k.recover(),()); self.assertEqual(self.k.snapshot()['budget'],7); self.assertFalse(self.k.dispatch_mock(c.token,raw()))
    def test_header_corruption_blocks(self):
        with closing(sqlite3.connect(self.path)) as db, db: db.execute('UPDATE state SET clock=0')
        with self.assertRaises(Rejected): self.k.snapshot()
    def test_cancel_fault_rolls_back_refund(self):
        t,c=self.committed(); before=self.k.snapshot()
        with self.assertRaises(RuntimeError): self.fail('before_commit').cancel(c.token)
        self.assertEqual(self.k.snapshot(),before); self.assertTrue(self.k.cancel(c.token))
    def test_concurrent_process_dispatch(self):
        t,c=self.committed()
        code="""import sys
from durable import DurableKernel
from kernel import canonical
k=DurableKernel(sys.argv[1],clock=lambda:100)
print(int(k.dispatch_mock(sys.argv[2],canonical(dict(principal='operator',effect='write',resource='sample',cost=3)))))
"""
        args=[sys.executable,'-c',code,str(self.path),c.token]
        procs=[subprocess.Popen(args,cwd=Path(__file__).resolve().parents[1],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(4)]
        results=[]
        for p in procs:
            out,err=p.communicate(timeout=10); self.assertEqual(p.returncode,0,err.decode()); results.append(int(out))
        self.assertEqual(sum(results),1); self.assertEqual(len(self.k.snapshot()['effects']),1)
    def test_random_lifecycle_conservation(self):
        rng=random.Random(44); spent=0
        path=self.path.parent/'random.db'
        self.k=DurableKernel.create(path,P,C,300,principal='operator',clock=self.clock)
        for i in range(100):
            self.k.approve(A); t,r=self.prepared(); d,c=self.k.commit(t,r)
            self.assertTrue(d.eligible)
            if d.eligible:
                op=rng.choice(('dispatch','cancel','recover','stop'))
                if op=='dispatch': self.assertTrue(self.k.dispatch_mock(c.token,raw())); spent+=3
                elif op=='cancel': self.assertTrue(self.k.cancel(c.token))
                elif op=='recover': self.k.recover()
                else: self.k.approve(A); self.assertFalse(self.k.dispatch_mock(c.token,raw()))
            self.assertEqual(self.k.snapshot()['budget'],300-spent)
            self.assertEqual(len(self.k.snapshot()['effects'])*3,spent)
if __name__=='__main__': unittest.main()
