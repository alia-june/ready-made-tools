#!/usr/bin/env python3
"""Generic JSON batch coordinator for the codec-selected image converter."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from typing import Any


BATCH_VERSION = "1.0.0"
PROJECT_NAME = "image-data-transformation-tools"


class BatchError(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


def load_converter() -> Any:
    converter_path = Path(__file__).resolve().parent / "image_codec_converter.py"
    spec = importlib.util.spec_from_file_location("image_codec_converter_batch_component", converter_path)
    if spec is None or spec.loader is None:
        raise BatchError("CONVERTER_UNAVAILABLE", "Could not load the established image converter")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CONVERTER = load_converter()


def require_object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BatchError("INVALID_REQUEST", field + " must be a JSON object")
    return value


def require_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BatchError("INVALID_REQUEST", field + " must be a non-empty string")
    return value


def validate_job(raw_job: Any, index: int) -> dict[str, Any]:
    job = require_object(raw_job, "jobs[" + str(index) + "]")
    job_id = require_string(job.get("job_id"), "jobs[" + str(index) + "].job_id")
    input_dir = Path(require_string(job.get("input_dir"), "jobs[" + str(index) + "].input_dir")).resolve()
    output_dir = Path(require_string(job.get("output_dir"), "jobs[" + str(index) + "].output_dir")).resolve()
    quality = job.get("quality", 90)
    overwrite = job.get("overwrite", False)
    codec = job.get("codec", "png")
    if isinstance(quality, bool) or not isinstance(quality, int) or not 1 <= quality <= 100:
        raise BatchError("INVALID_REQUEST", "jobs[" + str(index) + "].quality must be an integer from 1 through 100")
    if not isinstance(overwrite, bool):
        raise BatchError("INVALID_REQUEST", "jobs[" + str(index) + "].overwrite must be true or false")
    if codec not in {"png", "webp"}:
        raise BatchError("INVALID_REQUEST", "jobs[" + str(index) + "].codec must be png or webp")
    if not input_dir.is_dir() or input_dir.is_symlink():
        raise BatchError("INVALID_INPUT_DIRECTORY", "input_dir must be a regular directory: " + str(input_dir))
    if input_dir == output_dir or output_dir.is_relative_to(input_dir):
        raise BatchError("INVALID_OUTPUT_DIRECTORY", "output_dir must differ from and not be inside input_dir")
    return {
        "job_id": job_id,
        "input_dir": input_dir,
        "output_dir": output_dir,
        "quality": quality,
        "overwrite": overwrite,
        "codec": codec,
    }


def validate_batch(request_value: Any) -> tuple[str, list[dict[str, Any]]]:
    request = require_object(request_value, "request")
    request_id = request.get("request_id", "")
    if not isinstance(request_id, str):
        raise BatchError("INVALID_REQUEST", "request_id must be a string")
    raw_jobs = request.get("jobs")
    if not isinstance(raw_jobs, list) or not raw_jobs:
        raise BatchError("INVALID_REQUEST", "jobs must be a non-empty array")
    jobs = [validate_job(raw_job, index) for index, raw_job in enumerate(raw_jobs)]
    job_ids = [job["job_id"] for job in jobs]
    if len(set(job_ids)) != len(job_ids):
        raise BatchError("DUPLICATE_JOB_ID", "every job_id must be unique")
    for left_index, left in enumerate(jobs):
        for right in jobs[left_index + 1 :]:
            left_output = left["output_dir"]
            right_output = right["output_dir"]
            if left_output == right_output or left_output.is_relative_to(right_output) or right_output.is_relative_to(left_output):
                raise BatchError("OVERLAPPING_OUTPUTS", "batch output directories must not overlap")
        for other in jobs:
            if left["output_dir"].is_relative_to(other["input_dir"]):
                raise BatchError("OUTPUT_INSIDE_BATCH_INPUT", "an output directory must not be inside any batch input directory")
    return request_id, jobs


def batch_status(completed: int, refused: int) -> str:
    if not refused:
        return "COMPLETED"
    return "REFUSED" if not completed else "PARTIAL"


def run_batch(request_value: Any) -> dict[str, Any]:
    request_id, jobs = validate_batch(request_value)
    receipts: list[dict[str, Any]] = []
    completed = 0
    refused = 0
    image_count = 0
    source_bytes = 0
    output_bytes = 0
    for job in jobs:
        try:
            manifest = CONVERTER.convert_directory(job["input_dir"], job["output_dir"], codec=job["codec"], quality=job["quality"], overwrite=job["overwrite"])
            receipt = CONVERTER.conversion_receipt(manifest, request_id)
            receipt["job_id"] = job["job_id"]
            receipts.append(receipt)
            completed += 1
            image_count += receipt["image_count"]
            source_bytes += receipt["source_bytes"]
            output_bytes += receipt["output_bytes"]
        except Exception as error:
            refused += 1
            receipts.append(
                {
                    "job_id": job["job_id"],
                    "status": "REFUSED",
                    "code": getattr(error, "code", "CONVERSION_REFUSED"),
                    "detail": getattr(error, "detail", str(error)),
                }
            )
    return {
        "batch_version": BATCH_VERSION,
        "project_name": PROJECT_NAME,
        "request_id": request_id,
        "status": batch_status(completed, refused),
        "summary": {
            "selected_jobs": len(jobs),
            "completed_jobs": completed,
            "refused_jobs": refused,
            "image_count": image_count,
            "source_bytes": source_bytes,
            "output_bytes": output_bytes,
        },
        "jobs": receipts,
    }


def error_receipt(error: Exception) -> dict[str, Any]:
    return {
        "batch_version": BATCH_VERSION,
        "project_name": PROJECT_NAME,
        "status": "REFUSED",
        "code": getattr(error, "code", "BATCH_ERROR"),
        "detail": getattr(error, "detail", str(error)),
    }


def read_request(argv: list[str]) -> dict[str, Any]:
    if len(argv) > 1:
        raise BatchError("INVALID_ARGUMENTS", "provide one request JSON file or pipe one JSON request to standard input")
    try:
        if argv:
            path = Path(argv[0])
            if not path.is_file() or path.is_symlink():
                raise BatchError("INVALID_REQUEST", "request file must be a regular, non-symlinked file")
            value = json.loads(path.read_text(encoding="utf-8"))
        else:
            value = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise BatchError("INVALID_REQUEST", "request must be one UTF-8 JSON object") from error
    return require_object(value, "request")


def main(argv: list[str] | None = None) -> int:
    try:
        request = read_request(sys.argv[1:] if argv is None else argv)
        result = run_batch(request)
        print(json.dumps(result, sort_keys=True, ensure_ascii=False))
        return 0 if result["status"] == "COMPLETED" else 2
    except Exception as error:
        print(json.dumps(error_receipt(error), sort_keys=True, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
