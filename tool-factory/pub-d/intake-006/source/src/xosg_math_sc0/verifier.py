from __future__ import annotations

import math
from fractions import Fraction
from numbers import Number

from .types import ComputeRequest, ComputeResult, NumericMode, ResultStatus
from .backends.cpu import CPUBackend
from .interval import validate_wire
from .linalg import residual_inf_norm, inverse_residual_inf_norm


class Verifier:
    def __init__(self):
        self.reference = CPUBackend()

    def verify(self, request: ComputeRequest, result: ComputeResult) -> ComputeResult:
        # Prior verification is not evidence for the current subject.
        result.verified = False
        result.metadata.pop("verification_residual_inf", None)
        result.metadata.pop("verification_threshold", None)
        if result.status in {ResultStatus.WEB_SOURCED, ResultStatus.LLM_INFERRED, ResultStatus.FAILED}:
            return result
        if result.status not in {ResultStatus.COMPUTED, ResultStatus.VERIFIED, ResultStatus.UNVERIFIED}:
            result.status = ResultStatus.UNVERIFIED
            result.trace.append("verification: nonlocal or unknown status excluded")
            return result
        result.status = ResultStatus.UNVERIFIED
        try:
            # Proposal-only proof profile: bounded values and explicit operations.
            # A backend or exact flag alone is not a proof.
            if request.mode == NumericMode.INTERVAL:
                if result.backend != "interval" or result.exact:
                    raise ValueError("interval provenance mismatch")
                ok = _interval_add_check(request, result.value)
                method = "rational interval addition enclosure"
            elif request.mode == NumericMode.EXACT:
                if not result.exact or result.backend == "interval":
                    raise ValueError("exact provenance mismatch")
                ok = _exact_operation_check(request, result.value)
                method = "bounded exact operation identity"
            elif request.mode == NumericMode.FLOAT64:
                if result.exact or result.backend == "interval":
                    raise ValueError("float64 provenance mismatch")
                if request.operation in {"solve", "inverse"}:
                    # Existing D03 residual convention remains diagnostic/tolerance-based.
                    ok, residual, threshold = _float_matrix_check(request, result.value)
                    result.metadata["verification_residual_inf"] = residual
                    result.metadata["verification_threshold"] = threshold
                    method = "bounded float64 matrix residual"
                else:
                    ok = _scalar_operation_check(request, result.value, floats=True)
                    method = "bounded binary rational operation identity"
            else:
                raise ValueError("unsupported verification numeric mode")
            result.verified = bool(ok)
            result.status = ResultStatus.VERIFIED if ok else ResultStatus.UNVERIFIED
            result.trace.append(f"verification: {method}: {'accepted' if ok else 'mismatch'}")
        except Exception as exc:
            result.verified = False
            result.status = ResultStatus.UNVERIFIED
            result.metadata.pop("verification_residual_inf", None)
            result.metadata.pop("verification_threshold", None)
            result.trace.append(f"verification: operation check rejected: {type(exc).__name__}")
        return result


# Experimental verification limits, not production resource limits.
_PROOF_DIM = 8
_PROOF_BITS = 256
_PROOF_TEXT = 80


def _proof_scalar(value, *, floats=False, wire=False):
    if type(value) is int:
        if value.bit_length() > _PROOF_BITS:
            raise ValueError("scalar budget")
        q = Fraction(value)
    elif type(value) is Fraction:
        q = value
    elif floats and type(value) is float and math.isfinite(value):
        q = Fraction.from_float(value)
    elif wire and type(value) is str and len(value) <= _PROOF_TEXT:
        # Restricted decimal/fraction syntax; no exponent expansion.
        text = value[1:] if value[:1] in {"+", "-"} else value
        sep = "/" if "/" in text else "." if "." in text else None
        parts = text.split(sep) if sep else [text]
        if len(parts) != (2 if sep else 1) or not all(p and all("0" <= c <= "9" for c in p) for p in parts):
            raise ValueError("endpoint text syntax")
        q = Fraction(value)
    elif wire and type(value) is dict and set(value) == {"$type", "numerator", "denominator"} and value["$type"] == "fraction":
        n, d = value["numerator"], value["denominator"]
        if type(n) is not int or type(d) is not int or d <= 0 or max(n.bit_length(), d.bit_length()) > _PROOF_BITS:
            raise ValueError("fraction wire type or budget")
        q = Fraction(n, d)
    else:
        raise TypeError("unsupported proof scalar")
    if max(q.numerator.bit_length(), q.denominator.bit_length()) > _PROOF_BITS:
        raise ValueError("scalar budget")
    return q


def _proof_shape(value, *, floats=False, depth=0):
    if type(value) not in (list, tuple):
        return (), _proof_scalar(value, floats=floats)
    if depth >= 2 or not 1 <= len(value) <= _PROOF_DIM:
        raise ValueError("proof shape budget or empty")
    children = [_proof_shape(x, floats=floats, depth=depth+1) for x in value]
    if any(s != children[0][0] for s, _ in children):
        raise ValueError("ragged proof shape")
    return (len(value),) + children[0][0], [x for _, x in children]


def _nonsingular(matrix):
    a = [row[:] for row in matrix]
    for i in range(len(a)):
        pivot = next((j for j in range(i, len(a)) if a[j][i]), None)
        if pivot is None:
            return False
        a[i], a[pivot] = a[pivot], a[i]
        for j in range(i+1, len(a)):
            factor = a[j][i] / a[i][i]
            for k in range(i, len(a)):
                a[j][k] -= factor * a[i][k]
    return True


def _scalar_operation_check(request, value, *, floats=False):
    if len(request.operands) != 2 or request.operation not in {"add", "sub", "mul", "div"}:
        raise ValueError("unsupported scalar proof operation")
    a, b = (_proof_scalar(x, floats=floats) for x in request.operands)
    v = _proof_scalar(value, floats=floats)
    op = request.operation
    expected = a+b if op == "add" else a-b if op == "sub" else a*b if op == "mul" else a/b
    return v == expected


def _matrix_subject(request, value, *, floats=False):
    op = request.operation
    if len(request.operands) != (2 if op == "solve" else 1):
        raise ValueError("matrix arity")
    sa, a = _proof_shape(request.operands[0], floats=floats)
    sx, x = _proof_shape(value, floats=floats)
    if len(sa) != 2 or sa[0] != sa[1] or not _nonsingular(a):
        raise ValueError("square nonsingular coefficient matrix required")
    if op == "inverse":
        if sx != sa:
            raise ValueError("inverse shape")
        b = [[Fraction(int(i==j)) for j in range(sa[0])] for i in range(sa[0])]
    else:
        sb, b = _proof_shape(request.operands[1], floats=floats)
        if sx != sb or len(sx) not in (1,2) or sx[0] != sa[1]:
            raise ValueError("solve shape")
    return a, x, b


def _exact_operation_check(request, value):
    if request.operation in {"solve", "inverse"}:
        a, x, b = _matrix_subject(request, value)
        return _exact_solve_check(a, x, b)
    return _scalar_operation_check(request, value)


def _interval_pair(value, *, require_wire=False):
    if type(value) is dict and value.get("$type") == "interval":
        if set(value) != {"$type", "lo", "hi"}:
            raise ValueError("interval wire fields")
        lo, hi = (_proof_scalar(value[k], floats=True, wire=True) for k in ("lo", "hi"))
        if lo > hi:
            raise ValueError("reversed interval")
        return lo, hi
    if require_wire:
        raise ValueError("scalar interval result wire required")
    q = _proof_scalar(value, floats=True, wire=True)
    return q, q


def _interval_add_check(request, value):
    if request.operation != "add" or len(request.operands) != 2:
        raise ValueError("unsupported interval proof operation")
    a, b = map(_interval_pair, request.operands)
    lo, hi = _interval_pair(value, require_wire=True)
    return lo <= a[0] + b[0] and hi >= a[1] + b[1]


def _float_matrix_check(request, value):
    a, x, b = _matrix_subject(request, value, floats=True)
    tol = request.tolerance
    if type(tol) not in (int,float) or not math.isfinite(tol) or not 0 <= tol <= 1:
        raise ValueError("invalid tolerance")
    if request.operation == "solve":
        residual = residual_inf_norm(a, x, b)
        scale = _solve_scale(a, x, b)
    else:
        residual = inverse_residual_inf_norm(a, x)
        scale = _matrix_inf_norm(a) * _matrix_inf_norm(x)
    threshold = max(tol, 1e-12) * max(1.0, scale) * 10.0
    if not all(math.isfinite(v) for v in (scale, residual, threshold)):
        raise ValueError("nonfinite residual or threshold")
    return residual <= threshold, residual, threshold


def _finite_or_structured(value):
    if isinstance(value, Fraction):
        return True
    if isinstance(value, Number):
        try:
            return math.isfinite(float(value))
        except Exception:
            return True
    if isinstance(value, (list, tuple)):
        return all(_finite_or_structured(x) for x in value)
    return value is not None


def _close(a, b, tol):
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    try:
        af, bf = float(a), float(b)
        return math.isclose(af, bf, rel_tol=tol, abs_tol=tol)
    except Exception:
        return a == b


def _reference_request(request: ComputeRequest) -> ComputeRequest:
    def convert(value):
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                return value
        if isinstance(value, list):
            return [convert(x) for x in value]
        if isinstance(value, tuple):
            return tuple(convert(x) for x in value)
        return value

    return ComputeRequest(
        operation=request.operation,
        operands=tuple(convert(x) for x in request.operands),
        mode=NumericMode.FLOAT64,
        precision=request.precision,
        tolerance=max(request.tolerance, 1e-12),
        deterministic=request.deterministic,
        allow_web=False,
        allow_llm=False,
        metadata=request.metadata,
    )


def _matrix_inf_norm(matrix):
    return max((sum(abs(float(x)) for x in row) for row in matrix), default=0.0)

def _vector_inf_norm(vector):
    if vector and isinstance(vector[0], (list, tuple)):
        return max((sum(abs(float(x)) for x in row) for row in vector), default=0.0)
    return max((abs(float(x)) for x in vector), default=0.0)

def _solve_scale(matrix, solution, rhs):
    return _matrix_inf_norm(matrix) * _vector_inf_norm(solution) + _vector_inf_norm(rhs)


def _as_fraction_exact(value):
    if isinstance(value, Fraction): return value
    if isinstance(value, int) and not isinstance(value, bool): return Fraction(value, 1)
    if isinstance(value, str): return Fraction(value)
    return Fraction(value)

def _exact_solve_check(matrix, solution, rhs):
    from .linalg import matmul
    if rhs and isinstance(rhs[0], (list, tuple)):
        product = matmul(matrix, solution, _as_fraction_exact)
        target = [[_as_fraction_exact(x) for x in row] for row in rhs]
        return product == target
    target = [_as_fraction_exact(x) for x in rhs]
    product = []
    for row in matrix:
        product.append(sum((_as_fraction_exact(a) * _as_fraction_exact(x) for a, x in zip(row, solution, strict=True)), Fraction(0)))
    return product == target

def _exact_inverse_check(matrix, inv):
    from .linalg import matmul
    product = matmul(matrix, inv, _as_fraction_exact)
    n = len(matrix)
    identity = [[Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    return product == identity
