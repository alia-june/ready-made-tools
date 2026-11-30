# v0.18 — Exclusive successor authority (reference)

Production locked. No external effects, publication, or migration. One trusted provisioner establishes one authority per exact v0.16 predecessor pin. `fencing.py` is an alternative reference boundary over v0.17 signed registry records. It does not alter any predecessor code.

## Tranches 43–47

43: One transactional selection slot in a separately provisioned SQLite authority. The Operator signs the authority identity, exact source pin, successor descriptor and registry genesis digest. Selection verifies the v0.17 continuation authorization at both original creation and authority acceptance. It is permanent for the lifetime of this database; no reset, replacement or unselect endpoint. Concurrent selection attempts admit at most one.

44: The selected registry's public key, verified successor configuration, exact head and selection-derived fencing identifier bind each accepted record. The authority retains the full signed records and signs a chain of receipts. It independently replays the registry history and re-evaluates each candidate at its own acceptance time. It uses the existing source guard to lock and compare both predecessor stores during acceptance. A predecessor change blocks the authority. This does not physically prevent old writers, revoke their keys or protect legacy endpoints. Only authority ledger records count as protected v0.18 mock effects. A fencing identifier is public binding data, not a secret or permission. All commits still need the original Operator signatures, valid policy, evidence and successor history.

45: Exact expected authority receipt-head comparison is mandatory for mutations. This detects rollback when the caller independently retains the current head. It does not establish that the caller retained it independently. The authority is not a separately deployed OS or off-host service; no independently operating witness is mandated. A second provisioned authority, or a rollback of the authority combined with an old retained pin, still admits duplicated records (tested known limits). No global uniqueness or distributed consensus claim.

46: Export includes the selection descriptor and Operator command, full successor registry records and authority receipts. A public-key-only authority adapter can reconstruct and verify the export against a separately retained expected head, with trusted source objects and the exact pinned predecessor still available. It does not export the complete predecessor evidence, is not self-contained, and reuses the existing verifier implementation. A valid receipt does not grant authority or attest to external effects. Truncated or re-signed semantically invalid exports fail against the appropriate pin or semantic checks. Export size is bounded by the existing parser limit; near-capacity export overhead is a remaining issue.

47: Repeated epochs and explicit retirement of rejected successor candidates deferred. The authority holds a single immutable selection, and the inherited fixed-genesis source summary is still required. Arbitrary reselection would undermine uniqueness. A successor transition must carry the authority identity, retained head, budgets and tombstones forward under a separately designed fencing protocol. Do not clear or recreate the authority to resume work.

## Validation and trust boundary

Selection and acceptance record + receipt changes are one SQLite transaction, with injected before/after-commit faults. Final expiry checks prevent a record or selection that expires during verification from committing. Timing remains host-clock dependent. Authority signing key cannot equal the predecessor keys or selected registry/judgment key. Input objects and provisioner remain trusted reference interfaces. No OS-level access control, external trusted clock, off-host checkpoint, or real interception has been established for v0.18. SQLite ownership, code integrity, and independently retained heads remain assumptions. Joint rollback, competing authorities, predecessor denial of service, unknown legacy identities/effects, and storage/replay limits remain open. No formal proof of non-bypassability.

## Candidate-local decisions

One authoritative database per pinned predecessor, one permanent selection, selection-bound public fencing identifier, Ed25519 receipt chain, existing verifier and source guard, 32 MiB aggregate record/selection/receipt cap, max 1,000 effect records, exact expected receipt head, public-key-only export replay. No permanent implementation or deployment choices inferred.
