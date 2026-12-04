# Verified byte assembly

**Data-only · Python standard library · No I/O**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES.json)

Assemble already acquired immutable byte chunks only when their length and SHA-256 digest agree with supplied expectations. No source discovery, acquisition, decoding or permission grant is performed.

## Try it

From this directory:

```python
import hashlib
from verified_bytes import verify_chunks

expected = hashlib.sha256(b"abcd").hexdigest()
result = verify_chunks((b"ab", b"cd"), expected_size=4,
                       expected_sha256=expected)
print(result)
```

Illustrative expected output: `b'abcd'`. Changing the chunk order while retaining the expected digest raises `CaptureRejected("DIGEST_MISMATCH")`. The example calculates its own expected digest for a synthetic fixture; it is not independent evidence.

## Contract

| Input | Requirement |
| --- | --- |
| chunks | Exact tuple of exact immutable bytes; nonempty individual chunks |
| expected_size | Exact nonnegative integer within byte_limit |
| expected_sha256 | Exactly 64 lowercase hexadecimal characters |
| byte_limit | Exact integer from zero to 8 MiB; caller may lower it |

At most 1,024 chunks and 64 KiB per chunk. An empty tuple represents empty data. Successful return is immutable bytes; refusals are typed `CaptureRejected` exceptions with a reason. The limits bound assembly, not acquisition, total process memory or execution time.

## Reproduce the recorded scope

```sh
python -B -m unittest -v test_verified_bytes
python -OB -m unittest -v test_verified_bytes
```

Historical qualification: six methods per mode on Linux/Python 3.13.5, including 512 seeded partitions and negative controls. No fresh run is claimed in this README.

## Choose the next tool

Use [Canonical data codec](../canonical-data-codec/README.md) for a structured value or [Detached representation decoder](../detached-representation-decoder/README.md) for admitted snapshot bytes. Digest agreement does not authenticate the source, establish ownership or authorize recovery. No automatic composition is provided.

[MIT notice](../LICENSE)
