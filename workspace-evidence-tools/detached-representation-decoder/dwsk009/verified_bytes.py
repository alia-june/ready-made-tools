"""Research-only bounded assembly of already acquired immutable byte chunks.
No source discovery, I/O, parser invocation, or authority issuance.
"""
import hashlib
import hmac

MAX_BYTES = 8 * 1024 * 1024
MAX_CHUNKS = 1024
MAX_CHUNK_BYTES = 64 * 1024


class CaptureRejected(ValueError):
    pass


def verify_chunks(chunks, *, expected_size, expected_sha256, byte_limit=MAX_BYTES):
    """Return immutable bytes only after length and digest agreement.

    Input is a finite exact tuple of exact bytes, already held by the caller.
    Limits bound assembly, not acquisition, total RSS or execution time.
    Digest provenance and source authorization remain caller responsibilities.
    """
    if type(byte_limit) is not int or not 0 <= byte_limit <= MAX_BYTES:
        raise CaptureRejected("INVALID_LIMIT")
    if type(expected_size) is not int or not 0 <= expected_size <= byte_limit:
        raise CaptureRejected("SIZE_NOT_ADMITTED")
    if (type(expected_sha256) is not str or len(expected_sha256) != 64
            or any(c not in "0123456789abcdef" for c in expected_sha256)):
        raise CaptureRejected("INVALID_DIGEST")
    if type(chunks) is not tuple or len(chunks) > MAX_CHUNKS:
        raise CaptureRejected("CHUNK_INVENTORY")
    total = 0
    for chunk in chunks:
        if type(chunk) is not bytes or not 0 < len(chunk) <= MAX_CHUNK_BYTES:
            raise CaptureRejected("CHUNK_NOT_ADMITTED")
        total += len(chunk)
        if total > expected_size:
            raise CaptureRejected("LENGTH_MISMATCH")
    if total != expected_size:
        raise CaptureRejected("LENGTH_MISMATCH")
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(chunk)
    if not hmac.compare_digest(digest.hexdigest(), expected_sha256):
        raise CaptureRejected("DIGEST_MISMATCH")
    return b"".join(chunks)
