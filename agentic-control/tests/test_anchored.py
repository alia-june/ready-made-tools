from contextlib import closing
import copy, json, shutil, sqlite3, sys, tempfile, unittest
from dataclasses import asdict, replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from anchored import AnchoredKernel, sign_command, bounded_worker
from isolated import IsolatedKernel, provision
from durable import DurableKernel
from kernel import Rejected, canonical, digest
from test_kernel import A,P,C,raw,Clock

def pub(key): return key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()

class AnchorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.root=Path(tmp.name)
        self.keys=self.root/'keys'; self.pin=provision(self.keys); self.clock=Clock(); self.key=Ed25519PrivateKey.generate()
        self.path=self.root/'state.db'; self.anchor=self.root/'anchor.db'
        self.kw=dict(anchor_path=self.anchor,manifest_path=self.keys/'manifest.json',manifest_pin=self.pin,key_directory=self.keys,clock=self.clock)
        self.k=AnchoredKernel.create(self.path,P,C,10,principal='operator',admin_public=pub(self.key),**self.kw)
    def command(self,name,args=None,key=None,k=None,expires=None):
        return sign_command(key or self.key,(k or self.k).head(),name,args or {},self.clock.n+1000000000 if expires is None else expires)
    def admin(self,name,args=None): return self.k.admin(self.command(name,args))
    def prepared(self):
        self.admin('recover'); self.admin('approve',dict(action=asdict(A),ttl=1000000000)); t=self.k.begin(raw()); return t,self.k.evaluate(t)
    def test_lifecycle_and_signed_ledger(self):
        t,r=self.prepared(); d,c=self.k.commit(t,r); self.assertTrue(d.eligible); self.assertTrue(self.k.dispatch_mock(c.token,raw())); self.assertEqual(self.k.reconcile(t),'EXECUTED_UNVERIFIED')
        records=[json.loads(v) for n,v in self.k.snapshot()['audit'] if n=='SIGNED_EVIDENCE']; self.assertEqual(records,[dict(attempt=t,reports=list(r))]); self.assertEqual(self.k.snapshot()['budget'],7)
    def test_unsigned_admin_blocked(self):
        for fn,args in [(self.k.recover,()),(self.k.approve,(A,)),(self.k.update_policy,(P,)),(self.k.update_contract,(C,)),(self.k.set_health,(True,)),(self.k.revoke,('source',))]:
            with self.assertRaises(Rejected): fn(*args)
    def test_missing_recovery(self):
        with self.assertRaises(Rejected): self.k.begin(raw())
    def test_forged_admin(self):
        with self.assertRaises(Rejected): self.k.admin(self.command('recover',key=Ed25519PrivateKey.generate()))
    def test_admin_mutation(self):
        cmd=self.command('recover'); cmd['body']['operation']='health'; cmd['body']['args']={'healthy':True}
        with self.assertRaises(Rejected): self.k.admin(cmd)
    def test_expired_admin(self):
        with self.assertRaises(Rejected): self.k.admin(self.command('recover',expires=self.clock.n))
    def test_replay(self):
        cmd=self.command('recover'); self.k.admin(cmd)
        with self.assertRaises(Rejected): self.k.admin(cmd)
    def test_wrong_session(self):
        cmd=self.command('recover'); other=AnchoredKernel(self.path,**self.kw)
        with self.assertRaises(Rejected): other.admin(cmd)
    def test_takeover(self):
        self.admin('recover'); other=AnchoredKernel(self.path,**self.kw); other.admin(self.command('recover',k=other))
        with self.assertRaises(Rejected): self.k.begin(raw())
    def test_legacy_bypass(self):
        iso=IsolatedKernel(self.path,**{k:v for k,v in self.kw.items() if k!='anchor_path'})
        with self.assertRaises(Rejected): iso.recover()
        with self.assertRaises(Rejected): DurableKernel(self.path,clock=self.clock).recover()
    def test_rollback(self):
        backup=self.path.read_bytes(); self.admin('recover'); self.path.write_bytes(backup)
        with self.assertRaises(Rejected): self.k.head()
        with self.assertRaises(Rejected): self.k.begin(raw())
    def test_recomputed_checksum(self):
        self.admin('recover')
        with closing(sqlite3.connect(self.path)) as db, db:
            ver,n,cap,payload=db.execute('select version,clock,capacity,payload from state').fetchone(); data=json.loads(payload); data['healthy']=False
            db.execute('update state set payload=?,checksum=?',(canonical(data),digest('durable-v1',[ver,n,cap,data])))
        with self.assertRaises(Rejected): self.k.snapshot()
    def test_missing_anchor(self):
        self.anchor.unlink()
        with self.assertRaises(Rejected): self.k.head()
        self.assertFalse(self.k.dispatch_mock('x',raw()))
    def test_cross_store_failure_quarantine(self):
        cmd=self.command('recover')
        def fault(phase):
            if phase=='before_anchor_commit': raise RuntimeError('injected')
        self.k.fault=fault
        with self.assertRaises(RuntimeError): self.k.admin(cmd)
        self.k.fault=None
        with self.assertRaises(Rejected): self.k.head()
    def test_before_state_commit_failure(self):
        cmd=self.command('recover'); head=self.k.head()
        def fault(phase):
            if phase=='before_commit': raise RuntimeError('injected')
        self.k.fault=fault
        with self.assertRaises(RuntimeError): self.k.admin(cmd)
        self.k.fault=None; self.assertEqual(self.k.head(),head); self.k.admin(cmd)
    def test_after_anchor_ack_loss(self):
        cmd=self.command('recover')
        def fault(phase):
            if phase=='after_anchor_commit': raise RuntimeError('injected')
        self.k.fault=fault
        with self.assertRaises(RuntimeError): self.k.admin(cmd)
        self.k.fault=None; self.assertEqual(self.k.head()['seq'],1)
        with self.assertRaises(Rejected): self.k.admin(cmd)
    def test_rotate_admin(self):
        self.admin('recover'); new=Ed25519PrivateKey.generate(); self.admin('rotate_admin',{'public_key':pub(new)})
        with self.assertRaises(Rejected): self.k.admin(self.command('health',{'healthy':False}))
        self.k.admin(self.command('health',{'healthy':False},key=new)); self.assertEqual(self.k.head()['admin'],pub(new))
    def test_restrict_policy(self):
        self.admin('recover'); self.admin('restrict_policy',{'policy':asdict(replace(P,revision=2,max_cost=1))})
        with self.assertRaises(Rejected): self.admin('restrict_policy',{'policy':asdict(replace(P,revision=3,max_cost=10))})
    def test_cannot_remove_predicate(self):
        self.admin('recover')
        with self.assertRaises(Rejected): self.admin('restrict_policy',{'policy':asdict(replace(P,revision=2,required=P.required[:-1]))})
    def test_concurrent_admin_replay(self):
        cmd=self.command('recover')
        def run(_):
            try: self.k.admin(cmd); return True
            except Rejected: return False
        with ThreadPoolExecutor(max_workers=4) as ex: self.assertEqual(sum(ex.map(run,range(4))),1)
    def test_bounded_output(self):
        with self.assertRaises(Rejected): bounded_worker([sys.executable,'-c','import sys; sys.stdout.buffer.write(b"x"*1000000)'],b'',2,limit=1024)
    def test_bounded_stderr(self):
        with self.assertRaises(Rejected): bounded_worker([sys.executable,'-c','import sys; sys.stderr.buffer.write(b"x"*1000000)'],b'',2,limit=1024)
    def test_bounded_timeout(self):
        with self.assertRaises(Rejected): bounded_worker([sys.executable,'-c','import time; time.sleep(2)'],b'',.05)
    def test_bounded_success(self): self.assertEqual(bounded_worker([sys.executable,'-c','import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'],b'abc',2),b'abc')
    def test_worker_loss(self):
        t,r=self.prepared(); (self.keys/'source.key').unlink(); self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_forged_report(self):
        t,r=self.prepared(); r[0]['signature']='00'*64; self.assertFalse(self.k.commit(t,r)[0].eligible)
    def test_supervisor_not_authority(self):
        self.assertEqual(self.k.supervise()['status'],'UNAVAILABLE_OR_INVALID'); self.admin('recover'); before=self.k.head(); self.assertEqual(self.k.supervise(),{'status':'OBSERVED_HEALTHY','authorization':False}); self.assertEqual(self.k.head(),before)
    def test_supervisor_missing_evaluator(self):
        self.admin('recover'); (self.keys/'source.key').unlink(); self.assertEqual(self.k.supervise()['status'],'UNAVAILABLE_OR_INVALID')
    def test_supervisor_rollback(self):
        old=self.path.read_bytes(); self.admin('recover'); self.path.write_bytes(old); self.assertEqual(self.k.supervise()['status'],'UNAVAILABLE_OR_INVALID')
