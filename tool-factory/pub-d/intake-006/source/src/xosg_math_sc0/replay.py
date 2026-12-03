from __future__ import annotations

import hashlib
import json
import math
from fractions import Fraction
from typing import Any

from .types import ComputeRequest, ComputeResult, NumericMode, ResultStatus

REPLAY_VERSION = "0.2.0-candidate"
MAX_WIRE = 65536
MAX_TEXT = 4096
MAX_NODES = 2048
MAX_DEPTH = 16
MAX_BITS = 256


def request_fingerprint(request: ComputeRequest) -> str:
    if type(request) is not ComputeRequest or type(request.mode) is not NumericMode:
        raise ValueError("unsupported request or mode")
    payload = {
        "replay_version": REPLAY_VERSION,
        "protocol_version": request.protocol_version,
        "contract_version": request.contract_version,
        "operation": request.operation,
        "operands": request.operands,
        "mode": request.mode.value,
        "precision": request.precision,
        "tolerance": request.tolerance,
        "deterministic": request.deterministic,
        "allow_web": request.allow_web,
        "allow_llm": request.allow_llm,
        "metadata": request.metadata,
    }
    return _sha("request", payload)


def result_fingerprint(request: ComputeRequest, result: ComputeResult) -> str:
    if type(result) is not ComputeResult or type(result.status) is not ResultStatus:
        raise ValueError("unsupported result or status")
    payload = {
        "replay_version": REPLAY_VERSION,
        "request_fingerprint": request_fingerprint(request),
        "status": result.status.value,
        "backend": result.backend,
        "algorithm": result.algorithm,
        "verified": result.verified,
        "exact": result.exact,
        "value": result.value,
        "error_code": result.error_code,
    }
    return _sha("result", payload)


def _sha(domain: str, payload: Any) -> str:
    if domain not in ("request", "result"):
        raise ValueError("unsupported replay domain")
    data = json.dumps(_canonical(payload), separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(data) > MAX_WIRE:
        raise ValueError("replay output budget")
    return hashlib.sha256(b"TF-REPLAY-0.2.0-candidate\x00" + domain.encode("ascii") + b"\x00" + data).hexdigest()


def _canonical(value: Any) -> Any:
    """Bounded typed projection of inert built-in values, not an attestation."""
    nodes = 0
    chars = 0
    active = set()

    def text(v):
        nonlocal chars
        if type(v) is not str or len(v) > MAX_TEXT:
            raise ValueError("replay text type or length")
        chars += len(v.encode("utf-8", "strict"))
        if chars > MAX_WIRE:
            raise ValueError("replay text budget")
        return v

    def integer(v):
        if v.bit_length() > MAX_BITS:
            raise ValueError("replay integer budget")
        return str(v)

    def walk(v, depth):
        nonlocal nodes
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError("replay tree budget")
        t = type(v)
        if v is None:
            return ["null"]
        if t is bool:
            return ["bool", v]
        if t is int:
            return ["int", integer(v)]
        if t is float:
            if not math.isfinite(v):
                raise ValueError("non-finite replay value")
            return ["float", v.hex()]
        if t is Fraction:
            return ["fraction", integer(v.numerator), integer(v.denominator)]
        if t is str:
            return ["str", text(v)]
        if t not in (dict, list, tuple):
            raise ValueError("unsupported replay value type")
        if id(v) in active or len(v) > MAX_NODES:
            raise ValueError("replay cycle or width")
        active.add(id(v))
        try:
            if t is dict:
                pairs = [(text(k), walk(x, depth + 1)) for k, x in v.items()]
                return ["map", [[k, x] for k, x in sorted(pairs, key=lambda pair: pair[0])]]
            return ["list" if t is list else "tuple", [walk(x, depth + 1) for x in v]]
        finally:
            active.remove(id(v))

    return walk(value, 0)
