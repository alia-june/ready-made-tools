from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
BATCH_PATH = ROOT / "image_conversion_batch.py"
SPEC = importlib.util.spec_from_file_location("batch_under_test", BATCH_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load image conversion batch coordinator")
BATCH = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BATCH
SPEC.loader.exec_module(BATCH)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ImageConversionBatchTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.input_one = self.root / "input-one"
        self.input_two = self.root / "input-two"
        self.output_one = self.root / "output-one"
        self.output_two = self.root / "output-two"
        self.input_one.mkdir()
        self.input_two.mkdir()
        self.source_one = self.input_one / "one.png"
        self.source_two = self.input_two / "two.jpg"
        Image.new("RGB", (4, 3), color=(10, 20, 30)).save(self.source_one)
        Image.new("RGB", (3, 4), color=(30, 20, 10)).save(self.source_two)
        self.hashes = {self.source_one: file_hash(self.source_one), self.source_two: file_hash(self.source_two)}

    def tearDown(self):
        self.tempdir.cleanup()

    def request(self) -> dict:
        return {
            "request_id": "generic-batch-fixture",
            "jobs": [
                {
                    "job_id": "one",
                    "input_dir": str(self.input_one),
                    "output_dir": str(self.output_one),
                    "quality": 90,
                    "overwrite": False,
                },
                {
                    "job_id": "two",
                    "input_dir": str(self.input_two),
                    "output_dir": str(self.output_two),
                    "quality": 92,
                    "overwrite": False,
                },
            ],
        }

    def test_two_jobs_complete_and_preserve_sources(self):
        result = BATCH.run_batch(self.request())
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["project_name"], "image-data-transformation-tools")
        self.assertEqual(result["summary"]["completed_jobs"], 2)
        self.assertEqual(result["summary"]["image_count"], 2)
        self.assertTrue((self.output_one / "one.png").is_file())
        self.assertTrue((self.output_two / "two.png").is_file())
        for source, expected_hash in self.hashes.items():
            self.assertEqual(file_hash(source), expected_hash)

    def test_duplicate_job_id_is_refused_before_conversion(self):
        request = self.request()
        request["jobs"][1]["job_id"] = "one"
        with self.assertRaises(BATCH.BatchError) as raised:
            BATCH.run_batch(request)
        self.assertEqual(raised.exception.code, "DUPLICATE_JOB_ID")
        self.assertFalse(self.output_one.exists())
        self.assertFalse(self.output_two.exists())

    def test_later_invalid_image_produces_partial_batch(self):
        (self.input_two / "broken.png").write_bytes(b"not an image")
        result = BATCH.run_batch(self.request())
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["summary"]["completed_jobs"], 1)
        self.assertEqual(result["summary"]["refused_jobs"], 1)
        self.assertEqual(result["jobs"][0]["status"], "CONVERTED")
        self.assertEqual(result["jobs"][1]["status"], "REFUSED")

    def test_cli_emits_one_json_result(self):
        completed = subprocess.run(
            [sys.executable, str(BATCH_PATH)],
            input=json.dumps(self.request()),
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stderr, "")
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["summary"]["completed_jobs"], 2)


if __name__ == "__main__":
    unittest.main()
