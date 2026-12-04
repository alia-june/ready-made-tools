# Canonical data codec

**In-memory data transformation · Python standard library**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-02.json)


Standard-library Python research codec implementing the DWSK-CJ-1 data profile with proposed stricter duplicate-member rejection. APIs: normalize(value), dumps(value), bytes_(value), sha256(value), loads(text).

NFC Unicode normalization, sorted object keys, signed 64-bit integers, distinct booleans and integers, explicit null, no floats or insignificant whitespace. Duplicate JSON object members, including NFC-equivalent names, are refused before dictionary collapse. The module transforms supplied data in memory; no filesystem or network operations.

Use ordinary trusted built-ins. No recursion or aggregate allocation ceiling; not a hostile-input sandbox. An unpaired surrogate can survive loads but fails UTF-8 encoding in bytes_. Digest equality is not source authentication or authorization. The stricter candidate is not a canonical upstream version change.

Example:

```python
from canonical import bytes_, sha256
value = {"z": 1, "a": "e\u0301"}
encoded = bytes_(value)
digest = sha256(value)
```

From this directory: `python -B -m unittest -v test_canonical` (repeat with -OB). Prior source-bound qualification on Linux, Python 3.13.5: 7 tests passed in each mode, zero skips. Not rerun during publication. See ../SOURCE-IDENTITIES-TRANCHE-02.json and ../LICENSE.
