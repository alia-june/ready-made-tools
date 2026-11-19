from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from PIL.PngImagePlugin import PngInfo


ROOT = Path(__file__).resolve().parents[1]


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load " + filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


COMMON = load("metadata_common_under_test", "image_metadata_common.py")
STRIP = load("metadata_strip_under_test", "image_metadata_strip.py")
ADD = load("metadata_add_under_test", "image_metadata_add.py")


class ImageMetadataStageTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.input_dir = self.root / "input"
        self.input_dir.mkdir()
        self.source = self.input_dir / "fixture.webp"
        exif = Image.Exif()
        exif[315] = "Original creator"
        Image.new("RGB", (8, 6), color=(20, 40, 60)).save(
            self.source,
            "WEBP",
            lossless=True,
            exif=exif.tobytes(),
            xmp=b"<original>metadata</original>",
            icc_profile=b"fixture-icc-profile",
        )
        self.source_hash = COMMON.sha256(self.source)
        self.source_pixels = COMMON.pixel_sha256(self.source)[0]
        self.input_manifest = self.root / "input-manifest.json"
        self.input_manifest.write_text(
            json.dumps(
                {
                    "output_dir": str(self.input_dir),
                    "records": [{"output": str(self.source), "output_sha256": self.source_hash}],
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self):
        self.tempdir.cleanup()

    def strip_request(self) -> dict:
        return {
            "request_id": "metadata-strip-fixture",
            "input_manifest": str(self.input_manifest),
            "output_dir": str(self.root / "stripped"),
            "overwrite": False,
        }

    def test_stripper_removes_metadata_and_preserves_decoded_pixels(self):
        self.assertEqual(set(COMMON.metadata_categories(self.source)), {"exif", "xmp", "icc_profile"})
        result = STRIP.run_request(self.strip_request())
        self.assertEqual(result["status"], "STRIPPED")
        self.assertEqual(result["project_name"], "image-data-transformation-tools")
        manifest = json.loads(Path(result["manifest_path"]).read_text(encoding="utf-8"))
        record = manifest["records"][0]
        stripped = Path(record["output"])
        self.assertEqual(COMMON.metadata_categories(stripped), [])
        self.assertEqual(COMMON.pixel_sha256(stripped)[0], self.source_pixels)
        self.assertEqual(record["observed_metadata"], ["exif", "xmp", "icc_profile"])
        self.assertTrue(record["metadata_free_verified"])
        self.assertEqual(COMMON.sha256(self.source), self.source_hash)

    def test_adder_round_trips_only_allowed_profile_fields(self):
        stripped = STRIP.run_request(self.strip_request())
        profile = {
            "title": "Title & <value>",
            "description": "Description & <value>",
            "creator": "test creator",
            "rights": "All rights reserved",
            "software": "test harness",
        }
        result = ADD.run_request(
            {
                "request_id": "metadata-add-fixture",
                "input_manifest": result_manifest_path(stripped),
                "output_dir": str(self.root / "added"),
                "overwrite": False,
                "metadata": profile,
            }
        )
        self.assertEqual(result["status"], "ADDED")
        manifest = json.loads(Path(result["manifest_path"]).read_text(encoding="utf-8"))
        record = manifest["records"][0]
        added = Path(record["output"])
        with Image.open(added) as image:
            xmp = image.info["xmp"]
            if isinstance(xmp, bytes):
                xmp = xmp.decode("utf-8")
            exif = image.getexif()
        self.assertIn("Title &amp; &lt;value&gt;", xmp)
        self.assertEqual(exif.get(315), profile["creator"])
        self.assertEqual(exif.get(33432), profile["rights"])
        self.assertEqual(exif.get(305), profile["software"])
        self.assertEqual(COMMON.pixel_sha256(added)[0], self.source_pixels)
        self.assertTrue(record["metadata_round_trip_verified"])

    def test_rejects_unknown_metadata_field_before_writing(self):
        with self.assertRaises(ADD.COMMON.MetadataError) as raised:
            ADD.run_request(
                {
                    "input_manifest": str(self.input_manifest),
                    "output_dir": str(self.root / "rejected"),
                    "metadata": {"gps": "not accepted"},
                }
            )
        self.assertEqual(raised.exception.code, "UNSUPPORTED_METADATA")
        self.assertFalse((self.root / "rejected").exists())

    def test_stages_are_idempotent_when_existing_outputs_verify(self):
        first_strip = STRIP.run_request(self.strip_request())
        second_strip = STRIP.run_request(self.strip_request())
        self.assertEqual(second_strip["skipped_existing"], 1)
        add_request = {
            "input_manifest": result_manifest_path(first_strip),
            "output_dir": str(self.root / "added"),
            "metadata": {"creator": "test creator"},
        }
        ADD.run_request(add_request)
        second_add = ADD.run_request(add_request)
        self.assertEqual(second_add["skipped_existing"], 1)

    def test_strip_cli_emits_one_json_receipt(self):
        completed = subprocess.run(
            [sys.executable, str(ROOT / "image_metadata_strip.py")],
            input=json.dumps(self.strip_request()),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stderr, "")
        receipt = json.loads(completed.stdout)
        self.assertEqual(receipt["status"], "STRIPPED")
        self.assertEqual(receipt["project_name"], "image-data-transformation-tools")

    def test_add_cli_emits_one_json_receipt(self):
        stripped = STRIP.run_request(self.strip_request())
        request = {
            "input_manifest": result_manifest_path(stripped),
            "output_dir": str(self.root / "added-cli"),
            "metadata": {"creator": "test creator"},
        }
        completed = subprocess.run(
            [sys.executable, str(ROOT / "image_metadata_add.py")],
            input=json.dumps(request),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stderr, "")
        receipt = json.loads(completed.stdout)
        self.assertEqual(receipt["status"], "ADDED")
        self.assertEqual(receipt["metadata_profile"]["creator"], "test creator")

    def test_png_strip_and_add_use_png_text_profile(self):
        source = self.input_dir / "png-fixture.png"
        info = PngInfo()
        info.add_itxt("creator", "original creator")
        Image.new("RGBA", (5, 4), color=(20, 40, 60, 127)).save(source, "PNG", pnginfo=info)
        manifest = self.root / "png-input-manifest.json"
        manifest.write_text(json.dumps({"codec": "png", "output_dir": str(self.input_dir), "records": [{"output": str(source), "output_sha256": COMMON.sha256(source)}]}), encoding="utf-8")
        stripped = STRIP.run_request({"input_manifest": str(manifest), "output_dir": str(self.root / "png-stripped")})
        stripped_manifest = json.loads(Path(stripped["manifest_path"]).read_text(encoding="utf-8"))
        self.assertEqual(stripped_manifest["codec"], "png")
        self.assertEqual(COMMON.metadata_categories(Path(stripped_manifest["records"][0]["output"])), [])
        added = ADD.run_request({"input_manifest": stripped["manifest_path"], "output_dir": str(self.root / "png-added"), "metadata": {"creator": "test creator"}})
        added_image = Path(json.loads(Path(added["manifest_path"]).read_text(encoding="utf-8"))["records"][0]["output"])
        with Image.open(added_image) as image:
            self.assertEqual(image.text["creator"], "test creator")
            self.assertEqual(image.mode, "RGBA")


def result_manifest_path(result: dict) -> str:
    return result["manifest_path"]


if __name__ == "__main__":
    unittest.main()
