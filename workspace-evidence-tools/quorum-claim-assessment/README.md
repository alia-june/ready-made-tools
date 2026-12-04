# Quorum claim assessment

**Pure-data research model · Python standard library · No external observation**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES.json)

Compare the claimed outcomes of up to three snapshot representations and retain dissent and review holds. Agreement is a property of the supplied claims, not proof that a representation exists or was independently observed.

## Try it

```python
from quorum import evaluate, INVENTORY

inventory = tuple((kind, name, 0, "a"*64)
                  for kind, name in INVENTORY)
report = evaluate("synthetic", "b"*64, "c"*64, inventory, ())
print(report["agreement"])
print(report["review_holds"])
print(report["recovery_authority"])
```

Illustrative expected output:

```text
NO_QUORUM_CLAIM
('INCOMPLETE_EVIDENCE_REVIEW',)
NOT_EVALUATED
```

## Contract

Inventory is an exact tuple of three fixed descriptors (kind, filename, expected_size, expected_sha). Claims are an exact tuple of zero to three rows (kind, generation, manifest_sha, descriptor_size, descriptor_sha, terminal_state, observed_size, observed_sha, logical_sha). Use the module's UNAVAILABLE sentinel for fields not observed. Omitted kinds are UNOBSERVED.

Terminal states distinguish MISSING, POLICY_DENIED, OBJECT_UNVERIFIED, BYTE_MISMATCH, DECODE_REFUSED, REPLAY_REFUSED and ELIGIBLE_CLAIM. Inconsistent scope, duplicate kinds or contradictory stages raise EvidenceRejected.

| Agreement | Meaning |
| --- | --- |
| MATCHING_QUORUM_CLAIM | At least two eligible claims agree with the expected logical digest |
| NONMATCHING_QUORUM_CLAIM | At least two eligible claims agree on another digest |
| NO_QUORUM_CLAIM | Neither condition holds |

Review holds are independent of agreement. The report is mutable and records provenance as NOT_ESTABLISHED and recovery authority as NOT_EVALUATED. A matching claim cannot replace an independent witness.

## Reproduce the recorded scope

```sh
python -B -m unittest -v test_quorum
python -OB -m unittest -v test_quorum
```

Historical qualification: seven methods per mode on Linux/Python 3.13.5, including 1,000 representative state combinations and 36 order permutations. No fresh run is claimed. The inventory tuple field order differs from [Manifest admission](../manifest-record-admission/README.md); no implicit conversion is supplied.

[MIT notice](../LICENSE)
