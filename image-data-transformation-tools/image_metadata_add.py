#!/usr/bin/env python3
"""Add a constrained, verified metadata profile to codec-tagged derivatives."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any
from xml.sax.saxutils import escape

from PIL import Image


STAGE = "add"
ALLOWED_FIELDS = ("title", "description", "creator", "rights", "software")


def load_common() -> Any:
    path = Path(__file__).resolve().parent / "image_metadata_common.py"
    spec = importlib.util.spec_from_file_location("image_metadata_common_add", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load image metadata helpers")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


COMMON = load_common()


def profile_from_request(request: dict[str, Any]) -> dict[str, str]:
    raw = request.get("metadata")
    if not isinstance(raw, dict) or not raw:
        raise COMMON.MetadataError("INVALID_METADATA", "metadata must be a non-empty object")
    unexpected = set(raw) - set(ALLOWED_FIELDS)
    if unexpected:
        raise COMMON.MetadataError("UNSUPPORTED_METADATA", "metadata contains an unsupported field")
    profile: dict[str, str] = {}
    for field in ALLOWED_FIELDS:
        if field not in raw:
            continue
        value = raw[field]
        if not isinstance(value, str) or not value.strip() or "\x00" in value or len(value) > 4096:
            raise COMMON.MetadataError("INVALID_METADATA", field + " must be a non-empty string of at most 4096 characters")
        profile[field] = value
    if not profile:
        raise COMMON.MetadataError("INVALID_METADATA", "metadata must contain at least one supported field")
    return profile


def xmp_text_element(namespace: str, name: str, value: str | None) -> str:
    return "" if value is None else "<" + namespace + ":" + name + ">" + escape(value) + "</" + namespace + ":" + name + ">"


def build_xmp(profile: dict[str, str]) -> bytes:
    title = profile.get("title")
    description = profile.get("description")
    creator = profile.get("creator")
    rights = profile.get("rights")
    software = profile.get("software")
    content = []
    if title is not None:
        content.append("<dc:title><rdf:Alt><rdf:li xml:lang=\"x-default\">" + escape(title) + "</rdf:li></rdf:Alt></dc:title>")
    if description is not None:
        content.append("<dc:description><rdf:Alt><rdf:li xml:lang=\"x-default\">" + escape(description) + "</rdf:li></rdf:Alt></dc:description>")
    if creator is not None:
        content.append("<dc:creator><rdf:Seq><rdf:li>" + escape(creator) + "</rdf:li></rdf:Seq></dc:creator>")
    if rights is not None:
        content.append(xmp_text_element("dc", "rights", rights))
    if software is not None:
        content.append(xmp_text_element("xmp", "CreatorTool", software))
    text = (
        "<?xpacket begin=\"\ufeff\" id=\"W5M0MpCehiHzreSzNTczkc9d\"?>"
        "<x:xmpmeta xmlns:x=\"adobe:ns:meta/\">"
        "<rdf:RDF xmlns:rdf=\"http://www.w3.org/1999/02/22-rdf-syntax-ns#\">"
        "<rdf:Description rdf:about=\"\" xmlns:dc=\"http://purl.org/dc/elements/1.1/\" "
        "xmlns:xmp=\"http://ns.adobe.com/xap/1.0/\">"
        + "".join(content)
        + "</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end=\"w\"?>"
    )
    return text.encode("utf-8")


def build_exif(profile: dict[str, str]) -> bytes:
    exif = Image.Exif()
    description = profile.get("description") or profile.get("title")
    if description is not None:
        exif[270] = description
    if "creator" in profile:
        exif[315] = profile["creator"]
    if "rights" in profile:
        exif[33432] = profile["rights"]
    if "software" in profile:
        exif[305] = profile["software"]
    return exif.tobytes()


def verify_webp_metadata(output: Path, profile: dict[str, str], expected_xmp: bytes) -> None:
    with Image.open(output) as image:
        stored_xmp = image.info.get("xmp", b"")
        if isinstance(stored_xmp, str):
            stored_xmp = stored_xmp.encode("utf-8")
        if stored_xmp != expected_xmp:
            raise COMMON.MetadataError("METADATA_VERIFY_FAILED", "XMP bytes differ from the requested profile")
        exif = image.getexif()
    expected_exif = {}
    description = profile.get("description") or profile.get("title")
    if description is not None:
        expected_exif[270] = description
    if "creator" in profile:
        expected_exif[315] = profile["creator"]
    if "rights" in profile:
        expected_exif[33432] = profile["rights"]
    if "software" in profile:
        expected_exif[305] = profile["software"]
    for tag, expected in expected_exif.items():
        if exif.get(tag) != expected:
            raise COMMON.MetadataError("METADATA_VERIFY_FAILED", "EXIF field differs from the requested profile")


def verify_png_metadata(output: Path, profile: dict[str, str]) -> None:
    with Image.open(output) as image:
        text = getattr(image, "text", {})
    for field, expected in profile.items():
        if text.get(field) != expected:
            raise COMMON.MetadataError("METADATA_VERIFY_FAILED", "PNG text field differs from the requested profile")


def add_record(item: dict[str, Any], overwrite: bool, codec: Any, profile: dict[str, str], exif: bytes, xmp: bytes) -> dict[str, Any]:
    source = item["source"]
    output = item["output"]
    source_pixels, width, height = COMMON.pixel_sha256(source)
    if output.exists() and not overwrite:
        if output.is_symlink():
            raise COMMON.MetadataError("INVALID_OUTPUT", "existing output must not be a symlink")
        if codec.codec_id == "png":
            verify_png_metadata(output, profile)
        else:
            verify_webp_metadata(output, profile, xmp)
        record = COMMON.base_record(source, output, "skipped-existing", source_pixels, width, height)
    else:
        frame = COMMON.open_frame(source, codec)
        if codec.codec_id == "png":
            COMMON.save_png_profile(frame, output, profile)
            verify_png_metadata(output, profile)
        elif codec.codec_id == "webp":
            output.parent.mkdir(parents=True, exist_ok=True)
            frame.save(output, "WEBP", lossless=True, method=6, exact=True, exif=exif, xmp=xmp)
            verify_webp_metadata(output, profile, xmp)
        else:
            raise COMMON.MetadataError("UNSUPPORTED_CODEC", codec.codec_id)
        record = COMMON.base_record(source, output, "added", source_pixels, width, height)
    record["metadata_profile"] = profile
    record["xmp_sha256"] = hashlib.sha256(xmp).hexdigest()
    record["metadata_round_trip_verified"] = True
    return record


def run_request(request: dict[str, Any]) -> dict[str, Any]:
    profile = profile_from_request(request)
    request_id, input_manifest, _input_dir, output_dir, overwrite, codec, items = COMMON.load_work_items(request)
    exif = build_exif(profile)
    xmp = build_xmp(profile)
    records = [add_record(item, overwrite, codec, profile, exif, xmp) for item in items]
    manifest = COMMON.manifest_receipt(
        STAGE,
        request_id,
        input_manifest,
        output_dir,
        codec,
        records,
        metadata_profile=profile,
        xmp_sha256=hashlib.sha256(xmp).hexdigest(),
    )
    manifest_path = COMMON.write_manifest(output_dir, "metadata-add-manifest.json", manifest)
    return {
        "project_name": COMMON.PROJECT_NAME,
        "stage": STAGE,
        "request_id": request_id,
        "status": "ADDED",
        "manifest_path": str(manifest_path),
        "image_count": len(records),
        "added": sum(record["status"] == "added" for record in records),
        "skipped_existing": sum(record["status"] == "skipped-existing" for record in records),
        "source_bytes": manifest["source_bytes"],
        "output_bytes": manifest["output_bytes"],
        "metadata_profile": profile,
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
