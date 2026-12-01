import unittest
from collections import deque
from opaque_descriptor import describe


class DescriptorTests(unittest.TestCase):
    def test_exact_types(self):
        values = [None, "", b"", 1, 1.5, True, 1j, {}, [], (), set(),
                  frozenset(), deque(), bytearray()]
        for value in values:
            with self.subTest(kind=type(value).__name__):
                self.assertEqual(describe(value)["python_type"], type(value).__name__)
                self.assertEqual(describe(value)["module"], type(value).__module__)

    def test_hostile_object_and_metaclass(self):
        class Meta(type):
            def __getattribute__(self, name):
                raise AssertionError("class attribute accessed")
            def __eq__(self, other):
                raise AssertionError("class equality executed")
        class Hostile(metaclass=Meta):
            def __getattribute__(self, name):
                raise AssertionError("object attribute accessed")
            def __repr__(self):
                raise AssertionError("repr executed")
            def __str__(self):
                raise AssertionError("str executed")
        self.assertEqual(describe(Hostile())["python_type"], "opaque")

    def test_subclass_not_admitted(self):
        class ListSubclass(list):
            pass
        self.assertEqual(describe(ListSubclass())["python_type"], "opaque")

    def test_no_traversal(self):
        value = []
        value.append(value)
        self.assertEqual(describe(value)["python_type"], "list")

    def test_reason_boundary(self):
        self.assertEqual(describe(None, "x" * 256)["reason"], "x" * 256)
        with self.assertRaises(ValueError):
            describe(None, "x" * 257)
        with self.assertRaises(TypeError):
            describe(None, 42)
        class StringSubclass(str):
            pass
        with self.assertRaises(TypeError):
            describe(None, StringSubclass("reason"))

    def test_fresh_record_and_no_content(self):
        first = describe({"private": "sensitive"})
        first["python_type"] = "changed"
        second = describe({"private": "sensitive"})
        self.assertEqual(second["python_type"], "dict")
        self.assertNotIn("sensitive", str(second))
        self.assertEqual(second["repr_preview"], "<omitted>")


if __name__ == "__main__":
    unittest.main()
