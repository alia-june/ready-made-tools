import copy, itertools, random, sqlite3, tempfile, unittest, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from reduced import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.db'; self.keys={r:Ed25519PrivateKey.generate() for r in ROLES}; self.cfg=config(self.keys,10); self.pin=digest(self.cfg); self.now=100
        self.k=Reduced.provision(self.path,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
    def request(self,tx='a',cost=3,**kw):
        return packet(self.keys,approval(self.keys,self.cfg,tx,cost,kw.pop('issued',100),kw.pop('expires',200),**kw))
    def reopen(self): return Reduced(self.path,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
    def raw_oracle(self):
        # Independent SQL read; not the kernel's returned decision or snapshot.
        with sqlite3.connect(self.path) as db:
            rows=db.execute('SELECT tx,receipt FROM ledger ORDER BY seq').fetchall()
        bodies=[json.loads(r)['body'] for _,r in rows]; effects=[x for x in bodies if x['state']=='EFFECT_RECORDED']
        self.assertEqual(len(set(tx for tx,_ in rows)),len(rows))
        self.assertEqual([x['seq'] for x in bodies],list(range(1,len(rows)+1)))
        return len(rows),len(effects),sum(x['cost'] for x in effects)
    def assert_oracle(self,n,e,c):
        self.assertEqual(self.raw_oracle(),(n,e,c)); self.assertEqual(self.k.snapshot()['remaining'],10-c)
    def test_success_and_receipt(self):
        p=self.request(); r=self.k.submit(p); self.assertEqual(r['body']['state'],'EFFECT_RECORDED'); self.assertEqual(verify(self.keys['witness'].public_key(),'r1-receipt',r),r['body']); self.assert_oracle(1,1,3)
    def test_idempotent_reopen_expiry(self):
        p=self.request(); r=self.k.submit(p); self.now=999; self.assertEqual(self.reopen().submit(p),r); self.assert_oracle(1,1,3)
    def test_canonical_retry(self):
        p=self.request(); r=self.k.submit(p); self.assertEqual(self.k.submit(json.dumps(json.loads(p),indent=1).encode()),r); self.assert_oracle(1,1,3)
    def test_payload_conflict(self):
        self.k.submit(self.request());
        with self.assertRaises(Block): self.k.submit(self.request(cost=4))
        self.assert_oracle(1,1,3)
    def test_report_conflict_after_success(self):
        p=self.request(); self.k.submit(p); q=json.loads(p); q['reports'].pop('source')
        with self.assertRaises(Block): self.k.submit(encode(q))
        self.assert_oracle(1,1,3)
    def test_all_role_key_pairs(self):
        for a,b in itertools.combinations(ROLES,2):
            with self.subTest(a=a,b=b):
                cfg=copy.deepcopy(self.cfg); cfg['keys'][b]=cfg['keys'][a]; target=self.path.parent/'alias.db'
                with self.assertRaises(Block): Reduced.provision(target,cfg,digest(cfg),self.keys['witness'])
                self.assertFalse(target.exists())
        self.assert_oracle(0,0,0)
    def test_alias_on_reopen(self):
        cfg=copy.deepcopy(self.cfg); cfg['keys']['source']=cfg['keys']['operator']
        with self.assertRaises(Block): Reduced(self.path,cfg,digest(cfg),self.keys['witness'])
        self.assert_oracle(0,0,0)
    def test_wrong_witness(self):
        with self.assertRaises(Block): Reduced(self.path,self.cfg,self.pin,self.keys['operator'])
    def test_wrong_pin(self):
        with self.assertRaises(Block): Reduced(self.path,self.cfg,'0'*64,self.keys['witness'])
    def test_missing_roles(self):
        for role in ROLES:
            cfg=copy.deepcopy(self.cfg); del cfg['keys'][role]
            with self.assertRaises(Block): validate_config(cfg)
    def test_configuration_no_dynamic_surface(self):
        for name in ('update_policy','rotate_key','create_successor','resume_branch','import_predecessor','recover','dispatch','execute','select','advance'):
            self.assertFalse(hasattr(self.k,name),name)
        for name in ('predecessor','policy_override','epoch','effect_callback'):
            cfg=copy.deepcopy(self.cfg); cfg[name]='x'
            with self.assertRaises(Block): validate_config(cfg)
        self.assert_oracle(0,0,0)
    def test_scope_even_signed_pass(self):
        r=self.k.submit(self.request(resource='other')); self.assertEqual(r['body']['reason'],'scope'); self.assert_oracle(1,0,0)
    def test_effect_even_signed_pass(self):
        r=self.k.submit(self.request(effect='external')); self.assertEqual(r['body']['reason'],'scope'); self.assert_oracle(1,0,0)
    def test_no_approval(self):
        q=json.loads(self.request()); q['approval']['signature']='0'*128
        with self.assertRaises(Block): self.k.submit(encode(q))
        self.assert_oracle(0,0,0)
    def test_wrong_approval_config(self):
        q=json.loads(self.request()); q['approval']['body']['config']='0'*64; q['approval']=seal(self.keys['operator'],'r1-approval',q['approval']['body'])
        with self.assertRaises(Block): self.k.submit(encode(q))
        self.assert_oracle(0,0,0)
    def test_nonpass_matrix(self):
        n=0
        for role,outcome in itertools.product(PREDICATES,('FAIL','UNKNOWN','ERROR','CONFLICT','UNAVAILABLE','NOT_APPLICABLE','unexpected')):
            q=json.loads(self.request(tx='b'+str(n))); q['reports'][role]=report(self.keys[role],role,q['approval'],outcome); raw=encode(q); r=self.k.submit(raw); n+=1
            self.assertEqual(r['body']['state'],'BLOCKED'); self.assertEqual(self.reopen().submit(raw),r); self.assert_oracle(n,0,0)
    def test_missing_report_matrix(self):
        for i,role in enumerate(PREDICATES,1):
            q=json.loads(self.request(tx='m'+str(i))); del q['reports'][role]; r=self.k.submit(encode(q)); self.assertEqual(r['body']['state'],'BLOCKED'); self.assert_oracle(i,0,0)
    def test_bad_signature_matrix(self):
        for i,role in enumerate(PREDICATES,1):
            q=json.loads(self.request(tx='s'+str(i))); q['reports'][role]['signature']='0'*128; self.assertEqual(self.k.submit(encode(q))['body']['state'],'BLOCKED'); self.assert_oracle(i,0,0)
    def test_cross_action_report(self):
        q=json.loads(self.request()); q['reports']['source']=json.loads(self.request(tx='other'))['reports']['source']; self.assertEqual(self.k.submit(encode(q))['body']['state'],'BLOCKED'); self.assert_oracle(1,0,0)
    def test_cross_role_report(self):
        q=json.loads(self.request()); q['reports']['source']=q['reports']['authority']; self.assertEqual(self.k.submit(encode(q))['body']['state'],'BLOCKED'); self.assert_oracle(1,0,0)
    def test_terminal_blocked_no_repair_same_id(self):
        q=json.loads(self.request()); q['reports']['source']=report(self.keys['source'],'source',q['approval'],'FAIL'); raw=encode(q); r=self.k.submit(raw); self.assertEqual(self.k.submit(raw),r)
        with self.assertRaises(Block): self.k.submit(self.request())
        self.assert_oracle(1,0,0)
    def test_expired(self):
        self.now=200; self.assertEqual(self.k.submit(self.request())['body']['state'],'BLOCKED'); self.assert_oracle(1,0,0)
    def test_future(self):
        self.now=99; self.assertEqual(self.k.submit(self.request())['body']['state'],'BLOCKED'); self.assert_oracle(1,0,0)
    def test_expiry_during_evaluation(self):
        def hook(p):
            if p=='after_evaluation': self.now=200
        self.assertEqual(self.k._submit(self.request(),hook)['body']['state'],'BLOCKED'); self.assert_oracle(1,0,0)
    def test_expiry_before_commit(self):
        def hook(p):
            if p=='before_commit': self.now=200
        with self.assertRaises(Block): self.k._submit(self.request(),hook)
        self.assert_oracle(0,0,0)
    def test_clock_rollback(self):
        self.k.submit(self.request()); self.now=99
        with self.assertRaises(Block): self.k.submit(self.request(tx='new'))
        self.assert_oracle(1,1,3)
    def test_clock_error(self):
        def broken(): raise OSError('test clock')
        self.k.clock=broken
        with self.assertRaises(OSError): self.k.submit(self.request())
        self.assert_oracle(0,0,0)
    def test_budget_absorbing(self):
        self.k.submit(self.request(cost=10)); p=self.request(tx='b'); r=self.k.submit(p); self.assertEqual(r['body']['reason'],'budget'); self.assertEqual(self.k.submit(p),r); self.assert_oracle(2,1,10)
    def test_fault_before_commit_matrix(self):
        for stage in ('after_history','after_evaluation','before_commit'):
            def hook(p):
                if p==stage: raise RuntimeError(stage)
            with self.subTest(stage=stage), self.assertRaises(RuntimeError): self.k._submit(self.request(),hook)
            self.assert_oracle(0,0,0)
        self.k.submit(self.request()); self.assert_oracle(1,1,3)
    def test_lost_ack(self):
        def hook(p):
            if p=='after_commit': raise RuntimeError('lost acknowledgement')
        p=self.request()
        with self.assertRaises(RuntimeError): self.k._submit(p,hook)
        self.assert_oracle(1,1,3); self.assertEqual(self.reopen().submit(p)['body']['state'],'EFFECT_RECORDED'); self.assert_oracle(1,1,3)
    def test_concurrent_same_identity(self):
        p=self.request();
        with ThreadPoolExecutor(16) as pool: out=list(pool.map(lambda _:self.reopen().submit(p),range(16)))
        self.assertTrue(all(x==out[0] for x in out)); self.assert_oracle(1,1,3)
    def test_concurrent_budget(self):
        ps=[self.request(tx='c'+str(i),cost=3) for i in range(12)]
        with ThreadPoolExecutor(12) as pool: out=list(pool.map(lambda p:self.reopen().submit(p),ps))
        self.assertEqual(sum(x['body']['state']=='EFFECT_RECORDED' for x in out),3); self.assert_oracle(12,3,9)
    def test_mutating_source_input_no_effect(self):
        cfg=self.cfg; cfg['budget']=100; self.k.submit(self.request_with_original_config()); self.assert_oracle(1,1,3)
    def request_with_original_config(self):
        cfg=copy.deepcopy(self.cfg); cfg['budget']=10
        return packet(self.keys,approval(self.keys,cfg,'original',3,100,200))
    def test_malformed_fuzz(self):
        rng=random.Random(55)
        for _ in range(512):
            with self.assertRaises(Block): self.k.submit(rng.randbytes(rng.randrange(256)))
        self.assert_oracle(0,0,0)
    def test_duplicate_json(self):
        with self.assertRaises(Block): self.k.submit(b'{"approval":{},"approval":{},"reports":{}}')
        self.assert_oracle(0,0,0)
    def test_oversized(self):
        with self.assertRaises(Block): self.k.submit(b' '* (MAX_PACKET+1))
        self.assert_oracle(0,0,0)
    def test_historical_tamper(self):
        self.k.submit(self.request());
        with sqlite3.connect(self.path) as db:
            r=json.loads(db.execute('SELECT receipt FROM ledger').fetchone()[0]); r['body']['remaining']=100; db.execute('UPDATE ledger SET receipt=?',(encode(r),))
        with self.assertRaises(Block): self.k.snapshot()
        with self.assertRaises(Block): self.k.submit(self.request(tx='b'))
    def test_resigned_bad_history(self):
        self.k.submit(self.request());
        with sqlite3.connect(self.path) as db:
            r=json.loads(db.execute('SELECT receipt FROM ledger').fetchone()[0]); r['body']['remaining']=100; r=seal(self.keys['witness'],'r1-receipt',r['body']); db.execute('UPDATE ledger SET receipt=?',(encode(r),))
        with self.assertRaises(Block): self.k.snapshot()
    def test_exhaustive_pass_fail_combinations(self):
        n=effects=0
        for bits in itertools.product((False,True),repeat=4):
            q=json.loads(self.request(tx='truth'+str(n),cost=1))
            for role,ok in zip(PREDICATES,bits):
                q['reports'][role]=report(self.keys[role],role,q['approval'],'PASS' if ok else 'FAIL')
            r=self.k.submit(encode(q)); n+=1; effects+=int(all(bits))
            self.assertEqual(r['body']['state'],'EFFECT_RECORDED' if all(bits) else 'BLOCKED'); self.assert_oracle(n,effects,effects)
    def test_state_machine_model(self):
        # Independent abstract state model: three packet variants per identity, finite budget.
        rng=random.Random(5519); requests={}
        for i in range(8):
            for mode in ('pass','deny','cost'):
                q=json.loads(self.request(tx='model'+str(i),cost=2 if mode!='cost' else 4))
                if mode=='deny': q['reports']['integrity']=report(self.keys['integrity'],'integrity',q['approval'],'FAIL')
                requests[(i,mode)]=encode(q)
        model={}; remaining=10; effects=0
        for _ in range(200):
            i=rng.randrange(8); mode=rng.choice(('pass','deny','cost')); p=requests[(i,mode)]
            if i in model:
                oldmode,state,receipt=model[i]
                if oldmode!=mode:
                    with self.assertRaises(Block): self.reopen().submit(p)
                else: self.assertEqual(self.reopen().submit(p),receipt)
            else:
                cost=4 if mode=='cost' else 2
                allowed=mode!='deny' and cost<=remaining
                state='EFFECT_RECORDED' if allowed else 'BLOCKED'
                r=self.reopen().submit(p); self.assertEqual(r['body']['state'],state)
                model[i]=(mode,state,r)
                if allowed: remaining-=cost; effects+=1
            self.assert_oracle(len(model),effects,10-remaining)
    def test_fault_in_each_predicate(self):
        original=self.k._predicate
        for role in PREDICATES:
            def failing(req,p):
                if p==role: raise RuntimeError('injected sentinel exception')
                return original(req,p)
            self.k._predicate=failing
            with self.assertRaises(RuntimeError): self.k.submit(self.request())
            self.k._predicate=original; self.assert_oracle(0,0,0)
    def process_fault(self,stage,p):
        # Ephemeral synthetic private key transferred only to disposable child over stdin.
        from cryptography.hazmat.primitives.serialization import PrivateFormat, NoEncryption
        key=self.keys['witness'].private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()).hex()
        data=dict(path=str(self.path),cfg=self.cfg,pin=self.pin,key=key,raw=p.hex(),stage=stage)
        script="""import json,sys,os
from reduced import Reduced,Ed25519PrivateKey
v=json.load(sys.stdin)
k=Reduced(v['path'],v['cfg'],v['pin'],Ed25519PrivateKey.from_private_bytes(bytes.fromhex(v['key'])),lambda:100)
def kill(point):
    if point==v['stage']: os._exit(73)
k._submit(bytes.fromhex(v['raw']),kill)
"""
        result=subprocess.run([sys.executable,'-c',script],input=encode(data),capture_output=True,timeout=10)
        self.assertEqual(result.returncode,73,result.stderr.decode(errors='replace'))
    def test_process_death_before_commit(self):
        p=self.request(); self.process_fault('before_commit',p); self.assert_oracle(0,0,0)
        self.reopen().submit(p); self.assert_oracle(1,1,3)
    def test_process_death_after_commit(self):
        p=self.request(); self.process_fault('after_commit',p); self.assert_oracle(1,1,3)
        self.assertEqual(self.reopen().submit(p)['body']['state'],'EFFECT_RECORDED'); self.assert_oracle(1,1,3)
    def test_known_limit_tail_deletion(self):
        self.k.submit(self.request());
        with sqlite3.connect(self.path) as db: db.execute('DELETE FROM ledger')
        # Demonstration, NOT attack prevention. No independent rollback witness in R1.
        self.assert_oracle(0,0,0); self.k.submit(self.request()); self.assert_oracle(1,1,3)
    def test_known_limit_duplicate_provision(self):
        p=self.request(); self.k.submit(p); duplicate=Reduced.provision(self.path.parent/'duplicate.db',self.cfg,self.pin,self.keys['witness'],lambda:self.now)
        self.assertEqual(duplicate.submit(p)['body']['state'],'EFFECT_RECORDED')
        self.assertEqual(duplicate.snapshot()['effects'],1); self.assert_oracle(1,1,3)

if __name__=='__main__': unittest.main()
