from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
CONVERTER = ROOT / "image_codec_converter.py"


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JsonConverterTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.input_dir = self.root / "input"
        self.output_dir = self.root / "output"
        self.input_dir.mkdir()
        self.source = self.input_dir / "fixture.png"
        Image.new("RGB", (4, 3), color=(24, 48, 72)).save(self.source)
        self.source_hash = file_hash(self.source)

    def tearDown(self):
        self.tempdir.cleanup()

    def request(self) -> dict:
        return {
            "request_id": "generic-image-fixture",
            "input_dir": str(self.input_dir),
            "output_dir": str(self.output_dir),
            "quality": 90,
            "overwrite": False,
        }

    def test_json_mode_emits_one_receipt_and_preserves_source(self):
        completed = subprocess.run(
            [sys.executable, str(CONVERTER), "--json"],
            input=json.dumps(self.request()),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stderr, "")
        receipt = json.loads(completed.stdout)
        self.assertEqual(receipt["status"], "CONVERTED")
        self.assertEqual(receipt["codec"], "png")
        self.assertEqual(receipt["request_id"], "generic-image-fixture")
        self.assertEqual(receipt["image_count"], 1)
        self.assertTrue(Path(receipt["manifest_path"]).is_file())
        self.assertTrue((self.output_dir / "fixture.png").is_file())
        self.assertEqual(file_hash(self.source), self.source_hash)

    def test_legacy_command_remains_available(self):
        completed = subprocess.run(
            [sys.executable, str(CONVERTER), str(self.input_dir), str(self.output_dir), "--quality", "90"],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn("Processed 1 PNG derivatives.", completed.stdout)
        self.assertTrue((self.output_dir / "conversion-manifest.json").is_file())
        self.assertEqual(file_hash(self.source), self.source_hash)

    def test_png_default_preserves_alpha_and_webp_is_explicit(self):
        alpha_source = self.input_dir / "alpha.png"
        Image.new("RGBA", (3, 2), color=(10, 20, 30, 77)).save(alpha_source)
        png_output = self.root / "png-output"
        png_manifest = subprocess.run(
            [sys.executable, str(CONVERTER), "--json"],
            input=json.dumps({"input_dir": str(self.input_dir), "output_dir": str(png_output)}),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(png_manifest.returncode, 0)
        with Image.open(png_output / "alpha.png") as image:
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.getpixel((0, 0))[3], 77)
        webp_output = self.root / "webp-output"
        webp_manifest = subprocess.run(
            [sys.executable, str(CONVERTER), "--json"],
            input=json.dumps({"input_dir": str(self.input_dir), "output_dir": str(webp_output), "codec": "webp"}),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(webp_manifest.returncode, 0)
        self.assertEqual(json.loads(webp_manifest.stdout)["codec"], "webp")
        self.assertTrue((webp_output / "alpha.webp").is_file())


if __name__ == "__main__":
    unittest.main()
