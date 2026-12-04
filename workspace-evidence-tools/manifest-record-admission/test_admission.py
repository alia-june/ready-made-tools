import copy
import unittest
from admission import AdmissionRejected, admit_manifest, admit_record_keys


def fixture():
    return {"format": "DWSK-SNAPSHOT-1", "generation": "synthetic", "created_at": "2026-12-01", "logical_digest": "a"*64,
            "representations": {k: {"file": n, "sha256": "b"*64, "size": 0} for k,n in [("sqlite","snapshot.sqlite3"),("jsonl","snapshot.jsonl"),("xml","snapshot.xml")]}}


class AdmissionTests(unittest.TestCase):
    def test_inventory_is_not_availability(self):
        m = fixture()
        self.assertEqual(len(admit_manifest(m)), 3)
        self.assertEqual(admit_manifest(m)[1], ("jsonl", "snapshot.jsonl", "b"*64, 0))
        m["representations"].pop("sqlite")
        with self.assertRaises(AdmissionRejected): admit_manifest(m)

    def test_path_spellings(self):
        for name in ("../snapshot.jsonl", "/snapshot.jsonl", "C:\\snapshot.jsonl", "./snapshot.jsonl", "snapshot.jsonl?x", "snapshot.jsonl\x00", "snapshot.xml"):
            m = fixture(); m["representations"]["jsonl"]["file"] = name
            with self.subTest(name=name), self.assertRaises(AdmissionRejected): admit_manifest(m)

    def test_size_and_digest(self):
        for field, values in (("size", [True,-1,2**63,"1",1.0]), ("sha256", ["a"*63,"A"*64,"z"*64,1])):
            for value in values:
                m = fixture(); m["representations"]["xml"][field] = value
                with self.subTest(field=field,value=value), self.assertRaises(AdmissionRejected): admit_manifest(m)

    def test_detached_descriptor(self):
        m = fixture(); result = admit_manifest(m); before = copy.deepcopy(m)
        self.assertEqual(m,before)
        m["representations"]["sqlite"]["size"] = 10
        self.assertEqual(result[0][3],0)

    def test_duplicate_records(self):
        for a,b in (("x","x"),("e\u0301","é")):
            rows = [{"key":a,"value":1},{"key":b,"value":2}]
            before = copy.deepcopy(rows)
            with self.subTest(a=a,b=b), self.assertRaises(AdmissionRejected): admit_record_keys(rows)
            self.assertEqual(rows,before)
        self.assertEqual(admit_record_keys([{"key":"x","value":1},{"key":"y","value":1}]),2)
        self.assertEqual(admit_record_keys([]),0)


if __name__ == '__main__': unittest.main()
