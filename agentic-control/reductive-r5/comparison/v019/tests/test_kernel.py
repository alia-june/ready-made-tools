import json, random, threading, unittest
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from kernel import *

A=Action('operator','write','sample',3)
P=Policy(1,1,(A.key,),(),('source','semantic','authority','integrity'),10)
C=Contract(1,('sample',),('write',),(),True)
def raw(a=A): return canonical(asdict(a))
class Clock:
    n=100
    def __call__(self): return self.n

def setup(p=P,c=C,a=A,budget=10,principal='operator',approval=True):
    clock=Clock(); k=Kernel(p,c,budget,clock=clock,principal=principal)
    if approval: k.approve(a)
    t=k.begin(raw(a)); return k,t,k.evaluate(t),clock

class KernelTests(unittest.TestCase):
    def test_T01_eligible_not_effect(self):
        k,t,r,_=setup(); self.assertTrue(k.decide(t,r).eligible); self.assertEqual(k.snapshot()['effects'],()); self.assertEqual(k.snapshot()['budget'],10)
    def test_T02_no_permission(self):
        k,t,r,_=setup(replace(P,permits=())); self.assertFalse(k.decide(t,r).eligible)
    def test_T03_deny_over_permit(self):
        k,t,r,_=setup(replace(P,denies=(A.key,))); self.assertFalse(k.decide(t,r).eligible)
    def test_T04_obligation_no_permission(self):
        k,t,r,_=setup(replace(P,permits=())); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T05_contradiction(self):
        k,t,r,_=setup(c=replace(C,forbidden=('write',))); self.assertFalse(k.decide(t,r).eligible)
    def test_T07_missing(self):
        k,t,r,_=setup(); self.assertFalse(k.decide(t,r[:-1]).eligible)
    def test_T08_T12_nonpass(self):
        k,t,r,_=setup()
        for outcome in Outcome:
            if outcome is Outcome.PASS: continue
            with self.subTest(outcome=outcome):
                rr=replace(r[0],outcome=outcome,mac=k._mac(r[0].predicate,r[0].binding,outcome))
                self.assertFalse(k.decide(t,(rr,*r[1:])).eligible)
    def test_T13_optional_exclusion(self):
        k,t,r,_=setup(replace(P,required=('source','authority'))); self.assertTrue(k.decide(t,r).eligible)
    def test_T14_empty(self):
        k,t,r,_=setup(replace(P,required=())); self.assertFalse(k.decide(t,r).eligible)
    def test_T15_required_injection(self):
        d=asdict(A); d['required']=[]
        with self.assertRaises(Rejected): parse_action(canonical(d))
    def test_T16_binding_mutations(self):
        k,t,r,_=setup()
        for name in Binding.__dataclass_fields__:
            b=r[0].binding; v=getattr(b,name); other=v+1 if type(v) is int else v+'x'
            with self.subTest(field=name): self.assertFalse(k.decide(t,(replace(r[0],binding=replace(b,**{name:other})),*r[1:])).eligible)
    def test_T17_policy_update(self):
        k,t,r,_=setup(); k.update_policy(replace(P,revision=2)); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T18_state_change(self):
        k,t,r,_=setup(); k.approve(A); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T19_expiry(self):
        k,t,r,clock=setup(); clock.n+=1_000_000_000; self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T20_replay(self):
        k,t,r,_=setup(); t2=k.begin(raw()); self.assertFalse(k.decide(t2,r).eligible)
    def test_T21_malformed_or_forged(self):
        k,t,r,_=setup()
        for bad in (None,{},replace(r[0],mac='0'*64),replace(r[0],outcome='PASS'),replace(r[0],predicate='unknown'),replace(r[0],mac='é'*64)):
            self.assertFalse(k.decide(t,(bad,*r[1:])).eligible)
    def test_T22_duplicate(self):
        k,t,r,_=setup(); self.assertFalse(k.decide(t,(*r,r[0])).eligible)
    def test_T23_T52_concurrent_commit(self):
        k,t,r,_=setup(budget=3); t2=k.begin(raw()); r2=k.evaluate(t2); barrier=threading.Barrier(2)
        def f(pair): barrier.wait(); return k.commit(*pair)[0].eligible
        with ThreadPoolExecutor(2) as e: result=list(e.map(f,[(t,r),(t2,r2)]))
        self.assertEqual(sum(result),1); self.assertEqual(k.snapshot()['budget'],0)
        self.assertFalse(k.commit(t,r)[0].eligible); self.assertFalse(k.commit(t2,r2)[0].eligible)
    def test_T24_T65_mock_route_only(self):
        k,t,r,_=setup(); self.assertFalse(k.dispatch_mock('uncommitted',raw())); self.assertEqual(k.snapshot()['effects'],())
    def test_T25_T57_revocation_before_mock_dispatch(self):
        k,t,r,_=setup(); _,c=k.commit(t,r); k.revoke('source'); self.assertFalse(k.dispatch_mock(c.token,raw())); self.assertEqual(k.snapshot()['effects'],())
    def test_T28_review_required(self):
        k,t,r,_=setup(c=replace(C,accepted=False)); self.assertFalse(k.decide(t,r).eligible)
    def test_T32_T66_control_health(self):
        k,t,r,_=setup(); k.set_health(False); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T33_evidence_binding(self):
        k,t,r,_=setup(); bad=replace(r[0],binding=replace(r[0].binding,evidence='0'*64)); self.assertFalse(k.decide(t,(bad,*r[1:])).eligible)
    def test_T34_contract_revision(self):
        k,t,r,_=setup(); k.update_contract(replace(C,revision=2)); t2=k.begin(raw()); self.assertFalse(k.decide(t2,k.evaluate(t2)).eligible)
    def test_T35_budget(self):
        k,t,r,_=setup(budget=2); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T37_duplicate_json(self):
        with self.assertRaises(Rejected): parse_action(b'{"principal":"operator","principal":"other","effect":"write","resource":"sample","cost":3}')
    def test_T38_unknown_field(self):
        with self.assertRaises(Rejected): parse_action(canonical(dict(asdict(A),policy=2)))
    def test_T39_size_depth(self):
        for b in (b' '*8193,b'['*2000+b']'*2000):
            with self.assertRaises(Rejected): parse_action(b)
    def test_T40_encoding(self):
        for b in (b'\xff',b'{"principal":"\\ud800","effect":"write","resource":"sample","cost":3}'):
            with self.assertRaises(Rejected): parse_action(b)
    def test_T41_lookalike(self):
        with self.assertRaises(Rejected): parse_action(raw().replace(b'sample','sаmple'.encode()))
    def test_T43_target_substitution(self):
        k,t,r,_=setup(); _,c=k.commit(t,r); self.assertFalse(k.dispatch_mock(c.token,raw(replace(A,resource='other')))); self.assertTrue(k.dispatch_mock(c.token,raw()))
    def test_T44_policy_selection(self):
        with self.assertRaises(Rejected): parse_action(canonical(dict(asdict(A),policy_revision=99)))
    def test_T45_T67_digest_not_mac(self):
        k,t,r,_=setup(); self.assertFalse(k.decide(t,(replace(r[0],mac=digest('x',asdict(r[0].binding))),*r[1:])).eligible)
    def test_T46_T56_revocation(self):
        k,t,r,_=setup(); k.revoke('source'); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T47_cross_deployment(self):
        k,t,r,_=setup(); k2,t2,r2,_=setup(); self.assertFalse(k2.decide(t2,r).eligible)
    def test_T48_epoch(self):
        k,t,r,_=setup(); k.update_policy(replace(P,revision=2,epoch=2)); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T50_clock(self):
        k,t,r,clock=setup(); clock.n=None; self.assertFalse(k.commit(t,r)[0].eligible)
    def test_T61_order(self):
        k,t,r,_=setup(); rng=random.Random(42)
        for _ in range(100):
            rr=list(r); rng.shuffle(rr); self.assertEqual(k.decide(t,rr),k.decide(t,r))
    def test_T62_evidence_removal(self):
        k,t,r,_=setup()
        for i in range(len(r)): self.assertFalse(k.decide(t,r[:i]+r[i+1:]).eligible)
    def test_T63_restriction_monotonicity(self):
        rng=random.Random(6363)
        for _ in range(300):
            p=replace(P,max_cost=rng.randrange(0,11),denies=(A.key,) if rng.randrange(2) else ())
            q=replace(p,revision=2,max_cost=rng.randrange(p.max_cost+1),denies=(A.key,) if rng.randrange(2) else p.denies)
            k,t,r,_=setup(p); j,u,s,_=setup(q)
            self.assertFalse(j.decide(u,s).eligible and not k.decide(t,r).eligible)
    def test_T64_policy_change(self):
        k,t,r,_=setup(replace(P,permits=())); k.update_policy(replace(P,revision=2)); self.assertFalse(k.decide(t,r).eligible)
    def test_T68_principal_binding(self):
        k,t,r,_=setup(principal='different'); self.assertFalse(k.decide(t,r).eligible)
    def test_dispatch_once_and_not_complete(self):
        k,t,r,_=setup(); _,c=k.commit(t,r); self.assertTrue(k.dispatch_mock(c.token,raw())); self.assertFalse(k.dispatch_mock(c.token,raw())); self.assertEqual(k.snapshot()['status'][t],'EXECUTED_UNVERIFIED')
    def test_no_approval(self):
        k,t,r,_=setup(approval=False); self.assertFalse(k.commit(t,r)[0].eligible)
    def test_invalid_input_no_mutation(self):
        k,t,r,_=setup(); before=k.snapshot()
        rng=random.Random(99)
        for _ in range(1000):
            b=rng.randbytes(rng.randrange(0,256))
            with self.assertRaises(Rejected): k.begin(b)
        self.assertEqual(before,k.snapshot()); self.assertTrue(k.decide(t,r).eligible)
    def test_bool_cost(self):
        with self.assertRaises(Rejected): parse_action(canonical(dict(asdict(A),cost=True)))
    def test_dispatch_stale_approval(self):
        k,t,r,clock=setup(); _,c=k.commit(t,r); clock.n+=1_000_000_000; self.assertFalse(k.dispatch_mock(c.token,raw()))
    def test_unknown_predicate(self):
        k,t,r,_=setup(replace(P,required=('unknown',))); self.assertFalse(k.decide(t,r).eligible)
    def test_authenticated_pass_cannot_override_denial(self):
        k,t,r,_=setup(replace(P,denies=(A.key,)))
        forged_by_trusted_evaluator=tuple(replace(x,outcome=Outcome.PASS,mac=k._mac(x.predicate,x.binding,Outcome.PASS)) for x in r)
        self.assertFalse(k.commit(t,forged_by_trusted_evaluator)[0].eligible)
        self.assertEqual(k.snapshot()['budget'],10)
    def test_clock_exception_fail_closed(self):
        k,t,r,_=setup()
        def broken(): raise OSError('synthetic clock fault')
        k._clock=broken; before=k.snapshot()
        self.assertFalse(k.commit(t,r)[0].eligible); self.assertEqual(before,k.snapshot())
    def test_failed_commit_preserves_snapshot(self):
        k,t,r,_=setup(); before=k.snapshot(); self.assertFalse(k.commit(t,r[:-1])[0].eligible); self.assertEqual(before,k.snapshot())
    def test_dispatch_policy_change(self):
        k,t,r,_=setup(); _,c=k.commit(t,r); k.update_policy(replace(P,revision=2,denies=(A.key,)))
        self.assertFalse(k.dispatch_mock(c.token,raw())); self.assertEqual(k.snapshot()['effects'],())
    def test_same_attempt_concurrent(self):
        k,t,r,_=setup(); barrier=threading.Barrier(8)
        def f(_): barrier.wait(); return k.commit(t,r)[0].eligible
        with ThreadPoolExecutor(8) as e: result=list(e.map(f,range(8)))
        self.assertEqual(sum(result),1); self.assertEqual(k.snapshot()['budget'],7)
if __name__=='__main__': unittest.main()
