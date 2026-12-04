"""Independent extraction tests for the unchanged DWSK-CJ-1 candidate."""
import copy
import hashlib
import unittest
import canonical as c


class CodecTests(unittest.TestCase):
    def test_canonical_bytes_and_digest(self):
        value = {'z': [True, 1, False, 0], 'a': 'e\u0301'}
        before = copy.deepcopy(value)
        expected = '{"a":"é","z":[true,1,false,0]}'.encode('utf-8')
        self.assertEqual(c.bytes_(value), expected)
        self.assertEqual(c.sha256(value), hashlib.sha256(expected).hexdigest())
        self.assertEqual(value, before)
        self.assertEqual(c.bytes_(c.loads(expected.decode('utf-8'))), expected)

    def test_signed_integer_boundaries(self):
        for n in (-2**63, 2**63-1):
            self.assertEqual(c.loads(str(n)), n)
        for n in (-2**63-1, 2**63):
            with self.assertRaises(c.CanonicalizationError): c.dumps(n)
            with self.assertRaises(c.CanonicalizationError): c.loads(str(n))

    def test_scalar_distinction(self):
        for value, raw in ((True,b'true'),(False,b'false'),(1,b'1'),(0,b'0'),(None,b'null'),('',b'""')):
            self.assertEqual(c.bytes_(value),raw)
            self.assertIs(type(c.loads(raw.decode('ascii'))),type(value))

    def test_exact_and_normalized_duplicate_members(self):
        for text in ('{"x":1,"x":2}', '{"x":1,"\\u0078":2}', '{"é":1,"e\\u0301":2}', '{"nested":{"k":1,"k":2}}'):
            with self.subTest(text=text), self.assertRaises(c.CanonicalizationError): c.loads(text)
        with self.assertRaises(c.CanonicalizationError): c.normalize({'é':1,'e\u0301':2})

    def test_disallowed_values(self):
        for value in (1.5,float('inf'),float('nan'),(1,),b'x',{1:'x'}):
            with self.subTest(value=value), self.assertRaises(c.CanonicalizationError): c.dumps(value)
        for text in ('1.0','1e0','NaN','Infinity','-Infinity'):
            with self.assertRaises(c.CanonicalizationError): c.loads(text)

    def test_unicode_and_encoding_boundary(self):
        self.assertEqual(c.bytes_({'e\u0301':'漢字\x00'}),'{"é":"漢字\\u0000"}'.encode('utf-8'))
        with self.assertRaises(UnicodeEncodeError): c.bytes_(c.loads('"\\ud800"'))

    def test_ordering_and_detachment(self):
        value = {'b':[2,1],'a':{'z':0,'y':1}}
        out = c.normalize(value)
        self.assertEqual(list(out),['a','b'])
        self.assertEqual(list(out['a']),['y','z'])
        value['b'].append(3)
        self.assertEqual(out['b'],[2,1])


if __name__ == '__main__': unittest.main()
