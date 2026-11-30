# v0.19 — Final construction cutoff (tranche 55)

The Operator requested stopping at tranche 55. This candidate freezes development, not production approval. No external effects or publication are performed.

## Architecture and scope
`FinalWitness` pins one successor authority identity and its predecessor pin, verifies the full exported history using the v0.18 public-key verification adapter, retains its exact prefix and signs a new checkpoint in a SQLite transaction. Requests must carry an authority signature, exact expected head, bundle digest, nonce, and bounded validity window. The witness independently checks the original selection/action authorization deadlines and clock floor before commit. Signed responses bind the caller nonce. `WitnessedBoundary` checks alignment before calling the candidate authority, then submits the exact next export; only the witness record represents a protected mock effect in this version. If a local record leads the witness, ordinary operations block. Explicit `publish_candidate(previous)` can forward exactly one valid unexpired entry; it cannot rebaseline or skip entries. Lost acknowledgement after witness commit can be reconciled by reading the signed current checkpoint.

## Tranche disposition
- 50: Authenticated request/reply reference interface; no independent OS process or remote transport deployed. The wrapper holds trusted in-process references including the authority and witness key owners.
- 51: Mandatory checkpoint comparison and witness-owned commitment within the new reference path. No external host retention.
- 52: One authority pinned per explicitly provisioned witness; global uniqueness across cloned or independently provisioned stores not solved.
- 53: Prior v0.18 fence and witness-owned ledger exclude unselected candidates within the reference boundary. Physical previous-writer revocation and legacy-path exclusion not implemented.
- 54: Repeated epoch transition and retirement deferred, not replaced with a reset.
- 55: Regression accounting, all-record updates, freeze.

## Trust assumptions and limitations
The witness and authority use separate stores and keys, but remain same-process reference objects. The public-key adapter still reads live predecessor evidence using existing source objects. No separate authentication of an OS service identity, no off-host trust, no independent clock, no verifier diversity. Joint rollback of authority and witness is a demonstrated vulnerability; duplicate independent provisioning is outside this boundary. Historical replay and the bounded full export may become expensive or exceed capacity. The witness does not prove actual external execution or completion. A compromised caller with direct access to legacy objects can continue to write legacy candidate records. Request nonce freshness depends on caller generation; signature freshness does not prove current state under rollback. The recovery API can forward an unexpired exact local lead, but cannot safely resolve an expired or divergent branch. Candidate-local choices: signed envelopes, full bundle retention, one-step exact prefix comparison, 60-second maximum request window, separate SQLite store and no automatic recovery. No licensing decision was made.

## Construction freeze
No tranche 56. No production or publication clearance. Outstanding requirements retained in records/error-log.md. All predecessor code and tests preserved. For executed evidence see validation/coverage-v0.19.md. The original anonymized release remains a separate artifact; this development archive is not yet a publication-ready distribution.
