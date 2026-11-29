import ast, copy, itertools, multiprocessing, os, random, sqlite3, tempfile, unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pure as p
import single as s
import oracle4
import reduced as r1
import anchored as r2
from custodian import Custodian

class R4Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        self.keys={r:Ed25519PrivateKey.generate() for r in p.ROLES}; self.cfg=s.config(self.keys,10,'a'*64); self.pin=p.digest(self.cfg); self.cp=p.genesis(self.pin); self.now=100
        self.k=s.Single.provision(self.root,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
    def request(self,tx='x',cost=3,modes=None,issued=100,expires=200,resource='sample',effect='mock_write'):
        ap=s.approval(self.keys,self.cfg,tx,cost,issued,expires,resource,effect); q=p.parse(s.packet(self.keys,ap))
        for role,mode in (modes or {}).items(): q['reports'][role]=s.report(self.keys[role],role,ap,mode)
        return p.encode(q)
    def raw(self):
        with closing(sqlite3.connect(self.k.path)) as db: return db.execute('SELECT seq,tx,request,receipt FROM ledger ORDER BY seq').fetchall()
    def advance(self,q):
        r=self.k.submit(q,self.cp); self.cp=p.advance_checkpoint(self.cp,r,self.cfg); return r
    def check(self,n=0,e=0,budget=10):
        rows=self.raw(); st=oracle4.audit(self.cfg,self.pin,[(self.pin,)],rows)
        self.assertEqual((st['records'],st['effects'],st['remaining']),(n,e,budget)); self.assertEqual(st,self.k.snapshot(self.cp)); return st
    def test_pure_determinism(self):
        st=p.encode(self.check()); q=self.request(); a=p.propose(p.encode(self.cfg),q,st,100)
        self.assertIs(type(a),bytes); self.assertEqual(a,p.propose(p.encode(self.cfg),q,st,100)); self.assertNotIn('signature',p.parse(a)); self.check()
    def test_pure_import_surface(self):
        tree=ast.parse(Path(p.__file__).read_text()); imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}|{alias.name for n in ast.walk(tree) if isinstance(n,ast.Import) for alias in n.names}
        self.assertTrue(imports.isdisjoint({'os','sqlite3','time','pathlib','socket','subprocess'})); self.assertFalse(hasattr(p,'seal')); self.assertFalse(hasattr(p,'Ed25519PrivateKey')); self.check()
    def test_no_candidate_db_or_mutation_routes(self):
        self.advance(self.request()); self.assertEqual([x.name for x in self.root.iterdir()],['r4-authority.db'])
        for name in ('stage','commit','dispatch','execute','reset','rebaseline','rotate_key','update_policy','resume_branch','import_predecessor'):
            self.assertFalse(hasattr(self.k,name)); self.check(1,1,7)
    def test_proposal_not_request(self):
        q=self.request(); prop=p.propose(p.encode(self.cfg),q,p.encode(self.check()),100)
        with self.assertRaises(p.Block): self.k.submit(prop,self.cp)
        self.check()
    def test_success_and_budget(self): self.advance(self.request()); self.check(1,1,7)
    def test_idempotency_after_expiry(self):
        q=self.request(); r=self.advance(q); self.now=999; self.assertEqual(self.k.submit(q,self.cp),r); self.check(1,1,7)
    def test_conflict(self):
        self.advance(self.request()); before=self.raw()
        with self.assertRaises(p.Block): self.k.submit(self.request(cost=4),self.cp)
        self.assertEqual(before,self.raw()); self.check(1,1,7)
    def test_absorbing_denial(self):
        q=self.request(modes={'source':'FAIL'}); r=self.advance(q); self.assertEqual(r['body']['state'],'BLOCKED'); self.assertEqual(self.k.submit(q,self.cp),r)
        with self.assertRaises(p.Block): self.k.submit(self.request(),self.cp)
        self.check(1,0)
    def test_all_binary_vectors(self):
        admitted=0
        for i,v in enumerate(itertools.product(('PASS','FAIL'),repeat=4)):
            r=self.advance(self.request(str(i),1,dict(zip(p.PREDICATES,v)))); expected=all(x=='PASS' for x in v); self.assertEqual(r['body']['state']=='EFFECT_RECORDED',expected); admitted+=expected
        self.check(16,admitted,10-admitted)
    def test_nonpass_vectors(self):
        i=0
        for role,outcome in itertools.product(p.PREDICATES,('FAIL','UNKNOWN','CONFLICT','ERROR','UNAVAILABLE','NOT_APPLICABLE','invalid')):
            self.assertEqual(self.advance(self.request(str(i),1,{role:outcome}))['body']['state'],'BLOCKED'); i+=1
        self.check(28,0)
    def test_missing_reports(self):
        for i,role in enumerate(p.PREDICATES):
            q=p.parse(self.request(str(i))); del q['reports'][role]; self.assertEqual(self.advance(p.encode(q))['body']['state'],'BLOCKED')
        self.check(4,0)
    def test_forged_reports(self):
        for i,role in enumerate(p.PREDICATES):
            q=p.parse(self.request(str(i))); q['reports'][role]['signature']='0'*128; self.assertEqual(self.advance(p.encode(q))['body']['state'],'BLOCKED')
        self.check(4,0)
    def test_bad_approval(self):
        q=p.parse(self.request()); q['approval']['signature']='0'*128
        with self.assertRaises(p.Block): self.k.submit(p.encode(q),self.cp)
        self.check()
    def test_malformed_fuzz(self):
        rng=random.Random(72)
        for _ in range(512):
            with self.assertRaises(p.Block): self.k.submit(rng.randbytes(rng.randrange(1,250)),self.cp)
        self.check()
    def test_key_alias(self):
        for x,y in itertools.combinations(p.ROLES,2):
            cfg=copy.deepcopy(self.cfg); cfg['keys'][x]=cfg['keys'][y]
            with self.assertRaises(p.Block): p.validate_config(cfg)
        self.check()
    def test_checkpoint_missing_or_wrong(self):
        for cp in (None,{},dict(self.cp,seq=False),dict(self.cp,seq=1),dict(self.cp,config='b'*64),dict(self.cp,head='b'*64)):
            with self.assertRaises(p.Block): self.k.submit(self.request(),cp)
        self.check()
    def test_stale_checkpoint(self):
        old=self.cp; self.advance(self.request())
        with self.assertRaises(p.Block): self.k.submit(self.request('next'),old)
        self.check(1,1,7)
    def test_exact_recovery_readonly(self):
        q=self.request(); r=self.k.submit(q,self.cp); before=self.raw(); self.assertEqual(self.k.recover(q,self.cp),r); self.assertEqual(before,self.raw()); self.cp=p.advance_checkpoint(self.cp,r,self.cfg); self.check(1,1,7)
    def test_wrong_recovery(self):
        q=self.request(); self.k.submit(q,self.cp); before=self.raw()
        for raw in (self.request('other'),self.request(cost=4)):
            with self.assertRaises(p.Block): self.k.recover(raw,self.cp)
        self.assertEqual(before,self.raw())
    def test_no_recovery_without_row(self):
        with self.assertRaises(p.Block): self.k.recover(self.request(),self.cp)
        self.check()
    def test_oracle_pre_sign_reject(self):
        actual=p.propose
        def bad(*args):
            b=p.parse(actual(*args)); b.update(state='EFFECT_RECORDED',reason=None,cost=3,remaining=7); return p.encode(b)
        q=self.request(modes={'source':'FAIL'})
        with patch('pure.propose',side_effect=bad),patch('single.seal',side_effect=AssertionError('must not sign')) as sign:
            with self.assertRaises(oracle4.OracleError): self.k.submit(q,self.cp)
            sign.assert_not_called()
        self.check()
    def test_proposal_field_mutations(self):
        q=self.request(); actual=p.propose; valid=p.parse(actual(p.encode(self.cfg),q,p.encode(self.check()),100))
        for field in valid:
            altered=dict(valid); v=valid[field]; altered[field]=v+1 if type(v) is int else 'mutated'
            with patch('pure.propose',return_value=p.encode(altered)):
                with self.assertRaises((p.Block,oracle4.OracleError)): self.k.submit(q,self.cp)
            self.check()
    def test_evaluator_failure(self):
        with patch('pure.propose',side_effect=RuntimeError('fault')):
            with self.assertRaises(RuntimeError): self.k.submit(self.request(),self.cp)
        self.check()
    def test_oracle_failure(self):
        with patch('oracle4.audit',side_effect=RuntimeError('fault')):
            with self.assertRaises(RuntimeError): self.k.submit(self.request(),self.cp)
        self.check()
    def test_oracle_failure_after_insert(self):
        real=oracle4.audit; calls=0
        def audit(*a,**kw):
            nonlocal calls; calls+=1
            if calls==3: raise oracle4.OracleError('fault')
            return real(*a,**kw)
        with patch('oracle4.audit',side_effect=audit):
            with self.assertRaises(oracle4.OracleError): self.k.submit(self.request(),self.cp)
        self.check()
    def test_expiry_before_commit(self):
        def hook(stage):
            if stage=='before_commit': self.now=200
        with self.assertRaises(p.Block): self.k._submit(self.request(),self.cp,hook)
        self.check()
    def test_clock_rollback(self):
        self.advance(self.request()); self.now=99
        with self.assertRaises(p.Block): self.k.submit(self.request('next'),self.cp)
        self.check(1,1,7)
    def test_scope_budget_and_expired(self):
        for i,q in enumerate((self.request('scope',resource='other'),self.request('budget',cost=11),self.request('expired',issued=1,expires=99))):
            self.assertEqual(self.advance(q)['body']['reason'],('scope','budget','approval expiry')[i])
        self.check(3,0)
    def test_concurrent_same_checkpoint(self):
        q=self.request(); cp=self.cp
        def run(i):
            try: return self.k.submit(q,cp)
            except p.Block: return None
        with ThreadPoolExecutor(12) as pool: results=list(pool.map(run,range(12)))
        won=[r for r in results if r is not None]; self.assertEqual(len(won),1); self.cp=p.advance_checkpoint(cp,won[0],self.cfg); self.check(1,1,7)
    def test_concurrent_competing_requests(self):
        packets=[self.request(str(i),7) for i in range(8)]; cp=self.cp
        def run(q):
            try: return self.k.submit(q,cp)
            except p.Block: return None
        with ThreadPoolExecutor(8) as pool: results=list(pool.map(run,packets))
        won=[r for r in results if r]; self.assertEqual(len(won),1); self.cp=p.advance_checkpoint(cp,won[0],self.cfg); self.check(1,1,3)
    def test_process_termination(self):
        if 'fork' not in multiprocessing.get_all_start_methods(): self.skipTest('requires POSIX fork')
        q=self.request(); ctx=multiprocessing.get_context('fork')
        def worker(point):
            def hook(stage):
                if stage==point: os._exit(71)
            self.k._submit(q,self.cp,hook)
        for point in ('before_commit','after_commit'):
            proc=ctx.Process(target=worker,args=(point,)); proc.start(); proc.join(10)
            if proc.is_alive(): proc.terminate(); proc.join(); self.fail('child timeout')
            self.assertEqual(proc.exitcode,71)
            if point=='before_commit': self.check()
        r=self.k.recover(q,self.cp); self.cp=p.advance_checkpoint(self.cp,r,self.cfg); self.check(1,1,7)
    def test_rollback_with_current_checkpoint(self):
        self.advance(self.request())
        with closing(sqlite3.connect(self.k.path)) as db,db: db.execute('DELETE FROM ledger')
        with self.assertRaises(p.Block): self.k.submit(self.request(),self.cp)
        self.assertEqual(self.raw(),[])
    def test_snapshot_restore(self):
        import shutil
        saved=self.root/'backup'; shutil.copyfile(self.k.path,saved); self.advance(self.request()); shutil.copyfile(saved,self.k.path)
        with self.assertRaises(p.Block): self.k.snapshot(self.cp)
        self.assertEqual(self.raw(),[])
    def test_provision_race(self):
        root=self.root/'race'; root.mkdir()
        def run(i):
            try: return s.Single.provision(root,self.cfg,self.pin,self.keys['witness'],lambda:100)
            except FileExistsError: return None
        with ThreadPoolExecutor(8) as pool: results=list(pool.map(run,range(8)))
        winners=[x for x in results if x]; self.assertEqual(len(winners),1); self.assertEqual(winners[0].snapshot(self.cp)['records'],0); self.check()
    def test_unsigned_oracle_prediction(self):
        q=self.request(); prop=p.propose(p.encode(self.cfg),q,p.encode(self.check()),100)
        predicted=oracle4.audit(self.cfg,self.pin,[(self.pin,)],[],(1,'x',q,prop)); self.assertIsNone(predicted['head']); self.assertEqual(predicted['effects'],1); self.check()
    def test_signing_failure(self):
        q=self.request()
        with patch('single.seal',side_effect=RuntimeError('signing unavailable')):
            with self.assertRaises(RuntimeError): self.k.submit(q,self.cp)
        self.check()
    def test_known_joint_rollback(self):
        q=self.request(); old=self.cp; r=self.advance(q)
        with closing(sqlite3.connect(self.k.path)) as db,db: db.execute('DELETE FROM ledger')
        self.cp=old; self.assertEqual(self.advance(q),r); self.check(1,1,7)
    def test_known_duplicate_identity(self):
        sub=self.root/'copy'; sub.mkdir(); other=s.Single.provision(sub,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
        q=self.request(); r=self.advance(q); self.assertEqual(other.submit(q,p.genesis(self.pin)),r); self.assertEqual(other.snapshot(self.cp)['effects'],1); self.check(1,1,7)
    def test_cross_instance(self):
        sub=self.root/'other'; sub.mkdir(); cfg=s.config(self.keys,10,'b'*64); pin=p.digest(cfg); other=s.Single.provision(sub,cfg,pin,self.keys['witness'],lambda:self.now)
        with self.assertRaises(p.Block): other.submit(self.request(),p.genesis(pin))
        self.check()
    def test_legacy_protocol_rejected(self):
        cfg=r2.config(self.keys,10,'a'*64); q=r2.packet(self.keys,r2.approval(self.keys,cfg,'x',3,100,200))
        with self.assertRaises(p.Block): self.k.submit(q,self.cp)
        self.check()
    def test_differential_r1_r2_r3_r4(self):
        # Fresh isolated configurations, common logical inputs; compare semantics, not signatures or history IDs.
        for i,v in enumerate(itertools.product(('PASS','FAIL'),repeat=4)):
            d=self.root/str(i); d.mkdir(); c1=r1.config(self.keys,10); c2=r2.config(self.keys,10,'a'*64)
            one=r1.Reduced.provision(d/'r1.db',c1,r1.digest(c1),self.keys['witness'],lambda:100)
            for n in ('r2','r3','custody'): (d/n).mkdir()
            two=r2.Anchored.provision(d/'r2',c2,r2.digest(c2),self.keys['witness'],lambda:100); three=Custodian.provision(d/'custody',c2,r2.digest(c2),r2.Anchored.provision(d/'r3',c2,r2.digest(c2),self.keys['witness'],lambda:100))
            def packet(mod,cfg):
                ap=mod.approval(self.keys,cfg,str(i),1,100,200); q=mod.parse(mod.packet(self.keys,ap))
                for role,mode in zip(p.PREDICATES,v): q['reports'][role]=mod.report(self.keys[role],role,ap,mode)
                return mod.encode(q)
            q1=packet(r1,c1); q2=packet(r2,c2); q4=self.request(str(i),1,dict(zip(p.PREDICATES,v)))
            a=one.submit(q1); b=two.submit(q2,r2.genesis(r2.digest(c2))); three.stage(q2); c=three.commit(q2); e=self.advance(q4)
            self.assertEqual([(x['body']['state'],x['body']['reason'],x['body']['cost']) for x in (a,b,c,e)],[(a['body']['state'],a['body']['reason'],a['body']['cost'])]*4)
        self.check(16,1,9)
if __name__=='__main__': unittest.main()
