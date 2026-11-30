import unittest, sqlite3, os
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import Rejected, canonical
from trust_service import signed, verified
from recovery import RecoveryGate, RecoveryWitness, RECOVER, WITNESS, fingerprint, meta_hash
from test_judgment import A, nonce, request
import test_continuity as fixtures

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        fixtures.ContinuityTests.setUp(self)
        self.g=RecoveryGate.create(self.root/'recovery',self.gkey,self.v,clock=lambda:self.clock)
    head=fixtures.ContinuityTests.head
    call=fixtures.ContinuityTests.call
    prep=fixtures.ContinuityTests.prep
    stage=fixtures.ContinuityTests.stage
    bundle=fixtures.ContinuityTests.bundle
    final=fixtures.ContinuityTests.final
    def req(self,action=A):
        t=self.call('challenge',action=action)
        return request(self.admin,self.cfg,self.head(),self.clock,action=action,tx=t['tx'])
    def pending(self):
        r=self.req(); self.prep(r); return r
    def command(self,**changes):
        s=self.call('checkpoint'); h=s['state']['body']; m=s['metadata']; b=dict(context=self.g.context,state=fingerprint(h),metadata=meta_hash(m),tx=h['pending']['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=self.clock,expires=self.clock+1000); b.update(changes); return signed(self.admin,RECOVER,b)
    def expire(self): self.clock+=11_000_000_000
    def recover(self,cmd=None): return self.call('recover','operator',command=cmd or self.command())
    def witness(self): return RecoveryWitness.create(self.root/'witness',Ed25519PrivateKey.generate(),self.gkey.public_key(),self.g.context,self.call('checkpoint'))
    def test_normal(self):
        r=self.pending(); self.stage(r); self.assertEqual(self.final()['body']['seq'],1)
    def test_no_ticket(self):
        with self.assertRaises(Rejected): self.prep(request(self.admin,self.cfg,self.head(),self.clock))
    def test_wrong_ticket(self):
        self.req()
        with self.assertRaises(Rejected): self.prep(request(self.admin,self.cfg,self.head(),self.clock))
    def test_ticket_action_substitution(self):
        r=self.req(); r['action']=dict(A,cost=1)
        with self.assertRaises(Rejected): self.prep(r)
    def test_no_second_ticket(self):
        self.req()
        with self.assertRaises(Rejected): self.req()
    def test_expired_ticket_replaced(self):
        r=self.req(); self.clock+=61_000_000_000; new=self.req(); self.assertNotEqual(r['tx'],new['tx'])
        with self.assertRaises(Rejected): self.prep(r)
    def test_approval_before_ticket(self):
        r=self.req(); r=request(self.admin,self.cfg,self.head(),self.clock-1,tx=r['tx'])
        with self.assertRaises(Rejected): self.prep(r)
    def test_recover_expired(self):
        r=self.pending(); before=self.call('status')['head']; self.expire(); self.assertEqual(self.recover()['status'],'RETIRED_NO_GATE_EFFECT'); h=self.call('status'); self.assertIsNone(h['pending']); self.assertEqual(h['head'],before); self.assertIn(r['tx'],self.call('checkpoint')['metadata']['body']['retired']); self.prep(self.req())
    def test_live_recovery_denied(self):
        self.pending()
        with self.assertRaises(Rejected): self.recover()
    def test_controller_recovery_denied(self):
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.call('recover',command=self.command())
    def test_forged_recovery(self):
        self.pending(); self.expire(); cmd=signed(self.jkey,RECOVER,self.command()['body'])
        with self.assertRaises(Rejected): self.recover(cmd)
    def test_wrong_state(self):
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.recover(self.command(state='0'*64))
    def test_wrong_metadata(self):
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.recover(self.command(metadata='0'*64))
    def test_wrong_tx(self):
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.recover(self.command(tx=nonce()))
    def test_no_effect_claim(self):
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.recover(self.command(decision='EXTERNAL_EFFECT_ABSENT'))
    def test_expired_command(self):
        self.pending(); self.expire(); cmd=self.command(); self.clock+=1000
        with self.assertRaises(Rejected): self.recover(cmd)
    def test_replay(self):
        self.pending(); self.expire(); cmd=self.command(); self.recover(cmd)
        with self.assertRaises(Rejected): self.recover(cmd)
        self.pending(); self.expire()
        with self.assertRaises(Rejected): self.recover(cmd)
    def test_candidate_judgment_not_undone(self):
        r=self.pending(); self.stage(r); self.expire(); self.recover(); self.assertEqual(self.head()['seq'],1); self.assertEqual(self.call('status')['head']['seq'],0)
        with self.assertRaises(Rejected): self.final()
    def test_recovery_rollback(self):
        self.pending(); self.expire(); cmd=self.command()
        def fault(point):
            if point=='before_recovery_commit': raise RuntimeError('fault')
        self.g.fault=fault
        with self.assertRaises(RuntimeError): self.recover(cmd)
        self.assertIsNotNone(self.call('status')['pending']); self.g.fault=None; self.recover(cmd)
    def test_lost_ack(self):
        r=self.pending(); self.expire()
        def fault(point):
            if point=='after_recovery_commit': raise RuntimeError('fault')
        self.g.fault=fault
        with self.assertRaises(RuntimeError): self.recover()
        self.assertIn(r['tx'],self.call('checkpoint')['metadata']['body']['retired'])
    def test_concurrent_recover(self):
        self.pending(); self.expire(); cmd=self.command()
        def run(_):
            try: self.recover(cmd); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=8) as ex: self.assertEqual(sum(ex.map(run,range(8))),1)
    def test_meta_tamper(self):
        with closing(sqlite3.connect(self.g.path)) as db: db.execute('UPDATE recovery SET envelope=?',(b'{}',)); db.commit()
        with self.assertRaises(Rejected): self.call('status')
    def test_witness_each_revision(self):
        w=self.witness(); r=self.req(); w.observe(self.call('checkpoint')); self.prep(r); w.observe(self.call('checkpoint')); self.stage(r); self.final(); e=w.observe(self.call('checkpoint')); self.assertEqual(verified(w.key.public_key(),WITNESS,e)['revision'],3)
    def test_witness_rollback(self):
        w=self.witness(); before=self.g.path.read_bytes(); self.req(); w.observe(self.call('checkpoint')); self.g.path.write_bytes(before)
        with self.assertRaises(Rejected): w.observe(self.call('checkpoint'))
    def test_witness_skipped_revision(self):
        w=self.witness(); self.pending()
        with self.assertRaises(Rejected): w.observe(self.call('checkpoint'))
    def test_witness_same_revision_fork(self):
        w=self.witness(); before=self.g.path.read_bytes(); self.req(); w.observe(self.call('checkpoint')); self.g.path.write_bytes(before); self.req()
        with self.assertRaises(Rejected): w.observe(self.call('checkpoint'))
    def test_witness_joint_rollback_limit(self):
        w=self.witness(); g=self.g.path.read_bytes(); old=w.path.read_bytes(); self.req(); w.observe(self.call('checkpoint')); self.g.path.write_bytes(g); w.path.write_bytes(old); self.assertEqual(w.observe(self.call('checkpoint'))['body']['revision'],0)
    def test_witness_offline_limit(self):
        w=self.witness(); r=self.pending(); self.stage(r); self.final(); self.assertEqual(self.call('status')['head']['seq'],1)
        with self.assertRaises(Rejected): w.observe(self.call('checkpoint'))
    @unittest.skipUnless(hasattr(os,'fork'),'POSIX process fault fixture')
    def test_process_crash_before_recovery_commit(self):
        self.pending(); self.expire(); cmd=self.command()
        self.g.fault=lambda point: os._exit(71) if point=='before_recovery_commit' else None
        pid=os.fork()
        if pid==0:
            try: self.recover(cmd)
            finally: os._exit(99)
        _,status=os.waitpid(pid,0); self.assertEqual(os.waitstatus_to_exitcode(status),71)
        self.g.fault=None; self.assertIsNotNone(self.call('status')['pending']); self.recover(cmd)
    @unittest.skipUnless(hasattr(os,'fork'),'POSIX process fault fixture')
    def test_process_crash_after_recovery_commit(self):
        r=self.pending(); self.expire(); cmd=self.command()
        self.g.fault=lambda point: os._exit(72) if point=='after_recovery_commit' else None
        pid=os.fork()
        if pid==0:
            try: self.recover(cmd)
            finally: os._exit(99)
        _,status=os.waitpid(pid,0); self.assertEqual(os.waitstatus_to_exitcode(status),72)
        self.g.fault=None; self.assertIsNone(self.call('status')['pending']); self.assertIn(r['tx'],self.call('checkpoint')['metadata']['body']['retired'])
