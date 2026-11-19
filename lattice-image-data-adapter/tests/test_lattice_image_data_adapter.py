from __future__ import annotations

import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("lattice_image_data_adapter", ROOT / "lattice_image_data_adapter.py")
assert SPEC is not None and SPEC.loader is not None
ADAPTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ADAPTER)


def request(operation: str = "CONVERT") -> dict:
    return {
        "protocol": "LATTICE_IMAGE_DATA_ADAPTER_V0_1",
        "request_id": "adapter-test-001",
        "operation": operation,
        "image_request": {"input_dir": "C:\\source", "output_dir": "C:\\output", "overwrite": False},
    }


class LatticeImageDataAdapterTests(unittest.TestCase):
    def test_prepares_fixed_convert_operation_without_invocation(self) -> None:
        receipt = ADAPTER.adapt(request())
        self.assertEqual(receipt["status"], "PREPARED_CONTRACT_ONLY")
        self.assertEqual(receipt["network_actions"], 0)
        self.assertEqual(receipt["image_tool_invocations"], 0)
        self.assertEqual(receipt["lattice_runtime"]["code"], "LATTICE_RUNTIME_UNAVAILABLE")
        prepared = receipt["lattice_request"]
        self.assertEqual(prepared["protocol"], "LATTICE_PYTHON_FRONT_API_CANDIDATE_V0_1")
        self.assertEqual(prepared["inputs"]["generic"]["image_tool"], "image_codec_converter.py")
        self.assertEqual(prepared["inputs"]["data"]["image_request"], request()["image_request"])
        self.assertEqual(prepared["inputs"]["other"], {"$sentinel": "SENTINEL_UNRECORDED"})

    def test_maps_only_known_tool_operations(self) -> None:
        expected = {
            "CONVERT": "image_codec_converter.py",
            "BATCH_CONVERT": "image_conversion_batch.py",
            "STRIP_METADATA": "image_metadata_strip.py",
            "ADD_METADATA": "image_metadata_add.py",
        }
        for operation, tool in expected.items():
            with self.subTest(operation=operation):
                receipt = ADAPTER.adapt(request(operation))
                self.assertEqual(receipt["lattice_request"]["inputs"]["generic"]["image_tool"], tool)

    def test_refuses_null_float_and_unknown_operation(self) -> None:
        bad_null = request()
        bad_null["image_request"]["optional"] = None
        with self.assertRaisesRegex(ADAPTER.AdapterError, "explicit typed sentinel"):
            ADAPTER.adapt(bad_null)
        bad_float = request()
        bad_float["image_request"]["quality"] = 90.0
        with self.assertRaisesRegex(ADAPTER.AdapterError, "integer-only"):
            ADAPTER.adapt(bad_float)
        with self.assertRaisesRegex(ADAPTER.AdapterError, "finite adapter registry"):
            ADAPTER.adapt(request("DELETE_EVERYTHING"))

    def test_refusal_receipt_is_json_safe(self) -> None:
        receipt = ADAPTER.error_receipt(ADAPTER.AdapterError("INVALID_REQUEST", "bad input"))
        self.assertEqual(receipt["status"], "REFUSED")
        self.assertEqual(receipt["code"], "INVALID_REQUEST")

    def test_refuses_duplicate_input_key_before_mapping(self) -> None:
        stream = SimpleNamespace(
            buffer=io.BytesIO(
                b'{"protocol":"LATTICE_IMAGE_DATA_ADAPTER_V0_1",'
                b'"request_id":"first","request_id":"second",'
                b'"operation":"CONVERT","image_request":{"x":1}}'
            )
        )
        with self.assertRaisesRegex(ADAPTER.AdapterError, "duplicate key"):
            ADAPTER.read_json_request(stream)


if __name__ == "__main__":
    unittest.main()
