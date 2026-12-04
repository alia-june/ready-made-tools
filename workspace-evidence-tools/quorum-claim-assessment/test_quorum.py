import itertools
import unittest
from quorum import evaluate, EvidenceRejected, INVENTORY, UNAVAILABLE as U

GEN = 'synthetic'
MAN = 'a'*64
EXPECTED = 'b'*64
OTHER = 'c'*64
THIRD = 'd'*64
INV = tuple((kind, name, i+1, str(i+1)*64) for i,(kind,name) in enumerate(INVENTORY))


def claim(i, state, logical=U):
    kind, _, size, sha = INV[i]
    if state in ('MISSING', 'POLICY_DENIED', 'OBJECT_UNVERIFIED'):
        actual_size, actual_sha = U, U
    elif state == 'BYTE_MISMATCH':
        actual_size, actual_sha = size+1, sha
    else:
        actual_size, actual_sha = size, sha
    return (kind, GEN, MAN, size, sha, state, actual_size, actual_sha, logical)


def run(claims, inventory=INV):
    return evaluate(GEN, MAN, EXPECTED, inventory, claims)


class Tests(unittest.TestCase):
    def test_exhaustive_model(self):
        states = (('UNOBSERVED', U), ('MISSING', U), ('POLICY_DENIED', U),
                  ('OBJECT_UNVERIFIED', U), ('BYTE_MISMATCH', U), ('DECODE_REFUSED', U),
                  ('REPLAY_REFUSED', U), ('ELIGIBLE_CLAIM', EXPECTED),
                  ('ELIGIBLE_CLAIM', OTHER), ('ELIGIBLE_CLAIM', THIRD))
        for choices in itertools.product(states, repeat=3):
            claims = tuple(claim(i, s, d) for i,(s,d) in enumerate(choices) if s != 'UNOBSERVED')
            report = run(claims)
            pairs = [(a,b) for a,b in itertools.combinations(choices, 2) if a[0] == b[0] == 'ELIGIBLE_CLAIM' and a[1] == b[1]]
            oracle = ('MATCHING_QUORUM_CLAIM' if any(a[1] == EXPECTED for a,b in pairs) else
                      'NONMATCHING_QUORUM_CLAIM' if pairs else 'NO_QUORUM_CLAIM')
            self.assertEqual(report['agreement'], oracle, choices)
            self.assertEqual(report['recovery_authority'], 'NOT_EVALUATED')
            self.assertEqual(report['provenance'], 'NOT_ESTABLISHED')
            self.assertEqual('POLICY_DENIAL_REVIEW' in report['review_holds'], any(s == 'POLICY_DENIED' for s,d in choices))
            self.assertEqual('INCOMPLETE_EVIDENCE_REVIEW' in report['review_holds'], any(s in ('UNOBSERVED','OBJECT_UNVERIFIED') for s,d in choices))
            self.assertEqual('DISSENT_REVIEW' in report['review_holds'], any(s == 'ELIGIBLE_CLAIM' and d != EXPECTED for s,d in choices))

    def test_order_independent(self):
        claims = (claim(0,'ELIGIBLE_CLAIM',EXPECTED),claim(1,'ELIGIBLE_CLAIM',EXPECTED),claim(2,'MISSING'))
        expected = run(claims)
        for inv in itertools.permutations(INV):
            for c in itertools.permutations(claims):
                self.assertEqual(run(c,inv),expected)

    def test_inventory_refusal(self):
        for inv in (INV[:2], INV[:2]+(INV[0],), ((INV[0][0], '../snapshot.sqlite3', 1,'1'*64),)+INV[1:],
                    ((INV[0][0], INV[0][1], True,'1'*64),)+INV[1:]):
            with self.assertRaises(EvidenceRejected): run((),inv)

    def test_scope_and_duplicates(self):
        c = claim(0,'ELIGIBLE_CLAIM',EXPECTED)
        for index,value in ((0,'other'),(1,'other'),(2,'e'*64),(3,2),(4,'e'*64)):
            bad = list(c); bad[index]=value
            with self.assertRaises(EvidenceRejected): run((tuple(bad),))
        with self.assertRaises(EvidenceRejected): run((c,c))

    def test_stage_contradictions(self):
        for state,index,value in (('MISSING',8,EXPECTED),('POLICY_DENIED',6,1),
                                  ('BYTE_MISMATCH',6,1),('DECODE_REFUSED',8,EXPECTED),
                                  ('REPLAY_REFUSED',7,'f'*64),('ELIGIBLE_CLAIM',8,U),
                                  ('ELIGIBLE_CLAIM',6,True)):
            row=list(claim(0,state,EXPECTED if state=='ELIGIBLE_CLAIM' else U)); row[index]=value
            with self.assertRaises(EvidenceRejected): run((tuple(row),))

    def test_exact_types(self):
        class Hostile(tuple):
            def __len__(self): raise AssertionError('length hook')
        class Evil(str):
            def __eq__(self, other): raise AssertionError('equality hook')
        with self.assertRaises(EvidenceRejected): run(Hostile(()))
        c=list(claim(0,'MISSING')); c[0]=Evil('sqlite')
        with self.assertRaises(EvidenceRejected): run((tuple(c),))

    def test_holds_do_not_change_agreement(self):
        for state in ('MISSING','BYTE_MISMATCH','DECODE_REFUSED','REPLAY_REFUSED','POLICY_DENIED','OBJECT_UNVERIFIED'):
            result=run((claim(0,'ELIGIBLE_CLAIM',EXPECTED),claim(1,'ELIGIBLE_CLAIM',EXPECTED),claim(2,state)))
            self.assertEqual(result['agreement'],'MATCHING_QUORUM_CLAIM')
            self.assertEqual(result['recovery_authority'],'NOT_EVALUATED')
        self.assertEqual(run((claim(0,'ELIGIBLE_CLAIM',EXPECTED),claim(1,'ELIGIBLE_CLAIM',EXPECTED),claim(2,'POLICY_DENIED')))['review_holds'],('POLICY_DENIAL_REVIEW',))

if __name__ == '__main__': unittest.main()
