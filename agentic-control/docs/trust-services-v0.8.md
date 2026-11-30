# Independent trust services — v0.8

## Scope and design

Nine Linux identities: the eight from v0.7 plus trust UID. Trust service owns a private SQLite database and Ed25519 signing key. Root-owned config pins socket identity, public key and allowed peers. Controller can request head, event, prepare and finalize; supervisor can only read head/event and independently verify a snapshot of the signed hash chain. Agent has no direct trust access. Existing sentinel, administrative and admission checks stay in the controller. The trust service independently validates signatures and head binding on submitted admin envelopes, but cannot prove every admin action was submitted or correctly applied. A remote controller uses the inherited domain service with an injected kernel factory, not a user-selectable runtime class.

Genesis is explicitly provisioned using the initial operational fingerprint, admin public key and manifest pin. No automatic bootstrap of a missing trust store. All requests have fresh random nonce; signed responses bind request digest and nonce. Event receipts have a separate signature domain, index and previous receipt digest. SQLite serializes compare-and-swap, receipt creation, unique transaction ID record and head update. Max 10,000 events; fail closed at capacity, no retention policy. A pending prepare can consume the last event and prevent finalize: reserve capacity before prepare in future revision. Chain audit is a point-in-time integrity check, not proof of continuity against rollback of the trust store. Audit rejects changes during traversal; it is linear, not a continuous watchdog.

## Protocol and failure semantics

1. Fetch pinned signed head. Require no pending transition and equality to local row fingerprint.
2. Within the local write transaction, compute the proposed row and request trust prepare with expected head, new fingerprint, unique tx, session, and optional admin command. Trust service persists prepare before returning a signed receipt.
3. Commit local row, then compare actual local fingerprint to proposal.
4. Finalize with prepared event digest, tx and claimed observed fingerprint. Trust service atomically advances head and appends signed `CONTROLLER_REPORTED_COMMIT`.
5. Controller verifies receipt and current checkpoint before returning. Observations check head again and reject changes.

Crash before trust prepare: local transaction rolls back. Crash after prepare but before local commit: pending persists, local row rolls back, new work blocked (tested via real process exit). Crash after local commit before finalization: pending persists by protocol design, but this precise boundary has not been fault-injection tested in v0.8. Lost response after finalize: caller receives uncertain result; independent journal retains receipt. This version provides forensic observation and quarantine, not a complete signed reconciliation or idempotent client RPC protocol. No automatic recovery/cancel is allowed. An operator must inspect evidence outside the current runtime; a future independently authorized reconciliation path is needed.

## Explicit adversarial limitation

A controller possessing its own legitimate identity can submit arbitrary candidate fingerprints and claim commit. Test `test_controller_claim_is_not_proof` documents this admitted attack, not its prevention. A controller can hide unauthorized changes by obtaining new journal receipts, bypass application logic or omit admin evidence. Journal service does not read or validate operational rows, verify complete evaluator reports or gate effects itself. It cannot independently attest execution or completion. It can protect its own records against direct controller filesystem writes, reject stale CAS and identify interrupted transactions; it does not prevent Byzantine controller behavior. A compromised trust-service owner can rewrite its own journal and keys; full rollback of both stores remains out of scope. Full signed evaluator reports still reside in controller-owned state. The supervisor reads transition history, not independent external evidence; it has no mutation rights or authority. Root and trusted provisioner remain trusted infrastructure assumptions, not agent privileges.

## Next proof obligations

Independent transition validation and effect mediation; split trust anchor and attestation ownership; supervisor-owned pinned high-water mark or external witness; independent recovery evidence; signed operator reconciliation; idempotent durable client receipts; complete code/dependency attestation; resource quotas and retention; new admin key proof of possession. Continue to prohibit real effects and production promotion.
