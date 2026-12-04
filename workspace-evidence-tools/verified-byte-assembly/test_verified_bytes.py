import hashlib
import random
import unittest
from verified_bytes import (verify_chunks, CaptureRejected, MAX_BYTES,
                            MAX_CHUNKS, MAX_CHUNK_BYTES)


def verify(chunks, data, **kw):
    return verify_chunks(chunks, expected_size=len(data),
                         expected_sha256=hashlib.sha256(data).hexdigest(), **kw)


class CaptureTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(verify((), b"", byte_limit=0), b"")

    def test_chunk_partitions(self):
        rng = random.Random(8008)
        for _ in range(512):
            data = rng.randbytes(rng.randrange(0, 4097))
            chunks = []
            offset = 0
            while offset < len(data):
                width = rng.randrange(1, 257)
                chunks.append(data[offset:offset+width])
                offset += width
            self.assertEqual(verify(tuple(chunks), data), data)

    def test_corruption_and_order(self):
        for chunks in ((b"ab", b"dc"), (b"cd", b"ab"), (b"abcdx",), (b"abc",)):
            with self.subTest(chunks=chunks), self.assertRaises(CaptureRejected):
                verify(chunks, b"abcd")

    def test_exact_types(self):
        class Hostile(bytes):
            def __len__(self):
                raise AssertionError("length hook")
        class HostileTuple(tuple):
            def __iter__(self):
                raise AssertionError("iteration hook")
        for chunks in ([b"x"], (bytearray(b"x"),), (memoryview(b"x"),),
                       (Hostile(b"x"),), HostileTuple((b"x",)), (b"", b"x")):
            with self.assertRaises(CaptureRejected):
                verify(chunks, b"x")

    def test_metadata(self):
        valid = hashlib.sha256(b"x").hexdigest()
        for size in (True, -1, MAX_BYTES+1, "1"):
            with self.assertRaises(CaptureRejected):
                verify_chunks((b"x",), expected_size=size, expected_sha256=valid)
        for digest in (valid.upper(), "g"*64, valid[:-1], b"x", "0"*64):
            with self.assertRaises(CaptureRejected):
                verify_chunks((b"x",), expected_size=1, expected_sha256=digest)
        for limit in (True, -1, MAX_BYTES+1, 0):
            with self.assertRaises(CaptureRejected):
                verify((b"x",), b"x", byte_limit=limit)

    def test_bounds(self):
        chunk = b"x" * MAX_CHUNK_BYTES
        data = chunk * (MAX_BYTES // MAX_CHUNK_BYTES)
        self.assertEqual(verify((chunk,) * (MAX_BYTES // MAX_CHUNK_BYTES), data), data)
        self.assertEqual(verify((b"x",)*MAX_CHUNKS, b"x"*MAX_CHUNKS), b"x"*MAX_CHUNKS)
        for chunks, data in (((b"x",)*(MAX_CHUNKS+1), b"x"*(MAX_CHUNKS+1)),
                             ((chunk+b"x",), chunk+b"x")):
            with self.assertRaises(CaptureRejected):
                verify(chunks, data)


if __name__ == "__main__": unittest.main()
