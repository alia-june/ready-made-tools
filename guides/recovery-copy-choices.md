# Recovery Data Tools: inspect, flatten, or preserve?

If two fields refer to the **same list**, copying the values and copying their relationships are different jobs. The Recovery Data Tools source preview provides three independent ways to handle that case. This example uses invented data, leaves the original unchanged, and does not read a disk image or recover files.

| Try | What you get back | What happens to sharing |
| --- | --- | --- |
| [003: Bounded graph inspection](../recovery-data-tools/003-graph-inspection/README.md) | Counts, not a copy | Reports an edge to an already visited object |
| [002: Bounded JSON-value copy](../recovery-data-tools/002-bounded-json-copy/README.md) | A detached tree of Python values | Copies a shared mutable branch separately at each occurrence |
| [004: Checked structural copy](../recovery-data-tools/004-checked-structural-copy/README.md) | A detached graph of supported Python objects | Both fields point to the same new list |

## One input, three results

From the repository root, save this as `compare_recovery_tools.py` beside the root README and run `python -B compare_recovery_tools.py`. The script uses only the standard library and the three modules in this checkout.

```python
from pathlib import Path
import sys

tools = Path(__file__).resolve().parent / "recovery-data-tools"
for name in (
    "002-bounded-json-copy",
    "003-graph-inspection",
    "004-checked-structural-copy",
):
    sys.path.insert(0, str(tools / name))

from bounded_json_copy import CopyRejected, copy_json
from checked_copy import checked_copy
from graph_inspector import inspect_graph

shared = ["sample"]
original = {"left": shared, "right": shared}

report = inspect_graph(original)
tree = copy_json(original)
graph = checked_copy(original)

print("Inspection alias edges:", report["alias_edges"])
print("JSON copy shares branches:", tree["left"] is tree["right"])
print("Structural copy shares branches:", graph["left"] is graph["right"])

graph["left"].append("copy only")
print("Structural copy, right branch:", graph["right"])
print("Original, right branch:", original["right"])

cycle = []
cycle.append(cycle)
print("Inspection cycle edges:", inspect_graph(cycle)["back_edges"])
try:
    copy_json(cycle)
except CopyRejected:
    print("JSON copy rejects the cycle")
else:
    raise RuntimeError("The JSON copy should reject cycles")

cloned_cycle = checked_copy(cycle)
print("Structural copy preserves the cycle:", cloned_cycle[0] is cloned_cycle)
```

Expected output:

```text
Inspection alias edges: 1
JSON copy shares branches: False
Structural copy shares branches: True
Structural copy, right branch: ['sample', 'copy only']
Original, right branch: ['sample']
Inspection cycle edges: 1
JSON copy rejects the cycle
Structural copy preserves the cycle: True
```

The right branch changes in the structural copy because it points to the same new list as the left branch. The original still points to its own list. With JSON-value copy the two branches are separate, so an edit through one branch cannot be seen through the other.

## Choose by the property you need

- **Only checking shape?** Inspect first and read the counts. A graph that can be inspected may still contain types a copy tool rejects.
- **Need separate tree branches?** Use JSON-value copy for supported Python values. It does not parse a JSON file, and it rejects cycles.
- **Need identity relationships to survive the copy?** Use checked structural copy for documented types. Preserving a reference inside the copy does not mean retaining the original mutable object.

The example does not establish memory quotas, isolation, or Windows/macOS compatibility. See the [tool directory](../recovery-data-tools/README.md) for platform claims and the per-tool contracts. This guide sits outside the checksummed source preview.

[Back to Ready-Made Tools](../README.md)
