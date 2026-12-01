# Bounded graph inspection

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You want to check whether a Python object graph contains shared branches or cycles before choosing what to do with it.

```text
object graph -> bounded traversal -> counts only
```

## Worked example

Run this from the component folder with the local module on the import path.

```python
from graph_inspector import inspect_graph

shared = []
sample = [shared, shared]
sample.append(sample)

report = inspect_graph(sample)
assert report["alias_edges"] == 1
assert report["back_edges"] == 1

print("shared references:", report["alias_edges"])
print("cycle edges:", report["back_edges"])
```

Expected output:

```text
shared references: 1
cycle edges: 1
```

**Boundary:** This describes topology, not contents. The counts do not predict copy cost or grant permission to copy.

Compare [Bounded JSON-value copy](../002-bounded-json-copy/README.md) with [Checked structural copy](../004-checked-structural-copy/README.md).

## Detailed contract and verification

`inspect_graph(value, *, max_depth=64, max_items=100_000, max_scalar_cost=8_388_608)` returns aggregate depth-first traversal metrics. Admits exact Python scalars None, str, bytes, int, float, bool, complex and containers dict, list, tuple, set, frozenset, deque, bytearray. No custom subclasses. Dictionary keys and values both visited. Bytearray is an opaque mutable leaf. No copying or data representation, object addresses or caller metadata returned.

Occurrences = root plus encountered edges. Each container's children expand once. Unique containers = mutable + immutable. Occurrences = scalar occurrences + unique containers + alias edges + back edges. Back edges target active DFS ancestors; alias edges target completed containers. Classification and maximum encounter depth depend on traversal order; encounter depth is not the longest graph path. Scalar aliases are not reported. Immutable containers may contain mutable objects. Cycles are reported. Scalar cost is 4*len(str), len(bytes), rounded-up integer bit length in bytes, or len(bytearray) once per unique bytearray; other scalars cost zero. This is partial accounting, not total memory, encoded size or CPU bound. Item budget counts all encounters. Limits are exact integers within default ceilings. Contract rejection raises `InspectionRejected`.

Requires a trusted interpreter and stable inputs. Actual exhaustion, concurrency and arbitrary interpreter modification are outside scope. Inspection does not authorize copying; a compact shared tuple graph can have expensive expanded copy work.

Run `python -m unittest -v` (10 methods, including 1,000 generated graphs; seed 9003).
