#!/usr/bin/env python3
"""Create a non-destructive, codec-selected image derivative tree.

PNG is the deliberately conservative default: it is lossless, broadly
supported, and preserves an alpha channel. WebP remains available only when
the caller explicitly selects it. This module creates derivative manifests;
it never uploads or otherwise transfers files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from PIL import Image

from image_codecs import SOURCE_EXTENSIONS, CodecError, ImageCodec, get_codec


MARKDOWN_LINK_PATTERN = re.compile(r"(\]\()([^)]+)(\))")
CONVERTER_VERSION = "2.0.0"


@dataclass
class ImageRecord:
    source: str
    output: str
    status: str
    source_bytes: int
    output_bytes: int
    width: int
    height: int
    source_sha256: str
    output_sha256: str


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a codec-selected derivative tree for an image directory.")
    parser.add_argument("input_dir", type=Path, nargs="?", help="Directory containing source files")
    parser.add_argument("output_dir", type=Path, nargs="?", help="Empty or existing derivative directory")
    parser.add_argument("--codec", default="png", choices=("png", "webp"), help="Output codec. Default: png")
    parser.add_argument("--quality", type=int, default=90, choices=range(1, 101), metavar="1-100", help="WebP quality when --codec webp is selected. Default: 90")
    parser.add_argument("--overwrite", action="store_true", help="Recreate existing outputs instead of validating and skipping them")
    parser.add_argument("--json", action="store_true", help="Read one conversion request JSON object from standard input and emit one JSON receipt")
    arguments = parser.parse_args(argv)
    if arguments.json:
        if arguments.input_dir is not None or arguments.output_dir is not None:
            parser.error("--json does not accept positional directories; provide input_dir and output_dir in JSON")
    elif arguments.input_dir is None or arguments.output_dir is None:
        parser.error("input_dir and output_dir are required unless --json is used")
    return arguments


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_directories(input_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    input_path = input_dir.resolve()
    output_path = output_dir.resolve()
    if not input_path.is_dir() or input_path.is_symlink():
        raise ValueError(f"Input directory must be a regular directory: {input_path}")
    if input_path == output_path:
        raise ValueError("Input and output directories must be different.")
    if output_path.is_relative_to(input_path):
        raise ValueError("The output directory cannot be inside the input directory.")
    return input_path, output_path


def output_relative_path(source_relative: Path, codec: ImageCodec) -> Path:
    return source_relative.with_suffix(codec.output_extension) if source_relative.suffix.lower() in SOURCE_EXTENSIONS else source_relative


def discover_files(input_dir: Path) -> list[Path]:
    return sorted((path for path in input_dir.rglob("*") if path.is_file() and not path.is_symlink()), key=lambda path: path.relative_to(input_dir).as_posix().casefold())


def validate_no_collisions(input_dir: Path, files: list[Path], codec: ImageCodec) -> None:
    seen: dict[Path, Path] = {}
    for source in files:
        relative = source.relative_to(input_dir)
        output = output_relative_path(relative, codec)
        existing = seen.get(output)
        if existing is not None:
            raise ValueError("Two files map to the same output: " + f"{existing.relative_to(input_dir)} and {relative}")
        seen[output] = source


def image_details(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        return image.size


def create_or_validate_derivative(source: Path, output: Path, codec: ImageCodec, quality: int, overwrite: bool) -> ImageRecord:
    source_hash = sha256(source)
    width, height = image_details(source)
    if output.exists() and not overwrite:
        if output.is_symlink():
            raise ValueError("Existing output must not be a symlink: " + str(output))
        output_width, output_height = image_details(output)
        if (output_width, output_height) != (width, height):
            raise ValueError(f"Existing output dimensions differ from source: {output}")
        return ImageRecord(str(source), str(output), "skipped-existing", source.stat().st_size, output.stat().st_size, width, height, source_hash, sha256(output))
    frame = codec.frame_from_source(source)
    codec.save(frame, output, quality=quality)
    output_width, output_height = image_details(output)
    if (output_width, output_height) != (width, height):
        raise ValueError(f"Output dimensions changed during conversion: {output}")
    return ImageRecord(str(source), str(output), "converted", source.stat().st_size, output.stat().st_size, width, height, source_hash, sha256(output))


def copy_non_images(input_dir: Path, output_dir: Path, files: list[Path]) -> list[Path]:
    markdown_files: list[Path] = []
    for source in files:
        relative = source.relative_to(input_dir)
        if source.suffix.lower() in SOURCE_EXTENSIONS:
            continue
        output = output_dir / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, output)
        if output.suffix.lower() == ".md":
            markdown_files.append(output)
    return markdown_files


def rewrite_markdown_links(markdown_files: list[Path], input_dir: Path, output_dir: Path, codec: ImageCodec) -> None:
    for markdown_file in markdown_files:
        source_directory = markdown_file.relative_to(output_dir).parent
        text = markdown_file.read_text(encoding="utf-8")
        def replace_link(match: re.Match[str]) -> str:
            original_link = match.group(2)
            if "://" in original_link or original_link.startswith("#"):
                return match.group(0)
            path_part, separator, fragment_part = original_link.partition("#")
            try:
                source_target = (input_dir / source_directory / unquote(path_part)).resolve().relative_to(input_dir)
            except ValueError:
                return match.group(0)
            if source_target.suffix.lower() not in SOURCE_EXTENSIONS:
                return match.group(0)
            converted = output_relative_path(source_target, codec)
            relative_target = Path(os.path.relpath(output_dir / converted, markdown_file.parent)).as_posix()
            if not relative_target.startswith("."):
                relative_target = "./" + relative_target
            return f"{match.group(1)}{quote(relative_target, safe='/%#?&=:+-_.~')}{separator}{fragment_part}{match.group(3)}"
        markdown_file.write_text(MARKDOWN_LINK_PATTERN.sub(replace_link, text), encoding="utf-8")


def convert_directory(input_dir: Path, output_dir: Path, *, codec: str = "png", quality: int = 90, overwrite: bool = False) -> dict[str, Any]:
    """Create or validate one codec-selected derivative tree and return its manifest."""
    if isinstance(quality, bool) or not isinstance(quality, int) or not 1 <= quality <= 100:
        raise ValueError("quality must be an integer from 1 through 100")
    if not isinstance(overwrite, bool):
        raise ValueError("overwrite must be true or false")
    output_codec = get_codec(codec)
    input_path, output_path = validate_directories(input_dir, output_dir)
    files = discover_files(input_path)
    validate_no_collisions(input_path, files, output_codec)
    output_path.mkdir(parents=True, exist_ok=True)
    records = [create_or_validate_derivative(source, output_path / output_relative_path(source.relative_to(input_path), output_codec), output_codec, quality, overwrite) for source in files if source.suffix.lower() in SOURCE_EXTENSIONS]
    markdown_files = copy_non_images(input_path, output_path, files)
    rewrite_markdown_links(markdown_files, input_path, output_path, output_codec)
    manifest = {"schema_version": "2.0", "stage": "conversion", "codec": output_codec.codec_id, "input_dir": str(input_path), "output_dir": str(output_path), "quality": quality, "image_count": len(records), "source_bytes": sum(record.source_bytes for record in records), "output_bytes": sum(record.output_bytes for record in records), "records": [asdict(record) for record in records]}
    (output_path / "conversion-manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def conversion_receipt(manifest: dict[str, Any], request_id: str = "") -> dict[str, Any]:
    records = manifest["records"]
    return {"converter_version": CONVERTER_VERSION, "request_id": request_id, "status": "CONVERTED", "codec": manifest["codec"], "manifest_path": str(Path(manifest["output_dir"]) / "conversion-manifest.json"), "image_count": manifest["image_count"], "converted": sum(record["status"] == "converted" for record in records), "skipped_existing": sum(record["status"] == "skipped-existing" for record in records), "source_bytes": manifest["source_bytes"], "output_bytes": manifest["output_bytes"]}


def read_json_request() -> dict[str, Any]:
    try:
        value = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("standard input must contain one UTF-8 JSON object") from error
    if not isinstance(value, dict):
        raise ValueError("conversion request must be a JSON object")
    return value


def conversion_request_value(request: dict[str, Any], name: str) -> str:
    value = request.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " must be a non-empty string")
    return value


def json_main() -> int:
    try:
        request = read_json_request()
        request_id = request.get("request_id", "")
        if not isinstance(request_id, str):
            raise ValueError("request_id must be a string")
        manifest = convert_directory(Path(conversion_request_value(request, "input_dir")), Path(conversion_request_value(request, "output_dir")), codec=request.get("codec", "png"), quality=request.get("quality", 90), overwrite=request.get("overwrite", False))
        print(json.dumps(conversion_receipt(manifest, request_id), sort_keys=True, ensure_ascii=False))
        return 0
    except (OSError, ValueError, CodecError, Image.UnidentifiedImageError) as error:
        print(json.dumps({"converter_version": CONVERTER_VERSION, "status": "REFUSED", "code": "CONVERSION_REFUSED", "detail": str(error)}, sort_keys=True, ensure_ascii=False))
        return 2


def legacy_main(arguments: argparse.Namespace) -> int:
    try:
        manifest = convert_directory(arguments.input_dir, arguments.output_dir, codec=arguments.codec, quality=arguments.quality, overwrite=arguments.overwrite)
        print(f"Processed {manifest['image_count']} {manifest['codec'].upper()} derivatives. {manifest['source_bytes']} bytes -> {manifest['output_bytes']} bytes.")
        return 0
    except (OSError, ValueError, CodecError, Image.UnidentifiedImageError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    arguments = parse_arguments(argv)
    return json_main() if arguments.json else legacy_main(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
