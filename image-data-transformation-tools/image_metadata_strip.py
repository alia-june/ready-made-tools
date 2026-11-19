#!/usr/bin/env python3
"""Create a metadata-minimized derivative tree from a codec-tagged manifest."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from typing import Any


STAGE = "strip"


def load_common() -> Any:
    path = Path(__file__).resolve().parent / "image_metadata_common.py"
    spec = importlib.util.spec_from_file_location("image_metadata_common_strip", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load image metadata helpers")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


COMMON = load_common()


def strip_record(item: dict[str, Any], overwrite: bool, codec: Any) -> dict[str, Any]:
    source = item["source"]
    output = item["output"]
    observed = COMMON.metadata_categories(source, codec)
    source_pixels, width, height = COMMON.pixel_sha256(source)
    if output.exists() and not overwrite:
        if output.is_symlink():
            raise COMMON.MetadataError("INVALID_OUTPUT", "existing output must not be a symlink")
        if COMMON.metadata_categories(output, codec):
            raise COMMON.MetadataError("EXISTING_METADATA", "existing output retains removable metadata")
        record = COMMON.base_record(source, output, "skipped-existing", source_pixels, width, height)
    else:
        frame = COMMON.open_frame(source, codec)
        COMMON.save_without_metadata(frame, output, codec)
        if COMMON.metadata_categories(output, codec):
            raise COMMON.MetadataError("STRIP_VERIFY_FAILED", "output retains removable metadata")
        record = COMMON.base_record(source, output, "stripped", source_pixels, width, height)
    record["observed_metadata"] = observed
    record["removed_metadata"] = observed
    record["metadata_free_verified"] = True
    return record


def run_request(request: dict[str, Any]) -> dict[str, Any]:
    request_id, input_manifest, _input_dir, output_dir, overwrite, codec, items = COMMON.load_work_items(request)
    records = [strip_record(item, overwrite, codec) for item in items]
    manifest = COMMON.manifest_receipt(
        STAGE,
        request_id,
        input_manifest,
        output_dir,
        codec,
        records,
        supported_metadata_categories=list(codec.metadata_categories),
    )
    manifest_path = COMMON.write_manifest(output_dir, "metadata-strip-manifest.json", manifest)
    return {
        "project_name": COMMON.PROJECT_NAME,
        "stage": STAGE,
        "request_id": request_id,
        "status": "STRIPPED",
        "manifest_path": str(manifest_path),
        "image_count": len(records),
        "stripped": sum(record["status"] == "stripped" for record in records),
        "skipped_existing": sum(record["status"] == "skipped-existing" for record in records),
        "source_bytes": manifest["source_bytes"],
        "output_bytes": manifest["output_bytes"],
    }


def main(argv: list[str] | None = None) -> int:
    try:
        request = COMMON.read_json_request(sys.argv[1:] if argv is None else argv)
        print(json.dumps(run_request(request), sort_keys=True, ensure_ascii=False))
        return 0
    except Exception as error:
        print(json.dumps(COMMON.json_error(error, STAGE), sort_keys=True, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
