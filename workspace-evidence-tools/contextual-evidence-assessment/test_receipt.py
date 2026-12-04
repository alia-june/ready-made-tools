import hashlib
import itertools
import unittest
from receipt import assess, EvidenceRejected, CAP, UNOBSERVED

CTX = ('a'*32, 'synthetic-generation', 'b'*64, 3, 'c'*64, 'd'*64, 'e'*64)
OUT = b'synthetic'
CLAIM = (CTX, len(OUT), hashlib.sha256(OUT).hexdigest())


def check(expected=CTX, observed=CTX, claim=CLAIM, stdout=OUT, stderr=b'',
          lifecycle=('DIRECT_CHILD_REAPED',0), transport='COMPLETE'):
    return assess(expected, observed, claim, stdout, stderr, lifecycle, transport)


class EvidenceTests(unittest.TestCase):
    def test_scope_binding(self):
        for i,v in enumerate(('f'*32, 'other', 'f'*64, 4, 'f'*64, 'f'*64, 'f'*64)):
            changed = CTX[:i]+(v,)+CTX[i+1:]
            with self.subTest(i=i), self.assertRaises(EvidenceRejected):
                check(observed=changed)
            with self.subTest(i=i), self.assertRaises(EvidenceRejected):
                check(claim=(changed,)+CLAIM[1:])

    def test_exact_types_and_budget(self):
        class Custom(bytes):
            def __len__(self): raise AssertionError('hook')
        for value in (bytearray(OUT), Custom(OUT), b'x'*(CAP+1)):
            with self.assertRaises(EvidenceRejected): check(stdout=value)
        for state in (('DIRECT_CHILD_REAPED',True), ('UNREAPED',0), ('other',0)):
            with self.assertRaises(EvidenceRejected): check(lifecycle=state)
        with self.assertRaises(EvidenceRejected): check(stdout=b'x'*CAP,stderr=b'y')
        with self.assertRaises(EvidenceRejected): check(expected=CTX[:3]+(True,)+CTX[4:])

    def test_exhaustive_terminal_model(self):
        for life,transport,err,out in itertools.product(
            [('DIRECT_CHILD_REAPED',0),('DIRECT_CHILD_REAPED',1),('DIRECT_CHILD_REAPED',-9),('UNREAPED',UNOBSERVED)],
            ['COMPLETE','INCOMPLETE'], [b'',b'e'], [OUT,b'wrong']):
            report=check(lifecycle=life,transport=transport,stderr=err,stdout=out)
            want = life == ('DIRECT_CHILD_REAPED',0) and transport == 'COMPLETE' and err == b'' and out == OUT
            self.assertEqual(report[8]=='CLAIM_CONSISTENT',want)
            self.assertEqual(report[-2:],('PROVENANCE_NOT_ESTABLISHED','RECOVERY_AUTHORITY_NOT_EVALUATED'))

    def test_binding_and_forgery_limit(self):
        report=check()
        self.assertEqual(report[1:4],(CTX,CTX,CLAIM))
        self.assertEqual(report[6],CLAIM[1:])
        # No registry/signature: repeated or fabricated internally consistent evidence passes.
        self.assertEqual(check(),report)
        other=('f'*32,)+CTX[1:]
        self.assertEqual(check(expected=other,observed=other,claim=(other,)+CLAIM[1:])[8],'CLAIM_CONSISTENT')


if __name__=='__main__': unittest.main()
