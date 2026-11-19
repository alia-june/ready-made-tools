"""Shared manifest, codec, and integrity helpers for external metadata stages."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from image_codecs import CodecError, ImageCodec, codec_from_manifest


PROJECT_NAME = "image-data-transformation-tools"
METADATA_SCHEMA_VERSION = "2.0"


class MetadataError(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pixel_sha256(path: Path) -> tuple[str, int, int]:
    with Image.open(path) as image:
        pixels = image.convert("RGBA")
        return hashlib.sha256(pixels.tobytes()).hexdigest(), image.width, image.height


def metadata_categories(path: Path, codec: ImageCodec | None = None) -> list[str]:
    if codec is None:
        with Image.open(path) as image:
            codec = codec_from_manifest({"codec": image.format.lower()})
    return codec.inspect_metadata(path)


def open_frame(path: Path, codec: ImageCodec) -> Image.Image:
    with Image.open(path) as image:
        if image.format != codec.codec_id.upper():
            raise MetadataError("UNSUPPORTED_IMAGE", f"manifest declares {codec.codec_id}, but file format is {image.format}")
        frame = image.copy()
    if frame.mode not in ("RGB", "RGBA"):
        frame = frame.convert("RGBA" if "A" in frame.getbands() else "RGB")
    frame.info.clear()
    return frame


def save_without_metadata(frame: Image.Image, output: Path, codec: ImageCodec) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if codec.codec_id == "png":
        frame.save(output, "PNG", pnginfo=PngInfo())
        return
    if codec.codec_id == "webp":
        frame.save(output, "WEBP", lossless=True, method=6, exact=True)
        return
    raise MetadataError("UNSUPPORTED_CODEC", codec.codec_id)


def save_png_profile(frame: Image.Image, output: Path, profile: dict[str, str]) -> None:
    info = PngInfo()
    for key, value in profile.items():
        info.add_itxt(key, value)
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.save(output, "PNG", pnginfo=info)


def read_json_request(argv: list[str]) -> dict[str, Any]:
    if len(argv) > 1:
        raise MetadataError("INVALID_ARGUMENTS", "provide one request JSON file or pipe one JSON request to standard input")
    try:
        if argv:
            path = Path(argv[0])
            if not path.is_file() or path.is_symlink():
                raise MetadataError("INVALID_REQUEST", "request file must be a regular, non-symlinked file")
            value = json.loads(path.read_text(encoding="utf-8"))
        else:
            value = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise MetadataError("INVALID_REQUEST", "request must be one UTF-8 JSON object") from error
    if not isinstance(value, dict):
        raise MetadataError("INVALID_REQUEST", "request must be a JSON object")
    return value


def require_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MetadataError("INVALID_REQUEST", field + " must be a non-empty string")
    return value


def require_boolean(value: Any, field: str, default: bool = False) -> bool:
    if value is None:
        return default
    if not isinstance(value, bool):
        raise MetadataError("INVALID_REQUEST", field + " must be true or false")
    return value


def load_work_items(request: dict[str, Any]) -> tuple[str, Path, Path, Path, bool, ImageCodec, list[dict[str, Any]]]:
    request_id = request.get("request_id", "")
    if not isinstance(request_id, str):
        raise MetadataError("INVALID_REQUEST", "request_id must be a string")
    manifest_path = Path(require_string(request.get("input_manifest"), "input_manifest"))
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise MetadataError("INVALID_MANIFEST", "input_manifest must be a regular, non-symlinked file")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise MetadataError("INVALID_MANIFEST", "input_manifest is not valid UTF-8 JSON") from error
    if not isinstance(manifest, dict):
        raise MetadataError("INVALID_MANIFEST", "input_manifest must contain an object")
    try:
        codec = codec_from_manifest(manifest)
    except CodecError as error:
        raise MetadataError("UNSUPPORTED_CODEC", str(error)) from error
    input_dir = Path(require_string(manifest.get("output_dir"), "manifest.output_dir")).resolve()
    output_dir = Path(require_string(request.get("output_dir"), "output_dir")).resolve()
    if not input_dir.is_dir() or input_dir.is_symlink():
        raise MetadataError("INVALID_MANIFEST", "manifest.output_dir must be a regular directory")
    if input_dir == output_dir or output_dir.is_relative_to(input_dir):
        raise MetadataError("INVALID_OUTPUT_DIRECTORY", "output_dir must differ from and not be inside manifest.output_dir")
    overwrite = require_boolean(request.get("overwrite"), "overwrite")
    records = manifest.get("records")
    if not isinstance(records, list) or not records:
        raise MetadataError("INVALID_MANIFEST", "manifest.records must be a non-empty array")
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise MetadataError("INVALID_MANIFEST", "manifest.records entry must be an object")
        source = Path(require_string(record.get("output"), f"manifest.records[{index}].output")).resolve()
        expected_hash = require_string(record.get("output_sha256"), f"manifest.records[{index}].output_sha256")
        if not source.is_file() or source.is_symlink():
            raise MetadataError("INVALID_SOURCE", "manifest output must be a regular, non-symlinked file")
        try:
            relative = source.relative_to(input_dir).as_posix()
        except ValueError as error:
            raise MetadataError("INVALID_MANIFEST", "manifest output lies outside manifest.output_dir") from error
        if not relative or relative in seen:
            raise MetadataError("INVALID_MANIFEST", "manifest output paths must be unique")
        if source.suffix.lower() != codec.output_extension:
            raise MetadataError("UNSUPPORTED_IMAGE", "manifest output extension does not match its codec")
        if sha256(source) != expected_hash:
            raise MetadataError("SOURCE_HASH_MISMATCH", "manifest output hash differs from the current source")
        seen.add(relative)
        items.append({"source": source, "output": output_dir / relative, "relative": relative})
    return request_id, manifest_path.resolve(), input_dir, output_dir, overwrite, codec, items


def base_record(source: Path, output: Path, status: str, source_pixels: str, width: int, height: int) -> dict[str, Any]:
    output_pixels, output_width, output_height = pixel_sha256(output)
    if (output_width, output_height) != (width, height) or output_pixels != source_pixels:
        raise MetadataError("PIXEL_VERIFY_FAILED", "output dimensions or decoded pixels differ from source")
    return {"source": str(source), "output": str(output), "status": status, "source_bytes": source.stat().st_size, "output_bytes": output.stat().st_size, "width": width, "height": height, "source_sha256": sha256(source), "output_sha256": sha256(output), "source_pixel_sha256": source_pixels, "output_pixel_sha256": output_pixels, "pixel_verified": True}


def manifest_receipt(stage: str, request_id: str, input_manifest: Path, output_dir: Path, codec: ImageCodec, records: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    manifest = {"schema_version": METADATA_SCHEMA_VERSION, "project_name": PROJECT_NAME, "stage": stage, "request_id": request_id, "input_manifest": str(input_manifest), "codec": codec.codec_id, "output_dir": str(output_dir), "image_count": len(records), "source_bytes": sum(record["source_bytes"] for record in records), "output_bytes": sum(record["output_bytes"] for record in records), "records": records}
    manifest.update(extra)
    return manifest


def write_manifest(output_dir: Path, filename: str, manifest: dict[str, Any]) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / filename
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def json_error(error: Exception, stage: str) -> dict[str, Any]:
    return {"project_name": PROJECT_NAME, "stage": stage, "status": "REFUSED", "code": getattr(error, "code", "METADATA_ERROR"), "detail": getattr(error, "detail", str(error))}
