"""Post-freeze assurance tests. Tests named finding_* reproduce defects, not successful prevention."""
import copy, random, unittest, time, sqlite3
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from kernel import Rejected, digest
from epoch import ZERO
from fencing import SELECT, RECEIPT
from final_witness import FinalWitness, verify_response, REQUEST
from trust_service import signed
import test_final_witness as fixtures

class Hammer(unittest.TestCase):
    setUp=fixtures.CutoffTests.setUp
    for name in ('head','call','prep','stage','bundle','final','req','pending','expire','snapshot','propose','state','cmd','transition','prepared','command','advance','submit','decide','candidate_stage','pin_source','carry','verifier','setup_epoch','prior_effect','retire','new_bundle','commit','genesis','choice','other','select','effect','request','direct'):
        locals()[name]=getattr(fixtures.CutoffTests,name)
    del name
    def test_expired_epoch_transition_at_witness(self):
        d,g,_=self.choice(); b=self.f.selection_body(d,g,self.clock,self.clock+2000)
        self.f.select(d,g,signed(self.admin,SELECT,b),ZERO)
        self.clock=g['body']['command']['body']['expires']
        bundle=self.f.export()
        # The original epoch transition deadline must be enforced.
        with self.assertRaises(Rejected): self.fw.advance(bundle,self.request(bundle))
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_finding_witness_operator_key_reuse(self):
        w=FinalWitness.provision(self.root/'reuse-admin-key',self.admin,self.v,clock=lambda:self.clock)
        self.assertEqual(w.key.public_key().public_bytes_raw(),self.admin.public_key().public_bytes_raw())
    def test_finding_witness_registry_key_reuse(self):
        w=FinalWitness.provision(self.root/'reuse-registry-key',self.ek,self.v,clock=lambda:self.clock)
        self.assertEqual(w.key.public_key().public_bytes_raw(),self.ek.public_key().public_bytes_raw())
    def test_finding_predecessor_change_after_validation(self):
        b=self.direct()
        def fault(point):
            if point=='before_commit':
                p,_=self.propose('challenge',action=dict(principal='agent',effect='write',resource='sample',cost=3)); self.submit(p); self.decide('commit',p)
        self.fw.fault=fault
        reply=self.fw.advance(b,self.request(b))
        self.assertEqual(verify_response(self.wk.public_key(),self.fw.identity,'1'*64,reply)['seq'],0)
        with self.assertRaises(Rejected): self.boundary.checkpoint()
    def test_finding_predecessor_change_before_effect_commit(self):
        self.select(); old=self.boundary.checkpoint()['head']
        record=self.commit(self.new_bundle()); h=self.f.head()
        self.f.accept(record,h['fence'],h['head']); bundle=self.f.export()
        def fault(point):
            if point=='before_commit':
                p,_=self.propose('challenge',action=dict(principal='agent',effect='write',resource='sample',cost=3)); self.submit(p); self.decide('commit',p)
        self.fw.fault=fault
        reply=self.fw.advance(bundle,self.request(bundle,head=old))
        result=verify_response(self.wk.public_key(),self.fw.identity,'1'*64,reply)
        self.assertEqual(result['seq'],1)
        with self.assertRaises(Rejected): self.boundary.checkpoint()
    def test_budget_exhaustion_preserves_witness(self):
        self.select()
        for _ in range(self.cfg['capacity']//3): self.effect()
        head=self.boundary.checkpoint()
        with self.assertRaises(Rejected): self.effect()
        self.assertEqual(self.boundary.checkpoint(),head)
    def test_signed_request_field_mutations(self):
        b=self.direct(); base=self.request(b)['body']; cases=[]
        for field in base:
            for value in (None,True,[],{},-1,'x'):
                v=copy.deepcopy(base); v[field]=value; cases.append(v)
        for v in cases:
            with self.assertRaises(Rejected): self.fw.advance(b,signed(self.ak,REQUEST,v))
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
        print(f'  MUTATION_CASES={len(cases)}')
    def test_signature_bit_flips(self):
        b=self.direct(); base=self.request(b); rng=random.Random(19055)
        for _ in range(1024):
            r=copy.deepcopy(base); sig=bytearray.fromhex(r['signature']); n=rng.randrange(64); sig[n]^=1<<rng.randrange(8); r['signature']=sig.hex()
            with self.assertRaises(Rejected): self.fw.advance(b,r)
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_resigned_invalid_receipts(self):
        b=self.direct(); base=b['receipts'][0]['body']; cases=0
        for field in ('authority','fence','record','previous','kind','authorization','seq','accepted'):
            for value in (None, True, [], {}, -1, 'x', 'f'*64, 2**63):
                candidate=copy.deepcopy(b); body=copy.deepcopy(base); body[field]=value
                candidate['receipts'][0]=signed(self.ak,RECEIPT,body)
                with self.assertRaises(Rejected): self.fw.advance(candidate,self.request(candidate))
                cases+=1
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
        print(f'  RESIGNED_INVALID_RECEIPTS={cases}')
    def test_randomized_signed_requests(self):
        b=self.direct(); base=self.request(b)['body']; rng=random.Random(5519)
        for _ in range(512):
            body=copy.deepcopy(base); field=rng.choice(tuple(body)); body[field]=rng.choice([None,True,{'x':rng.randrange(100)},[rng.randrange(100)],-rng.randrange(1,100),'invalid'+str(rng.randrange(100))])
            with self.assertRaises(Rejected): self.fw.advance(b,signed(self.ak,REQUEST,body))
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_16_contending_requests(self):
        b=self.direct(); r=self.request(b)
        def attempt(_):
            try: self.fw.advance(b,r); return 1
            except Rejected: return 0
        with ThreadPoolExecutor(max_workers=16) as pool: self.assertEqual(sum(pool.map(attempt,range(16))),1)
        self.assertEqual(self.boundary.aligned()['seq'],0)
    def test_expiry_inside_witness_transaction(self):
        b=self.direct(); req=self.request(b)
        self.fw.fault=lambda p:setattr(self,'clock',req['body']['expires']) if p=='before_commit' else None
        with self.assertRaises(Rejected): self.fw.advance(b,req)
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_malformed_request_no_mutation(self):
        b=self.direct()
        for r in (None,[],{},True,1,'',{'body':{},'signature':None}):
            with self.assertRaises(Rejected): self.fw.advance(b,r)
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)
    def test_oversized_bundle(self):
        with self.assertRaises(Rejected): self.fw.advance({'x':'x'*(32*1024*1024)}, {})
        self.assertEqual(self.boundary.checkpoint()['head'],ZERO)

if __name__=='__main__': unittest.main(verbosity=2)
