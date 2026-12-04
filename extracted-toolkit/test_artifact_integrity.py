from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from artifact_integrity import manifest, preflight_zip, verify_manifest


class ArtifactIntegrityTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_manifest_round_trip_and_drift(self):
        for name in ("a.txt", "b.txt"):
            (self.root / name).write_bytes(name.encode())
        expected = manifest(self.root, ["b.txt", "a.txt"])
        self.assertEqual(expected, manifest(self.root, ["a.txt", "b.txt"]))
        self.assertTrue(verify_manifest(self.root, expected, ["a.txt", "b.txt"])["ok"])
        self.assertEqual(expected["members"][0]["sha256"], sha256(b"a.txt").hexdigest())
        (self.root / "a.txt").write_bytes(b"changed")
        (self.root / "c.txt").write_bytes(b"new")
        self.assertEqual(
            verify_manifest(self.root, expected, ["a.txt", "c.txt"]),
            {"ok": False, "missing": ["b.txt"], "extra": ["c.txt"], "changed": ["a.txt"]},
        )

    def test_invalid_manifest_inputs(self):
        (self.root / "a.txt").write_bytes(b"x")
        with self.assertRaises(ValueError):
            manifest(self.root, ["a.txt", "a.txt"])
        with self.assertRaises(ValueError):
            manifest(self.root, ["../a.txt"])
        with self.assertRaises(ValueError):
            verify_manifest(self.root, {"members": [], "member_count": 1}, [])

    def test_preflight_with_and_without_digest(self):
        path = self.root / "example.zip"
        with ZipFile(path, "w") as archive:
            archive.writestr("example/data.txt", "fixture")
        self.assertEqual(preflight_zip(path), {"ok": True, "members_checked": 1, "issues": []})
        self.assertTrue(preflight_zip(path, expected_sha256=sha256(path.read_bytes()).hexdigest())["ok"])
        self.assertEqual(preflight_zip(path, expected_sha256="0" * 64)["issues"], [{"code": "digest_mismatch"}])

    def test_preflight_rejects_bad_zip_and_portable_collision(self):
        path = self.root / "example.zip"
        path.write_bytes(b"plain text")
        self.assertEqual(preflight_zip(path)["issues"], [{"code": "invalid_archive"}])
        with ZipFile(path, "w") as archive:
            archive.writestr("sample.txt", "first")
            archive.writestr("SAMPLE.TXT", "second")
        self.assertEqual(preflight_zip(path)["issues"], [{"code": "duplicate_name", "member": 2}])
