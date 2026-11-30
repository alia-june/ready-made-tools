import copy, unittest, sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, Rejected
from verification import Verifier, load
from trust_service import signed
from epoch import EpochRegistry, source_summary, TRANSITION, COMMIT, RECORD
from judgment import Judgment
from test_judgment import A, nonce, pub, request
import test_reconcile as fixtures
from recovery import RECOVER, fingerprint, meta_hash

class EpochTests(unittest.TestCase):
    def setUp(self):
        fixtures.ReconciliationTests.setUp(self)
        self.ek=Ed25519PrivateKey.generate(); self.nk=Ed25519PrivateKey.generate()
    head=fixtures.ReconciliationTests.head; call=fixtures.ReconciliationTests.call; prep=fixtures.ReconciliationTests.prep; stage=fixtures.ReconciliationTests.stage; bundle=fixtures.ReconciliationTests.bundle; final=fixtures.ReconciliationTests.final; req=fixtures.ReconciliationTests.req; pending=fixtures.ReconciliationTests.pending; expire=fixtures.ReconciliationTests.expire; snapshot=fixtures.ReconciliationTests.snapshot; propose=fixtures.ReconciliationTests.propose; state=fixtures.ReconciliationTests.state; cmd=fixtures.ReconciliationTests.cmd; transition=fixtures.ReconciliationTests.transition; prepared=fixtures.ReconciliationTests.prepared; command=fixtures.ReconciliationTests.command; advance=fixtures.ReconciliationTests.advance; submit=fixtures.ReconciliationTests.submit; decide=fixtures.ReconciliationTests.decide; candidate_stage=fixtures.ReconciliationTests.candidate_stage
    def pin_source(self):
        h=self.c.call('head'); return dict(anchor=self.r.anchor_id,seq=h['seq'],head=h['head'])
    def carry(self,pin=None):
        with source_summary(self.r,self.w,pin or self.pin_source(),self.clock) as summary: return copy.deepcopy(summary)
    def verifier(self,cap=None,mutate=None):
        c=copy.deepcopy(self.cfg); c['deployment']=nonce(); c['policy']['epoch']+=1; c['policy']['revision']+=1; c['capacity']=self.carry()['remaining'] if cap is None else cap
        if mutate: mutate(c)
        g=dict(config=digest('judgment-config-v1',c),seq=0,budget=c['capacity'],last='0'*64,clock=self.clock)
        return Verifier(c,g,pub(self.nk))
    def setup_epoch(self,cap=None,mutate=None,command_mutate=None,wrong_signer=False):
        self.pin=self.pin_source(); self.nv=self.verifier(cap,mutate); self.summary=self.carry(self.pin)
        s=EpochRegistry(self.root/'epoch',self.ek,self.r,self.w,self.pin,self.nv,clock=lambda:self.clock)
        b=s.transition_body(self.summary,self.clock,self.clock+1000)
        if command_mutate: command_mutate(b)
        cmd=signed(self.gkey if wrong_signer else self.admin,TRANSITION,b)
        self.e=EpochRegistry.provision(s.path,self.ek,self.r,self.w,self.pin,self.nv,cmd,clock=lambda:self.clock)
        self.nj=Judgment.create(self.root/'new-judgment',self.nk,config=self.nv.config,evaluator=self.j.evaluator,clock=lambda:self.clock)
    def prior_effect(self):
        r=self.prepared(); self.stage(r); p,_=self.propose('finalize',bundle=self.bundle()); self.submit(p); self.decide('commit',p); return r
    def retire(self,archive=True):
        r=self.prepared(); self.stage(r); self.expire(); s=self.snapshot(); cmd=signed(self.admin,RECOVER,dict(context=self.g.context,state=fingerprint(s['state']['body']),metadata=meta_hash(s['metadata']),tx=r['tx'],decision='RETIRE_NO_GATE_EFFECT',issued=self.clock,expires=self.clock+1000)); self.transition('recover','operator',command=cmd)
        if archive:
            b=self.bundle(); e=self.wrapper16.propose('operator',dict(op='archive',data=dict(bundle=b,command=self.cmd('archive',digest('witnessed-abandoned-branch-v1',b))))); self.advance(e)
        return r
    def new_bundle(self,tx=None,action=A):
        self.clock+=1; h=self.nj.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']; r=request(self.admin,self.nv.config,h,self.clock,action=action,tx=tx); self.nj.handle('controller',r)
        with self.nj.db() as db:
            head=self.nj.head(db); events=[dict(receipt=load(r),evidence=load(e)) for r,e in db.execute('SELECT receipt,evidence FROM events ORDER BY seq')]
        return dict(head=head,events=events)
    def commit(self,bundle,mutate=None,head=None,signer=None):
        h=head or self.e.head()['head']; b=self.e.commit_body(h,bundle,self.clock,self.clock+1000)
        if mutate: mutate(b)
        return self.e.accept(bundle,signed(signer or self.admin,COMMIT,b),h)
    def test_empty_continuation(self):
        self.setup_epoch(); self.assertEqual(self.e.head()['judgment']['budget'],self.cfg['capacity']); b=self.new_bundle(); self.commit(b); self.assertEqual(self.e.head()['judgment']['budget'],self.cfg['capacity']-3)
    def test_committed_budget(self):
        r=self.prior_effect(); s=self.carry(); self.assertEqual(s['remaining'],self.cfg['capacity']-3); self.assertIn(r['tx'],s['transactions']); self.assertEqual(s['conservative_reserve'],0); self.setup_epoch(); self.commit(self.new_bundle()); self.assertEqual(self.e.head()['judgment']['budget'],self.cfg['capacity']-6)
    def test_retired_archived_branch(self):
        r=self.retire(); s=self.carry(); self.assertIn(r['tx'],s['archived']); self.assertIn(r['tx'],s['transactions']); self.assertEqual(s['conservative_reserve'],3); self.setup_epoch(); self.commit(self.new_bundle()); self.assertEqual(self.e.head()['judgment']['budget'],self.cfg['capacity']-6)
    def test_unarchived_retired_reserve(self):
        r=self.retire(False); s=self.carry(); self.assertIn(r['tx'],s['transactions']); self.assertEqual(s['conservative_reserve'],3); self.assertEqual(s['archived'],[])
    def test_cross_epoch_replay(self):
        r=self.prior_effect(); self.setup_epoch(); b=self.new_bundle(tx=r['tx']); self.assertEqual(self.e.head()['seq'],0)
        with self.assertRaises(Rejected): self.commit(b)
    def test_retired_replay(self):
        r=self.retire(); self.setup_epoch(); b=self.new_bundle(tx=r['tx'])
        with self.assertRaises(Rejected): self.commit(b)
    def test_aborted_ticket_replay(self):
        p,result=self.propose('challenge',action=A); self.submit(p); self.decide('abort',p); self.setup_epoch(); self.assertIn(result['tx'],self.summary['transactions']); b=self.new_bundle(tx=result['tx'])
        with self.assertRaises(Rejected): self.commit(b)
    def test_pending_blocks(self):
        self.prepared()
        with self.assertRaises(Rejected): self.carry()
    def test_stage_blocks(self):
        self.candidate_stage()
        with self.assertRaises(Rejected): self.carry()
        self.advance(self.wrapper16.candidate())
        with self.assertRaises(Rejected): self.carry()
    def test_ticket_blocks(self):
        self.transition('challenge',action=A)
        with self.assertRaises(Rejected): self.carry()
    def test_pin_mismatch(self):
        p=self.pin_source(); p['head']=nonce()
        with self.assertRaises(Rejected): self.carry(p)
    def test_budget_increase(self):
        self.prior_effect()
        with self.assertRaises(Rejected): self.setup_epoch(cap=self.cfg['capacity'])
    def test_policy_expand(self):
        with self.assertRaises(Rejected): self.setup_epoch(mutate=lambda c:c['policy'].__setitem__('max_cost',100))
    def test_policy_tighten(self):
        self.setup_epoch(mutate=lambda c:c['policy'].__setitem__('max_cost',2)); self.commit(self.new_bundle(action=dict(A,cost=2)))
    def test_epoch_skip(self):
        with self.assertRaises(Rejected): self.setup_epoch(mutate=lambda c:c['policy'].__setitem__('epoch',5))
    def test_deployment_reuse(self):
        with self.assertRaises(Rejected): self.setup_epoch(mutate=lambda c:c.__setitem__('deployment',self.cfg['deployment']))
    def test_wrong_signer(self):
        with self.assertRaises(Rejected): self.setup_epoch(wrong_signer=True)
    def test_summary_substitution(self):
        with self.assertRaises(Rejected): self.setup_epoch(command_mutate=lambda b:b.__setitem__('summary',nonce()))
    def test_expired_transition(self):
        with self.assertRaises(Rejected): self.setup_epoch(command_mutate=lambda b:b.__setitem__('expires',self.clock))
    def test_wrong_commit_signer(self):
        self.setup_epoch(); b=self.new_bundle()
        with self.assertRaises(Rejected): self.commit(b,signer=self.gkey)
    def test_forged_commit_binding(self):
        self.setup_epoch(); b=self.new_bundle()
        with self.assertRaises(Rejected): self.commit(b,mutate=lambda b:b.__setitem__('history',nonce()))
    def test_stale_pin(self):
        self.setup_epoch(); b=self.new_bundle(); h=self.e.head()['head']; self.commit(b); b=self.new_bundle()
        with self.assertRaises(Rejected): self.commit(b,head=h)
    def test_exact_extension(self):
        self.setup_epoch(); self.new_bundle(); b=self.new_bundle()
        with self.assertRaises(Rejected): self.commit(b)
    def test_legacy_advance_blocks(self):
        self.setup_epoch(); b=self.new_bundle(); h=self.e.head()['head']; p,_=self.propose('challenge',action=A); self.submit(p); self.decide('commit',p)
        with self.assertRaises(Rejected): self.commit(b,head=h)
    def test_concurrent_accept(self):
        self.setup_epoch(); b=self.new_bundle(); h=self.e.head()['head']; cmd=signed(self.admin,COMMIT,self.e.commit_body(h,b,self.clock,self.clock+1000))
        def run(_):
            try: self.e.accept(b,cmd,h); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=5) as ex: self.assertEqual(sum(ex.map(run,range(5))),1)
    def test_after_commit_fault(self):
        self.setup_epoch(); b=self.new_bundle(); self.e.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='after_commit' else None
        with self.assertRaises(RuntimeError): self.commit(b)
        self.assertEqual(self.e.head()['seq'],1)
    def test_before_commit_fault(self):
        self.setup_epoch(); b=self.new_bundle(); self.e.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='before_commit' else None
        with self.assertRaises(RuntimeError): self.commit(b)
        self.assertEqual(self.e.head()['seq'],0)
    def test_rollback_with_retained_head(self):
        self.setup_epoch(); b=self.new_bundle(); self.commit(b); pinned=self.e.head()['head']; b=self.new_bundle()
        with closing(self.e.db()) as db: db.execute('DELETE FROM records WHERE seq=1'); db.commit()
        with self.assertRaises(Rejected): self.commit(b,head=pinned)
    def test_tail_rollback_known_limit(self):
        self.setup_epoch(); b=self.new_bundle(); old=self.e.head()['head']; self.commit(b)
        with closing(self.e.db()) as db: db.execute('DELETE FROM records WHERE seq=1'); db.commit()
        self.assertEqual(self.e.head()['head'],old)
    def test_tamper(self):
        self.setup_epoch(); self.commit(self.new_bundle())
        with closing(self.e.db()) as db:
            e=load(db.execute('SELECT envelope FROM records WHERE seq=1').fetchone()[0]); e['body']['command']['body']['decision']='RESET'; db.execute('UPDATE records SET envelope=? WHERE seq=1',(canonical(signed(self.ek,RECORD,e['body'])),)); db.commit()
        with self.assertRaises(Rejected): self.e.head()
    def test_cross_epoch_challenge_replay(self):
        from judgment import REPORT, RECEIPT
        self.prior_effect(); self.setup_epoch(); b=self.new_bundle(); ev=b['events'][0]; report=ev['evidence']['reports'][0]; rb=report['body']; rb['challenge']=self.summary['challenges'][0]
        ev['evidence']['reports'][0]=signed(self.keys[rb['predicate']],REPORT,rb)
        body=ev['receipt']['body']; body['evidence']=digest('judgment-evidence-v1',ev['evidence']); ev['receipt']=signed(self.nk,RECEIPT,body); b['head']['last']=digest('judgment-receipt-v1',ev['receipt'])
        self.nv.replay(canonical(b)) # Valid in new epoch viewed in isolation.
        with self.assertRaises(Rejected): self.commit(b)
    def test_source_joint_rollback_against_pin(self):
        old_w=self.w.path.read_bytes(); old_r=self.r.path.read_bytes(); self.prior_effect(); self.setup_epoch(); self.w.path.write_bytes(old_w); self.r.path.write_bytes(old_r)
        with self.assertRaises(Rejected): self.e.head()
    def test_multiple_successor_known_limit(self):
        self.setup_epoch(); original=self.e; other_key=Ed25519PrivateKey.generate(); other=EpochRegistry(self.root/'another-epoch',other_key,self.r,self.w,self.pin,self.nv,clock=lambda:self.clock)
        cmd=signed(self.admin,TRANSITION,other.transition_body(self.summary,self.clock,self.clock+1000)); other=EpochRegistry.provision(other.path,other_key,self.r,self.w,self.pin,self.nv,cmd,clock=lambda:self.clock)
        # Both independently signed successor registries can exist. No global uniqueness service.
        self.assertEqual(original.head()['judgment'],other.head()['judgment']); self.assertNotEqual(original.context,other.context)
        b=self.new_bundle(); self.commit(b); h=other.head()['head']; cmd=signed(self.admin,COMMIT,other.commit_body(h,b,self.clock,self.clock+1000)); other.accept(b,cmd,h)
        self.assertEqual(original.head()['seq'],1); self.assertEqual(other.head()['seq'],1)
    def test_source_key_reuse(self):
        self.nk=self.jkey
        with self.assertRaises(Rejected): self.setup_epoch()
    def test_missing_source(self):
        self.setup_epoch(); self.r.path.unlink()
        with self.assertRaises(sqlite3.Error): self.e.head()
    def test_expiry_during_verification(self):
        self.setup_epoch(); b=self.new_bundle(); h=self.e.head()['head']; cmd=signed(self.admin,COMMIT,self.e.commit_body(h,b,self.clock,self.clock+1000))
        ticks=iter([self.clock,self.clock,self.clock+1000]); self.e.clock=lambda:next(ticks)
        with self.assertRaises(Rejected): self.e.accept(b,cmd,h)
        self.e.clock=lambda:self.clock; self.assertEqual(self.e.head()['seq'],0)
