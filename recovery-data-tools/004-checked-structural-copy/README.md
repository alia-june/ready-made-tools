# Checked structural copy

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You need a separate object graph, but references that point to the same mutable object must still point to the same copy.

```text
object graph -> copy supported nodes -> check structure
```

## Worked example

Run this from the component folder with the local module on the import path.

```python
from checked_copy import checked_copy

shared = []
original = [shared, shared]
original.append(original)

copied = checked_copy(original)
assert copied[0] is copied[1]
assert copied[0] is not shared
assert copied[2] is copied

print("shared reference preserved:", copied[0] is copied[1])
print("separate from original:", copied[0] is not shared)
print("cycle preserved:", copied[2] is copied)
```

Expected output:

```text
shared reference preserved: True
separate from original: True
cycle preserved: True
```

**Boundary:** Only the documented types are supported. The limits govern traversal and estimated cost; they are not physical memory quotas.

If you only need counts, use [Bounded graph inspection](../003-graph-inspection/README.md).

## Detailed contract and verification

`checked_copy(root, *, max_items=100000, max_depth=64, max_cost=8388608)` copies stable exact Python lists, string-keyed dictionaries, tuples, deques and bytearrays, with exact immutable scalars (None, bool, int, float, complex, str, bytes). Sets, frozensets, composite keys and subclasses are rejected. No fallback. Immutable scalar identity may be shared. Mutable shells are allocated before tuple resolution, then populated; tuple memoization avoids expanded DAG traversal. Internal checks verify mutable identity separation, shape, edge correspondence, byte content and deque capacity. Empty tuples may share identity.

Limits are encounter, immutable-resolution depth and estimated scalar cost limits, not CPU or memory quotas. Stable inputs and trusted interpreter required; concurrent mutation and actual exhaustion are outside scope. No execution authority.

Run `python -m unittest -v` (5 methods, including 500 generated cyclic/shared list graphs; seed 10004).
