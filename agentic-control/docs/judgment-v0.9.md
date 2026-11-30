# Independent judgment — v0.9 development candidate

## Scope and threat model

Reference alternative to v0.8 RemoteKernel, not a migration or replacement of its existing API. The controller is treated as an untrusted proposal sender. The host, root provisioner, judgment service, independently pinned configuration, operator signing key and evaluator identities remain trusted. The new service owns the authoritative modeled effect ledger. It does not attest to the controller's local database or mediate actual tools. A controller may lie to an agent; consumers must verify judgment receipts directly. No production clearance.

## Protocol

The provisioner explicitly creates an empty store with pinned configuration and independent service key. It sets up evaluator endpoints to accept the judgment UID (not the controller UID). The controller sends only `execute`, action, transaction identifier, nonce, and signed operator approval. Approval binds deployment, configuration digest, exact head digest, transaction, action digest, issue time and expiry (at most 60 seconds). No generic prepare/finalize or state-setting operations. Operator and supervisor may read the head and receipts/evidence, not execute. The controller may also read these records. Authentication of operator approval is independent of the controller's UID.

Under a SQLite write transaction, the judgment service checks journal integrity, exact policy, scope, principal, contract acceptance/consistency, budget, replay, clock and approval. It constructs its own snapshot and binding, then challenges all four pinned evaluator identities directly. Every response must have the expected signature, binding, challenge, identity and PASS. Expiration is rechecked after evaluation. The service derives a budget decrement and appends a signed receipt plus the full approval, snapshot and signed reports atomically. Status is EXECUTED_UNVERIFIED and means ONLY a modeled ledger entry, not an actual effect or completion. Signed response binds request digest and nonce. Read-only receipt lookup is the reconciliation route after a lost response. Replaying the execute request is blocked; there is no automatic retry.

The journal validates signatures, ordering, evidence hashes and budget conservation on each admission/read. This is not an externally anchored anti-rollback log: whole-store rollback remains possible. One thousand events maximum; no garbage collection or policy mutation. Approval binds exact head, so concurrent independent approvals may become stale. Failed precommit evaluation does not consume the transaction; the same still-valid approval may be resubmitted only when absence of a recorded mock effect is established. The portable fault fixtures inject exceptions, not actual OS power loss. The Linux test uses real distinct UIDs, real evaluator processes and Unix peer credentials, tests forbidden fingerprint input, supervisor mutation, replay, direct database/key access and evaluator termination. Its operator signature is created by the trusted test provisioner, not a separately deployed operator signing application.

## Proof obligations and outstanding issues

- J01: No controller-supplied state or claimed effect accepted. Tested for new API only.
- J02: Signed action approval cannot expand policy. Tested.
- J03: Exact head, action and transaction binding; direct signed sentinel coverage. Tested within fixtures.
- J04: Atomic mock effect, evidence and budget conservation. Tested, including concurrent replay and injected exceptions.
- J05: Independent receipt consumption, including verification of response nonce/digest. Demonstrated in fixtures; no production client.
- J06: Prevent malicious controller from accessing all protected external tools or issuing misleading responses. Unresolved. No actual effects allowed.
- J07: Whole-store rollback, trust-service compromise, evaluator semantic correctness, host attestation and denial-of-service. Unresolved.
- J08: Signed administrative policy updates, proof of possession for key rotation, migration from prior stores, cross-store reconciliation. Deferred; configuration immutable in this candidate.
- J09: Independent completion evidence and canonical contract schema. Deferred. Current contract consistency is limited to structured representation, not natural-language semantic equivalence.
- J10: Full independently replayed semantic validation of historical receipts. Pending; journal rechecks signed receipts and evidence digests but does not rerun historical sentinels.

## Candidate-local decisions

Single authoritative SQLite store for mock effects; exact-head single-use operator approvals; fixed four-sentinel coverage; mandatory direct evaluator invocation; full signed evidence retention; no dynamic administration; separate alternative service path. These choices deliberately reduce scope to make the reference judgment boundary testable. They do not establish final architecture or production readiness.
