import hashlib
import random
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from . import detached as d, formats as f, canonical as c
from .verified_bytes import CaptureRejected


def decode(kind, data):
    chunks = tuple(data[i:i+65536] for i in range(0,len(data),65536))
    return d.decode(kind, chunks, expected_size=len(data), expected_sha256=hashlib.sha256(data).hexdigest())


class Tests(unittest.TestCase):
    def test_roundtrip(self):
        rng = random.Random(9009)
        def value(depth):
            if depth == 0 or rng.randrange(3) == 0:
                return rng.choice([None,True,False,0,-2**63,2**63-1,'','e\u0301','\x00','漢字'])
            if rng.randrange(2): return [value(depth-1) for _ in range(rng.randrange(4))]
            return {str(i):value(depth-1) for i in range(rng.randrange(4))}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'snapshot'
            for _ in range(64):
                data = f.bundle({'x':value(3),'y':value(3)}, [{'seq':1,'payload':value(3)}], {'event_count':1})
                for kind,write in [('jsonl',f.write_jsonl),('xml',f.write_xml),('sqlite',f.write_sqlite)]:
                    write(path,data); raw=path.read_bytes(); path.unlink()
                    self.assertEqual(c.bytes_(decode(kind,raw)),c.bytes_(data))
                    self.assertFalse(path.exists())

    def test_digest_before_parse(self):
        with patch.object(d,'jsonl',side_effect=AssertionError('parser reached')):
            with self.assertRaises(CaptureRejected):
                d.decode('jsonl',(b'x',),expected_size=1,expected_sha256='0'*64)
        with self.assertRaises(d.DecodeRejected): decode('other',b'x')

    def test_json_refusals(self):
        meta=b'{"kind":"meta","value":{}}\n'
        for raw in [b'',meta[:-1],meta+meta,meta+b'{"kind":"record","key":"a","value":1,"value":2}\n',
                    meta+b'{"kind":"record","key":"a","value":1}\n'*2,
                    meta+b'{"kind":"record","key":"a","value":"\\ud800"}\n',
                    meta+b' '*65537+b'\n',meta+b'{"kind":"event","value":1}\n']:
            with self.subTest(raw=raw[:100]), self.assertRaises(d.DecodeRejected): decode('jsonl',raw)

    def test_xml_refusals(self):
        start=b'<durable-workspace-snapshot format="DWSK-XML-1">'
        end=b'</durable-workspace-snapshot>'
        core=b'<meta><object/></meta><records/><events/>'
        for raw in [b'<!DOCTYPE x [<!ENTITY a "test">]>'+start+core+end,
                    start+core+b'<meta><object/></meta>'+end,
                    start+b'<meta><object/></meta><records>unexpected</records><events/>'+end,
                    start+b'<meta><object><member><key encoding="base64-utf8">eA==</key><value><int>01</int></value></member></object></meta><records/><events/>'+end,
                    start+b'<meta>'+b'<array><item>'*70+b'<null/>'+b'</item></array>'*70+b'</meta><records/><events/>'+end]:
            with self.assertRaises(d.DecodeRejected): decode('xml',raw)

    def test_sqlite_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'db'; f.write_sqlite(path,f.bundle({},[],{})); raw=path.read_bytes()
            conn=sqlite3.connect(path); conn.execute('CREATE VIEW unexpected AS SELECT * FROM records'); conn.close()
            altered=path.read_bytes()
            for data in (b'bad',raw[:18]+b'\x02\x02'+raw[20:],altered):
                with self.assertRaises(d.DecodeRejected): decode('sqlite',data)
            with patch.object(d.sqlite3,'Connection',object):
                with self.assertRaisesRegex(d.DecodeRejected,'SQLITE_CAPABILITY'): decode('sqlite',raw)

    def test_row_budget(self):
        data=b'{"kind":"meta","value":{}}\n'+b'{"kind":"event","value":{}}\n'*(d.MAX_ROWS+1)
        with self.assertRaisesRegex(d.DecodeRejected,'ROW_BUDGET'): decode('jsonl',data)

if __name__ == '__main__': unittest.main()
