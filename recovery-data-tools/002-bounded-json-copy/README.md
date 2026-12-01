# Bounded JSON-value copy

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You need an independent working copy of tree-shaped Python data, such as a small set of options.

```text
JSON-compatible values -> bounded traversal -> detached tree
```

## Worked example

Run this from the component folder with the local module on the import path.

```python
from bounded_json_copy import copy_json

original = {"pages": [1, 2]}
working = copy_json(original)
working["pages"].append(3)

assert original == {"pages": [1, 2]}
assert working == {"pages": [1, 2, 3]}

print("original:", original)
print("working:", working)
```

Expected output:

```text
original: {'pages': [1, 2]}
working: {'pages': [1, 2, 3]}
```

**Boundary:** The function accepts Python values, not a JSON text file. Shared mutable branches are copied separately. Cycles or unsupported values cause rejection.

To preserve shared references or cycles, use [Checked structural copy](../004-checked-structural-copy/README.md).

## Detailed contract and verification

`copy_json(value, *, max_depth=64, max_items=100_000, max_scalar_cost=8_388_608)` returns a detached structural tree. Admits exact list and dict containers, exact string keys, and exact str, int, finite float, bool and None scalars. Immutable scalars may be shared; mutable aliases expand independently. Cycles and unsupported values are rejected. No parsing, serialization, fallback or execution authority. `CopyRejected` denotes contract/limit rejection, not every runtime exception.

Root depth is zero. Items count keys, values and containers per occurrence. Limits are exact integers between zero and their default ceilings. Cost units: str 12*len+2, int bit_length+2, float 32, bool/None 5, container 2. These are accounting units, not physical memory or encoded-size quotas. Large integers and lone surrogates are retained; wire interoperability is not asserted. Requires stable inputs and trusted interpreter; concurrent mutation and actual exhaustion are outside the contract. No partial tree is returned on rejection.

Run `python -m unittest -v` (10 methods, including 2,000 deterministic differential values; seed 8002).
