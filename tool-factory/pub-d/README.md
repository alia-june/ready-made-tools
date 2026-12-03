# Restricted numerical assurance research — PUB-D v0.1.0

**Research preview. MIT for first-party material. Not a production system, security certification or independent assurance provider.**

Selected interfaces: 006-D bounded numerical verifier; 006-H numerical assessment; 006-I typed replay projection. The interval implementation, CPU reference, linear algebra, base backend and types are shared dependencies, not new tool releases. No dispatcher, exact backend, operation registry, provider integration, independent witness or trust anchor is included.

## Reproduce

Tested with Python 3.13.5, NumPy 2.3.5 and mpmath 1.3.0. Dependencies are not bundled; use a reviewed isolated environment with those packages. Run from this directory:

```sh
python -I -B qualification/tests/pilot_006cdi_v2_proposed.py
python -I -B qualification/tests/pilot_006h_v2_D06_candidate.py
python -I -B boundary_check.py
```

Repeat with `-O`. The first pilot retains 4,302 interval dependency checks in order to preserve its historical RNG stream and fixture sequence. Report those separately from the 1,549 verifier and 2,051 replay checks. The second pilot contains 5,149 numerical-evidence checks. Both are unchanged Q005 proposed profiles; neither is an adopted historical contract.

## Assurance boundaries

- Verification is a local mathematical check, not an authenticated statement about origin, execution or authorization. Exact scalar add/sub/mul/div and small nonsingular solve/inverse are supported in the candidate proof profile; interval proof is scalar addition enclosure only. Matrix dimension <=8, scalar numerator/denominator <=256 bits, restricted endpoint text <=80 characters. AUTO and HIGH_PRECISION verification are not supported. Exact rational equality of binary floating-point values may reject valid rounded results; float matrix checks are tolerance-based, not exact proofs.
- Numerical assessment mutates local metadata but does not upgrade status or verified flags. Rigorous evidence requires fresh exact/interval checks. The proposed schema does not promise interval width for an unrelated enclosure. Float estimates are model-based, not error certificates for arbitrary injected results. Generated assessments are not arbitrary metadata serialization guarantees. Mutable values may invalidate evidence after assessment.
- Replay v0.2.0-candidate is incompatible with old fingerprints. SHA-256 projections are unkeyed, not authentication, full identity, freshness, or replay prevention. Result trace, metadata, error text and tolerance are excluded. Non-string map keys are rejected. Limits: 64 KiB encoded projection, 4,096 code points per string, 2,048 visited nodes, depth 16, 256-bit integer/fraction components. These are projection limits, not external memory/time containment. The ordinary operation contract admits larger values.
- Trusted inert inputs and stable single-threaded state only. No hostile-object containment or runtime security guarantees. Do not use a result or digest to grant permission.

## Distribution and license

First-party source, tests and documentation are offered under MIT pursuant to Operator approval. Development was AI-assisted. NumPy 2.3.5 and mpmath 1.3.0 are external dependencies, not bundled; their installed license texts are retained in THIRD_PARTY_LICENSES (NumPy's notice also covers libraries in its distribution, none of which are included here). Optional SymPy determinant reference code is unqualified and SymPy is not a declared dependency of the tested profiles. Use the pinned tested dependencies in a reviewed, isolated, unprivileged environment. Other platforms and versions are unqualified.

## Recorded scope

Per execution: 8,749 selected-interface checks, 4,302 shared interval checks and 27 boundary observations (13,078 total). The boundary tests include deliberately reproduced limitations, not mitigations. Local test results do not establish independent execution integrity. Historical `promotion: HOLD` fields describe production qualification, not research publication. See SECURITY.md, NOTICE, PROVENANCE.json and MANIFEST.json.
