# Agentic Control — Sentinel Kernel v0.3

Isolated construction candidate; not a production guard, not integrated with the public v0.1 application. No external effects or network access. The source design drafts are preserved in docs/.

## Run

Python 3.13.5 was used for validation; standard library only. From the extracted directory:

```sh
python -m unittest discover -s tests -v
```

`kernel.py` exposes strict JSON intake, immutable action/policy/contract representations, trusted-fixture approval and principal binding, four local sentinel predicates, authenticated report envelopes, independent admission, single-process atomic commitment and a mock dispatcher. The mock dispatcher records effects in memory only, ending at EXECUTED_UNVERIFIED. The host fixture is assumed trusted; its administrative methods are not an agent API. Test code intentionally uses internal methods to inject faulty authenticated reports. Do not expose the object or its keys to untrusted Python code.

## Scope and decisions

Selected Python, a local canonical ASCII JSON subset, domain-separated SHA-256 digests, per-instance ephemeral HMAC keys, monotonic clock, exact ASCII identifiers, exact-match policy rules, a global state revision and an in-process RLock for this reference candidate only. IDs and keys are randomized; decision behavior for fixed inputs is deterministic. No claim of RFC canonicalization, canonical contract compatibility, real principal authentication, independent process isolation or secure key provisioning. Source predicate checks structural intake only; semantic predicate checks acceptance and explicit simple conflicts only, not natural-language equivalence. Evidence digest binds a local Boolean snapshot, not externally verified evidence bytes. Required predicates are a trusted fixture list, not a complete production applicability engine. A more restrictive policy cannot grant eligibility in the tested exact-match subset. Obligations are not exhaustively modeled.

Global revisions conservatively invalidate outstanding work, even unrelated changes. Reserved budget is retained after blocked dispatch; no reconciliation/refund path. All state is volatile and unbounded over repeated use. Thread lock does not provide transactional crash durability. No external dispatch, OS interception, isolation, remote idempotency, cancellation, durable audit, or completion verification. No proof of non-bypassability. Public licensing and canonical schema remain unresolved. No license selected.

## Validation

53 unittest methods passed. Subtests/loops cover all seven result states, 1000 random byte inputs, 300 restriction comparisons and 100 report permutations. These are bounded tests, not mathematical proofs, and not all 68 design oracles are covered. See validation/coverage.md and test-run.txt. Baseline integrity manifest reverified. Production gate locked; publication not performed.
