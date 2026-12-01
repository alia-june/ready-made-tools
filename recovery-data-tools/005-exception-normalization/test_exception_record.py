import unittest
from exception_record import normalize_exception


class Tests(unittest.TestCase):
    def test_known(self):
        for cls, kind in ((TimeoutError, "timeout_error"),
                          (PermissionError, "security_error"),
                          (ValueError, "validation_error"),
                          (TypeError, "validation_error"),
                          (KeyError, "validation_error"),
                          (OSError, "resource_error"),
                          (MemoryError, "resource_error"),
                          (RuntimeError, "execution_error"),
                          (Exception, "execution_error")):
            r = normalize_exception(cls("private"))
            self.assertEqual(r["class"], kind)
            self.assertFalse(r["recoverable"])
            self.assertNotIn("private", str(r))

    def test_opaque(self):
        class Meta(type):
            def __eq__(self, other):
                raise AssertionError("equality")
            def __getattribute__(self, name):
                raise AssertionError("metadata")
        class Hidden(Exception, metaclass=Meta):
            def __getattribute__(self, name):
                raise AssertionError("attribute")
            def __str__(self):
                raise AssertionError("message")
        for x in (Hidden(), KeyboardInterrupt(), SystemExit(), object(), None):
            self.assertEqual(normalize_exception(x)["class"], "unknown_error")

    def test_fresh(self):
        err = RuntimeError("private")
        normalize_exception(err)["recoverable"] = True
        self.assertFalse(normalize_exception(err)["recoverable"])
