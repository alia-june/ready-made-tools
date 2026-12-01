import json
import math
import random
import unittest

from bounded_json_copy import CopyRejected, copy_json


class CopyTests(unittest.TestCase):
    def test_detachment_and_alias_expansion(self):
        shared = {"x": [1]}
        original = [shared, shared]
        result = copy_json(original)
        self.assertEqual(result, original)
        self.assertIsNot(result[0], result[1])
        result[0]["x"].append(2)
        self.assertEqual(result[1], shared)
        self.assertEqual(shared, {"x": [1]})

    def test_cycles(self):
        a = []
        b = {"a": a}
        a.append(b)
        for value in (a, b):
            with self.assertRaises(CopyRejected):
                copy_json(value)

    def test_rejects_non_json(self):
        for value in (b"x", (1,), {1}, complex(1), {1: "x"},
                      float("nan"), float("inf"), -float("inf")):
            with self.subTest(kind=type(value)):
                with self.assertRaises(CopyRejected):
                    copy_json(value)

    def test_no_hooks(self):
        class Hostile(list):
            def __iter__(self):
                raise AssertionError("iteration hook")
            def __repr__(self):
                raise AssertionError("repr hook")
        class Key(str):
            pass
        class Meta(type):
            def __eq__(self, other):
                raise AssertionError("type equality hook")
        class Other(metaclass=Meta):
            pass
        for value in (Hostile(), [Other()], {Key("x"): 1}):
            with self.assertRaises(CopyRejected):
                copy_json(value)

    def test_limits(self):
        for kwargs in ({"max_depth": True}, {"max_depth": 65},
                       {"max_items": -1}, {"max_items": 100001},
                       {"max_scalar_cost": 8388609}, {"max_items": 1.0}):
            with self.assertRaises(CopyRejected):
                copy_json(None, **kwargs)
        self.assertEqual(copy_json([], max_depth=0, max_items=1,
                                   max_scalar_cost=2), [])
        for kwargs in ({"max_depth": 0}, {"max_items": 1},
                       {"max_scalar_cost": 2}):
            with self.assertRaises(CopyRejected):
                copy_json([None], **kwargs)

    def test_key_accounting(self):
        self.assertEqual(copy_json({"x": 1}, max_items=3), {"x": 1})
        with self.assertRaises(CopyRejected):
            copy_json({"x": 1}, max_items=2)
        with self.assertRaises(CopyRejected):
            copy_json({"x": 1}, max_scalar_cost=18)
        self.assertEqual(copy_json({"x": 1}, max_scalar_cost=19), {"x": 1})

    def test_expanded_budget(self):
        node = []
        for _ in range(25):
            node = [node, node]
        with self.assertRaises(CopyRejected):
            copy_json(node, max_items=200)

    def test_depth_boundary(self):
        node = None
        for _ in range(64):
            node = [node]
        copy_json(node)
        with self.assertRaises(CopyRejected):
            copy_json([node])

    def test_scalar_boundary_and_identity(self):
        self.assertEqual(copy_json("a", max_scalar_cost=14), "a")
        with self.assertRaises(CopyRejected):
            copy_json("a", max_scalar_cost=13)
        self.assertEqual(copy_json(2**4096), 2**4096)
        self.assertEqual(math.copysign(1, copy_json(-0.0)), -1)
        self.assertEqual(copy_json("\ud800"), "\ud800")

    def test_differential(self):
        rng = random.Random(8002)
        scalars = [None, True, False, -0.0, 1.25, 10**80, "a\u2603", ""]
        def generate(depth):
            if depth == 0 or rng.randrange(3) == 0:
                return rng.choice(scalars)
            if rng.randrange(2):
                return [generate(depth - 1) for _ in range(rng.randrange(5))]
            return {str(i): generate(depth - 1) for i in range(rng.randrange(5))}
        for _ in range(2000):
            value = generate(5)
            self.assertEqual(copy_json(value), json.loads(json.dumps(value)))


if __name__ == "__main__":
    unittest.main()
