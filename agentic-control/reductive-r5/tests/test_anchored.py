import copy, itertools, random, sqlite3, tempfile, unittest, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import anchored as a
import oracle

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.keys={r:a.Ed25519PrivateKey.generate() for r in a.ROLES}
        self.cfg=a.config(self.keys,10,'a'*64); self.pin=a.digest(self.cfg); self.cp=a.genesis(self.pin); self.now=100
        self.k=a.Anchored.provision(self.root,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
    def reopen(self): return a.Anchored(self.root,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
    def request(self,tx='x',cost=3,mode='PASS',**kw):
        ap=a.approval(self.keys,self.cfg,tx,cost,kw.pop('issued',100),kw.pop('expires',200),**kw)
        q=a.parse(a.packet(self.keys,ap))
        if mode!='PASS': q['reports']['source']=a.report(self.keys['source'],'source',ap,mode)
        return a.encode(q)
    def advance(self,p):
        r=self.k.submit(p,self.cp); self.cp=a.advance_checkpoint(self.cp,r,self.cfg); return r
    def raw(self):
        with closing(sqlite3.connect(self.k.path)) as db:
            return db.execute('SELECT pin FROM meta').fetchall(), db.execute('SELECT seq,tx,request,receipt FROM ledger ORDER BY seq').fetchall()
    def check(self,n,e,c):
        m,rows=self.raw(); d=oracle.audit(self.cfg,self.pin,m,rows)
        self.assertEqual((d['records'],d['effects'],d['remaining']),(n,e,10-c))
        self.assertEqual(d['head'],self.cp['head']); self.assertEqual(self.k.snapshot(self.cp)['effects'],e)
    def test_exact_pin_success(self):
        self.advance(self.request()); self.check(1,1,3)
    def test_bad_pins(self):
        for cp in (None,{}, {'seq':0}, {**self.cp,'seq':False},{**self.cp,'head':'b'*64},{**self.cp,'config':'b'*64},{**self.cp,'seq':1}):
            with self.assertRaises(a.Block): self.k.submit(self.request(),cp)
        self.check(0,0,0)
    def test_stale_pin(self):
        p=self.request(); old=self.cp; self.advance(p)
        for q in (p,self.request(tx='new')):
            with self.assertRaises(a.Block): self.reopen().submit(q,old)
        self.check(1,1,3)
    def test_idempotent_retry_after_expiry(self):
        p=self.request(); r=self.advance(p); self.now=999
        self.assertEqual(self.reopen().submit(p,self.cp),r); self.check(1,1,3)
    def test_conflicting_payload(self):
        self.advance(self.request())
        with self.assertRaises(a.Block): self.reopen().submit(self.request(cost=4),self.cp)
        self.check(1,1,3)
    def test_blocked_absorbing(self):
        p=self.request(mode='FAIL'); r=self.advance(p); self.assertEqual(r['body']['state'],'BLOCKED')
        self.assertEqual(self.reopen().submit(p,self.cp),r)
        with self.assertRaises(a.Block): self.k.submit(self.request(),self.cp)
        self.check(1,0,0)
    def test_recovery_read_only(self):
        p=self.request(); old=self.cp; r=self.k.submit(p,old); before=self.raw()
        self.assertEqual(self.reopen().recover(p,old),r); self.assertEqual(self.raw(),before)
        self.cp=a.advance_checkpoint(old,r,self.cfg); self.check(1,1,3)
    def test_recovery_wrong_request(self):
        old=self.cp; self.advance(self.request())
        for p in (self.request(tx='other'),self.request(cost=4)):
            with self.assertRaises(a.Block): self.k.recover(p,old)
        self.check(1,1,3)
    def test_recovery_multiple_extensions(self):
        old=self.cp; self.advance(self.request()); self.advance(self.request(tx='next'))
        with self.assertRaises(a.Block): self.k.recover(self.request(tx='next'),old)
        self.check(2,2,6)
    def test_recovery_no_extension(self):
        with self.assertRaises(a.Block): self.k.recover(self.request(),self.cp)
        self.check(0,0,0)
    def test_tail_deletion_with_retained_pin(self):
        self.advance(self.request())
        with closing(sqlite3.connect(self.k.path)) as db, db: db.execute('DELETE FROM ledger')
        for op in (lambda:self.k.snapshot(self.cp),lambda:self.k.submit(self.request(),self.cp),lambda:self.k.recover(self.request(),self.cp)):
            with self.assertRaises(a.Block): op()
        self.assertEqual(self.raw()[1],[])
    def test_known_joint_rollback(self):
        p=self.request(); old=self.cp; self.advance(p)
        with closing(sqlite3.connect(self.k.path)) as db, db: db.execute('DELETE FROM ledger')
        self.cp=old; self.advance(p); self.check(1,1,3)
    def test_provision_single_root(self):
        with self.assertRaises(FileExistsError): a.Anchored.provision(self.root,self.cfg,self.pin,self.keys['witness'])
        self.check(0,0,0)
    def test_cross_instance_approval(self):
        sub=self.root/'other'; sub.mkdir(); cfg=a.config(self.keys,10,'b'*64); pin=a.digest(cfg)
        k=a.Anchored.provision(sub,cfg,pin,self.keys['witness'],lambda:100)
        with self.assertRaises(a.Block): k.submit(self.request(),a.genesis(pin))
        self.assertEqual(k.snapshot(a.genesis(pin))['effects'],0); self.check(0,0,0)
    def test_known_duplicate_root(self):
        sub=self.root/'other'; sub.mkdir(); k=a.Anchored.provision(sub,self.cfg,self.pin,self.keys['witness'],lambda:100)
        p=self.request(); first=self.advance(p); other=k.submit(p,a.genesis(self.pin))
        self.assertEqual(first,other); self.assertEqual(k.snapshot(a.advance_checkpoint(a.genesis(self.pin),other,self.cfg))['effects'],1); self.check(1,1,3)
    def test_all_role_pairs(self):
        for x,y in itertools.combinations(a.ROLES,2):
            cfg=copy.deepcopy(self.cfg); cfg['keys'][x]=cfg['keys'][y]
            with self.assertRaises(a.Block): a.validate_config(cfg)
        self.check(0,0,0)
    def test_no_legacy_capabilities(self):
        for name in ('dispatch','execute','update_policy','rotate_key','import_predecessor','create_successor','resume_branch','reset','delete','rebaseline'):
            self.assertFalse(hasattr(self.k,name),name)
        self.check(0,0,0)
    def test_r1_approval_domain(self):
        import reduced
        cfg=reduced.config(self.keys,10); p=reduced.packet(self.keys,reduced.approval(self.keys,cfg,'x',3,100,200))
        with self.assertRaises(a.Block): self.k.submit(p,self.cp)
        self.check(0,0,0)
    def test_truth_table(self):
        e=0
        for i,bits in enumerate(itertools.product((False,True),repeat=4),1):
            q=a.parse(self.request(tx=str(i),cost=1))
            for role,ok in zip(a.PREDICATES,bits): q['reports'][role]=a.report(self.keys[role],role,q['approval'],'PASS' if ok else 'FAIL')
            r=self.advance(a.encode(q)); self.assertEqual(r['body']['state'],'EFFECT_RECORDED' if all(bits) else 'BLOCKED'); e+=int(all(bits)); self.check(i,e,e)
    def test_nonpass_outcomes(self):
        i=0
        for role,mode in itertools.product(a.PREDICATES,('FAIL','UNKNOWN','CONFLICT','ERROR','UNAVAILABLE','NOT_APPLICABLE','invalid')):
            i+=1; q=a.parse(self.request(tx=str(i))); q['reports'][role]=a.report(self.keys[role],role,q['approval'],mode)
            self.assertEqual(self.advance(a.encode(q))['body']['state'],'BLOCKED'); self.check(i,0,0)
    def test_missing_and_forged_reports(self):
        i=0
        for role,kind in itertools.product(a.PREDICATES,('missing','forged')):
            i+=1; q=a.parse(self.request(tx=str(i)))
            if kind=='missing': del q['reports'][role]
            else: q['reports'][role]['signature']='0'*128
            self.assertEqual(self.advance(a.encode(q))['body']['state'],'BLOCKED'); self.check(i,0,0)
    def test_fault_every_stage(self):
        for stage in ('after_history','after_evaluation','before_commit'):
            def hook(p):
                if p==stage: raise RuntimeError('fixture fault')
            with self.assertRaises(RuntimeError): self.k._submit(self.request(),self.cp,hook)
            self.check(0,0,0)
    def test_fault_every_predicate(self):
        original=self.k._predicate
        for role in a.PREDICATES:
            def failing(q,r):
                if role==r: raise RuntimeError('fixture fault')
                return original(q,r)
            self.k._predicate=failing
            with self.assertRaises(RuntimeError): self.k.submit(self.request(),self.cp)
            self.k._predicate=original; self.check(0,0,0)
    def test_oracle_catches_faulty_admission(self):
        self.k._reason=lambda *args: None
        with self.assertRaises(oracle.OracleError): self.k.submit(self.request(mode='FAIL'),self.cp)
        self.check(0,0,0)
    def test_oracle_unavailable(self):
        with patch('oracle.audit',side_effect=OSError('fixture unavailable')):
            with self.assertRaises(OSError): self.k.submit(self.request(),self.cp)
        self.check(0,0,0)
    def test_oracle_disagreement(self):
        with patch('oracle.audit',return_value={}):
            with self.assertRaises(a.Block): self.k.submit(self.request(),self.cp)
        self.check(0,0,0)
    def test_oracle_invalid_signed_history(self):
        self.advance(self.request()); m,rows=self.raw(); seq,tx,raw,r=rows[0]; v=a.parse(r)['body']; v['remaining']=99
        rr=a.encode(a.seal(self.keys['witness'],'r2-receipt',v))
        with self.assertRaises(oracle.OracleError): oracle.audit(self.cfg,self.pin,m,[(seq,tx,raw,rr)])
        self.check(1,1,3)
    def test_expiry_before_commit(self):
        def hook(stage):
            if stage=='before_commit': self.now=200
        with self.assertRaises(a.Block): self.k._submit(self.request(),self.cp,hook)
        self.check(0,0,0)
    def test_concurrent_same_checkpoint(self):
        p=self.request(); cp=self.cp; barrier=threading.Barrier(12)
        def f(i):
            barrier.wait()
            try: return self.reopen().submit(p,cp)
            except a.Block: return None
        with ThreadPoolExecutor(12) as pool: results=list(pool.map(f,range(12)))
        good=[r for r in results if r is not None]; self.assertEqual(len(good),1)
        self.cp=a.advance_checkpoint(cp,good[0],self.cfg); self.check(1,1,3)
    def test_concurrent_competing_requests(self):
        cp=self.cp; barrier=threading.Barrier(8)
        def f(i):
            p=self.request(tx=str(i),cost=7); barrier.wait()
            try: return self.reopen().submit(p,cp)
            except a.Block: return None
        with ThreadPoolExecutor(8) as pool: rs=list(pool.map(f,range(8)))
        good=[r for r in rs if r is not None]; self.assertEqual(len(good),1); self.cp=a.advance_checkpoint(cp,good[0],self.cfg); self.check(1,1,7)
    def test_model_comparison(self):
        rng=random.Random(56); model={}; remaining=10; effects=0
        for _ in range(200):
            tx=str(rng.randrange(10)); cost=rng.choice((1,3)); mode=rng.choice(('PASS','FAIL')); p=self.request(tx=tx,cost=cost,mode=mode)
            if tx in model:
                old,r=model[tx]
                if old==p: self.assertEqual(self.reopen().submit(p,self.cp),r)
                else:
                    with self.assertRaises(a.Block): self.reopen().submit(p,self.cp)
            else:
                allowed=mode=='PASS' and cost<=remaining; r=self.advance(p); model[tx]=(p,r)
                self.assertEqual(r['body']['state'],'EFFECT_RECORDED' if allowed else 'BLOCKED')
                if allowed: remaining-=cost; effects+=1
            self.check(len(model),effects,10-remaining)
    def test_process_faults(self):
        from cryptography.hazmat.primitives.serialization import PrivateFormat,NoEncryption
        key=self.keys['witness'].private_bytes(a.Encoding.Raw,PrivateFormat.Raw,NoEncryption()).hex(); p=self.request(); old=self.cp
        script="""import json,sys,os
from anchored import Anchored,Ed25519PrivateKey
v=json.load(sys.stdin); k=Anchored(v['root'],v['cfg'],v['pin'],Ed25519PrivateKey.from_private_bytes(bytes.fromhex(v['key'])),lambda:100)
def fault(stage):
    if stage==v['stage']: os._exit(73)
k._submit(bytes.fromhex(v['raw']),v['cp'],fault)
"""
        for stage in ('before_commit','after_commit'):
            data=dict(root=str(self.root),cfg=self.cfg,pin=self.pin,key=key,raw=p.hex(),cp=old,stage=stage)
            r=subprocess.run([sys.executable,'-c',script],input=a.encode(data),capture_output=True,timeout=10)
            self.assertEqual(r.returncode,73,r.stderr.decode(errors='replace'))
            if stage=='before_commit': self.check(0,0,0)
        r=self.reopen().recover(p,old); self.cp=a.advance_checkpoint(old,r,self.cfg); self.check(1,1,3)
    def test_checkpoint_advance_forged(self):
        old=self.cp; r=self.advance(self.request()); r['signature']='0'*128
        with self.assertRaises(a.Block): a.advance_checkpoint(old,r,self.cfg)
        self.check(1,1,3)
    def test_actual_snapshot_rollback(self):
        # SQLite backup of a valid older state, restored while the current pin survives.
        snapshot=self.root/'old.db'
        with closing(sqlite3.connect(self.k.path)) as src, closing(sqlite3.connect(snapshot)) as dst: src.backup(dst)
        self.advance(self.request()); retained=copy.deepcopy(self.cp)
        with closing(sqlite3.connect(snapshot)) as src, closing(sqlite3.connect(self.k.path)) as dst: src.backup(dst)
        with self.assertRaises(a.Block): self.reopen().submit(self.request(),retained)
        self.assertEqual(self.raw()[1],[])
    def test_recover_denial(self):
        p=self.request(mode='FAIL'); old=self.cp; r=self.k.submit(p,old); before=self.raw()
        self.assertEqual(r['body']['state'],'BLOCKED'); self.assertEqual(self.k.recover(p,old),r); self.assertEqual(self.raw(),before)
        self.cp=a.advance_checkpoint(old,r,self.cfg); self.check(1,0,0)
    def test_invalid_approval_not_consumed(self):
        p=self.request(); q=a.parse(p); q['approval']['signature']='0'*128
        with self.assertRaises(a.Block): self.k.submit(a.encode(q),self.cp)
        self.check(0,0,0); self.advance(p); self.check(1,1,3)
    def test_legacy_writer_cannot_open_r2_ledger(self):
        import reduced
        cfg=reduced.config(self.keys,10); old=reduced.Reduced(self.k.path,cfg,reduced.digest(cfg),self.keys['witness'],lambda:100)
        p=reduced.packet(self.keys,reduced.approval(self.keys,cfg,'x',3,100,200))
        with self.assertRaises(reduced.Block): old.submit(p)
        self.check(0,0,0)
    def test_concurrent_provision_one_root(self):
        sub=self.root/'new'; sub.mkdir(); barrier=threading.Barrier(8)
        def f(i):
            barrier.wait()
            try: a.Anchored.provision(sub,self.cfg,self.pin,self.keys['witness'],lambda:100); return True
            except FileExistsError: return False
        with ThreadPoolExecutor(8) as pool: self.assertEqual(sum(pool.map(f,range(8))),1)
        self.assertEqual(a.Anchored(sub,self.cfg,self.pin,self.keys['witness']).snapshot(self.cp)['records'],0); self.check(0,0,0)
    def test_malformed_packets(self):
        rng=random.Random(5600)
        for _ in range(512):
            with self.assertRaises(a.Block): self.k.submit(rng.randbytes(rng.randrange(256)),self.cp)
        self.check(0,0,0)
    def test_cross_profile_differential(self):
        import importlib.util
        path=Path(__file__).resolve().parents[1]/'comparison/v019/kernel.py'
        spec=importlib.util.spec_from_file_location('historical_kernel',path); kmod=importlib.util.module_from_spec(spec); sys.modules[spec.name]=kmod; spec.loader.exec_module(kmod)
        for idx,(scope,cost,approved,allpass) in enumerate(itertools.product((True,False),(1,11),(True,False),(True,False))):
            sub=self.root/('d'+str(idx)); sub.mkdir(); cfg=a.config(self.keys,10,format(idx+1,'064x')); pin=a.digest(cfg); cp=a.genesis(pin)
            new=a.Anchored.provision(sub,cfg,pin,self.keys['witness'],lambda:100)
            resource='sample' if scope else 'other'; act=kmod.Action('operator','mock_write',resource,cost)
            policy=kmod.Policy(1,1,(('operator','mock_write','sample'),),(),('source','semantic','authority','integrity'),10)
            contract=kmod.Contract(1,('sample',),(),(),True); old=kmod.Kernel(policy,contract,10,principal='operator',clock=lambda:100)
            if approved: old.approve(act)
            raw=kmod.canonical(kmod.asdict(act)); attempt=old.begin(raw); reports=old.evaluate(attempt)
            if not allpass:
                from dataclasses import replace
                x=reports[0]; reports=(replace(x,outcome=kmod.Outcome.FAIL,mac=old._mac(x.predicate,x.binding,kmod.Outcome.FAIL)),*reports[1:])
            admitted=old.commit(attempt,reports)[0].eligible
            ap=a.approval(self.keys,cfg,'x',cost,100,200,resource=resource); q=a.parse(a.packet(self.keys,ap))
            if not approved: q['approval']['signature']='0'*128
            if not allpass: q['reports']['source']=a.report(self.keys['source'],'source',ap,'FAIL')
            try: result=new.submit(a.encode(q),cp); accepted=result['body']['state']=='EFFECT_RECORDED'
            except a.Block: accepted=False
            self.assertEqual(accepted,admitted,(scope,cost,approved,allpass)); self.assertEqual(accepted,scope and cost<=10 and approved and allpass)
        self.check(0,0,0)
if __name__=='__main__': unittest.main()
