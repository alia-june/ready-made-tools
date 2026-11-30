import copy, itertools, random, sqlite3, tempfile, unittest, shutil, multiprocessing, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import pure as p, single as s, oracle4, trustclient as c, trustmodel as m
import trustroot as t

class R5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.dir=Path(self.tmp.name)
        self.now=100; self.keys={r:Ed25519PrivateKey.generate() for r in p.ROLES}; self.admin=Ed25519PrivateKey.generate(); self.adminpub=p.public(self.admin.public_key()); self.id='1'*64
        self.cfg=s.config(self.keys,10,'a'*64); self.ns=self.cfg['namespace']; self.witnesses={self.ns:self.keys['witness']}
        self.root=t.TrustRoot.create(self.dir/'root.db',self.id,self.adminpub,self.witnesses,lambda:self.now)
        self.reg=self.registration(self.cfg); self.root.register(self.reg)
    def registration(self,cfg,root=None): return p.encode(s.seal(self.admin,'r5-registration',dict(root=root or self.id,config=cfg)))
    def request(self,tx='x',cost=3,modes=None,issued=100,expires=200,cfg=None,keys=None):
        cfg=cfg or self.cfg; keys=keys or self.keys; ap=s.approval(keys,cfg,tx,cost,issued,expires); q=p.parse(s.packet(keys,ap))
        for role,outcome in (modes or {}).items(): q['reports'][role]=s.report(keys[role],role,ap,outcome)
        return p.encode(q)
    def rows(self):
        with closing(sqlite3.connect(self.root.path)) as db: return db.execute('SELECT seq,tx,request,receipt FROM ledger WHERE namespace=? ORDER BY seq',(self.ns,)).fetchall()
    def check(self,n=0,e=0,budget=10):
        st=oracle4.audit(self.cfg,p.digest(self.cfg),[(p.digest(self.cfg),)],self.rows()); self.assertEqual((st['records'],st['effects'],st['remaining']),(n,e,budget)); return st
    def send(self,q): return c.submit(self.root,self.ns,q)
    def propose(self,q): return c.propose_from_view(self.root.view(self.ns),q)
    def reject(self,fn):
        before=self.rows()
        with self.assertRaises((ValueError,sqlite3.Error,OSError,RuntimeError)): fn()
        self.assertEqual(self.rows(),before)
    def test_success(self): self.assertEqual(self.send(self.request())['body']['state'],'EFFECT_RECORDED'); self.check(1,1,7)
    def test_registration_retry(self): self.assertEqual(self.root.register(self.reg),p.digest(self.cfg)); self.check()
    def test_registration_bad_signature(self):
        reg=p.parse(self.reg); reg['signature']='0'*128; self.reject(lambda:self.root.register(p.encode(reg)))
    def test_registration_wrong_root(self): self.reject(lambda:self.root.register(self.registration(self.cfg,'2'*64)))
    def test_namespace_conflict(self): self.reject(lambda:self.root.register(self.registration(dict(self.cfg,budget=9))))
    def test_instance_conflict(self):
        self.reject(lambda:self.root.register(self.registration(dict(self.cfg,namespace='other'))))
    def test_cross_authority_key_alias(self): self.reject(lambda:self.root.register(self.registration(dict(self.cfg,namespace='other',instance='b'*64))))
    def test_registrar_alias(self):
        cfg=copy.deepcopy(self.cfg); cfg['keys']['operator']=self.adminpub; self.reject(lambda:self.root.register(self.registration(cfg)))
    def test_registration_role_aliases(self):
        for a,b in itertools.combinations(p.ROLES,2):
            cfg=copy.deepcopy(self.cfg); cfg['keys'][a]=cfg['keys'][b]; self.reject(lambda:self.root.register(self.registration(cfg)))
    def test_distinct_second_authority(self):
        keys={r:Ed25519PrivateKey.generate() for r in p.ROLES}; cfg=s.config(keys,4,'b'*64,'other'); self.root._witnesses['other']=keys['witness']
        self.root.register(self.registration(cfg)); q=self.request(cfg=cfg,keys=keys); self.assertEqual(c.submit(self.root,'other',q)['body']['remaining'],1); self.check()
        self.reject(lambda:c.submit(self.root,self.ns,q))
    def test_missing_witness(self):
        q=self.request(); prop=self.propose(q); self.root._witnesses.clear(); self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_unregistered(self): self.reject(lambda:self.root.view('missing'))
    def test_retry_from_stale_client(self):
        q=self.request(); prop=self.propose(q); r=self.root.accept(self.ns,q,prop); self.now=999
        self.assertEqual(self.root.accept(self.ns,q,prop),r); self.assertEqual(self.send(q),r); self.check(1,1,7)
    def test_conflicting_identity(self): self.send(self.request()); self.reject(lambda:self.send(self.request(cost=4))); self.check(1,1,7)
    def test_stale_proposal(self):
        q=self.request('y'); prop=self.propose(q); self.send(self.request()); self.reject(lambda:self.root.accept(self.ns,q,prop)); self.check(1,1,7)
    def test_future_observation(self):
        q=self.request(); prop=p.parse(self.propose(q)); prop['observed']=101; self.reject(lambda:self.root.accept(self.ns,q,p.encode(prop)))
    def test_stale_observation(self):
        q=self.request(expires=10_000_000_000); prop=self.propose(q); self.now+=t.MAX_AGE_NS+1; self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_expired_at_root(self):
        q=self.request(); prop=self.propose(q); self.now=200; self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_expired_before_commit(self):
        q=self.request(); prop=self.propose(q); times=iter((100,200)); self.root._clock=lambda:next(times); self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_caller_cannot_backdate_denial(self):
        q=self.request(issued=101); prop=self.propose(q); self.assertEqual(p.parse(prop)['state'],'BLOCKED'); self.now=101
        self.reject(lambda:self.root.accept(self.ns,q,prop)); self.assertEqual(self.send(q)['body']['observed'],101); self.check(1,1,7)
    def test_root_time_rebinds_proposal(self):
        q=self.request(); prop=self.propose(q); self.now=101
        self.assertEqual(self.root.accept(self.ns,q,prop)['body']['observed'],101); self.check(1,1,7)
    def test_clock_rollback(self):
        self.send(self.request()); self.now=99; self.reject(lambda:self.root.view(self.ns))
    def test_wrong_evaluator_before_sign(self):
        q=self.request(modes={'source':'FAIL'}); prop=p.parse(self.propose(q)); prop.update(state='EFFECT_RECORDED',reason=None,cost=3,remaining=7)
        with patch('trustroot.seal',side_effect=AssertionError('must not sign')) as sign:
            self.reject(lambda:self.root.accept(self.ns,q,p.encode(prop))); sign.assert_not_called()
    def test_all_binary_vectors(self):
        for i,vector in enumerate(itertools.product(('PASS','FAIL'),repeat=4)):
            r=self.send(self.request(str(i),1,dict(zip(p.PREDICATES,vector)))); self.assertEqual(r['body']['state']=='EFFECT_RECORDED',all(x=='PASS' for x in vector))
        self.check(16,1,9)
    def test_nonpass_vectors(self):
        for i,(role,outcome) in enumerate(itertools.product(p.PREDICATES,('FAIL','UNKNOWN','CONFLICT','ERROR','UNAVAILABLE','NOT_APPLICABLE','invalid'))):
            self.assertEqual(self.send(self.request(str(i),1,{role:outcome}))['body']['state'],'BLOCKED')
        self.check(28,0)
    def test_oracle_unavailable(self):
        q=self.request(); prop=self.propose(q)
        with patch('trustroot.oracle4.audit',side_effect=RuntimeError('offline')): self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_post_insert_oracle_failure(self):
        q=self.request(); prop=self.propose(q); actual=oracle4.audit; calls=0
        def fault(*args,**kw):
            nonlocal calls
            calls+=1
            if calls==3: raise RuntimeError('post-insert fault')
            return actual(*args,**kw)
        with patch('trustroot.oracle4.audit',side_effect=fault): self.reject(lambda:self.root.accept(self.ns,q,prop))
    def test_root_unavailable(self):
        q=self.request(); before=self.rows(); path=self.root.path; path.rename(self.dir/'offline.db')
        try:
            with self.assertRaises(sqlite3.Error): self.send(q)
        finally: (self.dir/'offline.db').rename(path)
        self.assertEqual(before,self.rows())
    def test_concurrent_identical(self):
        q=self.request(); prop=self.propose(q)
        with ThreadPoolExecutor(12) as pool: receipts=list(pool.map(lambda _:self.root.accept(self.ns,q,prop),range(12)))
        self.assertTrue(all(x==receipts[0] for x in receipts)); self.check(1,1,7)
    def test_concurrent_distinct(self):
        inputs=[(q,self.propose(q)) for q in [self.request(str(i),7) for i in range(8)]]
        def f(pair):
            try: self.root.accept(self.ns,*pair); return True
            except ValueError: return False
        with ThreadPoolExecutor(8) as pool: self.assertEqual(sum(pool.map(f,inputs)),1)
        self.check(1,1,3)
    def test_concurrent_registration_conflict(self):
        # Fresh namespace, two authorized but conflicting registrations with distinct keys.
        keys={r:Ed25519PrivateKey.generate() for r in p.ROLES}; cfg=s.config(keys,4,'b'*64,'other'); self.root._witnesses['other']=keys['witness']
        packets=[self.registration(dict(cfg,budget=i)) for i in range(1,9)]
        def f(raw):
            try: self.root.register(raw); return True
            except ValueError: return False
        with ThreadPoolExecutor(8) as pool: self.assertEqual(sum(pool.map(f,packets)),1)
        self.check()
    def test_malformed_packets(self):
        rng=random.Random(80)
        for _ in range(256):
            with self.assertRaises(ValueError): self.send(rng.randbytes(rng.randrange(1,100)))
        self.check()
    def test_model_exhaustive(self): self.assertEqual(m.explore(),dict(states=27,edges=783,operations=29))
    def test_reopen_and_lookup(self):
        q=self.request(); r=self.send(q); reopened=t.TrustRoot(self.root.path,self.id,self.adminpub,self.witnesses,lambda:self.now); self.assertEqual(reopened.lookup(self.ns,q),r); self.check(1,1,7)
    def test_wrong_root_pin(self):
        wrong=t.TrustRoot(self.root.path,'2'*64,self.adminpub,self.witnesses,lambda:self.now); self.reject(lambda:wrong.view(self.ns))
    def test_r4_differential(self):
        directory=self.dir/'r4'; directory.mkdir(); pin=p.digest(self.cfg); cp=p.genesis(pin)
        legacy=s.Single.provision(directory,self.cfg,pin,self.keys['witness'],lambda:self.now)
        for i,v in enumerate(itertools.product(('PASS','FAIL'),repeat=4)):
            q=self.request(str(i),1,dict(zip(p.PREDICATES,v))); old=legacy.submit(q,cp); new=self.send(q)
            self.assertEqual(old,new); cp=p.advance_checkpoint(cp,old,self.cfg)
        self.check(16,1,9)
    @unittest.skipUnless('fork' in multiprocessing.get_all_start_methods(),'requires disposable POSIX fork environment')
    def test_process_exit_before_commit(self):
        q=self.request(); prop=self.propose(q)
        def child():
            old=self.root._read; count=0
            def interrupt(*args):
                nonlocal count
                count+=1
                if count==2: os._exit(73) # inside transaction, after insert
                return old(*args)
            self.root._read=interrupt; self.root.accept(self.ns,q,prop)
        proc=multiprocessing.get_context('fork').Process(target=child); proc.start(); proc.join(10)
        if proc.is_alive(): proc.kill(); proc.join(); self.fail('child timed out')
        self.assertEqual(proc.exitcode,73); self.check(); self.assertIsNone(self.root.lookup(self.ns,q)); self.send(q); self.check(1,1,7)
    @unittest.skipUnless('fork' in multiprocessing.get_all_start_methods(),'requires disposable POSIX fork environment')
    def test_process_exit_after_commit(self):
        q=self.request(); prop=self.propose(q)
        def child(): self.root.accept(self.ns,q,prop); os._exit(74)
        proc=multiprocessing.get_context('fork').Process(target=child); proc.start(); proc.join(10)
        if proc.is_alive(): proc.kill(); proc.join(); self.fail('child timed out')
        self.assertEqual(proc.exitcode,74); r=self.root.lookup(self.ns,q); self.assertIsNotNone(r); self.assertEqual(self.send(q),r); self.check(1,1,7)
    def test_limit_receipt_origin_not_root_bound(self):
        # R4 receipt compatibility is intentional; custody of the signing key and actual root history matter.
        directory=self.dir/'local'; directory.mkdir(); pin=p.digest(self.cfg); legacy=s.Single.provision(directory,self.cfg,pin,self.keys['witness'],lambda:self.now)
        q=self.request(); local=legacy.submit(q,p.genesis(pin)); self.assertIsNone(self.root.lookup(self.ns,q)); self.check()
        self.assertEqual(local,self.send(q)); self.check(1,1,7)
    def test_limit_root_rollback(self):
        # Deliberate limitation: restoring the trusted root itself destroys freshness.
        backup=self.dir/'backup.db'; shutil.copyfile(self.root.path,backup); q=self.request(); first=self.send(q); shutil.copyfile(backup,self.root.path)
        self.check(); self.assertEqual(self.send(q),first); self.check(1,1,7)
    def test_limit_root_clone(self):
        # Deliberate limitation: two copies of root identity and private keys both accept.
        clone=self.dir/'clone.db'; shutil.copyfile(self.root.path,clone); other=t.TrustRoot(clone,self.id,self.adminpub,self.witnesses,lambda:self.now)
        q=self.request(); self.assertEqual(self.send(q),c.submit(other,self.ns,q)); self.check(1,1,7)
        self.assertEqual(p.parse(other.view(self.ns))['state']['effects'],1)
    def test_limit_fabricated_root_view(self):
        # Client transport authentication is not implemented; fake read-only view is indistinguishable here.
        v=p.parse(self.root.view(self.ns)); v['root']='2'*64; q=self.request(); self.assertEqual(c.propose_from_view(p.encode(v),q),self.propose(q)); self.check()
if __name__=='__main__': unittest.main()
