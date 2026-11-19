"""Codec capabilities and Pillow-backed PNG/WebP implementations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps
from PIL.PngImagePlugin import PngInfo


class CodecError(ValueError):
    pass


@dataclass(frozen=True)
class ImageCodec:
    codec_id: str
    output_extension: str
    lossless: bool
    alpha_supported: bool
    metadata_categories: tuple[str, ...]

    def frame_from_source(self, source: Path) -> Image.Image:
        with Image.open(source) as image:
            frame = ImageOps.exif_transpose(image).copy()
        if frame.mode not in ("RGB", "RGBA"):
            frame = frame.convert("RGBA" if "A" in frame.getbands() else "RGB")
        if not self.alpha_supported and frame.mode == "RGBA":
            frame = frame.convert("RGB")
        frame.info.clear()
        return frame

    def save(self, frame: Image.Image, output: Path, quality: int = 90, metadata: dict[str, str] | None = None) -> None:
        output.parent.mkdir(parents=True, exist_ok=True)
        if self.codec_id == "png":
            info = PngInfo()
            for key, value in (metadata or {}).items():
                info.add_itxt(key, value)
            frame.save(output, "PNG", pnginfo=info)
            return
        if self.codec_id == "webp":
            frame.save(output, "WEBP", quality=quality, method=6)
            return
        raise CodecError("unsupported codec")

    def inspect_metadata(self, path: Path) -> list[str]:
        with Image.open(path) as image:
            if self.codec_id == "png":
                found = []
                if image.info.get("exif"):
                    found.append("exif")
                if image.info.get("icc_profile"):
                    found.append("icc_profile")
                if getattr(image, "text", {}):
                    found.append("text")
                return found
            if self.codec_id == "webp":
                return [key for key in self.metadata_categories if image.info.get(key)]
        return []

    def verify_metadata(self, path: Path, profile: dict[str, str]) -> None:
        with Image.open(path) as image:
            if self.codec_id == "png":
                text = getattr(image, "text", {})
                for key, value in profile.items():
                    if text.get(key) != value:
                        raise CodecError("PNG metadata differs from requested profile")
                return
            if self.codec_id == "webp":
                exif = image.getexif()
                xmp = image.info.get("xmp", b"")
                if isinstance(xmp, bytes):
                    xmp = xmp.decode("utf-8", errors="replace")
                for value in profile.values():
                    if value not in xmp:
                        raise CodecError("WebP XMP differs from requested profile")
                tags = {"description": 270, "title": 270, "creator": 315, "rights": 33432, "software": 305}
                for field, tag in tags.items():
                    if field in profile and exif.get(tag) not in (profile[field], profile.get("description") or profile.get("title")):
                        raise CodecError("WebP EXIF differs from requested profile")
                return
        raise CodecError("unsupported codec")


PNG_CODEC = ImageCodec("png", ".png", True, True, ("exif", "icc_profile", "text"))
WEBP_CODEC = ImageCodec("webp", ".webp", False, True, ("exif", "xmp", "icc_profile"))
CODECS: dict[str, ImageCodec] = {"png": PNG_CODEC, "webp": WEBP_CODEC}
SOURCE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tga", ".webp"}


def get_codec(codec_id: str) -> ImageCodec:
    if not isinstance(codec_id, str) or codec_id not in CODECS:
        raise CodecError("codec must be one of: " + ", ".join(sorted(CODECS)))
    return CODECS[codec_id]


def codec_from_manifest(manifest: dict[str, Any]) -> ImageCodec:
    declared = manifest.get("codec")
    if declared is not None:
        return get_codec(declared)
    records = manifest.get("records")
    if isinstance(records, list) and records and isinstance(records[0], dict):
        output = records[0].get("output")
        if isinstance(output, str) and Path(output).suffix.lower() == ".webp":
            return WEBP_CODEC
    return PNG_CODEC
