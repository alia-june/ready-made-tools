# Detached representation decoder

**Detached in-memory decoding · Test fixtures write temporary files**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-02.json)


Research decoder for supplied immutable byte chunks, supporting JSONL, typed XML and rollback-profile SQLite images. Public runtime entry point: dwsk009.detached.decode(kind, chunks, *, expected_size, expected_sha256). Runtime modules: __init__.py, canonical.py, verified_bytes.py, detached.py. No filesystem acquisition or recovery action. SQLite decode uses an in-memory connection, checked trusted_schema=OFF and query_only=ON, expected schema and integrity checks.

```python
import hashlib
from dwsk009.detached import decode
raw = b'{"kind":"meta","value":{}}\n'
bundle = decode("jsonl", (raw,), expected_size=len(raw),
                expected_sha256=hashlib.sha256(raw).hexdigest())
```

The digest above is a synthetic demonstration. For evidence assessment use an independently supplied expected digest; recomputing a digest from suspect bytes does not authenticate them.

Limits: 8 MiB input, 64 KiB chunks and JSONL lines, 1,024 chunks, 4,096 rows, depth 64, 100,000 nodes. Limits vary by representation; native parser work and allocations before checks are not fully bounded. No hostile-input sandbox, WAL support, full replay verification, identity or recovery authorization. Returned normalized dictionary remains mutable. Helper functions can bypass top-level byte checks. Resource errors are not exhaustively normalized.

## Test-only support

dwsk009/formats.py is retained exclusively as historical fixture support, NOT the decoder runtime API. Its path-based writers can overwrite explicitly supplied paths; never call them on real workspace material. The test suite creates its own temporary directories, generates synthetic fixtures and deletes only its own generated files. Run in disposable scratch space: `python -B -m unittest -v dwsk009.test_detached` (repeat with -OB).

Recorded source-bound Linux qualification, Python 3.13.5 and SQLite 3.46.1: 6 tests passed per mode, zero skips, including 192 synthetic round-trip comparisons per mode. These are prior results, not a fresh publication run or independent platform qualification. See ../SOURCE-IDENTITIES-TRANCHE-02.json and ../LICENSE.
