import unittest
from contextlib import closing
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, Rejected
from trust_service import signed
from witnessed import ENTRY, entry_hash, proposal_hash
from verification import load
from reconcile import ReconciliationAnchor, ReconciliationClient, ReconciliationJournal, RECONCILE, REPLY
from test_judgment import A, nonce
import test_external_anchor as fixtures

class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        fixtures.AnchorTests.setUp(self)
        self.rk=Ed25519PrivateKey.generate()
        self.r=ReconciliationAnchor.provision(self.root/'reconcile',self.rk,self.wkey.public_key(),self.gkey.public_key(),self.v,entry_hash(self.gen),self.gen,clock=lambda:self.clock)
        self.c=ReconciliationClient(self.rk.public_key(),self.r.anchor_id,lambda req:self.r.handle('operator',req))
        self.wrapper16=ReconciliationJournal(self.w,self.c)
    head=fixtures.AnchorTests.head; call=fixtures.AnchorTests.call; prep=fixtures.AnchorTests.prep; stage=fixtures.AnchorTests.stage; bundle=fixtures.AnchorTests.bundle; final=fixtures.AnchorTests.final; req=fixtures.AnchorTests.req; pending=fixtures.AnchorTests.pending; expire=fixtures.AnchorTests.expire; snapshot=fixtures.AnchorTests.snapshot; propose=fixtures.AnchorTests.propose; state=fixtures.AnchorTests.state; cmd=fixtures.AnchorTests.cmd; transition=fixtures.AnchorTests.transition; prepared=fixtures.AnchorTests.prepared
    def command(self,e,**changes):
        b=dict(anchor=self.r.anchor_id,previous=e['body']['previous'],entry=entry_hash(e),seq=e['body']['seq'],issued=self.clock,expires=self.clock+1000,decision='ANCHOR_EXACT_ENTRY'); b.update(changes); return signed(self.admin,RECONCILE,b)
    def candidate_stage(self):
        p,_=self.propose('challenge',action=A); e=self.wrapper16.propose('gate',dict(op='stage',data=p)); return p,e
    def advance(self,e,cmd=None): return self.c.call('advance',entry=e,command=cmd or self.command(e))
    def submit(self,p):
        e=self.wrapper16.propose('gate',dict(op='stage',data=p)); self.advance(e); return e
    def decide(self,op,p,cmd=None):
        e=self.wrapper16.propose('operator',dict(op=op,data=dict(command=cmd or self.cmd(op,proposal_hash(p))))); self.advance(e); return e
    def test_reconcile_stage(self):
        p,e=self.candidate_stage(); self.assertEqual(self.wrapper16.status()['mode'],'LOCAL_ONE_AHEAD'); self.assertEqual(self.wrapper16.candidate(),e); self.advance(e); self.assertEqual(self.wrapper16.status()['mode'],'ALIGNED')
    def test_reopen_pending(self):
        p,e=self.candidate_stage(); j=ReconciliationJournal(self.w,self.c); self.assertEqual(j.candidate(),e); self.advance(j.candidate()); self.assertEqual(j.status()['mode'],'ALIGNED')
    def test_no_more_local_writes(self):
        p,e=self.candidate_stage()
        with self.assertRaises(Rejected): self.wrapper16.propose('operator',dict(op='commit',data=dict(command=self.cmd('commit',proposal_hash(p)))))
    def test_unsigned_legacy_append(self):
        p,e=self.candidate_stage()
        with self.assertRaises(Rejected): self.r.handle('journal',dict(op='append',nonce=nonce(),entry=e))
    def test_wrong_role(self):
        p,e=self.candidate_stage()
        for role in ('journal','supervisor','gate'):
            with self.assertRaises(Rejected): self.r.handle(role,dict(op='advance',nonce=nonce(),entry=e,command=self.command(e)))
    def test_wrong_signer(self):
        p,e=self.candidate_stage(); cmd=signed(self.gkey,RECONCILE,self.command(e)['body'])
        with self.assertRaises(Rejected): self.advance(e,cmd)
    def test_binding_mutations(self):
        p,e=self.candidate_stage()
        for k,v in dict(anchor=nonce(),previous=nonce(),entry=nonce(),seq=2,decision='RESET',issued=self.clock+1,expires=self.clock).items():
            with self.subTest(k=k),self.assertRaises(Rejected): self.advance(e,self.command(e,**{k:v}))
        self.assertEqual(self.c.call('head')['seq'],0)
    def test_replay(self):
        p,e=self.candidate_stage(); self.advance(e)
        with self.assertRaises(Rejected): self.advance(e)
    def test_receipt(self):
        p,e=self.candidate_stage(); b=self.advance(e); self.assertEqual(self.c.call('receipt',seq=1,head=entry_hash(e))['receipt'],b['receipt'])
    def test_lost_ack(self):
        p,e=self.candidate_stage(); original=self.c.transport
        def lost(req):
            b=original(req)
            if req['op']=='advance': raise OSError()
            return b
        self.c.transport=lost
        with self.assertRaises(Rejected): self.advance(e)
        self.c.transport=original; self.assertEqual(self.wrapper16.status()['mode'],'ALIGNED'); self.assertEqual(self.c.call('receipt',seq=1,head=entry_hash(e))['seq'],1)
    def test_anchor_unavailable(self):
        self.c.transport=lambda req: (_ for _ in ()).throw(OSError())
        p,_=self.propose('challenge',action=A)
        with self.assertRaises(Rejected): self.wrapper16.propose('gate',dict(op='stage',data=p))
        self.assertEqual(self.state()['seq'],0)
    def test_invalid_signed_entry(self):
        p,e=self.candidate_stage(); e['body']['data']['before']=nonce(); e=signed(self.wkey,ENTRY,e['body'])
        with self.assertRaises(Rejected): self.advance(e)
    def test_expired_original_decision(self):
        p,e=self.candidate_stage(); self.advance(e); e=self.wrapper16.propose('operator',dict(op='commit',data=dict(command=self.cmd('commit',proposal_hash(p))))); self.clock+=1001
        with self.assertRaises(Rejected): self.advance(e)
        self.assertEqual(self.wrapper16.status()['mode'],'LOCAL_ONE_AHEAD')
    def test_missing_approval(self):
        p,e=self.candidate_stage(); self.advance(e)
        with closing(self.r.db()) as db: db.execute('DELETE FROM approvals')
        with self.assertRaises(Rejected): self.c.call('head')
    def test_tampered_receipt(self):
        p,e=self.candidate_stage(); self.advance(e)
        with closing(self.r.db()) as db:
            r=load(db.execute('SELECT receipt FROM approvals').fetchone()[0]); r['body']['accepted']+=1; db.execute('UPDATE approvals SET receipt=?',(canonical(r),))
        with self.assertRaises(Rejected): self.c.call('head')
    def test_anchor_rollback(self):
        p,e=self.candidate_stage(); self.advance(e); self.decide('commit',p)
        with closing(self.r.db()) as db: db.execute('DELETE FROM entries WHERE seq=2'); db.execute('DELETE FROM approvals WHERE seq=2')
        self.assertEqual(self.wrapper16.status()['mode'],'LOCAL_ONE_AHEAD') # rollback indistinguishable from interruption absent independent head
    def test_local_rollback(self):
        p,e=self.candidate_stage(); self.advance(e)
        with closing(self.w.db()) as db: db.execute('DELETE FROM entries WHERE seq=1')
        self.assertEqual(self.wrapper16.status()['mode'],'QUARANTINED')
    def test_multi_entry_gap(self):
        p,e=self.candidate_stage(); self.w.handle('operator',dict(op='commit',data=dict(command=self.cmd('commit',proposal_hash(p)))))
        self.assertEqual(self.wrapper16.status()['mode'],'QUARANTINED')
    def test_concurrent_advance(self):
        from concurrent.futures import ThreadPoolExecutor
        p,e=self.candidate_stage(); cmd=self.command(e)
        def run(_):
            try: self.advance(e,cmd); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=6) as pool: self.assertEqual(sum(pool.map(run,range(6))),1)
    def test_resigned_late_acceptance(self):
        from kernel import digest
        p,e=self.candidate_stage(); self.advance(e); e=self.decide('commit',p)
        self.clock+=1001
        cmd=self.command(e)
        receipt=signed(self.rk,REPLY,dict(anchor=self.r.anchor_id,seq=2,head=entry_hash(e),command=digest('v16-command-v1',cmd),accepted=self.clock,authorization=False))
        with closing(self.r.db()) as db: db.execute('UPDATE approvals SET command=?,receipt=? WHERE seq=2',(canonical(cmd),canonical(receipt)))
        with self.assertRaises(Rejected): self.c.call('head')
    def test_local_fault_before_commit(self):
        p,_=self.propose('challenge',action=A)
        def fault(point):
            if point=='before_commit': raise RuntimeError('injected')
        self.w.fault=fault
        with self.assertRaises(RuntimeError): self.wrapper16.propose('gate',dict(op='stage',data=p))
        self.assertEqual(self.wrapper16.status()['mode'],'ALIGNED')
    def test_local_fault_after_commit(self):
        p,_=self.propose('challenge',action=A)
        def fault(point):
            if point=='after_commit': raise RuntimeError('injected')
        self.w.fault=fault
        with self.assertRaises(RuntimeError): self.wrapper16.propose('gate',dict(op='stage',data=p))
        self.assertEqual(self.wrapper16.status()['mode'],'LOCAL_ONE_AHEAD')
        self.advance(self.wrapper16.candidate()); self.assertEqual(self.wrapper16.status()['mode'],'ALIGNED')
    def test_joint_rollback_known_limit(self):
        p,e=self.candidate_stage(); self.advance(e)
        with closing(self.r.db()) as db: db.execute('DELETE FROM entries WHERE seq=1'); db.execute('DELETE FROM approvals WHERE seq=1')
        with closing(self.w.db()) as db: db.execute('DELETE FROM entries WHERE seq=1')
        self.assertEqual(self.wrapper16.status()['mode'],'ALIGNED') # explicit known limitation
    def test_full_effect(self):
        r=self.prepared(); self.stage(r); p,_=self.propose('finalize',bundle=self.bundle()); self.submit(p); self.assertEqual(self.c.call('head')['effects'],0); self.decide('commit',p); self.assertEqual(self.c.call('head')['effects'],1)

if __name__=='__main__': unittest.main()
