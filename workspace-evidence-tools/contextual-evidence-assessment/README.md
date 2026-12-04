# Contextual evidence assessment

**Pure-data research model · Python standard library · No process execution**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES.json)

Compare an expected context, a caller-supplied observation, a worker claim and actual supplied output bytes. Preserve mismatches, incomplete transport and cleanup uncertainty without claiming that an external worker was authenticated.

## Try it

```python
import hashlib
from receipt import assess

ctx = ("a"*32, "synthetic", "b"*64, 0,
       "c"*64, "d"*64, "e"*64)
out = b"example"
claim = (ctx, len(out), hashlib.sha256(out).hexdigest())
report = assess(ctx, ctx, claim, out, b"",
                ("DIRECT_CHILD_REAPED", 0), "COMPLETE")
print(report[8])
print(report[-1])
```

Illustrative expected output:

```text
CLAIM_CONSISTENT
RECOVERY_AUTHORITY_NOT_EVALUATED
```

## Contract

The context is a seven-field tuple: transaction ID (32 lowercase hex characters), generation, manifest digest, input size, input digest, worker identity digest and limit-profile digest. Digests are 64 lowercase hex characters. The worker claim is (context, stdout size, stdout SHA-256). stdout and stderr are exact bytes; combined size is at most 4,096 bytes; declared input size at most 8 MiB.

Lifecycle is (DIRECT_CHILD_REAPED, exit code) or (UNREAPED, UNOBSERVED). Transport is COMPLETE or INCOMPLETE. The immutable assessment records HELD or CLAIM_CONSISTENT plus reasons. Shape or context refusal raises EvidenceRejected. The context and lifecycle labels are caller-supplied; the module never observes or terminates a real process.

## Reproduce the recorded scope

```sh
python -B -m unittest -v test_receipt
python -OB -m unittest -v test_receipt
```

Historical qualification: four methods per mode on Linux/Python 3.13.5. The tests explicitly demonstrate that consistent fabricated or repeated claims can pass. No signature, independent witness, freshness, process identity, operational permission or recovery authorization follows. The suite is a pure-evidence excerpt, not a process cleanup suite.

[MIT notice](../LICENSE)
