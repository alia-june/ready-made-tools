import copy, unittest, sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from types import SimpleNamespace
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import canonical,digest,Rejected
from verification import load
from trust_service import signed
from epoch import EpochRegistry,TRANSITION,COMMIT,RECORD,ZERO
from fencing import SuccessorAuthority,SELECT,RECEIPT
import test_epoch as fixtures

class FencingTests(unittest.TestCase):
    def setUp(self):
        fixtures.EpochTests.setUp(self); self.setup_epoch(); self.ak=Ed25519PrivateKey.generate()
        self.f=SuccessorAuthority.provision(self.root/'fence',self.ak,self.r,self.w,self.pin,clock=lambda:self.clock)
    # Borrow fixture helpers, not test cases.
    for name in ('head','call','prep','stage','bundle','final','req','pending','expire','snapshot','propose','state','cmd','transition','prepared','command','advance','submit','decide','candidate_stage','pin_source','carry','verifier','setup_epoch','prior_effect','retire','new_bundle','commit'):
        locals()[name]=getattr(fixtures.EpochTests,name)
    del name
    def genesis(self,reg=None):
        with closing((reg or self.e).db()) as db: return load(db.execute('SELECT envelope FROM records WHERE seq=0').fetchone()[0])
    def choice(self,reg=None,mutate=None,signer=None):
        reg=reg or self.e; d=self.f.descriptor(reg); g=self.genesis(reg); b=self.f.selection_body(d,g,self.clock,self.clock+1000)
        if mutate: mutate(b)
        return d,g,signed(signer or self.admin,SELECT,b)
    def select(self,reg=None,**kw): return self.f.select(*self.choice(reg,**kw),ZERO)
    def other(self):
        k=Ed25519PrivateKey.generate(); e=EpochRegistry(self.root/'other',k,self.r,self.w,self.pin,self.nv,clock=lambda:self.clock)
        return EpochRegistry.provision(e.path,k,self.r,self.w,self.pin,self.nv,signed(self.admin,TRANSITION,e.transition_body(self.summary,self.clock,self.clock+1000)),clock=lambda:self.clock)
    def accept(self,record=None,fence=None,head=None):
        s=self.f.head(); return self.f.accept(record or self.commit(self.new_bundle()),fence or s['fence'],head or s['head'])
    def test_empty(self): self.assertEqual(self.f.head()['head'],ZERO)
    def test_select_and_effect(self):
        self.select(); r=self.accept(); self.assertEqual(r['body']['kind'],'PROTECTED_MOCK_RECORD'); self.assertEqual(self.f.head()['seq'],1); self.accept(); self.assertEqual(self.f.head()['seq'],2)
    def test_duplicate_selection(self):
        self.select()
        with self.assertRaises(Rejected): self.select(self.other())
    def test_concurrent_selection(self):
        choices=[self.choice(),self.choice(self.other())]
        def run(c):
            try: self.f.select(*c,ZERO); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=2) as ex: self.assertEqual(sum(ex.map(run,choices)),1)
    def test_forged_select(self):
        with self.assertRaises(Rejected): self.select(signer=self.gkey)
    def test_selection_substitution(self):
        with self.assertRaises(Rejected): self.select(mutate=lambda b:b.update(descriptor='0'*64))
    def test_selection_expiry(self):
        with self.assertRaises(Rejected): self.select(mutate=lambda b:b.update(expires=self.clock))
    def test_missing_selection(self):
        r=self.commit(self.new_bundle())
        with self.assertRaises(Rejected): self.f.accept(r,'1'*64,ZERO)
    def test_unselected_record(self):
        other=self.other(); self.select(); b=self.new_bundle(); h=other.head()['head']; r=other.accept(b,signed(self.admin,COMMIT,other.commit_body(h,b,self.clock,self.clock+1000)),h)
        with self.assertRaises(Rejected): self.accept(r)
    def test_wrong_fence(self):
        self.select(); r=self.commit(self.new_bundle())
        with self.assertRaises(Rejected): self.accept(r,fence='f'*64)
    def test_stale_head(self):
        self.select(); h=self.f.head()['head']; self.accept(); r=self.commit(self.new_bundle())
        with self.assertRaises(Rejected): self.accept(r,head=h)
    def test_replay(self):
        self.select(); r=self.commit(self.new_bundle()); self.accept(r)
        with self.assertRaises(Rejected): self.accept(r)
    def test_concurrent_effect(self):
        self.select(); r=self.commit(self.new_bundle()); s=self.f.head()
        def run(_):
            try: self.f.accept(r,s['fence'],s['head']); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=4) as ex: self.assertEqual(sum(ex.map(run,range(4))),1)
    def test_expired_record(self):
        self.select(); r=self.commit(self.new_bundle()); self.clock=r['body']['command']['body']['expires']
        with self.assertRaises(Rejected): self.accept(r)
    def test_forged_record(self):
        self.select(); r=self.commit(self.new_bundle()); r['signature']='0'*128
        with self.assertRaises(Rejected): self.accept(r)
    def test_signed_bad_transition(self):
        self.select(); r=self.commit(self.new_bundle()); r['body']['bundle']['head']['budget']+=1; r=signed(self.ek,RECORD,r['body'])
        with self.assertRaises(Rejected): self.accept(r)
    def test_previous_writer_divergence(self):
        self.select(); r=self.commit(self.new_bundle()); s=self.f.head(); p,_=self.propose('challenge',action=fixtures.A); self.submit(p); self.decide('commit',p)
        with self.assertRaises(Rejected): self.f.accept(r,s['fence'],s['head'])
    def test_before_commit(self):
        self.select(); r=self.commit(self.new_bundle()); self.f.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='before_commit' else None
        with self.assertRaises(RuntimeError): self.accept(r)
        self.assertEqual(self.f.head()['seq'],0)
    def test_after_commit(self):
        self.select(); r=self.commit(self.new_bundle()); self.f.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='after_commit' else None
        with self.assertRaises(RuntimeError): self.accept(r)
        self.assertEqual(self.f.head()['seq'],1); self.assertEqual(self.f.export()['records'][-1],r)
    def test_public_export(self):
        self.select(); self.accept(); h=self.f.head(); verifier=SuccessorAuthority(self.root/'unused',SimpleNamespace(public_key=self.ak.public_key),self.r,self.w,self.pin,clock=lambda:self.clock)
        self.assertEqual(verifier.verify_export(self.f.export(),h['head']),h)
    def test_export_truncation(self):
        self.select(); self.accept(); h=self.f.head(); e=self.f.export(); e['records'].pop(); e['receipts'].pop()
        with self.assertRaises(Rejected): self.f.verify_export(e,h['head'])
    def test_export_tamper(self):
        self.select(); self.accept(); h=self.f.head(); e=self.f.export(); e['receipts'][1]['body']['kind']='AUTHORIZATION'
        with self.assertRaises(Rejected): self.f.verify_export(e,h['head'])
    def test_resigned_bad_receipt(self):
        self.select(); self.accept(); e=self.f.export(); b=e['receipts'][1]['body']; b['accepted']=e['records'][1]['body']['command']['body']['expires']; e['receipts'][1]=signed(self.ak,RECEIPT,b)
        with self.assertRaises(Rejected): self.f.verify_export(e,digest('fenced-receipt-v1',e['receipts'][1]))
    def test_missing_store(self):
        self.select(); self.f.path.unlink()
        with self.assertRaises(sqlite3.Error): self.f.head()
    def test_rollback_against_pin(self):
        self.select(); old=self.f.path.read_bytes(); self.accept(); h=self.f.head(); self.f.path.write_bytes(old); r=self.commit(self.new_bundle())
        with self.assertRaises(Rejected): self.f.accept(r,h['fence'],h['head'])
    def test_authority_rollback_known_limit(self):
        self.select(); old=self.f.path.read_bytes(); r=self.commit(self.new_bundle()); first=self.accept(r); self.f.path.write_bytes(old); second=self.accept(r); self.assertEqual(first,second)
    def test_duplicate_authority_known_limit(self):
        self.select(); other=SuccessorAuthority.provision(self.root/'other-fence',Ed25519PrivateKey.generate(),self.r,self.w,self.pin,clock=lambda:self.clock); d=other.descriptor(self.e); g=self.genesis(); other.select(d,g,signed(self.admin,SELECT,other.selection_body(d,g,self.clock,self.clock+1000)),ZERO)
        r=self.commit(self.new_bundle()); self.accept(r); h=other.head(); other.accept(r,h['fence'],h['head']); self.assertEqual(other.head()['seq'],1)
    def test_selection_expires_during_final_verification(self):
        d,g,c=self.choice(); ticks=iter([self.clock,self.clock,self.clock,c['body']['expires']]); self.f.clock=lambda:next(ticks)
        with self.assertRaises(Rejected): self.f.select(d,g,c,ZERO)
        self.f.clock=lambda:self.clock; self.assertEqual(self.f.head()['seq'],-1)
    def test_effect_expires_during_final_verification(self):
        self.select(); r=self.commit(self.new_bundle()); s=self.f.head(); ticks=iter([self.clock,self.clock,self.clock,r['body']['command']['body']['expires']]); self.f.clock=lambda:next(ticks)
        with self.assertRaises(Rejected): self.f.accept(r,s['fence'],s['head'])
        self.f.clock=lambda:self.clock; self.assertEqual(self.f.head()['seq'],0)
    def test_authority_key_reuse(self):
        with self.assertRaises(Rejected): SuccessorAuthority(self.root/'bad',self.admin,self.r,self.w,self.pin,clock=lambda:self.clock)
    def test_selection_fault(self):
        self.f.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='before_commit' else None
        with self.assertRaises(RuntimeError): self.select()
        self.assertEqual(self.f.head()['head'],ZERO)
        self.f.fault=None; self.select(); self.assertEqual(self.f.head()['seq'],0)
