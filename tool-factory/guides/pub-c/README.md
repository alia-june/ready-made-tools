# PUB-C — Mathematical utilities

**Compute exact values and inspect numerical input contracts.**

[All sixteen interfaces](../../README.md) · [Original release README](../../pub-c/README.md) · [Edition TODO](TODO.md)

> [!NOTE]
> v0.1.0 public research preview. Reviewed finite inputs only. No production certification, execution authority or general isolation.

## Pick an interface

| ID | Source | What it returns | What it cannot establish |
| --- | --- | --- | --- |
| 006-A | [Exact rational arithmetic](../../pub-c/intake-006/source/src/xosg_math_sc0/backends/exact.py) | Explicit supported request → rational result | Contract admission does not guarantee backend support. |
| 006-B | [Linear algebra and residuals](../../pub-c/intake-006/source/src/xosg_math_sc0/linalg.py) | Small exact systems and matrix inputs → arithmetic or residual diagnostics | Residual is maximum absolute entry, not induced infinity norm. |
| 006-C | [Rational and directed intervals](../../pub-c/intake-006/source/src/xosg_math_sc0/interval.py) | Supported interval inputs → rational/directed enclosures | Raw fraction coercion and strict interval-wire validation differ. |
| 006-J | [Operation contracts](../../pub-c/intake-006/source/src/xosg_math_sc0/contracts.py) | Computation request → validation or contract rejection | Estimates and input limits do not contain backend execution. |

## Read one example

With `intake-006/source/src` on the Python import path, the release README gives this small, trusted-input example:

```python
from xosg_math_sc0.types import ComputeRequest, NumericMode
from xosg_math_sc0.contracts import OperationContractRegistry
from xosg_math_sc0.backends.exact import ExactBackend

request = ComputeRequest('add', ('1/2', '1/3'), mode=NumericMode.EXACT,
                         allow_web=False, allow_llm=False)
validated = OperationContractRegistry().validate(request)
result = ExactBackend().compute(validated.request)
print(result.value)
```

Expected value: `5/6`. The explicit backend selection is part of the example; this is not a dispatcher. No new execution is claimed.

## Solve a small system, then check the residual

Start in `tool-factory/pub-c/` with `intake-006/source/src` on the Python module path. Keep the adjacent `source/protocol/` data from the release: the registry reads its operation-contract file. Save and run this as `demo.py` with `python -B demo.py`.

```python
from xosg_math_sc0.types import ComputeRequest, NumericMode
from xosg_math_sc0.contracts import OperationContractRegistry
from xosg_math_sc0.backends.exact import ExactBackend
from xosg_math_sc0.linalg import residual_inf_norm

matrix = [[2, 1], [1, 1]]
rhs = [5, 3]
request = ComputeRequest("solve", (matrix, rhs), mode=NumericMode.EXACT,
                         allow_web=False, allow_llm=False)
checked = OperationContractRegistry().validate(request)
backend = ExactBackend()
print("supported:", backend.supports(checked.request))
result = backend.compute(checked.request)
print("solution:", [str(x) for x in result.value])
print("residual:", residual_inf_norm(matrix, result.value, rhs))
print("wrong solution residual:", residual_inf_norm(matrix, [1, 2], rhs))
```

Captured output from the isolated example:

```text
supported: True
solution: ['2', '1']
residual: 0.0
wrong solution residual: 1.0
```

The registry validates the request; the chosen backend reports support; the computation returns two exact rational values. The residual helper evaluates the largest absolute entry of the difference between the matrix product and the supplied right-hand side. For the incorrect vector, that largest difference is 1.0. The helper returns a floating diagnostic; it is not a general exact proof or a measure of the solution error.

The example was run against the published source on Linux (Python 3.12). The edition's qualification scope and counts below are historical and were not rerun for this guide.

## Reproduce the edition

Recorded runtime: Python 3.13.5. Dependency profile: Python + mpmath 1.3.0. Review [security](../../pub-c/SECURITY.md) and [provenance](../../pub-c/PROVENANCE.json), then use the original release directory and [reproduction instructions](../../REPRODUCE.md). Do not run arbitrary inputs or substitute unrelated source files.

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_006ab_only.py](../../pub-c/qualification/tests/pilot_006ab_only.py) | Exact and linear algebra: 6,284 |
| [qualification/tests/pilot_006c_only.py](../../pub-c/qualification/tests/pilot_006c_only.py) | 4,302 |
| [qualification/tests/pilot_006j.py](../../pub-c/qualification/tests/pilot_006j.py) | 3,622 |
| [boundary_check.py](../../pub-c/boundary_check.py) | 10 (boundary observations) |

Total per normal or optimized execution: **14,218**. These are recorded checks, not a new execution or independent certification.

## Extend responsibly

Open [edition TODO](TODO.md) for prioritized acceptance criteria. Keep the release unchanged when trying an alternative. Version changed implementations, preserve the failing cases and repeat scoped verification. Document whether a boundary test shows a limitation or an actual mitigation.

[Manifest](../../pub-c/MANIFEST.json) · [License](../../pub-c/LICENSE) · [Notice](../../pub-c/NOTICE) · [All releases](../../RELEASES.md)
