import random
import unittest
from collections import deque
from checked_copy import checked_copy, CopyRejected


class Tests(unittest.TestCase):
    def test_mixed_cycle(self):
        a = []
        t = (a,)
        a.extend([t, t, a])
        b = checked_copy(a)
        self.assertIsNot(a, b)
        self.assertIs(b[0], b[1])
        self.assertIs(b[0][0], b)
        self.assertIs(b[2], b)

    def test_dag(self):
        x = (1,)
        for _ in range(30):
            x = (x, x)
        y = checked_copy(x, max_items=62)
        for _ in range(30):
            self.assertIs(y[0], y[1])
            y = y[0]
        self.assertEqual(y, (1,))

    def test_mutable_types(self):
        b = bytearray(b"abc")
        q = deque([b], maxlen=2)
        x = {"q": q, "b": b}
        y = checked_copy(x)
        self.assertEqual(y, x)
        self.assertIs(y["q"][0], y["b"])
        self.assertIsNot(y["b"], b)
        self.assertEqual(y["q"].maxlen, 2)

    def test_rejection(self):
        class Hostile(list):
            def __iter__(self):
                raise AssertionError("hook")
        for v in (Hostile(), {1: 2}, {1}, frozenset(), object()):
            with self.assertRaises(CopyRejected):
                checked_copy(v)
        for kw in ({"max_items": 1}, {"max_depth": 0}, {"max_cost": 0}):
            with self.assertRaises(CopyRejected):
                checked_copy([1], **kw)
        with self.assertRaises(CopyRejected):
            checked_copy([], max_items=True)

    def test_generated(self):
        rng = random.Random(10004)
        for _ in range(500):
            a = [[] for _ in range(12)]
            for node in a:
                node.extend(rng.choice(a) if rng.randrange(2) else 1 for _ in range(3))
            b = checked_copy(a)
            self.assertEqual(len({id(x) for x in b}), len(a))
            for old, new in zip(a, b):
                self.assertIsNot(old, new)
                for x, y in zip(old, new):
                    if type(x) is list:
                        self.assertIs(y, b[next(i for i, n in enumerate(a) if n is x)])
                    else:
                        self.assertIs(x, y)
