# PUB-D — Restricted numerical assurance research

**Evaluate what a local calculation or fingerprint actually establishes.**

[All sixteen interfaces](../../README.md) · [Original release README](../../pub-d/README.md) · [Edition TODO](TODO.md)

> [!NOTE]
> v0.1.0 public research preview. Reviewed finite inputs only. No production certification, execution authority or general isolation.

## Pick an interface

| ID | Source | What it returns | What it cannot establish |
| --- | --- | --- | --- |
| 006-D | [Numerical verification](../../pub-d/intake-006/source/src/xosg_math_sc0/verifier.py) | Request and result → bounded local check | Exact scalar operations and small solve/inverse; interval proof is scalar addition only. |
| 006-H | [Numerical evidence](../../pub-d/intake-006/source/src/xosg_math_sc0/numerical.py) | Request and mutable result → mathematical assessment metadata | Evidence can become stale; floating estimates are model-based. |
| 006-I | [Typed replay fingerprints](../../pub-d/intake-006/source/src/xosg_math_sc0/replay.py) | Typed request/result projection → SHA-256 digest | Unkeyed; excludes four result fields; no freshness or replay prevention. |

## Read one example

Consider a request to add 1 and 2. The selected exact proof profile checks a result of 3 against the mathematical identity. A result of 4 is rejected even if it carries a previously set verification flag. If a mutable result changes *after* assessment, stored evidence can become stale: reassessment is necessary.

Similarly, changing result trace alone can leave its replay digest unchanged because trace is outside the projection. Matching a digest is not full object identity or evidence of freshness.

These are documented boundary observations, not newly executed checks. The fixed boundary runner reproduces them using synthetic subjects.

## Separate a calculation check from a fingerprint

Start in `tool-factory/pub-d/` with `intake-006/source/src` on the Python module path. Save this as `demo.py` and run `python -B demo.py`. The example supplies both a correct and an incorrect answer to the same exact request.

```python
from dataclasses import replace
from xosg_math_sc0.types import ComputeRequest, ComputeResult, NumericMode, ResultStatus
from xosg_math_sc0.verifier import Verifier
from xosg_math_sc0.numerical import assess_numerics
from xosg_math_sc0.replay import result_fingerprint

request = ComputeRequest("add", (1, 2), mode=NumericMode.EXACT,
                         allow_web=False, allow_llm=False)
good = ComputeResult(value=3, status=ResultStatus.COMPUTED,
                     backend="exact", exact=True)
wrong = replace(good, value=4)
print("verify 3:", Verifier().verify(request, good).verified)
print("verify 4:", Verifier().verify(request, wrong).verified)
print("same digest with changed trace:",
      result_fingerprint(request, good) ==
      result_fingerprint(request, replace(good, trace=["note"])))
print("same digest with changed value:",
      result_fingerprint(request, good) == result_fingerprint(request, wrong))
for result in (good, wrong):
    assessment = assess_numerics(request, result).metadata["numerical_assessment"]
    print(result.value, assessment["error_bound"]["rigor"])
```

Captured output from the isolated example:

```text
verify 3: True
verify 4: False
same digest with changed trace: True
same digest with changed value: False
3 rigorous
4 not_established
```

The verifier rechecks the supported identity. The fingerprint changes when the result value changes, but not when a trace entry changes. These are different questions: a local proof depends on the mathematical relationship; a digest depends on the fields in its projection. A matching digest does not establish that the underlying records are identical, fresh, signed, or produced by a particular runtime. Rerun the assessment after changing a result rather than relying on previously stored evidence.

The example was run against the published source on Linux (Python 3.12). The edition's qualification scope and counts below are historical and were not rerun for this guide.

## Reproduce the edition

Recorded runtime: Python 3.13.5. Dependency profile: Python + NumPy 2.3.5 + mpmath 1.3.0. Review [security](../../pub-d/SECURITY.md) and [provenance](../../pub-d/PROVENANCE.json), then use the original release directory and [reproduction instructions](../../REPRODUCE.md). Do not run arbitrary inputs or substitute unrelated source files.

| Runner | Recorded checks |
| --- | --- |
| [qualification/tests/pilot_006cdi_v2_proposed.py](../../pub-d/qualification/tests/pilot_006cdi_v2_proposed.py) | 7,902 (includes 4,302 shared interval checks) |
| [qualification/tests/pilot_006h_v2_D06_candidate.py](../../pub-d/qualification/tests/pilot_006h_v2_D06_candidate.py) | 5,149 |
| [boundary_check.py](../../pub-d/boundary_check.py) | 27 (boundary observations) |

Total per normal or optimized execution: **13,078**. These are recorded checks, not a new execution or independent certification. The total includes 4,302 shared interval dependency checks, which are not new interfaces.

## Extend responsibly

Open [edition TODO](TODO.md) for prioritized acceptance criteria. Keep the release unchanged when trying an alternative. Version changed implementations, preserve the failing cases and repeat scoped verification. Document whether a boundary test shows a limitation or an actual mitigation.

[Manifest](../../pub-d/MANIFEST.json) · [License](../../pub-d/LICENSE) · [Notice](../../pub-d/NOTICE) · [All releases](../../RELEASES.md)
