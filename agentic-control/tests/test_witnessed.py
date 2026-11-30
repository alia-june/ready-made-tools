import unittest, sqlite3, os
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical,digest,Rejected
from trust_service import signed
from recovery import RECOVER, fingerprint, meta_hash
from online import snap_hash
from witnessed import WitnessedJournal, DECISION, ENTRY, proposal_hash, entry_hash
from test_judgment import A, nonce
import test_recovery as fixtures

class WitnessedTests(unittest.TestCase):
    def setUp(self):
        fixtures.RecoveryTests.setUp(self); self.wkey=Ed25519PrivateKey.generate(); self.w=WitnessedJournal.create(self.root/'strict',self.wkey,self.gkey.public_key(),self.v,self.snapshot(),clock=lambda:self.clock)
    head=fixtures.RecoveryTests.head; call=fixtures.RecoveryTests.call; prep=fixtures.RecoveryTests.prep; stage=fixtures.RecoveryTests.stage; bundle=fixtures.RecoveryTests.bundle; final=fixtures.RecoveryTests.final; req=fixtures.RecoveryTests.req; pending=fixtures.RecoveryTests.pending; expire=fixtures.RecoveryTests.expire
    def snapshot(self): return self.call('checkpoint','supervisor')
    def state(self): return self.w.handle('supervisor',dict(op='head'))
    def propose(self,op,role='controller',**kw):
        old=self.snapshot(); trans=dict(op=op,nonce=nonce(),**kw); result=self.g.handle(role,trans)['body']['result']; p=dict(id=nonce(),before=snap_hash(old),snapshot=self.snapshot(),transition=trans,effect=result if op=='finalize' else None); return p,result
    def submit(self,p): return self.w.handle('gate',dict(op='stage',data=p))
    def cmd(self,op,subject,**kw):
        h=self.state(); b=dict(context=self.w.context,head=h['head'],operation=op,subject=subject,issued=self.clock,expires=self.clock+1000); b.update(kw); return signed(self.admin,DECISION,b)
    def decide(self,op,p,cmd=None,role='operator'): return self.w.handle(role,dict(op=op,data=dict(command=cmd or self.cmd(op,proposal_hash(p)))))
    def transition(self,op,role='controller',**kw):
        p,r=self.propose(op,role,**kw); self.submit(p); self.decide('commit',p); return r
    def prepared(self):
        from test_judgment import request
        t=self.transition('challenge',action=A); r=request(self.admin,self.cfg,self.head(),self.clock,tx=t['tx']); self.transition('prepare',tx=r['tx'],action=r['action'],approval=r['approval']); return r
    def retired(self):
        r=self.prepared(); self.stage(r); self.expire(); s=self.snapshot(); cmd=signed(self.admin,RECOVER,dict(context=self.g.context,state=fingerprint(s['state']['body']),metadata=meta_hash(s['metadata']),tx=r['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=self.clock,expires=self.clock+1000)); self.transition('recover','operator',command=cmd); return r
    def archive(self,b,cmd=None): return self.w.handle('operator',dict(op='archive',data=dict(bundle=b,command=cmd or self.cmd('archive',digest('witnessed-abandoned-branch-v1',b)))))
    def test_stage_no_effect(self):
        r=self.prepared(); self.stage(r); p,_=self.propose('finalize',bundle=self.bundle()); self.submit(p); self.assertEqual(self.state()['effects'],[]); self.assertEqual(self.state()['snapshot']['state']['body']['head']['seq'],0); self.decide('commit',p); self.assertEqual(len(self.state()['effects']),1)
    def test_durable_stage(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.w=WitnessedJournal(self.w.path,self.wkey,self.gkey.public_key(),self.v,clock=lambda:self.clock); self.assertEqual(self.state()['pending'],p)
    def test_gate_cannot_commit(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.decide('commit',p,role='gate')
    def test_gate_cannot_abort(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.decide('abort',p,role='gate')
    def test_no_unsigned_commit(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.decide('commit',p,cmd=signed(self.gkey,DECISION,self.cmd('commit',proposal_hash(p))['body']))
    def test_no_stage(self):
        p,_=self.propose('challenge',action=A)
        with self.assertRaises(Rejected): self.decide('commit',p)
    def test_decision_wrong_subject(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.decide('commit',p,self.cmd('commit',nonce()))
    def test_decision_wrong_head(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.decide('commit',p,self.cmd('commit',proposal_hash(p),head=nonce()))
    def test_abort(self):
        p,_=self.propose('challenge',action=A); old=self.state()['snapshot']; self.submit(p); self.decide('abort',p); self.assertEqual(self.state()['snapshot'],old); self.assertIsNone(self.state()['pending'])
        with self.assertRaises(Rejected): self.submit(p)
    def test_replay_commit(self):
        p,_=self.propose('challenge',action=A); self.submit(p); c=self.cmd('commit',proposal_hash(p)); self.decide('commit',p,c)
        with self.assertRaises(Rejected): self.decide('commit',p,c)
    def test_expired_commit(self):
        r=self.prepared(); self.stage(r); p,_=self.propose('finalize',bundle=self.bundle()); self.submit(p); self.expire()
        with self.assertRaises(Rejected): self.decide('commit',p)
        self.assertEqual(self.state()['effects'],[]); self.decide('abort',p)
    def test_wrong_before(self):
        p,_=self.propose('challenge',action=A); p['before']=nonce()
        with self.assertRaises(Rejected): self.submit(p)
    def test_second_stage(self):
        p,_=self.propose('challenge',action=A); self.submit(p)
        with self.assertRaises(Rejected): self.submit(dict(p,id=nonce()))
    def test_concurrent_commit(self):
        p,_=self.propose('challenge',action=A); self.submit(p); cmd=self.cmd('commit',proposal_hash(p))
        def run(_):
            try: self.decide('commit',p,cmd); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=6) as ex: self.assertEqual(sum(ex.map(run,range(6))),1)
    def test_before_commit_fault(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.w.fault=lambda point: (_ for _ in ()).throw(RuntimeError()) if point=='before_commit' else None
        with self.assertRaises(RuntimeError): self.decide('commit',p)
        self.assertEqual(self.state()['pending'],p)
    def test_after_commit_fault(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.w.fault=lambda point: (_ for _ in ()).throw(RuntimeError()) if point=='after_commit' else None
        with self.assertRaises(RuntimeError): self.decide('commit',p)
        self.assertIsNone(self.state()['pending']); self.assertEqual(self.state()['snapshot'],p['snapshot'])
    def test_historical_tamper(self):
        self.transition('challenge',action=A)
        with closing(sqlite3.connect(self.w.path)) as db: db.execute('DELETE FROM entries WHERE seq=1'); db.commit()
        with self.assertRaises(Rejected): self.state()
    def test_resigned_bad_history(self):
        self.transition('challenge',action=A)
        with closing(sqlite3.connect(self.w.path)) as db:
            from verification import load
            env=load(db.execute('SELECT envelope FROM entries WHERE seq=2').fetchone()[0]); b=env['body']; b['data']['command']=signed(self.gkey,DECISION,b['data']['command']['body']); db.execute('UPDATE entries SET envelope=? WHERE seq=2',(canonical(signed(self.wkey,ENTRY,b)),)); db.commit()
        with self.assertRaises(Rejected): self.state()
    def test_archive_retired_branch(self):
        r=self.retired(); b=self.bundle(); old=self.state()['snapshot']; self.archive(b); self.assertEqual(self.state()['archived'][r['tx']],digest('witnessed-abandoned-branch-v1',b)); self.assertEqual(self.state()['snapshot'],old); self.assertEqual(self.bundle(),b); self.assertEqual(self.state()['effects'],[])
        with self.assertRaises(Rejected): self.archive(b)
    def test_archive_active_branch(self):
        r=self.prepared(); self.stage(r)
        with self.assertRaises(Rejected): self.archive(self.bundle())
    def test_archive_forged(self):
        self.retired(); b=self.bundle(); c=self.cmd('archive',digest('witnessed-abandoned-branch-v1',b)); c=signed(self.gkey,DECISION,c['body'])
        with self.assertRaises(Rejected): self.archive(b,c)
    def test_clock_rollback(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.clock-=1
        with self.assertRaises(Rejected): self.decide('commit',p)
    def test_tail_rollback_known_limit(self):
        p,_=self.propose('challenge',action=A); self.submit(p); self.decide('commit',p)
        with closing(sqlite3.connect(self.w.path)) as db: db.execute('DELETE FROM entries WHERE seq=2'); db.commit()
        self.assertEqual(self.state()['pending'],p) # no independent retained head
    def test_pinned_tail_rollback(self):
        self.transition('challenge',action=A); h=self.state(); self.w.audit(h['seq'],h['head'])
        with closing(sqlite3.connect(self.w.path)) as db: db.execute('DELETE FROM entries WHERE seq=2'); db.commit()
        with self.assertRaises(Rejected): self.w.audit(h['seq'],h['head'])
    def test_pinned_prefix_extension(self):
        h=self.state(); self.transition('challenge',action=A); self.assertEqual(self.w.audit(h['seq'],h['head'])['seq'],2)
    def test_wrong_pinned_head(self):
        with self.assertRaises(Rejected): self.w.audit(0,nonce())
    def test_archive_wrong_approval(self):
        from test_judgment import request
        r=self.prepared(); self.stage(request(self.admin,self.cfg,self.head(),self.clock,tx=r['tx'],action=dict(A,cost=1))); self.expire(); s=self.snapshot()
        cmd=signed(self.admin,RECOVER,dict(context=self.g.context,state=fingerprint(s['state']['body']),metadata=meta_hash(s['metadata']),tx=r['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=self.clock,expires=self.clock+1000)); self.transition('recover','operator',command=cmd)
        with self.assertRaises(Rejected): self.archive(self.bundle())
