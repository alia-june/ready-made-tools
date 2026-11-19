#!/usr/bin/env python3
"""Prepare fixed image-tool JSON requests for the staged Lattice front shape.

This is a boundary adapter, not an image processor and not a Lattice runtime.
It never imports, invokes, alters, or discovers the image-data-transformation-
tools programs.  It only carries one validated request across a documented
data-shape boundary.  The resulting ``lattice_request`` is suitable for an
explicitly supplied, locally running Lattice front implementation; this module
does not send it anywhere.
"""

from __future__ import annotations

import json
import sys
from typing import Any


ADAPTER_VERSION = "0.1.0"
ADAPTER_PROTOCOL = "LATTICE_IMAGE_DATA_ADAPTER_V0_1"
LATTICE_FRONT_PROTOCOL = "LATTICE_PYTHON_FRONT_API_CANDIDATE_V0_1"
MAX_INPUT_BYTES = 1_048_576

OPERATIONS = {
    "CONVERT": "image_codec_converter.py",
    "BATCH_CONVERT": "image_conversion_batch.py",
    "STRIP_METADATA": "image_metadata_strip.py",
    "ADD_METADATA": "image_metadata_add.py",
}


class AdapterError(Exception):
    """An input refusal with a stable machine-readable code."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AdapterError("DUPLICATE_JSON_KEY", "JSON object contains a duplicate key: " + key)
        result[key] = value
    return result


def read_json_request(stream: Any) -> dict[str, Any]:
    raw = stream.buffer.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise AdapterError("REQUEST_TOO_LARGE", "request exceeds the 1 MiB front-interface bound")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise AdapterError("NON_UTF8_REQUEST", "request must be UTF-8 JSON") from error
    try:
        value = json.loads(text, object_pairs_hook=reject_duplicate_keys)
    except AdapterError:
        raise
    except json.JSONDecodeError as error:
        raise AdapterError("INVALID_JSON", "request must be exactly one JSON object") from error
    if not isinstance(value, dict):
        raise AdapterError("INVALID_REQUEST", "request must be a JSON object")
    return value


def validate_lattice_value(value: Any, path: str = "$") -> None:
    """Enforce the documented front numeric/null profile recursively."""
    if value is None:
        raise AdapterError("NATIVE_NULL_REFUSED", path + " must use an explicit typed sentinel, not JSON null")
    if isinstance(value, float):
        raise AdapterError("FLOAT_REFUSED", path + " must use the inherited integer-only numeric profile")
    if isinstance(value, list):
        for index, item in enumerate(value):
            validate_lattice_value(item, path + "[" + str(index) + "]")
    elif isinstance(value, dict):
        for key, item in value.items():
            validate_lattice_value(item, path + "." + key)


def require_string(request: dict[str, Any], name: str) -> str:
    value = request.get(name)
    if not isinstance(value, str) or not value.strip():
        raise AdapterError("INVALID_REQUEST", name + " must be a non-empty string")
    return value


def build_lattice_request(request: dict[str, Any]) -> dict[str, Any]:
    """Map one fixed image-tool request into the documented ingress channels."""
    validate_lattice_value(request)
    protocol = require_string(request, "protocol")
    if protocol != ADAPTER_PROTOCOL:
        raise AdapterError("UNSUPPORTED_PROTOCOL", "protocol must be " + ADAPTER_PROTOCOL)
    request_id = require_string(request, "request_id")
    operation = require_string(request, "operation")
    if operation not in OPERATIONS:
        raise AdapterError("UNREGISTERED_IMAGE_OPERATION", "operation is not in the finite adapter registry")
    image_request = request.get("image_request")
    if not isinstance(image_request, dict):
        raise AdapterError("INVALID_IMAGE_REQUEST", "image_request must be a JSON object")
    if not image_request:
        raise AdapterError("INVALID_IMAGE_REQUEST", "image_request must not be empty")
    validate_lattice_value(image_request, "$.image_request")

    return {
        "protocol": LATTICE_FRONT_PROTOCOL,
        "request_id": request_id,
        "inputs": {
            "generic": {
                "kind": "record",
                "adapter": "lattice-image-data-adapter",
                "adapter_version": ADAPTER_VERSION,
                "image_operation": operation,
                "image_tool": OPERATIONS[operation],
            },
            "data": {"image_request": image_request},
            "meta": {
                "mode": "contract-only",
                "source_protocol": ADAPTER_PROTOCOL,
                "source_project": "image-data-transformation-tools",
            },
            "other": {"$sentinel": "SENTINEL_UNRECORDED"},
        },
    }


def adapt(request: dict[str, Any]) -> dict[str, Any]:
    lattice_request = build_lattice_request(request)
    return {
        "adapter_protocol": ADAPTER_PROTOCOL,
        "adapter_version": ADAPTER_VERSION,
        "request_id": lattice_request["request_id"],
        "status": "PREPARED_CONTRACT_ONLY",
        "network_actions": 0,
        "image_tool_invocations": 0,
        "lattice_runtime": {
            "status": "UNAVAILABLE",
            "code": "LATTICE_RUNTIME_UNAVAILABLE",
            "detail": "No Lattice implementation, endpoint, or registered image operation is supplied by this adapter.",
        },
        "lattice_request": lattice_request,
    }


def error_receipt(error: Exception) -> dict[str, Any]:
    return {
        "adapter_protocol": ADAPTER_PROTOCOL,
        "adapter_version": ADAPTER_VERSION,
        "status": "REFUSED",
        "code": getattr(error, "code", "ADAPTER_ERROR"),
        "detail": getattr(error, "detail", str(error)),
    }


def main() -> int:
    try:
        print(json.dumps(adapt(read_json_request(sys.stdin)), ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as error:
        print(json.dumps(error_receipt(error), ensure_ascii=False, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
