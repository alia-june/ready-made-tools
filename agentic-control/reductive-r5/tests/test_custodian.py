import copy, os, sqlite3, tempfile, unittest, threading, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch
import anchored as a
import oracle
from custodian import Custodian

class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.cr=self.root/'candidate'; self.cr.mkdir(); self.hr=self.root/'holder'; self.hr.mkdir()
        self.keys={r:a.Ed25519PrivateKey.generate() for r in a.ROLES}; self.cfg=a.config(self.keys,10,'a'*64); self.pin=a.digest(self.cfg); self.now=100
        self.k=a.Anchored.provision(self.cr,self.cfg,self.pin,self.keys['witness'],lambda:self.now)
        self.h=Custodian.provision(self.hr,self.cfg,self.pin,self.k)
    def request(self,tx='a',cost=3,mode='PASS'):
        p=a.parse(a.packet(self.keys,a.approval(self.keys,self.cfg,tx,cost,100,200)))
        p['reports']['source']=a.report(self.keys['source'],'source',p['approval'],mode); return a.encode(p)
    def check(self,n=0,e=0,p=False):
        s=self.h.snapshot(); self.assertEqual((s['records'],s['effects'],s['pending'] is not None),(n,e,p)); return s
    def transact(self,q): self.h.stage(q); return self.h.commit(q)
    def test_stage_is_not_effect(self):
        q=self.request(); self.h.stage(q); self.check(p=True); self.assertEqual(self.k.snapshot(a.genesis(self.pin))['effects'],0)
    def test_stage_idempotent(self):
        q=self.request(); self.assertEqual(self.h.stage(q),self.h.stage(q)); self.check(p=True)
    def test_stage_conflict(self):
        self.h.stage(self.request());
        with self.assertRaises(a.Block): self.h.stage(self.request('b'))
        self.check(p=True)
    def test_no_prepare_no_commit(self):
        with self.assertRaises(a.Block): self.h.commit(self.request())
        self.check()
    def test_no_prepare_no_recovery(self):
        with self.assertRaises(a.Block): self.h.recover(self.request())
        self.check()
    def test_exact_pending(self):
        self.h.stage(self.request());
        with self.assertRaises(a.Block): self.h.commit(self.request(cost=4))
        self.check(p=True)
    def test_effect_and_budget(self):
        self.transact(self.request()); self.assertEqual(self.check(1,1)['remaining'],7)
    def test_denial_terminal(self):
        q=self.request(mode='FAIL'); r=self.transact(q); self.assertEqual(r['body']['state'],'BLOCKED'); self.check(1,0); self.assertEqual(self.h.stage(q)['receipt'],r)
    def test_receipt_idempotency(self):
        q=self.request(); r=self.transact(q); self.assertEqual(self.h.stage(q)['receipt'],r); self.assertEqual(self.h.receipt(q),r); self.check(1,1)
    def test_replay_conflict(self):
        self.transact(self.request());
        with self.assertRaises(a.Block): self.h.stage(self.request(cost=4))
        self.check(1,1)
    def test_recovery_no_dispatch(self):
        q=self.request(); self.h.stage(q)
        with patch.object(self.k,'submit',side_effect=AssertionError('dispatch forbidden')):
            with self.assertRaises(a.Block): self.h.recover(q)
        self.check(p=True)
    def test_lost_candidate_ack(self):
        q=self.request(); self.h.stage(q)
        def hook(stage):
            if stage=='after_candidate': raise RuntimeError('lost ack')
        with self.assertRaises(RuntimeError): self.h._finish(q,True,hook)
        self.check(p=True)
        with self.assertRaises(a.Block): self.h.commit(q)
        with patch.object(self.k,'submit',side_effect=AssertionError('dispatch forbidden')): self.h.recover(q)
        self.check(1,1)
    def test_loss_before_custody_commit(self):
        q=self.request(); self.h.stage(q)
        def hook(stage):
            if stage=='before_custody_commit': raise RuntimeError('fault')
        with self.assertRaises(RuntimeError): self.h._finish(q,True,hook)
        self.check(p=True); self.h.recover(q); self.check(1,1)
    def test_loss_after_custody_commit(self):
        q=self.request(); self.h.stage(q)
        def hook(stage):
            if stage=='after_custody_commit': raise RuntimeError('fault')
        with self.assertRaises(RuntimeError): self.h._finish(q,True,hook)
        self.check(1,1); self.assertEqual(self.h.receipt(q),self.h.stage(q)['receipt'])
    def test_reopen_pending(self):
        q=self.request(); self.h.stage(q); self.h=Custodian(self.hr,self.cfg,self.pin,self.k); self.check(p=True); self.h.commit(q); self.check(1,1)
    def test_unavailable_candidate(self):
        q=self.request(); self.h.stage(q)
        with patch.object(self.k,'snapshot',side_effect=OSError('unavailable')):
            with self.assertRaises(OSError): self.h.commit(q)
        self.check(p=True)
    def test_oracle_failure(self):
        q=self.request(); self.h.stage(q)
        with patch('oracle.audit',side_effect=oracle.OracleError('failed')):
            with self.assertRaises(oracle.OracleError): self.h.commit(q)
        self.check(p=True)
    def test_signed_invalid_receipt(self):
        q=self.request(); self.h.stage(q); real=self.k.submit(q,a.genesis(self.pin)); body=dict(real['body'],remaining=99); invalid=a.seal(self.keys['witness'],'r2-receipt',body)
        with patch.object(self.k,'recover',return_value=invalid):
            with self.assertRaises(oracle.OracleError): self.h.recover(q)
        self.check(p=True); self.h.recover(q); self.check(1,1)
    def test_direct_candidate_write_no_r3_effect(self):
        self.k.submit(self.request(),a.genesis(self.pin)); self.check()
        with self.assertRaises(a.Block): self.h.stage(self.request('b'))
        self.check()
    def test_candidate_rollback(self):
        self.transact(self.request());
        with closing(sqlite3.connect(self.k.path)) as db,db: db.execute('DELETE FROM ledger')
        with self.assertRaises(a.Block): self.h.stage(self.request('b'))
        self.check(1,1)
    def test_holder_rollback(self):
        self.transact(self.request());
        with closing(sqlite3.connect(self.h.path)) as db,db: db.execute('DELETE FROM accepted')
        with self.assertRaises(a.Block): self.h.stage(self.request('b'))
        self.check()
    def test_known_joint_rollback(self):
        q=self.request(); self.transact(q)
        for path,table in ((self.h.path,'accepted'),(self.k.path,'ledger')):
            with closing(sqlite3.connect(path)) as db,db: db.execute('DELETE FROM '+table)
        self.transact(q); self.check(1,1)
    def test_known_duplicate_provisioning(self):
        q=self.request(); self.transact(q); cr=self.root/'copy-c'; hr=self.root/'copy-h'; cr.mkdir(); hr.mkdir()
        k=a.Anchored.provision(cr,self.cfg,self.pin,self.keys['witness'],lambda:100); h=Custodian.provision(hr,self.cfg,self.pin,k); h.stage(q); h.commit(q)
        self.assertEqual(h.snapshot()['effects'],1); self.check(1,1)
    def test_same_root_exclusive(self):
        with self.assertRaises(FileExistsError): Custodian.provision(self.hr,self.cfg,self.pin,self.k)
        self.check()
    def test_wrong_config(self):
        with self.assertRaises(a.Block): Custodian(self.hr,self.cfg,'0'*64,self.k)
    def test_expiry(self):
        q=self.request(); self.h.stage(q); self.now=200; r=self.h.commit(q); self.assertEqual(r['body']['state'],'BLOCKED'); self.check(1,0)
    def test_budget_denial(self):
        self.transact(self.request(cost=8)); r=self.transact(self.request('b',cost=3)); self.assertEqual(r['body']['state'],'BLOCKED'); self.assertEqual(self.check(2,1)['remaining'],2)
    def test_concurrent_stage(self):
        barrier=threading.Barrier(8)
        def f(i):
            barrier.wait()
            try: self.h.stage(self.request(str(i))); return 1
            except a.Block: return 0
        with ThreadPoolExecutor(8) as ex: self.assertEqual(sum(ex.map(f,range(8))),1)
        self.check(p=True)
    def test_concurrent_commit(self):
        q=self.request(); self.h.stage(q); barrier=threading.Barrier(8)
        def f(i):
            barrier.wait()
            try: self.h.commit(q); return 1
            except a.Block: return 0
        with ThreadPoolExecutor(8) as ex: self.assertEqual(sum(ex.map(f,range(8))),1)
        self.check(1,1)
    def test_malformed_no_pending(self):
        with self.assertRaises(a.Block): self.h.stage(b'{')
        self.check()
    def test_forged_approval(self):
        q=a.parse(self.request()); q['approval']['signature']='0'*128
        with self.assertRaises(a.Block): self.h.stage(a.encode(q))
        self.check()
    def test_receipt_absent(self):
        with self.assertRaises(a.Block): self.h.receipt(self.request())
        self.check()
    def test_wrong_candidate_history(self):
        q=self.request(); self.h.stage(q); self.k.submit(self.request('b'),a.genesis(self.pin))
        with self.assertRaises(a.Block): self.h.recover(q)
        self.check(p=True)
    def test_tampered_receipt(self):
        self.transact(self.request());
        with closing(sqlite3.connect(self.h.path)) as db,db: db.execute('UPDATE accepted SET receipt=?',(b'{}',))
        with self.assertRaises(oracle.OracleError): self.h.snapshot()
    def test_tampered_pending(self):
        self.h.stage(self.request());
        with closing(sqlite3.connect(self.h.path)) as db,db: db.execute('UPDATE pending SET request=?',(b'{}',))
        with self.assertRaises(a.Block): self.h.snapshot()
    def test_no_removed_capabilities(self):
        for method in ('reset','rebaseline','dispatch','execute','rotate_key','update_policy','abort','delete','create_successor'):
            self.assertFalse(hasattr(self.h,method))
        self.check()
    def crash_child(self,q,stage):
        from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, NoEncryption
        witness=self.keys['witness'].private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption()).hex()
        fixture=a.encode(dict(cfg=self.cfg,pin=self.pin,witness=witness,request=q.hex(),stage=stage))
        script="""import sys, os, json
import anchored as a
from custodian import Custodian
x=json.load(sys.stdin); root=sys.argv[1]
key=a.Ed25519PrivateKey.from_private_bytes(bytes.fromhex(x['witness']))
k=a.Anchored(root+'/candidate',x['cfg'],x['pin'],key,lambda:100)
h=Custodian(root+'/holder',x['cfg'],x['pin'],k)
def fault(stage):
    if stage==x['stage']: os._exit(73)
h._finish(bytes.fromhex(x['request']),True,fault)
"""
        r=subprocess.run([sys.executable,'-c',script,str(self.root)],input=fixture,capture_output=True,timeout=15)
        self.assertEqual(r.returncode,73,r.stderr.decode())
    def test_process_death_before_candidate(self):
        q=self.request(); self.h.stage(q); self.crash_child(q,'before_candidate'); self.check(p=True)
        with self.assertRaises(a.Block): self.h.recover(q)
        self.h.commit(q); self.check(1,1)
    def test_process_death_between_commits(self):
        q=self.request(); self.h.stage(q); self.crash_child(q,'before_custody_commit'); self.check(p=True)
        self.h.recover(q); self.check(1,1)
    def test_process_death_after_custody_commit(self):
        q=self.request(); self.h.stage(q); self.crash_child(q,'after_custody_commit'); self.check(1,1)
        self.assertEqual(self.h.receipt(q),self.h.stage(q)['receipt'])
    def test_recovery_after_expiry_is_historical(self):
        q=self.request(); self.h.stage(q); self.k.submit(q,a.genesis(self.pin)); self.now=200
        with patch.object(self.k,'submit',side_effect=AssertionError('no new candidate')):
            self.h.recover(q)
        self.check(1,1)
    def test_candidate_advances_after_final_snapshot(self):
        q=self.request(); self.h.stage(q)
        def fault(stage):
            if stage=='before_custody_commit':
                r=self.k.recover(q,a.genesis(self.pin)); cp=a.advance_checkpoint(a.genesis(self.pin),r,self.cfg)
                self.k.submit(self.request('b'),cp)
        self.h._finish(q,True,fault); self.check(1,1)
        with self.assertRaises(a.Block): self.h.stage(self.request('c'))
        self.check(1,1)
if __name__=='__main__': unittest.main()
