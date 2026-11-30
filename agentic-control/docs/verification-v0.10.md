# v0.10 independent historical verification

## Scope and trust

A separate verifier reconstructs the exact static v0.9 mock transition model from independently pinned genesis (including its initial clock), policy, contract, manifest and public keys. No judgment private key, controller-supplied authorization result or execution privilege is needed. The verifier shares canonical encoding, schema primitives, cryptographic helpers and protocol constants with the candidate; independent judgment logic is not independent implementation diversity. Host, provisioning, canonical serialization, dependency integrity and public-key authenticity remain assumptions.

## Proof obligations

1. Reconstruct sequence, previous receipt digest, budget and head clock from genesis.
2. Authenticate receipt and exact evidence hash; reject unknown fields, malformed JSON and duplicate keys.
3. Verify signed operator approval binds config, deployment, prior head, exact action and transaction. Verify recorded times fall within the approval window; no external trusted timestamp is established.
4. Independently derive policy, scope, contract consistency and budget checks. A signed PASS cannot override a denial.
5. Reconstruct the exact expected evidence snapshot and report binding. Require four configured signed PASS results and unique challenges. Do not accept type confusion (canonical comparison distinguishes bool and integer).
6. Reject missing or reordered evidence, reused transactions and unsupported completion. Status remains EXECUTED_UNVERIFIED.
7. For authenticated collection, bind each signed response to a freshly generated request nonce and request digest; reject changed head or missing history. Transaction IDs must be supplied by the caller. The collector verifies history, not a freshness lease.
8. For witness advancement, independently replay the proposed history, transactionally compare its prefix with the signed retained checkpoint, and update only if the exact prefix is preserved. Same head is idempotent; lower, divergent, or longer divergent history rejected. Missing store is not recreated.
9. Witness observations are non-authorizing. Signed checkpoint status HISTORY_VERIFIED is a claim about the supplied historical record under the pinned model, not a claim of physical external effects or present host health.

## Bounds and remaining risks

32 MiB canonical bundle cap; 1000 events maximum; full replay is linear in history. The input transport must enforce its own pre-allocation/message limits. No durable independent nonce registry, trusted timestamp authority or cross-store atomicity. The witness is a separately retainable reference component, not an OS-deployed trust domain in v0.10. Joint rollback of both databases is a known counterexample; the witness cannot detect history withheld before it observes it. The judgment path is unchanged and can continue work without witness approval. No automatic quarantine of judgment or recovery/rebaseline. No external execution, production or publication. Future design: protected witness process, mandatory pre/post commitment receipts, continuity leases or equivalent, independent external checkpoint retention, failure reconciliation, legacy route exclusion and rollback fault tests. Operator approval required for production.
