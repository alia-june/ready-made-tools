import os
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from object_probe import observe, supported, MAX_SIZE


@unittest.skipUnless(supported(), 'Linux O_PATH and dir_fd required')
class ObjectProbeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'snapshot'
        self.root.mkdir()
        self.fd = os.open(self.root, os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.addCleanup(os.close, self.fd)
        self.file = self.root / 'snapshot.jsonl'

    def probe(self, size=3):
        return observe(self.fd, 'snapshot.jsonl', expected_size=size)

    def test_regular_and_size(self):
        self.file.write_bytes(b'abc')
        before = self.file.stat()
        result = self.probe()
        self.assertEqual(result, ('METADATA_MATCH', (before.st_dev, before.st_ino, 3, 1)))
        self.assertEqual(self.probe(4)[0], 'SIZE_MISMATCH')
        self.assertEqual(self.file.read_bytes(), b'abc')

    def test_missing(self):
        self.assertEqual(self.probe(), ('MISSING', ()))

    def test_nonregular(self):
        sibling = self.root.parent / 'synthetic'
        sibling.write_bytes(b'abc')
        self.file.symlink_to(sibling)
        self.assertEqual(self.probe()[0], 'NONREGULAR_REFUSED')
        self.file.unlink()
        self.file.mkdir()
        self.assertEqual(self.probe()[0], 'NONREGULAR_REFUSED')
        self.file.rmdir()
        os.mkfifo(self.file)
        self.assertEqual(self.probe()[0], 'NONREGULAR_REFUSED')
        self.file.unlink()
        with socket.socket(socket.AF_UNIX) as sock:
            sock.bind(str(self.file))
            self.assertEqual(self.probe()[0], 'NONREGULAR_REFUSED')

    def test_hardlink(self):
        self.file.write_bytes(b'abc')
        os.link(self.file, self.root.parent / 'alias')
        self.assertEqual(self.probe()[0], 'LINK_COUNT_REFUSED')

    def test_fixed_names_and_exact_types(self):
        class Custom(str):
            def __eq__(self, other):
                raise AssertionError('custom equality')
        with patch('object_probe.os.open', side_effect=AssertionError('open reached')):
            # Patching os.open changes the feature check; isolate that check.
            with patch('object_probe.supported', return_value=True):
                for name in ('../synthetic', '/synthetic', 'other', 'snapshot.jsonl/x', Custom('snapshot.jsonl')):
                    self.assertEqual(observe(self.fd, name, expected_size=3)[0], 'INPUT_REFUSED')
                for size in (True, -1, MAX_SIZE+1, '3'):
                    self.assertEqual(observe(self.fd, 'snapshot.jsonl', expected_size=size)[0], 'INPUT_REFUSED')

    def test_anchor_rename(self):
        self.file.write_bytes(b'abc')
        original = self.probe()
        self.root.rename(self.root.parent / 'renamed')
        self.root.mkdir()
        self.file.write_bytes(b'xyz')
        self.assertEqual(self.probe(), original)
        self.assertNotEqual(self.file.stat().st_ino, original[1][1])

    def test_same_size_mutation_not_detected(self):
        self.file.write_bytes(b'abc')
        first = self.probe()
        self.file.write_bytes(b'xyz')
        self.assertEqual(first, self.probe())
        self.assertEqual(self.file.read_bytes(), b'xyz')

    def test_invalid_root_and_capability(self):
        self.file.write_bytes(b'abc')
        fd = os.open(self.file, os.O_PATH)
        try:
            self.assertEqual(observe(fd, 'snapshot.jsonl', expected_size=3)[0], 'ROOT_NOT_DIRECTORY')
        finally:
            os.close(fd)
        with patch('object_probe.supported', return_value=False):
            self.assertEqual(self.probe()[0], 'UNSUPPORTED')


if __name__ == '__main__': unittest.main()
