import copy, json, sqlite3, tempfile, unittest
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical, digest, Rejected
from judgment import Judgment, APPROVAL, REPORT, RECEIPT, RESPONSE, signed, verified
from isolated import PREDICATES
from sentinel_worker import evaluate
from test_judgment import config, request, pub, nonce, A
from verification import Verifier, Witness, CHECKPOINT, load

class VerificationTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
        self.jkey=Ed25519PrivateKey.generate(); self.admin=Ed25519PrivateKey.generate(); self.keys={p:Ed25519PrivateKey.generate() for p in PREDICATES}; self.wkey=Ed25519PrivateKey.generate()
        self.cfg=config(self.admin,self.keys); self.clock=1000
        self.j=Judgment.create(self.root/'judgment',self.jkey,config=self.cfg,evaluator=self.evaluator,clock=lambda:self.clock)
        self.genesis=self.head(); self.v=Verifier(self.cfg,self.genesis,pub(self.jkey)); self.w=Witness.create(self.root/'witness',self.wkey,self.v)
    def evaluator(self,p,r):
        b={k:v for k,v in r.items() if k!='snapshot'}; b['outcome']=evaluate(p,r['snapshot'],r['binding']); return signed(self.keys[p],REPORT,b)
    def head(self): return self.j.handle('supervisor',dict(op='head',nonce=nonce()))['body']['result']
    def effect(self):
        self.clock+=1; r=request(self.admin,self.cfg,self.head(),self.clock); self.j.handle('controller',r); return r
    def bundle(self):
        with closing(sqlite3.connect(self.j.path)) as db:
            return dict(head=self.head(),events=[dict(receipt=json.loads(r),evidence=json.loads(e)) for r,e in db.execute('SELECT receipt,evidence FROM events ORDER BY seq')])
    def verify(self,b): return self.v.replay(canonical(b))[-1]
    def resign(self,b):
        # Model a compromised judgment key and repair all superficial hashes/chain.
        prev='0'*64
        for ev in b['events']:
            body=ev['receipt']['body']; body['previous']=prev; body['evidence']=digest('judgment-evidence-v1',ev['evidence']); ev['receipt']=signed(self.jkey,RECEIPT,body); prev=digest('judgment-receipt-v1',ev['receipt'])
        if b['events']:
            body=b['events'][-1]['receipt']['body']; b['head']=dict(config=body['config'],seq=body['seq'],budget=body['budget'],last=prev,clock=body['clock'])
        return b
    def mutation(self,fn):
        self.effect(); b=self.bundle(); fn(b['events'][0]); self.resign(b)
        with self.assertRaises(Rejected): self.verify(b)
    def test_empty(self): self.assertEqual(self.verify(self.bundle()),self.genesis)
    def test_full_history(self):
        for _ in range(3): self.effect()
        self.assertEqual(self.verify(self.bundle())['budget'],1)
    def test_witness_extension(self):
        self.effect(); env=self.w.advance(canonical(self.bundle())); self.assertEqual(verified(self.wkey.public_key(),CHECKPOINT,env)['head']['seq'],1)
        self.effect(); env=self.w.advance(canonical(self.bundle())); self.assertEqual(env['body']['head']['seq'],2); self.assertIs(env['body']['authorization'],False)
    def test_idempotent_witness(self):
        self.effect(); raw=canonical(self.bundle()); self.assertEqual(self.w.advance(raw),self.w.advance(raw))
    def test_rollback(self):
        self.effect(); old=canonical(self.bundle()); self.effect(); self.w.advance(canonical(self.bundle()))
        with self.assertRaises(Rejected): self.w.advance(old)
    def test_actual_judgment_database_rollback(self):
        self.effect(); old=self.j.path.read_bytes(); self.effect(); self.w.advance(canonical(self.bundle())); self.j.path.write_bytes(old)
        # v0.9 accepts its old internally valid history; witness rejects it.
        self.assertEqual(self.head()['seq'],1)
        with self.assertRaises(Rejected): self.w.advance(canonical(self.bundle()))
    def test_fork(self):
        old=self.j.path.read_bytes(); self.effect(); self.w.advance(canonical(self.bundle())); self.j.path.write_bytes(old); self.effect(); b=self.bundle(); self.verify(b)
        with self.assertRaises(Rejected): self.w.advance(canonical(b))
    def test_longer_fork(self):
        old=self.j.path.read_bytes(); self.effect(); self.w.advance(canonical(self.bundle())); self.j.path.write_bytes(old); self.effect(); self.effect(); b=self.bundle(); self.verify(b)
        with self.assertRaises(Rejected): self.w.advance(canonical(b))
    def test_concurrent_advance(self):
        self.effect(); a=canonical(self.bundle()); self.effect(); b=canonical(self.bundle())
        def run(raw):
            try: return self.w.advance(raw)['body']['head']['seq']
            except Rejected: return -1
        with ThreadPoolExecutor(max_workers=2) as ex: results=list(ex.map(run,[a,b]))
        self.assertEqual(results[1],2)
        with self.assertRaises(Rejected): self.w.advance(a)
    def test_receipt_signature(self):
        self.effect(); b=self.bundle(); b['events'][0]['receipt']['signature']='0'*128
        with self.assertRaises(Rejected): self.verify(b)
    def test_forged_approval(self): self.mutation(lambda e:e['evidence'].__setitem__('approval',signed(self.jkey,APPROVAL,e['evidence']['approval']['body'])))
    def test_missing_report(self): self.mutation(lambda e:e['evidence']['reports'].pop())
    def test_wrong_sentinel_key(self): self.mutation(lambda e:e['evidence']['reports'].__setitem__(0,signed(self.jkey,REPORT,e['evidence']['reports'][0]['body'])))
    def test_signed_denial(self):
        def mutate(e):
            r=e['evidence']['reports'][0]['body']; r['outcome']='FAIL'; e['evidence']['reports'][0]=signed(self.keys[PREDICATES[0]],REPORT,r)
        self.mutation(mutate)
    def test_signed_binding_substitution(self):
        def mutate(e):
            r=e['evidence']['reports'][0]['body']; r['binding']['state']=99; e['evidence']['reports'][0]=signed(self.keys[PREDICATES[0]],REPORT,r)
        self.mutation(mutate)
    def test_challenge_reuse(self):
        def mutate(e):
            reports=e['evidence']['reports']; r=reports[1]['body']; r['challenge']=reports[0]['body']['challenge']; reports[1]=signed(self.keys[PREDICATES[1]],REPORT,r)
        self.mutation(mutate)
    def test_snapshot_budget_fabrication(self): self.mutation(lambda e:e['evidence']['snapshot'].__setitem__('budget',1000))
    def test_snapshot_type_confusion(self): self.mutation(lambda e:e['evidence']['snapshot'].__setitem__('healthy',1))
    def test_receipt_budget_fabrication(self): self.mutation(lambda e:e['receipt']['body'].__setitem__('budget',10))
    def test_false_completion(self): self.mutation(lambda e:e['receipt']['body'].__setitem__('status','COMPLETED'))
    def test_expired_historical_approval(self): self.mutation(lambda e:e['receipt']['body'].__setitem__('clock',e['evidence']['approval']['body']['expires']))
    def test_action_substitution(self): self.mutation(lambda e:e['receipt']['body']['action'].__setitem__('cost',1))
    def test_policy_denial_even_signed_by_all(self):
        def mutate(e):
            b=e['receipt']['body']; ev=e['evidence']; a=b['action']; a['resource']='other'; p=ev['approval']['body']; p['action']=digest('action-v1',a); ev['approval']=signed(self.admin,APPROVAL,p)
            # Even all authentic signatures cannot override policy.
            s=ev['snapshot']; s['action']=a; s['approval']['action_digest']=p['action']
            for i,report in enumerate(ev['reports']):
                r=report['body']; r['binding']['action']=p['action']; ev['reports'][i]=signed(self.keys[PREDICATES[i]],REPORT,r)
        self.mutation(mutate)
    def test_head_truncation(self):
        self.effect(); self.effect(); b=self.bundle(); b['events'].pop()
        with self.assertRaises(Rejected): self.verify(b)
    def test_response_nonce_and_request(self):
        req=dict(op='head',nonce=nonce()); env=self.j.handle('supervisor',req); self.assertEqual(self.v.response(req,env),self.genesis)
        for r in (dict(req,nonce=nonce()),dict(req,op='receipt')):
            with self.assertRaises(Rejected): self.v.response(r,env)
    def test_wrong_genesis(self):
        with self.assertRaises(Rejected): Verifier(self.cfg,dict(self.genesis,budget=11),pub(self.jkey))
    def test_wrong_judgment_key(self):
        self.effect(); v=Verifier(self.cfg,self.genesis,pub(self.wkey))
        with self.assertRaises(Rejected): v.replay(canonical(self.bundle()))
    def test_missing_checkpoint(self):
        self.w.path.unlink()
        with self.assertRaises(sqlite3.Error): self.w.advance(canonical(self.bundle()))
        self.assertFalse(self.w.path.exists())
    def test_checkpoint_tampering(self):
        with closing(sqlite3.connect(self.w.path)) as db: db.execute('UPDATE checkpoint SET envelope=?',(b'{}',)); db.commit()
        with self.assertRaises(Rejected): self.w.advance(canonical(self.bundle()))
    def test_duplicate_json(self):
        with self.assertRaises(Rejected): self.v.replay(b'{"head":{},"head":{},"events":[]}')
    def test_malformed_history(self):
        for b in (None,[],{},dict(head=self.genesis,events=[None]),dict(head=self.genesis,events='x')):
            with self.assertRaises(Rejected): self.verify(b)
    def test_event_bound(self):
        with self.assertRaises(Rejected): self.verify(dict(head=self.genesis,events=[None]*1001))
    def test_joint_rollback_known_limit(self):
        oldj=self.j.path.read_bytes(); oldw=self.w.path.read_bytes(); self.effect(); self.w.advance(canonical(self.bundle())); self.j.path.write_bytes(oldj); self.w.path.write_bytes(oldw)
        # Expected limitation: no external pin survives a rollback of both stores.
        self.assertEqual(self.w.advance(canonical(self.bundle()))['body']['head']['seq'],0)
    def test_collect_authenticated_history(self):
        ids=[self.effect()['tx'] for _ in range(2)]
        raw=self.v.collect(ids,lambda r:self.j.handle('supervisor',r))
        self.assertEqual(self.w.advance(raw)['body']['head']['seq'],2)
    def test_collect_omission(self):
        self.effect()
        with self.assertRaises(Rejected): self.v.collect([],lambda r:self.j.handle('supervisor',r))
    def test_collect_head_change(self):
        tx=self.effect()['tx']; calls=[]
        def transport(r):
            calls.append(r['op'])
            if calls==['head','receipt','evidence','head']: self.effect()
            return self.j.handle('supervisor',r)
        with self.assertRaises(Rejected): self.v.collect([tx],transport)
    def test_witness_key_reuse(self):
        with self.assertRaises(Rejected): Witness.create(self.root/'bad',self.jkey,self.v)
        self.assertFalse((self.root/'bad').exists())
