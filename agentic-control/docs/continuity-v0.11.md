# Continuity service specification and implementation notes — v0.11

## Trust and scope
The protected resource is a synthetic effect ledger owned by the continuity service. The v0.9 `Judgment` still writes its own independently signed historical records; those records are treated as candidate evidence in this path. No change to the older implementation or statuses is implied. No real tool or resource is connected. Trusted provisioning establishes the gate key, verifier context, static policy, genesis and Linux UID. Gate service owner, root, dependency integrity and joint snapshot rollback are outside the verified boundary.

## Protocol
- Read the signed gate state; validate retained history, signed effect chain, sequence and budget. A missing store is not bootstrapped automatically.
- Controller requests `prepare` with exact transaction ID, action and Operator approval. Independently check signature, scope, authorization, obligations, budget, current anchored head, clock and expiration. Persist one pending transition. Reply `PREPARED_NOT_AUTHORIZED`, authorization=false.
- Candidate judgment is obtained separately. The gate does not issue a capability to the judgment service; it does not prevent standalone legacy staging.
- Controller requests `finalize` with complete history. Reconstruct historical state using the v0.10 verifier. Require exactly one extension of the retained head, the matching transaction/action/approval, historical time ordering within the pending and approval window, and a live gate clock check after verification.
- In one SQLite transaction insert the signed mock effect, advance the retained history, and clear pending. The receipt is a record of modeled effect, not a permission or completion proof. Lost reply: query receipt; never finalize blindly.
- Operator and supervisor may read but cannot mutate through this service. Controller cannot modify gate-owned files in the tested UID fixture. There is no automatic abort or reconciliation.

## Invariants
No gate prepare => no gate effect. No exact one-step valid extension => no gate effect. No valid approval => no gate effect. Existing pending => no additional prepare. Receipt and retained head advance atomically. Prior history cannot be replaced by a divergent prefix. No reset or automatic rebaseline. These are implementation properties subject to stated trust and test boundaries, not formal universal proofs.

## Residual risks
Joint rollback is demonstrated. Gate state and effect ledger share one owner and store, so an independent witness outside that domain is still needed. The preflight is not cryptographically challenge-bound to the candidate evaluator requests; timestamps are signed historical assertions, not proof of causal ordering from independently trusted time. The gate does not require live sentinel probes at finalization. Legacy paths remain callable; production migration and exclusion are unresolved. IPC is bounded to 64 KiB, Python API to 32 MiB; full-history replay grows linearly and is repeated on reads. No quotas or retention. Approval may expire after final clock sample but before durable COMMIT. No externally verified completion, real side effects, Windows service integration, formal proof or crash/power-loss guarantees. Fault injection in this tranche uses exceptions at SQLite boundaries; earlier process death tests do not establish this new path's crash behavior. No operator-approved resolution for expired or inconsistent pending transitions.
