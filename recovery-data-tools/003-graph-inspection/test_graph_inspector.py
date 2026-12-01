import random
import unittest
from collections import deque

from graph_inspector import InspectionRejected, inspect_graph


class GraphTests(unittest.TestCase):
    def test_scalar_root(self):
        self.assertEqual(inspect_graph("abc"), dict(
            occurrences=1, scalar_occurrences=1, unique_containers=0,
            mutable_containers=0, immutable_containers=0, alias_edges=0,
            back_edges=0, max_encounter_depth=0, scalar_cost=12))

    def test_types(self):
        root = [None, True, 1, 1.0, 1j, b"x", "x", {}, [], (),
                set(), frozenset(), deque(), bytearray(b"abc")]
        r = inspect_graph(root)
        self.assertEqual(r["unique_containers"], 8)
        self.assertEqual(r["mutable_containers"], 6)
        self.assertEqual(r["immutable_containers"], 2)
        self.assertEqual(r["scalar_occurrences"], 7)
        self.assertEqual(r["scalar_cost"], 9)

    def test_cycles_and_aliases(self):
        a = []
        b = (a,)
        a.extend([b, b, a])
        r = inspect_graph(a)
        self.assertEqual(r["back_edges"], 2)
        self.assertEqual(r["alias_edges"], 1)
        self.assertEqual(r["unique_containers"], 2)
        self.assertEqual(r["occurrences"], 5)

    def test_dictionary_keys(self):
        key = ("x",)
        r = inspect_graph({key: key})
        self.assertEqual(r["occurrences"], 4)
        self.assertEqual(r["alias_edges"], 1)
        self.assertEqual(r["scalar_cost"], 4)

    def test_bytearray_once(self):
        data = bytearray(b"abc")
        r = inspect_graph([data, data])
        self.assertEqual(r["scalar_cost"], 3)
        self.assertEqual(r["alias_edges"], 1)

    def test_hooks(self):
        class Meta(type):
            def __eq__(self, other):
                raise AssertionError("type equality")
        class Opaque(metaclass=Meta):
            def __getattribute__(self, name):
                raise AssertionError("attribute access")
            def __repr__(self):
                raise AssertionError("representation")
        class CustomList(list):
            def __iter__(self):
                raise AssertionError("iteration")
        for value in (Opaque(), [Opaque()], CustomList()):
            with self.assertRaises(InspectionRejected):
                inspect_graph(value)

    def test_limits(self):
        for kw in ({"max_depth": True}, {"max_depth": 65},
                   {"max_items": -1}, {"max_items": 100001},
                   {"max_scalar_cost": 8388609}):
            with self.assertRaises(InspectionRejected):
                inspect_graph([], **kw)
        inspect_graph([], max_items=1, max_depth=0, max_scalar_cost=0)
        for kw in ({"max_depth": 0}, {"max_items": 1},
                   {"max_scalar_cost": 3}):
            with self.assertRaises(InspectionRejected):
                inspect_graph(["x"], **kw)
        inspect_graph(["x"], max_scalar_cost=4)

    def test_depth(self):
        node = []
        for _ in range(64):
            node = [node]
        self.assertEqual(inspect_graph(node)["max_encounter_depth"], 64)
        with self.assertRaises(InspectionRejected):
            inspect_graph([node])

    def test_compact_graph_not_copy_attestation(self):
        node = (1,)
        for _ in range(30):
            node = (node, node)
        r = inspect_graph(node, max_items=62)
        self.assertEqual(r["unique_containers"], 31)
        self.assertEqual(r["alias_edges"], 30)
        self.assertEqual(r["occurrences"], 62)

    def test_generated_topology(self):
        rng = random.Random(9003)
        for _ in range(1000):
            nodes = [[] for _ in range(rng.randrange(1, 20))]
            for node in nodes:
                node.extend(rng.choice(nodes) if rng.randrange(2) else 1
                            for _ in range(rng.randrange(5)))
            root = nodes[0]
            pending, visited = [root], set()
            edges = scalars = 0
            while pending:
                current = pending.pop()
                if id(current) in visited:
                    continue
                visited.add(id(current))
                edges += len(current)
                for child in current:
                    if type(child) is list:
                        pending.append(child)
                    else:
                        scalars += 1
            r = inspect_graph(root)
            self.assertEqual(r["unique_containers"], len(visited))
            self.assertEqual(r["occurrences"], edges + 1)
            self.assertEqual(r["scalar_occurrences"], scalars)
            self.assertEqual(r["alias_edges"] + r["back_edges"],
                             edges + 1 - scalars - len(visited))


if __name__ == "__main__":
    unittest.main()
