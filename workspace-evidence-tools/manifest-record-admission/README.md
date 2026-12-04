# Manifest and record admission

**Data-only · Python standard library · Preliminary structural admission**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES.json)

Check already parsed snapshot metadata against a fixed representation inventory, or reject duplicate logical record keys before forming a comparison map. This tool does not read files, parse a manifest or authorize access.

## Try it

```python
from admission import admit_record_keys, AdmissionRejected

print(admit_record_keys([
    {"key": "alpha", "value": 1},
    {"key": "beta", "value": 2},
]))
try:
    admit_record_keys([
        {"key": "same", "value": 1},
        {"key": "same", "value": 2},
    ])
except AdmissionRejected as exc:
    print(str(exc))
```

Illustrative expected output:

```text
2
duplicate record key
```

NFC-equivalent spellings also count as duplicates.

## APIs

| Interface | Input and result |
| --- | --- |
| admit_record_keys(rows) | Exact list of exact dictionaries containing key and value; nonempty string keys; returns row count |
| admit_manifest(manifest) | Already parsed exact dictionary with format, generation, created_at, logical_digest and representations; returns detached descriptor tuples |

The manifest profile is DWSK-SNAPSHOT-1. It expects exactly SQLite, JSONL and XML descriptors with fixed filenames snapshot.sqlite3, snapshot.jsonl and snapshot.xml. Each descriptor has file, sha256 and size. Digests are lowercase hexadecimal SHA-256 spellings; sizes are exact integers between zero and 2^63−1. Generation spelling checks are preliminary, not path containment. Timestamp semantics, payload content and actual object availability are not validated. Refusal raises AdmissionRejected.

Descriptor order is (kind, filename, sha256, size). [Quorum claim assessment](../quorum-claim-assessment/README.md) expects (kind, filename, size, sha256); use an explicit reviewed adapter rather than implicit composition.

## Reproduce the recorded scope

```sh
python -B -m unittest -v test_admission
python -OB -m unittest -v test_admission
```

Historical qualification: five methods per mode on Linux/Python 3.13.5. The extraction preserves the tested source. Trusted ordinary built-ins and stable caller inputs are assumed. Duplicate members already lost by a parser cannot be recovered; input size and hostile-object behavior are not comprehensively bounded. This proposal is not an adopted canonical tightening.

[MIT notice](../LICENSE)
