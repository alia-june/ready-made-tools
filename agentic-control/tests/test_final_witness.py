import copy, unittest, sqlite3
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import Rejected
from epoch import ZERO
from fencing import SuccessorAuthority
from final_witness import FinalWitness,WitnessedBoundary,verify_response,REQUEST
from trust_service import signed
import test_fencing as fixtures

class CutoffTests(unittest.TestCase):
    def setUp(self):
        fixtures.FencingTests.setUp(self)
        self.v=SuccessorAuthority(self.root/'unused',SimpleNamespace(public_key=self.ak.public_key),self.r,self.w,self.pin,clock=lambda:self.clock)
        self.wk=Ed25519PrivateKey.generate(); self.fw=FinalWitness.provision(self.root/'final-witness',self.wk,self.v,clock=lambda:self.clock)
        self.boundary=WitnessedBoundary(self.f,self.fw)
    for name in ('head','call','prep','stage','bundle','final','req','pending','expire','snapshot','propose','state','cmd','transition','prepared','command','advance','submit','decide','candidate_stage','pin_source','carry','verifier','setup_epoch','prior_effect','retire','new_bundle','commit','genesis','choice','other'):
        locals()[name]=getattr(fixtures.FencingTests,name)
    del name
    def select(self): return self.boundary.select(*self.choice())
    def effect(self): return self.boundary.accept(self.commit(self.new_bundle()),self.f.head()['fence'])
    def request(self,b,head=ZERO,key=None,nonce='1'*64): return signed(key or self.ak,REQUEST,self.fw.request_body(b,head,nonce,self.clock,self.clock+1000))
    def direct(self): self.f.select(*self.choice(),ZERO); return self.f.export()
    def test_full(self):
        self.assertEqual(self.select()['seq'],0); self.assertEqual(self.effect()['seq'],1); self.assertEqual(self.effect()['seq'],2)
    def test_empty(self): self.assertEqual(self.boundary.aligned()['head'],ZERO)
    def test_direct_candidate_not_effect(self):
        self.direct(); self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
        with self.assertRaises(Rejected): self.boundary.aligned()
    def test_exact_recovery(self):
        self.direct(); self.assertEqual(self.boundary.publish_candidate(ZERO)['seq'],0)
    def test_forged_request(self):
        b=self.direct()
        with self.assertRaises(Rejected): self.fw.advance(b,self.request(b,key=self.gkey))
    def test_tampered_export(self):
        b=self.direct(); b['receipts'][0]['body']['authorization']=True
        with self.assertRaises(Rejected): self.fw.advance(b,self.request(b))
    def test_replay(self):
        b=self.direct(); r=self.request(b); self.fw.advance(b,r)
        with self.assertRaises(Rejected): self.fw.advance(b,r)
    def test_nonce(self):
        r=self.fw.observe('1'*64)
        with self.assertRaises(Rejected): verify_response(self.wk.public_key(),self.fw.identity,'2'*64,r)
    def test_wrong_witness(self):
        r=self.fw.observe('1'*64)
        with self.assertRaises(Rejected): verify_response(self.wk.public_key(),'2'*64,'1'*64,r)
    def test_expired_original(self):
        b=self.direct(); self.clock=b['selection']['command']['body']['expires']
        with self.assertRaises(Rejected): self.fw.advance(b,self.request(b))
    def test_missing_store(self):
        self.fw.path.unlink()
        with self.assertRaises(sqlite3.Error): self.boundary.select(*self.choice())
        self.assertEqual(self.f.head()['head'],ZERO)
    def test_authority_rollback(self):
        old=self.f.path.read_bytes(); self.select(); self.f.path.write_bytes(old)
        with self.assertRaises(Rejected): self.boundary.aligned()
    def test_witness_rollback(self):
        old=self.fw.path.read_bytes(); self.select(); self.fw.path.write_bytes(old)
        with self.assertRaises(Rejected): self.boundary.aligned()
    def test_joint_rollback_known_limit(self):
        a=self.f.path.read_bytes(); w=self.fw.path.read_bytes(); self.select(); self.f.path.write_bytes(a); self.fw.path.write_bytes(w); self.assertEqual(self.boundary.aligned()['head'],ZERO)
    def test_concurrent(self):
        b=self.direct(); r=self.request(b)
        def attempt(_):
            try: self.fw.advance(b,r); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=4) as pool: self.assertEqual(sum(pool.map(attempt,range(4))),1)
    def test_before_commit(self):
        self.fw.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='before_commit' else None
        with self.assertRaises(RuntimeError): self.select()
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_after_commit(self):
        self.fw.fault=lambda p: (_ for _ in ()).throw(RuntimeError()) if p=='after_commit' else None
        with self.assertRaises(RuntimeError): self.select()
        self.assertEqual(self.boundary.aligned()['seq'],0)
    def test_gap(self):
        self.direct(); s=self.f.head(); self.f.accept(self.commit(self.new_bundle()),s['fence'],s['head'])
        b=self.f.export()
        with self.assertRaises(Rejected): self.fw.advance(b,self.request(b))
    def test_pinned_other_authority(self):
        other=SuccessorAuthority.provision(self.root/'other-authority',Ed25519PrivateKey.generate(),self.r,self.w,self.pin,clock=lambda:self.clock)
        with self.assertRaises(Rejected): WitnessedBoundary(other,self.fw)
    def test_reopen(self):
        self.select(); w=FinalWitness(self.fw.path,self.wk,self.v,clock=lambda:self.clock); self.assertEqual(WitnessedBoundary(self.f,w).aligned()['seq'],0)
