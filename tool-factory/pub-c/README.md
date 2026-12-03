# Mathematical utilities — PUB-C v0.1.0

**Research preview. MIT for first-party material. Not a production or security release.**

Four selected interfaces: 006-A exact rational arithmetic, 006-B linear algebra, 006-C rational/directed interval arithmetic, 006-J operation contracts. Six Python modules plus the original operation table; source bytes preserved. Python 3.13.5 and mpmath 1.3.0 tested (the latter needed for directed transcendental interval functions; not bundled). Other Python versions and platforms are unqualified. The namespace is a source tree, not an installed package or complete engine.

## Run fixed tests
From this directory, with the declared dependency installed independently in a trusted environment:

```sh
python -I -B qualification/tests/pilot_006ab_only.py
python -I -B qualification/tests/pilot_006c_only.py
python -I -B qualification/tests/pilot_006j.py
python -I -B boundary_check.py
```
Repeat with `-O` for the optimized profile. These fixed pilots execute reviewed Python only; their AST/import checks are not isolation. The first two are narrowed derivatives of shared proposed-profile pilots, and the first preserves the original pseudorandom sequence. The residual mismatch expectation is a proposed migration, not the original historical expectation. Historical originals remain in private review.

## Small example
With `intake-006/source/src` on the Python import path:

```python
from fractions import Fraction
from xosg_math_sc0.types import ComputeRequest, NumericMode
from xosg_math_sc0.contracts import OperationContractRegistry
from xosg_math_sc0.backends.exact import ExactBackend
request = ComputeRequest('add', ('1/2', '1/3'), mode=NumericMode.EXACT,
                         allow_web=False, allow_llm=False)
validated = OperationContractRegistry().validate(request)
result = ExactBackend().compute(validated.request)
print(result.value)  # Fraction(5, 6)
```
This is one explicitly selected trusted-input example, not an operation dispatcher. Validation does not guarantee backend support, safety, or verification.

## Boundaries
- Raw exact backend supports() is not comprehensive admission. The contract admits Fraction(2) and '2/1' exponents that raw exact compute rejects. Use compatible integer exponents for the demonstrated route. No automatic fallback.
- Exact matrix pilot covers small matrices; residual diagnostic uses max absolute entry, not induced infinity norm. Malformed dimensions now raise ValueError; nonfinite residuals yield infinity. No general stability or strict JSON guarantee.
- Directed interval transcendental tests cover selected rational enclosures and sample points, not a proof for all inputs. Strict interval-wire validation differs from permissive raw fraction conversion/constructor. Raw fraction coercion remains observable. Use typed Fraction endpoints, never arbitrary coercion as validation.
- Contract limits are input/work estimates, not independent CPU, allocation or memory containment. Raw backend calls can bypass them. No untrusted inputs or automatic execution.
- No verifier, numerical evidence assessment, replay, runtime, governance or third-party source bundled. No attestation or authority grant.
- First-party code, operation table, tests and documentation are MIT-licensed with Operator approval. Development was AI-assisted. mpmath is an external BSD-3-Clause dependency, not bundled. See NOTICE and THIRD_PARTY_LICENSES/mpmath-1.3.0.txt.

Recorded checks per mode: 14,208 pilot checks and 10 boundary observations. A passing boundary check can document an existing limitation; it does not mean that limitation is fixed. The prior proposed-profile migration is not formal production adoption.
