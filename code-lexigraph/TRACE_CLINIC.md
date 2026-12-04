# Trace clinic: account for every declaration

The [main walkthrough](HOW_TO.md) shows how to construct Python and a trace. This example starts at the opposite end: given a line of generated source, which declarations can account for it, and what happens when one declaration loses its explanation?

## Inspect both directions

From `code-lexigraph/`, save this as `demo.py` and run `python -B demo.py`. The script reads the shipped synthetic bundle and edits only a copy in memory. It never executes the generated Python.

```python
import json
from pathlib import Path
from code_lexigraph.rehydration import rehydrate

bundle = json.loads(Path("examples/minimal.bundle.json").read_text(encoding="utf-8"))
result = rehydrate(bundle)
for name in ("I01", "F01", "A01", "T01"):
    span = result["spans"][name]
    print(f"{name}: {span['start']}-{span['end']}")
print("C01:", ", ".join(result["inverse"]["C01"]))

bundle["supporting_declarations"] = []
try:
    rehydrate(bundle)
except ValueError as exc:
    print("Without support:", exc)
else:
    raise AssertionError("an unaccounted declaration was accepted")
```

Captured output:

```text
I01: 1-1
F01: 3-5
A01: 4-4
T01: 5-5
C01: F01, I01
Without support: unaccounted construction
```

`F01` covers the function from its declaration through its return. Its child spans `A01` and `T01` narrow that down to the assignment and return. The inverse list for code record `C01` also names `I01`, the import. That import is outside the function's span and must be accounted for separately.

Removing the support declaration does not remove the import from the requested module. The constructor refuses to return the result because a declared source span has no trace coverage. This tells you about the bundle's construction bookkeeping; it does not prove that the import or generated program is necessary, safe, or correct.

If the source or a meaning record changes, inspect the bundle and rerun construction. Do not hand-edit a trace to make stale evidence appear to fit a new source file. See the [package README](README.md) for scope and licensing.
